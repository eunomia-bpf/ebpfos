// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>

namespace asm_lifter {
// Scalar dword storage models overlapping XMM/YMM/ZMM registers. Legacy SSE
// writes preserve upper lanes; VEX/EVEX writes zero them. No LLVM vector
// operation is needed by the BPF backend. Unbound lanes are frozen unknowns
// and participate in the function emitter's ordinary live-state rejection.
class VectorState {
  IRBuilder<> &builder;
  Function &function;
  ObjectDecoder &decoder;
  std::array<std::array<AllocaInst *,16>,32> slots{};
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
      result=entry.CreateAlloca(entry.getInt32Ty());
      entry.CreateStore(entry.CreateFreeze(PoisonValue::get(entry.getInt32Ty()),"unbound.vector."+Twine(index)+"."+Twine(lane)),result);
    }
    return result;
  }
  SmallVector<Value *,16> read(unsigned number) {
    auto r=reg(number);SmallVector<Value *,16> result;
    if (!r) return result;
    for (unsigned i=0;i<r->lanes;++i)
      result.push_back(builder.CreateLoad(builder.getInt32Ty(),slot(r->index,i)));
    return result;
  }
  bool write(unsigned number,ArrayRef<Value *> values,bool zeroUpper) {
    auto r=reg(number);if (!r || r->lanes!=values.size()) return false;
    for (unsigned i=0;i<values.size();++i) builder.CreateStore(values[i],slot(r->index,i));
    if (zeroUpper) for (unsigned i=values.size();i<16;++i)
      builder.CreateStore(builder.getInt32(0),slot(r->index,i));
    return true;
  }
  SmallVector<Value *,16> load(Value *address,unsigned count,Align alignment=Align(1)) {
    SmallVector<Value *,16> result;
    for (unsigned i=0;i<count;++i) {
      auto *pointer=builder.CreateGEP(builder.getInt8Ty(),builder.CreateIntToPtr(address,builder.getPtrTy()),builder.getInt64(i*4));
      result.push_back(builder.CreateAlignedLoad(builder.getInt32Ty(),pointer,commonAlignment(alignment,i*4)));
    }
    return result;
  }
  Value *pair(ArrayRef<Value *> words,unsigned i) {
    return builder.CreateOr(builder.CreateZExt(words[i],builder.getInt64Ty()),
        builder.CreateShl(builder.CreateZExt(words[i+1],builder.getInt64Ty()),32));
  }
public:
  VectorState(IRBuilder<> &builder,Function &function,ObjectDecoder &decoder):
    builder(builder),function(function),decoder(decoder) {}
  void allocas(SmallVectorImpl<AllocaInst *> &out) {
    for (auto &parts:slots) for (auto *part:parts) if (part) out.push_back(part);
  }
  void clobberCABI() {
    // SysV C gives no preserved SIMD registers. Initialize every lane at
    // this program point, including lanes first accessed after the call.
    for (unsigned r=0;r<32;++r) for (unsigned i=0;i<16;++i)
      builder.CreateStore(builder.CreateFreeze(PoisonValue::get(builder.getInt32Ty()),
          "unbound.call.vector"),slot(r,i));
  }
  // Return 0 for another opcode, 1 for emitted, -1 for a malformed operand.
  int emit(const MCInst &inst,StringRef opcode,
      const std::function<Value *(unsigned)> &scalar,
      const std::function<Value *(unsigned)> &address,std::string &error) {
    auto fail=[&]() {if (error.empty()) error="invalid vector operand";return -1;};
    auto finish=[&](ArrayRef<Value *> words,bool vex=false) {
      return write(inst.getOperand(0).getReg(),words,vex)?1:fail();
    };
    if (opcode=="VZEROUPPER") {
      if (inst.getNumOperands()) return fail();
      for (unsigned r=0;r<16;++r) for (unsigned i=4;i<16;++i)
        builder.CreateStore(builder.getInt32(0),slot(r,i));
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
      Value *base=address(1);if (!base) return fail();
      auto *pointer=builder.CreateIntToPtr(base,builder.getPtrTy());
      Align alignment(1);
      if (opcode=="VMOVDQArm" || opcode=="VMOVDQAYrm") {
        alignment=Align(r->lanes*4);
        if (getKnownAlignment(pointer,function.getParent()->getDataLayout())<alignment) {
          error="aligned vector load requires a typed alignment fact";return -1;
        }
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
    if (opcode=="VMOVDQUmr" || opcode=="VMOVDQUYmr" || opcode=="VMOVPQI2QImr") {
      if (inst.getNumOperands()!=6) return fail();
      auto words=read(inst.getOperand(5).getReg());
      if (words.size()!=(opcode=="VMOVDQUYmr"?8U:4U)) return fail();
      Value *base=address(0);if (!base) return fail();
      if (opcode=="VMOVPQI2QImr")
        builder.CreateAlignedStore(pair(words,0),builder.CreateIntToPtr(base,builder.getPtrTy()),Align(1));
      else for (unsigned i=0;i<words.size();++i)
        builder.CreateAlignedStore(words[i],builder.CreateGEP(builder.getInt8Ty(),builder.CreateIntToPtr(base,builder.getPtrTy()),builder.getInt64(i*4)),Align(1));
      return 1;
    }
    if (opcode=="VEXTRACTI128rr") {
      if (inst.getNumOperands()!=3 || !inst.getOperand(2).isImm()) return fail();
      auto words=read(inst.getOperand(1).getReg());if (words.size()!=8) return fail();
      unsigned first=(inst.getOperand(2).getImm()&1)*4;
      return finish(ArrayRef<Value *>(words).slice(first,4),true);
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
    if (opcode=="MOVDQArr") {
      if (inst.getNumOperands()!=2) return fail();
      auto words=read(inst.getOperand(1).getReg());return finish(words);
    }
    if (opcode=="MOVDQUrm" || opcode=="MOVDQArm" || opcode=="MOVDI2PDIrm") {
      if (inst.getNumOperands()!=6) return fail();
      auto r=reg(inst.getOperand(0).getReg());if (!r || r->lanes!=4) return fail();
      Value *base=address(1);if (!base) return fail();
      Align alignment(1);
      if (opcode=="MOVDQArm") {
        auto *pointer=builder.CreateIntToPtr(base,builder.getPtrTy());
        if (getKnownAlignment(pointer,function.getParent()->getDataLayout())<Align(16)) {
          error="aligned vector load requires a typed alignment fact";return -1;
        }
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
    if (opcode=="MOVDQUmr" || opcode=="MOVPQI2QImr") {
      if (inst.getNumOperands()!=6) return fail();
      auto words=read(inst.getOperand(5).getReg());if (words.size()!=4) return fail();
      Value *base=address(0);if (!base) return fail();
      if (opcode=="MOVPQI2QImr")
        builder.CreateAlignedStore(pair(words,0),builder.CreateIntToPtr(base,builder.getPtrTy()),Align(1));
      else for (unsigned i=0;i<4;++i)
        builder.CreateAlignedStore(words[i],builder.CreateGEP(builder.getInt8Ty(),builder.CreateIntToPtr(base,builder.getPtrTy()),builder.getInt64(i*4)),Align(1));
      return 1;
    }
    bool memoryXor=opcode=="PXORrm";
    bool binary=opcode=="PADDDrr" || opcode=="PADDQrr" || opcode=="PORrr" ||
        opcode=="PXORrr" || memoryXor || opcode=="PUNPCKLDQrr" ||
        opcode=="PUNPCKLQDQrr" || opcode=="PSHUFBrr";
    bool immediate=opcode=="PSHUFDri" || opcode=="PSLLDri" || opcode=="PSRLDri";
    if (!binary && !immediate) return 0;
    if (inst.getNumOperands()!=(memoryXor?7U:3U)) return fail();
    auto left=read(inst.getOperand(1).getReg());if (left.size()!=4) return fail();
    SmallVector<Value *,16> right,result;
    if (binary) {
      if (memoryXor) {Value *base=address(2);if (!base) return fail();right=load(base,4);}
      else right=read(inst.getOperand(2).getReg());
      if (right.size()!=4) return fail();
    } else if (!inst.getOperand(2).isImm()) return fail();
    if (opcode=="PADDQrr") {
      for (unsigned i=0;i<4;i+=2) {
        Value *sum=builder.CreateAdd(pair(left,i),pair(right,i));
        result.push_back(builder.CreateTrunc(sum,builder.getInt32Ty()));
        result.push_back(builder.CreateTrunc(builder.CreateLShr(sum,32),builder.getInt32Ty()));
      }
    } else if (opcode=="PUNPCKLDQrr") result={left[0],right[0],left[1],right[1]};
    else if (opcode=="PUNPCKLQDQrr") result={left[0],left[1],right[0],right[1]};
    else if (opcode=="PSHUFBrr") {
      // Each mask byte independently selects within its 128-bit lane. Bit 7
      // zeros the result; bits 4..6 are ignored. All reads precede writes.
      for (unsigned i=0;i<4;++i) {
        Value *word=builder.getInt32(0);
        for (unsigned byte=0;byte<4;++byte) {
          Value *mask=builder.CreateAnd(builder.CreateLShr(right[i],byte*8),builder.getInt32(255));
          Value *index=builder.CreateAnd(mask,builder.getInt32(15));
          Value *chosen=builder.getInt32(0);
          for (unsigned n=0;n<16;++n) {
            Value *source=builder.CreateAnd(builder.CreateLShr(left[n/4],(n%4)*8),builder.getInt32(255));
            chosen=builder.CreateSelect(builder.CreateICmpEQ(index,builder.getInt32(n)),source,chosen);
          }
          chosen=builder.CreateSelect(builder.CreateICmpNE(builder.CreateAnd(mask,builder.getInt32(128)),builder.getInt32(0)),builder.getInt32(0),chosen);
          word=builder.CreateOr(word,builder.CreateShl(chosen,byte*8));
        }
        result.push_back(word);
      }
    } else for (unsigned i=0;i<4;++i) {
      if (opcode=="PADDDrr") result.push_back(builder.CreateAdd(left[i],right[i]));
      else if (opcode=="PORrr") result.push_back(builder.CreateOr(left[i],right[i]));
      else if (opcode=="PXORrr" || memoryXor) result.push_back(builder.CreateXor(left[i],right[i]));
      else {
        unsigned imm=inst.getOperand(2).getImm()&255;
        if (opcode=="PSHUFDri") result.push_back(left[(imm>>(i*2))&3]);
        else if (imm>=32) result.push_back(builder.getInt32(0));
        else result.push_back(opcode=="PSLLDri"?builder.CreateShl(left[i],imm):builder.CreateLShr(left[i],imm));
      }
    }
    return finish(result);
  }
};
}
