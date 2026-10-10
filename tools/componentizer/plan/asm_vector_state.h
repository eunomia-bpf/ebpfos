// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/BinaryFormat/Dwarf.h"

namespace asm_lifter {
// Scalar qwords hold pairs of dwords in overlapping XMM/YMM/ZMM registers.
// Legacy SSE writes preserve upper lanes; VEX/EVEX writes zero them. No LLVM vector
// operation is needed by the BPF backend. Unbound lanes are frozen unknowns
// and participate in the function emitter's ordinary live-state rejection.
class VectorState {
  IRBuilder<> &builder;
  Function &function;
  ObjectDecoder &decoder;
  std::array<std::array<AllocaInst *,8>,32> slots{};
  AllocaInst *sha256Packet=nullptr;
  AllocaInst *shuffleData=nullptr,*shuffleMask=nullptr,*shuffleOutput=nullptr;
  struct AlignmentRequest { WeakTrackingVH access,address; Align required; };
  SmallVector<AlignmentRequest> alignmentRequests;
  struct Register {unsigned index,lanes;};
  std::optional<Register> reg(unsigned number) {
    StringRef name=decoder.registers->getName(number);unsigned lanes=0,index;
    if (name.consume_front("XMM")) lanes=4;
    else if (name.consume_front("YMM")) lanes=8;
    else if (name.consume_front("ZMM")) lanes=16;
    if (!lanes || name.getAsInteger(10,index) || index>=32) return std::nullopt;
    return Register{index,lanes};
  }
  AllocaInst *slot(unsigned index,unsigned lane) {
    auto *&result=slots[index][lane];
    if (!result) {
      IRBuilder<> entry(&function.getEntryBlock(),function.getEntryBlock().begin());
      result=entry.CreateAlloca(entry.getInt64Ty());
      entry.CreateStore(entry.CreateFreeze(PoisonValue::get(entry.getInt64Ty()),"unbound.vector."+Twine(index)+"."+Twine(lane)),result);
    }
    return result;
  }
  SmallVector<Value *,16> read(unsigned number) {
    auto r=reg(number);SmallVector<Value *,16> result;
    if (!r) return result;
    for (unsigned i=0;i<r->lanes;i+=2) {
      Value *words=builder.CreateLoad(builder.getInt64Ty(),slot(r->index,i/2));
      result.push_back(builder.CreateTrunc(words,builder.getInt32Ty()));
      result.push_back(builder.CreateTrunc(builder.CreateLShr(words,32),builder.getInt32Ty()));
    }
    return result;
  }
  bool write(unsigned number,ArrayRef<Value *> values,bool zeroUpper) {
    auto r=reg(number);if (!r || r->lanes!=values.size()) return false;
    for (unsigned i=0;i<values.size();i+=2) builder.CreateStore(pair(values,i),slot(r->index,i/2));
    if (zeroUpper) for (unsigned i=values.size()/2;i<8;++i)
      builder.CreateStore(builder.getInt64(0),slot(r->index,i));
    return true;
  }
  SmallVector<Value *,16> load(Value *address,unsigned count,Align alignment=Align(1)) {
    SmallVector<Value *,16> result;
    for (unsigned i=0;i<count;++i) {
      auto *pointer=builder.CreateGEP(builder.getInt8Ty(),builder.CreateIntToPtr(address,builder.getPtrTy()),builder.getInt64(i*4));
      auto *value=builder.CreateAlignedLoad(builder.getInt32Ty(),pointer,Align(1));
      if (alignment>Align(1)) alignmentRequests.push_back({value,address,commonAlignment(alignment,i*4)});
      result.push_back(value);
    }
    return result;
  }
  Value *pair(ArrayRef<Value *> words,unsigned i) {
    return builder.CreateOr(builder.CreateZExt(words[i],builder.getInt64Ty()),
        builder.CreateShl(builder.CreateZExt(words[i+1],builder.getInt64Ty()),32));
  }
  SmallVector<Value *,16> rounds2(ArrayRef<Value *> left,ArrayRef<Value *> right,
                                 ArrayRef<Value *> message) {
    auto *module=function.getParent();Function *helper=nullptr;
    for (auto &candidate:*module)
      if (candidate.hasLocalLinkage() && candidate.getFnAttribute("ebpfos.asm.opcode").getValueAsString()=="SHA256RNDS2rr") {
        helper=&candidate;break;
      }
    if (!helper) {
      auto *signature=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
      helper=Function::Create(signature,GlobalValue::PrivateLinkage,"__ebpfos_mc_sha256rnds2",module);
      helper->addFnAttr("ebpfos.asm.opcode","SHA256RNDS2rr");helper->addFnAttr(Attribute::NoInline);
      // This is the compiler's fixed private packet, not a recovered native
      // pointee. Keep its actual layout available to normal BTF lowering.
      DIBuilder debug(*module);auto *file=debug.createFile("LLVM MC computational opcodes","");
      auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C_plus_plus,file,"eBPFOS LLVM MC",false,"",0);
      auto *word=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
      auto *array=debug.createArrayType(320,32,word,debug.getOrCreateArray({debug.getOrCreateSubrange(0,10)}));
      auto *packetType=debug.createPointerType(array,64);
      auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr,packetType}));
      auto *scope=debug.createFunction(unit,helper->getName(),helper->getName(),file,0,prototype,0,
          DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
      helper->setSubprogram(scope);
      IRBuilder<> body(BasicBlock::Create(function.getContext(),"entry",helper));
      Value *packet=helper->getArg(0);packet->setName("words");
      SmallVector<Value *,10> input;
      for (unsigned i=0;i<10;++i)
        input.push_back(body.CreateAlignedLoad(body.getInt32Ty(),body.CreateGEP(body.getInt32Ty(),packet,body.getInt64(i)),Align(4)));
      auto rotate=[&](Value *word,unsigned count) {
        return body.CreateOr(body.CreateLShr(word,count),body.CreateShl(word,32-count));
      };
      auto sigma=[&](Value *word,unsigned a,unsigned b,unsigned c) {
        return body.CreateXor(body.CreateXor(rotate(word,a),rotate(word,b)),rotate(word,c));
      };
      Value *a=input[7],*b=input[6],*c=input[3],*d=input[2];
      Value *e=input[5],*f=input[4],*g=input[1],*h=input[0];
      for (unsigned round=0;round<2;++round) {
        Value *choice=body.CreateXor(body.CreateAnd(e,f),body.CreateAnd(body.CreateNot(e),g));
        Value *majority=body.CreateXor(body.CreateXor(body.CreateAnd(a,b),body.CreateAnd(a,c)),body.CreateAnd(b,c));
        Value *first=body.CreateAdd(body.CreateAdd(h,sigma(e,6,11,25)),body.CreateAdd(choice,input[8+round]));
        Value *second=body.CreateAdd(sigma(a,2,13,22),majority);
        h=g;g=f;f=e;e=body.CreateAdd(d,first);d=c;c=b;b=a;a=body.CreateAdd(first,second);
      }
      unsigned i=0;
      for (Value *word:{f,e,b,a})
        body.CreateAlignedStore(word,body.CreateGEP(body.getInt32Ty(),packet,body.getInt64(i++)),Align(4));
      body.CreateRetVoid();
      auto *parameter=debug.createParameterVariable(scope,"words",1,file,0,packetType,true);
      auto *location=DILocation::get(function.getContext(),0,0,scope);
      debug.insertDbgValueIntrinsic(packet,parameter,debug.createExpression(),location,&*helper->getEntryBlock().getFirstInsertionPt());
      for (auto &block:*helper) for (auto &instruction:block) instruction.setDebugLoc(location);
      debug.finalize();
    }
    if (!sha256Packet) {
      IRBuilder<> entry(&function.getEntryBlock(),function.getEntryBlock().begin());
      sha256Packet=entry.CreateAlloca(ArrayType::get(builder.getInt32Ty(),10),nullptr,"sha256.words");
      sha256Packet->setAlignment(Align(4));
    }
    SmallVector<Value *,10> input(left.begin(),left.end());input.append(right.begin(),right.end());
    input.push_back(message[0]);input.push_back(message[1]);
    for (unsigned i=0;i<input.size();++i)
      builder.CreateAlignedStore(input[i],builder.CreateGEP(builder.getInt32Ty(),sha256Packet,builder.getInt64(i)),Align(4));
    builder.CreateCall(helper,{sha256Packet});SmallVector<Value *,16> result;
    for (unsigned i=0;i<4;++i)
      result.push_back(builder.CreateAlignedLoad(builder.getInt32Ty(),builder.CreateGEP(builder.getInt32Ty(),sha256Packet,builder.getInt64(i)),Align(4)));
    return result;
  }
  void store(Value *base,ArrayRef<Value *> words,Align alignment=Align(1)) {
    for (unsigned i=0;i<words.size();++i) {
      auto *pointer=builder.CreateGEP(builder.getInt8Ty(),builder.CreateIntToPtr(base,builder.getPtrTy()),builder.getInt64(i*4));
      auto *value=builder.CreateAlignedStore(words[i],pointer,Align(1));
      if (alignment>Align(1)) alignmentRequests.push_back({value,base,commonAlignment(alignment,i*4)});
    }
  }
public:
  VectorState(IRBuilder<> &builder,Function &function,ObjectDecoder &decoder):
    builder(builder),function(function),decoder(decoder) {}
  void allocas(SmallVectorImpl<AllocaInst *> &out) {
    for (auto &parts:slots) for (auto *part:parts) if (part) out.push_back(part);
  }
  bool validateAlignments(std::string &error,ScalarEvolution &evolution) {
    // Register spills hide pointer facts until promotion. Every load starts
    // with alignment one; prove all requirements before attaching alignment.
    for (const auto &request:alignmentRequests) {
      auto *access=dyn_cast_or_null<Instruction>(static_cast<Value *>(request.access));
      if (!access) continue; // LLVM removed a dead access.
      Value *pointer=isa<LoadInst>(access)?cast<LoadInst>(access)->getPointerOperand():cast<StoreInst>(access)->getPointerOperand();
      // ScalarEvolution carries divisibility through induction PHIs (for
      // example an aligned table address advanced by whole SIMD blocks).
      // ValueTracking alone cannot generally prove these cyclic addresses.
      // Query the original integer address, before IntToPtr hides its SCEV.
      // Each word offset is divisible by the request's common alignment.
      bool aligned=getKnownAlignment(pointer,function.getParent()->getDataLayout())>=request.required;
      if (!aligned)
        if (Value *address=request.address)
          aligned=evolution.getMinTrailingZeros(evolution.getSCEV(address))>=Log2_64(request.required.value());
      if (!aligned) {
        error=isa<LoadInst>(access)?"aligned vector load requires a typed alignment fact":
            "aligned vector store requires a typed alignment fact";return false;
      }
    }
    for (const auto &request:alignmentRequests)
      if (auto *access=dyn_cast_or_null<Instruction>(static_cast<Value *>(request.access))) {
        if (auto *load=dyn_cast<LoadInst>(access)) load->setAlignment(request.required);
        else cast<StoreInst>(access)->setAlignment(request.required);
      }
    return true;
  }
  void clobberCABI() {
    // SysV C gives no preserved SIMD registers. Initialize every lane at
    // this program point, including lanes first accessed after the call.
    for (unsigned r=0;r<32;++r) for (unsigned i=0;i<8;++i)
      builder.CreateStore(builder.CreateFreeze(PoisonValue::get(builder.getInt64Ty()),
          "unbound.call.vector"),slot(r,i));
  }
  // Return 0 for another opcode, 1 for emitted, -1 for a malformed operand.
  int emit(const MCInst &inst,StringRef opcode,
      const std::function<Value *(unsigned)> &scalar,
      const std::function<Value *(unsigned,unsigned)> &address,std::string &error) {
    bool vexAlias=false;unsigned arithmeticLanes=4;
    auto fail=[&]() {if (error.empty()) error="invalid vector operand";return -1;};
    auto finish=[&](ArrayRef<Value *> words,bool vex=false) {
      return write(inst.getOperand(0).getReg(),words,vex || vexAlias)?1:fail();
    };
    if (opcode=="VZEROUPPER") {
      if (inst.getNumOperands()) return fail();
      for (unsigned r=0;r<16;++r) for (unsigned i=2;i<8;++i)
        builder.CreateStore(builder.getInt64(0),slot(r,i));
      return 1;
    }
    if (opcode=="VMOVDQArr" || opcode=="VMOVDQArr_REV" ||
        opcode=="VMOVDQAYrr" || opcode=="VMOVDQAYrr_REV") {
      if (inst.getNumOperands()!=2) return fail();
      auto words=read(inst.getOperand(1).getReg());return finish(words,true);
    }
    if (opcode=="VMOVDQUrm" || opcode=="VMOVDQArm" ||
        opcode=="VMOVDQUYrm" || opcode=="VMOVDQAYrm" || opcode=="VPMOVZXBDYrm") {
      if (inst.getNumOperands()!=6) return fail();
      auto r=reg(inst.getOperand(0).getReg());if (!r || (r->lanes!=4 && r->lanes!=8)) return fail();
      Value *base=address(1,opcode=="VPMOVZXBDYrm"?8:r->lanes*4);if (!base) return fail();
      auto *pointer=builder.CreateIntToPtr(base,builder.getPtrTy());
      Align alignment(1);
      if (opcode=="VMOVDQArm" || opcode=="VMOVDQAYrm") {
        alignment=Align(r->lanes*4);
      }
      SmallVector<Value *,16> words;
      if (opcode=="VPMOVZXBDYrm") {
        if (r->lanes!=8) return fail();
        for (unsigned i=0;i<8;++i) {
          auto *byte=builder.CreateGEP(builder.getInt8Ty(),pointer,builder.getInt64(i));
          words.push_back(builder.CreateZExt(builder.CreateAlignedLoad(builder.getInt8Ty(),byte,Align(1)),builder.getInt32Ty()));
        }
      } else words=load(base,r->lanes,alignment);
      return finish(words,true);
    }
    if (opcode=="VMOVDI2PDIrr") {
      if (inst.getNumOperands()!=2) return fail();
      Value *value=scalar(inst.getOperand(1).getReg());if (!value || !value->getType()->isIntegerTy(32)) return fail();
      return finish({value,builder.getInt32(0),builder.getInt32(0),builder.getInt32(0)},true);
    }
    if (opcode=="VMOVDQUmr" || opcode=="VMOVDQUYmr" || opcode=="VMOVDQAmr" ||
        opcode=="VMOVDQAYmr" || opcode=="VMOVPQI2QImr") {
      if (inst.getNumOperands()!=6) return fail();
      auto words=read(inst.getOperand(5).getReg());
      if (words.size()!=((opcode=="VMOVDQUYmr" || opcode=="VMOVDQAYmr")?8U:4U)) return fail();
      Value *base=address(0,opcode=="VMOVPQI2QImr"?8:words.size()*4);if (!base) return fail();
      if (opcode=="VMOVPQI2QImr")
        builder.CreateAlignedStore(pair(words,0),builder.CreateIntToPtr(base,builder.getPtrTy()),Align(1));
      else store(base,words,(opcode=="VMOVDQAmr" || opcode=="VMOVDQAYmr")?Align(words.size()*4):Align(1));
      return 1;
    }
    if (opcode=="VEXTRACTI128rr") {
      if (inst.getNumOperands()!=3 || !inst.getOperand(2).isImm()) return fail();
      auto words=read(inst.getOperand(1).getReg());if (words.size()!=8) return fail();
      unsigned first=(inst.getOperand(2).getImm()&1)*4;
      return finish(ArrayRef<Value *>(words).slice(first,4),true);
    }
    if (opcode=="VPERM2I128rr") {
      if (inst.getNumOperands()!=4 || !inst.getOperand(3).isImm()) return fail();
      auto left=read(inst.getOperand(1).getReg()),right=read(inst.getOperand(2).getReg());
      if (left.size()!=8 || right.size()!=8) return fail();
      unsigned control=inst.getOperand(3).getImm()&255;SmallVector<Value *,16> result;
      for (unsigned half=0;half<2;++half) {
        unsigned select=(control>>(half*4))&3;
        for (unsigned word=0;word<4;++word)
          result.push_back(control&(8U<<(half*4))?builder.getInt32(0):
              select<2?left[select*4+word]:right[(select-2)*4+word]);
      }
      return finish(result,true);
    }
    if (opcode=="VPERMI2DZ256rr") {
      if (inst.getNumOperands()!=4) return fail();
      auto indices=read(inst.getOperand(1).getReg());
      auto left=read(inst.getOperand(2).getReg()),right=read(inst.getOperand(3).getReg());
      if (indices.size()!=8 || left.size()!=8 || right.size()!=8) return fail();
      SmallVector<Value *,16> result;
      for (unsigned i=0;i<8;++i) {
        Value *index=builder.CreateAnd(indices[i],builder.getInt32(15));
        Value *chosen=left[0];
        for (unsigned n=1;n<16;++n)
          chosen=builder.CreateSelect(builder.CreateICmpEQ(index,builder.getInt32(n)),n<8?left[n]:right[n-8],chosen);
        result.push_back(chosen);
      }
      return finish(result,true);
    }
    if (opcode=="VPTERNLOGDZ128rri") {
      if (inst.getNumOperands()!=5 || !inst.getOperand(4).isImm()) return fail();
      auto a=read(inst.getOperand(1).getReg()),b=read(inst.getOperand(2).getReg()),c=read(inst.getOperand(3).getReg());
      if (a.size()!=4 || b.size()!=4 || c.size()!=4) return fail();
      unsigned table=inst.getOperand(4).getImm()&255;
      SmallVector<Value *,16> result;
      for (unsigned i=0;i<4;++i) {
        Value *word=builder.getInt32(0);
        for (unsigned bit=0;bit<8;++bit) if (table&(1U<<bit)) {
          Value *term=builder.CreateAnd(bit&4?a[i]:builder.CreateNot(a[i]),bit&2?b[i]:builder.CreateNot(b[i]));
          term=builder.CreateAnd(term,bit&1?c[i]:builder.CreateNot(c[i]));
          word=builder.CreateOr(word,term);
        }
        result.push_back(word);
      }
      return finish(result,true);
    }
    if (opcode=="VPADDDrr" || opcode=="VPADDQrr" || opcode=="VPXORrr" ||
        opcode=="VPSHUFDri" || opcode=="VPRORDZ128ri") {
      if (inst.getNumOperands()!=3) return fail();
      auto left=read(inst.getOperand(1).getReg());if (left.size()!=4) return fail();
      SmallVector<Value *,16> right,result;
      bool imm=opcode=="VPSHUFDri" || opcode=="VPRORDZ128ri";
      if (imm) {if (!inst.getOperand(2).isImm()) return fail();}
      else {right=read(inst.getOperand(2).getReg());if (right.size()!=4) return fail();}
      if (opcode=="VPADDQrr") {
        for (unsigned i=0;i<4;i+=2) {
          Value *sum=builder.CreateAdd(pair(left,i),pair(right,i));
          result.push_back(builder.CreateTrunc(sum,builder.getInt32Ty()));
          result.push_back(builder.CreateTrunc(builder.CreateLShr(sum,32),builder.getInt32Ty()));
        }
      } else for (unsigned i=0;i<4;++i) {
        if (opcode=="VPADDDrr") result.push_back(builder.CreateAdd(left[i],right[i]));
        else if (opcode=="VPXORrr") result.push_back(builder.CreateXor(left[i],right[i]));
        else if (opcode=="VPSHUFDri") result.push_back(left[(inst.getOperand(2).getImm()>>(i*2))&3]);
        else {
          unsigned shift=inst.getOperand(2).getImm()&31;
          result.push_back(builder.CreateOr(builder.CreateLShr(left[i],shift),builder.CreateShl(left[i],(32-shift)&31)));
        }
      }
      return finish(result,true);
    }
    // YMM arithmetic uses the same scalar dwords as SSE. Shuffles below
    // retain their separate 128-bit lanes; only VPERM2I128 crosses halves.
    for (auto [wide,narrow]:{std::pair<StringRef,StringRef>{"VPSHUFBYrr","PSHUFBrr"},
        {"VPADDDYrr","PADDDrr"},{"VPADDDYrm","PADDDrm"},{"VPORYrr","PORrr"},
        {"VPXORYrr","PXORrr"},{"VPSHUFDYri","PSHUFDri"},{"VPALIGNRYrri","PALIGNRrri"},
        {"VPSLLDYri","PSLLDri"},{"VPSRLDYri","PSRLDri"},
        {"VPSRLQYri","PSRLQri"},{"VPSLLQYri","PSLLQri"}})
      if (opcode==wide) {opcode=narrow;vexAlias=true;arithmeticLanes=8;break;}
    // These VEX XMM forms have the same explicit MC operand positions as
    // their SSE counterparts, but zero the upper register lanes.
    if (!vexAlias) {
      vexAlias=opcode=="VPSHUFBrr" || opcode=="VPORrr" || opcode=="VPXORrr" ||
          opcode=="VPADDDrm" || opcode=="VPALIGNRrri" || opcode=="VPSLLDri" ||
          opcode=="VPSRLDri" || opcode=="VPSRLQri" || opcode=="VPSLLQri";
      if (vexAlias) opcode=opcode.drop_front();
    }
    if (opcode=="MOVDQArr") {
      if (inst.getNumOperands()!=2) return fail();
      auto words=read(inst.getOperand(1).getReg());return finish(words);
    }
    if (opcode=="MOVDQUrm" || opcode=="MOVDQArm" || opcode=="MOVDI2PDIrm") {
      if (inst.getNumOperands()!=6) return fail();
      auto r=reg(inst.getOperand(0).getReg());if (!r || r->lanes!=4) return fail();
      Value *base=address(1,opcode=="MOVDI2PDIrm"?4:16);if (!base) return fail();
      Align alignment(1);
      if (opcode=="MOVDQArm") {
        alignment=Align(16);
      }
      auto words=load(base,opcode=="MOVDI2PDIrm"?1:4,alignment);
      while (words.size()<4) words.push_back(builder.getInt32(0));
      return finish(words);
    }
    if (opcode=="MOVDI2PDIrr") {
      if (inst.getNumOperands()!=2) return fail();
      Value *value=scalar(inst.getOperand(1).getReg());if (!value || !value->getType()->isIntegerTy(32)) return fail();
      return finish({value,builder.getInt32(0),builder.getInt32(0),builder.getInt32(0)});
    }
    if (opcode=="MOV64toPQIrr") {
      if (inst.getNumOperands()!=2) return fail();
      Value *value=scalar(inst.getOperand(1).getReg());if (!value || !value->getType()->isIntegerTy(64)) return fail();
      return finish({builder.CreateTrunc(value,builder.getInt32Ty()),
          builder.CreateTrunc(builder.CreateLShr(value,32),builder.getInt32Ty()),builder.getInt32(0),builder.getInt32(0)});
    }
    if (opcode=="MOVDQUmr" || opcode=="MOVDQAmr" || opcode=="MOVPQI2QImr") {
      if (inst.getNumOperands()!=6) return fail();
      auto words=read(inst.getOperand(5).getReg());if (words.size()!=4) return fail();
      Value *base=address(0,opcode=="MOVPQI2QImr"?8:16);if (!base) return fail();
      if (opcode=="MOVPQI2QImr")
        builder.CreateAlignedStore(pair(words,0),builder.CreateIntToPtr(base,builder.getPtrTy()),Align(1));
      else store(base,words,opcode=="MOVDQAmr"?Align(16):Align(1));
      return 1;
    }
    if (opcode=="SHA256MSG1rr" || opcode=="SHA256MSG2rr" || opcode=="SHA256RNDS2rr") {
      if (inst.getNumOperands()!=3) return fail();
      auto left=read(inst.getOperand(1).getReg()),right=read(inst.getOperand(2).getReg());
      if (left.size()!=4 || right.size()!=4) return fail();
      auto rotate=[&](Value *word,unsigned count) {
        return builder.CreateOr(builder.CreateLShr(word,count),builder.CreateShl(word,32-count));
      };
      auto sigma=[&](Value *word,unsigned a,unsigned b,unsigned c,bool shift) {
        return builder.CreateXor(builder.CreateXor(rotate(word,a),rotate(word,b)),
            shift?builder.CreateLShr(word,c):rotate(word,c));
      };
      SmallVector<Value *,16> result;
      if (opcode=="SHA256MSG1rr") {
        for (unsigned i=0;i<4;++i)
          result.push_back(builder.CreateAdd(left[i],sigma(i<3?left[i+1]:right[0],7,18,3,true)));
      } else if (opcode=="SHA256MSG2rr") {
        for (unsigned i=0;i<4;++i)
          result.push_back(builder.CreateAdd(left[i],sigma(i<2?right[i+2]:result[i-2],17,19,10,true)));
      } else {
        // SHA256RNDS2 implicitly reads the low two dwords of XMM0. The
        // result is A,B,E,F after two rounds, packed from high to low lanes.
        unsigned xmm0=0;
        for (unsigned r=1;r<decoder.registers->getNumRegs();++r)
          if (StringRef(decoder.registers->getName(r))=="XMM0") {xmm0=r;break;}
        auto message=read(xmm0);if (message.size()!=4) return fail();
        result=rounds2(left,right,message);
      }
      return finish(result);
    }
    if (opcode=="PSLLDQri" || opcode=="PSRLDQri") {
      if (inst.getNumOperands()!=3 || !inst.getOperand(2).isImm()) return fail();
      auto words=read(inst.getOperand(1).getReg());if (words.size()!=4) return fail();
      unsigned count=inst.getOperand(2).getImm()&255;SmallVector<Value *,16> result;
      for (unsigned lane=0;lane<4;++lane) {
        Value *word=builder.getInt32(0);
        for (unsigned byte=0;byte<4;++byte) {
          int source=int(lane*4+byte)+(opcode=="PSRLDQri"?int(count):-int(count));
          if (source<0 || source>=16) continue;
          Value *part=builder.CreateAnd(builder.CreateLShr(words[source/4],(source%4)*8),builder.getInt32(255));
          word=builder.CreateOr(word,builder.CreateShl(part,byte*8));
        }
        result.push_back(word);
      }
      return finish(result);
    }
    if (opcode=="PSRLQri" || opcode=="PSLLQri") {
      if (inst.getNumOperands()!=3 || !inst.getOperand(2).isImm()) return fail();
      auto words=read(inst.getOperand(1).getReg());if (words.size()!=arithmeticLanes) return fail();
      unsigned count=inst.getOperand(2).getImm()&255;SmallVector<Value *,16> result;
      for (unsigned i=0;i<arithmeticLanes;i+=2) {
        Value *value=count>=64?builder.getInt64(0):opcode=="PSRLQri"?
            builder.CreateLShr(pair(words,i),count):builder.CreateShl(pair(words,i),count);
        result.push_back(builder.CreateTrunc(value,builder.getInt32Ty()));
        result.push_back(builder.CreateTrunc(builder.CreateLShr(value,32),builder.getInt32Ty()));
      }
      return finish(result);
    }
    if (opcode=="PALIGNRrri") {
      if (inst.getNumOperands()!=4 || !inst.getOperand(3).isImm()) return fail();
      auto left=read(inst.getOperand(1).getReg()),right=read(inst.getOperand(2).getReg());
      if (left.size()!=arithmeticLanes || right.size()!=arithmeticLanes) return fail();
      unsigned shift=inst.getOperand(3).getImm()&255;
      SmallVector<Value *,16> result;
      for (unsigned lane=0;lane<arithmeticLanes;++lane) {
        Value *word=builder.getInt32(0);
        for (unsigned byte=0;byte<4;++byte) {
          unsigned index=shift+(lane%4)*4+byte;
          if (index>=32) continue;
          unsigned half=(lane/4)*4;
          Value *source=index<16?right[half+index/4]:left[half+(index-16)/4];
          Value *part=builder.CreateAnd(builder.CreateLShr(source,(index%4)*8),builder.getInt32(255));
          word=builder.CreateOr(word,builder.CreateShl(part,byte*8));
        }
        result.push_back(word);
      }
      return finish(result);
    }
    bool memoryXor=opcode=="PXORrm";
    bool memoryBinary=memoryXor || opcode=="PADDDrm";
    bool binary=opcode=="PADDDrr" || opcode=="PADDDrm" || opcode=="PADDQrr" || opcode=="PORrr" ||
        opcode=="PXORrr" || memoryXor || opcode=="PUNPCKLDQrr" ||
        opcode=="PUNPCKLQDQrr" || opcode=="PUNPCKHQDQrr" || opcode=="PSHUFBrr";
    bool immediate=opcode=="PSHUFDri" || opcode=="PSLLDri" || opcode=="PSRLDri";
    if (!binary && !immediate) return 0;
    if (inst.getNumOperands()!=(memoryBinary?7U:3U)) return fail();
    auto left=read(inst.getOperand(1).getReg());if (left.size()!=arithmeticLanes) return fail();
    SmallVector<Value *,16> right,result;
    if (binary) {
      if (memoryBinary) {
        Value *base=address(2,arithmeticLanes*4);if (!base) return fail();
        Align alignment(1);
        if (opcode=="PADDDrm" && !vexAlias) {
          alignment=Align(16);
        }
        right=load(base,arithmeticLanes,alignment);
      }
      else right=read(inst.getOperand(2).getReg());
      if (right.size()!=arithmeticLanes) return fail();
    } else if (!inst.getOperand(2).isImm()) return fail();
    if (opcode=="PADDQrr") {
      for (unsigned i=0;i<4;i+=2) {
        Value *sum=builder.CreateAdd(pair(left,i),pair(right,i));
        result.push_back(builder.CreateTrunc(sum,builder.getInt32Ty()));
        result.push_back(builder.CreateTrunc(builder.CreateLShr(sum,32),builder.getInt32Ty()));
      }
    } else if (opcode=="PUNPCKLDQrr") result={left[0],right[0],left[1],right[1]};
    else if (opcode=="PUNPCKLQDQrr") result={left[0],left[1],right[0],right[1]};
    else if (opcode=="PUNPCKHQDQrr") result={left[2],left[3],right[2],right[3]};
    else if (opcode=="PSHUFBrr") {
      // Scalarize YMM byte selection through a bounded loop. Expanding all
      // 32 dynamic selections together creates excessive BPF spill pressure.
      // Each byte still selects only within its own 128-bit lane.
      if (arithmeticLanes==8) {
        unsigned bytes=arithmeticLanes*4;
        // Decoded instructions run in order. Each shuffle consumes all
        // inputs and reads its entire result before another instruction
        // reuses this private storage; no pointer to it escapes.
        if (!shuffleData) {
          IRBuilder<> entry(&function.getEntryBlock(),function.getEntryBlock().begin());
          auto *array=ArrayType::get(builder.getInt8Ty(),bytes);
          shuffleData=entry.CreateAlloca(array,nullptr,"pshufb.data");
          shuffleMask=entry.CreateAlloca(array,nullptr,"pshufb.mask");
          shuffleOutput=entry.CreateAlloca(array,nullptr,"pshufb.output");
          shuffleData->setAlignment(Align(4));shuffleMask->setAlignment(Align(4));shuffleOutput->setAlignment(Align(4));
        }
        auto *data=shuffleData,*mask=shuffleMask,*output=shuffleOutput;
        for (unsigned i=0;i<arithmeticLanes;++i) {
          builder.CreateAlignedStore(left[i],builder.CreateGEP(builder.getInt8Ty(),data,builder.getInt64(i*4)),Align(4));
          builder.CreateAlignedStore(right[i],builder.CreateGEP(builder.getInt8Ty(),mask,builder.getInt64(i*4)),Align(4));
        }
        auto *start=builder.GetInsertBlock();
        auto *loop=BasicBlock::Create(function.getContext(),"pshufb.bytes",&function);
        auto *exit=BasicBlock::Create(function.getContext(),"pshufb.done",&function);
        builder.CreateBr(loop);builder.SetInsertPoint(loop);
        auto *index=builder.CreatePHI(builder.getInt64Ty(),2,"pshufb.index");index->addIncoming(builder.getInt64(0),start);
        Value *control=builder.CreateZExt(builder.CreateLoad(builder.getInt8Ty(),
            builder.CreateGEP(builder.getInt8Ty(),mask,index)),builder.getInt64Ty());
        Value *selected=builder.CreateOr(builder.CreateAnd(index,builder.getInt64(~15ULL)),
            builder.CreateAnd(control,builder.getInt64(15)));
        Value *byte=builder.CreateLoad(builder.getInt8Ty(),builder.CreateGEP(builder.getInt8Ty(),data,selected));
        byte=builder.CreateSelect(builder.CreateICmpEQ(builder.CreateAnd(control,builder.getInt64(128)),builder.getInt64(0)),byte,builder.getInt8(0));
        builder.CreateStore(byte,builder.CreateGEP(builder.getInt8Ty(),output,index));
        Value *next=builder.CreateAdd(index,builder.getInt64(1));index->addIncoming(next,loop);
        auto *branch=builder.CreateCondBr(builder.CreateICmpULT(next,builder.getInt64(bytes)),loop,exit);
        auto &context=function.getContext();
        auto *unroll=MDNode::get(context,{MDString::get(context,"llvm.loop.unroll.disable")});
        auto *vectorize=MDNode::get(context,{MDString::get(context,"llvm.loop.vectorize.enable"),ConstantAsMetadata::get(builder.getFalse())});
        auto *metadata=MDNode::getDistinct(context,{nullptr,unroll,vectorize});metadata->replaceOperandWith(0,metadata);
        branch->setMetadata(LLVMContext::MD_loop,metadata);
        builder.SetInsertPoint(exit);
        for (unsigned i=0;i<arithmeticLanes;++i)
          result.push_back(builder.CreateAlignedLoad(builder.getInt32Ty(),builder.CreateGEP(builder.getInt8Ty(),output,builder.getInt64(i*4)),Align(4)));
      } else {
        // Legacy/XMM masks select from the same 16-byte lane.
        for (unsigned i=0;i<arithmeticLanes;++i) {
          Value *word=builder.getInt32(0);
          for (unsigned byte=0;byte<4;++byte) {
            Value *mask=builder.CreateAnd(builder.CreateLShr(right[i],byte*8),builder.getInt32(255));
            Value *index=builder.CreateAnd(mask,builder.getInt32(15));
            Value *chosen=builder.getInt32(0);
            for (unsigned n=0;n<16;++n) {
              Value *candidate=builder.CreateAnd(builder.CreateLShr(left[n/4],(n%4)*8),builder.getInt32(255));
              chosen=builder.CreateSelect(builder.CreateICmpEQ(index,builder.getInt32(n)),candidate,chosen);
            }
            chosen=builder.CreateSelect(builder.CreateICmpNE(builder.CreateAnd(mask,builder.getInt32(128)),builder.getInt32(0)),builder.getInt32(0),chosen);
            word=builder.CreateOr(word,builder.CreateShl(chosen,byte*8));
          }
          result.push_back(word);
        }
      }
    } else for (unsigned i=0;i<arithmeticLanes;++i) {
      if (opcode=="PADDDrr" || opcode=="PADDDrm") result.push_back(builder.CreateAdd(left[i],right[i]));
      else if (opcode=="PORrr") result.push_back(builder.CreateOr(left[i],right[i]));
      else if (opcode=="PXORrr" || memoryXor) result.push_back(builder.CreateXor(left[i],right[i]));
      else {
        unsigned imm=inst.getOperand(2).getImm()&255;
        if (opcode=="PSHUFDri") result.push_back(left[(i/4)*4+((imm>>((i%4)*2))&3)]);
        else if (imm>=32) result.push_back(builder.getInt32(0));
        else result.push_back(opcode=="PSLLDri"?builder.CreateShl(left[i],imm):builder.CreateLShr(left[i],imm));
      }
    }
    return finish(result);
  }
};
}
