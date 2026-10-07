// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_object.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/InstructionSimplify.h"
#include <optional>

namespace asm_lifter {
struct FunctionInstruction {
  uint64_t offset=0, size=0;
  MCInst inst;
  std::optional<uint64_t> branch;
  std::string relocationTarget;
  bool hasRelocation=false;
};

inline Expected<std::vector<FunctionInstruction>> decodeObjectFunction(
    const object::ObjectFile &object, object::SymbolRef symbol,
    ObjectDecoder &decoder) {
  auto section=symbol.getSection();
  if (!section) return section.takeError();
  if (*section==object.section_end())
    return createStringError(inconvertibleErrorCode(),"undefined object symbol");
  auto data=(*section)->getContents(); if (!data) return data.takeError();
  uint64_t start=cantFail(symbol.getAddress())-(*section)->getAddress();
  uint64_t length=object::ELFSymbolRef(symbol).getSize();
  if (!length || start>data->size() || length>data->size()-start)
    return createStringError(inconvertibleErrorCode(),"missing/invalid function extent");
  ArrayRef<uint8_t> bytes(reinterpret_cast<const uint8_t *>(data->data()+start),length);
  std::vector<FunctionInstruction> instructions;
  for (uint64_t offset=0;offset<length;) {
    FunctionInstruction item; item.offset=offset;
    if (!decoder.decode(bytes.drop_front(offset),start+offset,item.inst,item.size))
      return createStringError(inconvertibleErrorCode(),"decode failed at offset %llu",
                               (unsigned long long)offset);
    uint64_t destination;
    if (decoder.analysis->evaluateBranch(item.inst,start+offset,item.size,destination))
      if (destination>=start && destination<start+length) item.branch=destination-start;
    // Retain each relocation. A symbolic branch may leave this function even
    // though its pre-link zero displacement appears to be an internal edge.
    for (auto relocSection:object.sections()) {
      auto relocated=relocSection.getRelocatedSection();
      if (!relocated) return relocated.takeError();
      if (*relocated!=*section) continue;
      for (auto relocation:relocSection.relocations()) {
        if (relocation.getOffset()<start+offset ||
            relocation.getOffset()>=start+offset+item.size) continue;
        auto target=relocation.getSymbol();
        if (target==object.symbol_end())
          return createStringError(inconvertibleErrorCode(),"relocation has no symbol");
        item.relocationTarget=cantFail(target->getName()).str();
        item.hasRelocation=true;
        item.branch.reset();
        const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
        if (desc.isBranch() || desc.isCall()) {
          if (relocation.getType()!=2 && relocation.getType()!=4)
            return createStringError(inconvertibleErrorCode(),"unsupported control relocation");
          auto targetSection=target->getSection(); if (!targetSection) return targetSection.takeError();
          auto addend=object::ELFRelocationRef(relocation).getAddend();
          if (!addend) return addend.takeError();
          // PC32/PLT32 is relative to the displacement field. For a direct
          // near branch that field ends at the end of the instruction.
          int64_t bias=start+offset+item.size-relocation.getOffset();
          uint64_t targetAddress=cantFail(target->getAddress())+*addend+bias;
          if (*targetSection==*section && targetAddress>=start && targetAddress<start+length)
            item.branch=targetAddress-start;
        }
      }
    }
    instructions.push_back(std::move(item));offset+=instructions.back().size;
  }
  return instructions;
}

struct MachineRegister {unsigned index=0,bits=0,shift=0;};
inline std::optional<MachineRegister> machineRegister(StringRef name) {
  static const char *groups[][5]={
    {"RAX","EAX","AX","AL","AH"},{"RCX","ECX","CX","CL","CH"},
    {"RDX","EDX","DX","DL","DH"},{"RBX","EBX","BX","BL","BH"},
    {"RSP","ESP","SP","SPL",""},{"RBP","EBP","BP","BPL",""},
    {"RSI","ESI","SI","SIL",""},{"RDI","EDI","DI","DIL",""}};
  for (unsigned i=0;i<8;++i) for (unsigned j=0;j<5;++j)
    if (!name.empty() && name==groups[i][j])
      return MachineRegister{i,j==0?64U:j==1?32U:j==2?16U:8U,j==4?8U:0U};
  for (unsigned i=8;i<16;++i) {
    std::string base="R"+std::to_string(i);
    for (auto suffix:{"","D","W","B"})
      if (name==base+suffix) return MachineRegister{i,*suffix==0?64U:*suffix=='D'?32U:*suffix=='W'?16U:8U,0};
  }
  return std::nullopt;
}

// x86 register/flags state is IR storage promoted to SSA after lifting.
// Unbound incoming state is a frozen unknown. Reject it when it remains live
// after removing dead state, before any optimization can choose a value.
class FunctionEmitter {
  Function &function;
  ObjectDecoder &decoder;
  IRBuilder<> builder;
  std::array<AllocaInst *,16> registers;
  std::array<AllocaInst *,5> flags; // CF,ZF,SF,OF,PF
  std::array<unsigned,16> initialWidths{}, boundWidths{};
  std::vector<AllocaInst *> stack;
  std::map<uint64_t,BasicBlock *> blocks;
  std::map<uint64_t,int> depths;
  std::string error;
  Value *read(unsigned number) {
    auto r=machineRegister(decoder.registers->getName(number));
    if (!r) {error="unsupported register";return nullptr;}
    if (initialWidths[r->index] && initialWidths[r->index]<64 &&
        boundWidths[r->index]<r->bits+r->shift) {
      error="wider alias of a narrow caller operand is unbound";return nullptr;
    }
    Value *value=builder.CreateLoad(builder.getInt64Ty(),registers[r->index]);
    if (r->shift) value=builder.CreateLShr(value,r->shift);
    return builder.CreateTruncOrBitCast(value,builder.getIntNTy(r->bits));
  }
  bool write(unsigned number,Value *value) {
    auto r=machineRegister(decoder.registers->getName(number));
    if (!r) {error="unsupported destination register";return false;}
    boundWidths[r->index]=r->bits>=32?64:std::max(boundWidths[r->index],r->bits+r->shift);
    value=builder.CreateZExtOrTrunc(value,builder.getInt64Ty());
    if (r->bits<32) {
      uint64_t mask=((uint64_t(1)<<r->bits)-1)<<r->shift;
      Value *previous=builder.CreateLoad(builder.getInt64Ty(),registers[r->index]);
      value=builder.CreateOr(builder.CreateAnd(previous,builder.getInt64(~mask)),
                            builder.CreateShl(value,r->shift));
    }
    builder.CreateStore(value,registers[r->index]);return true;
  }
  Value *operand(const MCOperand &operand,unsigned bits) {
    if (operand.isImm()) return builder.getIntN(bits,operand.getImm());
    if (operand.isReg()) return read(operand.getReg());
    error="symbolic scalar operand";return nullptr;
  }
  Value *flag(unsigned n) {return builder.CreateLoad(builder.getInt1Ty(),flags[n]);}
  void flag(unsigned n,Value *value) {builder.CreateStore(value,flags[n]);}
  Value *undefinedFlag() {
    return builder.CreateFreeze(PoisonValue::get(builder.getInt1Ty()),"undefined.flag");
  }
  void resultFlags(Value *result) {
    unsigned bits=result->getType()->getIntegerBitWidth();
    flag(1,builder.CreateICmpEQ(result,ConstantInt::get(result->getType(),0)));
    flag(2,builder.CreateICmpSLT(result,ConstantInt::get(result->getType(),0)));
    Value *byte=builder.CreateZExtOrTrunc(result,builder.getInt8Ty());
    Value *count=populationCount(builder,byte);
    flag(4,builder.CreateICmpEQ(builder.CreateAnd(count,builder.getInt8(1)),builder.getInt8(0)));
    (void)bits;
  }
  void arithmeticFlags(Value *left,Value *right,Value *result,bool subtract) {
    resultFlags(result);
    flag(0,subtract?builder.CreateICmpULT(left,right):builder.CreateICmpULT(result,left));
    Value *same=builder.CreateXor(left,right);
    if (!subtract) same=builder.CreateNot(same);
    Value *overflow=builder.CreateAnd(same,builder.CreateXor(left,result));
    flag(3,builder.CreateICmpSLT(overflow,ConstantInt::get(left->getType(),0)));
  }
  Value *condition(unsigned code) {
    switch (code) {
    case 0:return flag(3); case 1:return builder.CreateNot(flag(3));
    case 2:return flag(0); case 3:return builder.CreateNot(flag(0));
    case 4:return flag(1); case 5:return builder.CreateNot(flag(1));
    case 6:return builder.CreateOr(flag(0),flag(1));
    case 7:return builder.CreateNot(builder.CreateOr(flag(0),flag(1)));
    case 8:return flag(2); case 9:return builder.CreateNot(flag(2));
    case 10:return flag(4); case 11:return builder.CreateNot(flag(4));
    case 12:return builder.CreateXor(flag(2),flag(3));
    case 13:return builder.CreateNot(builder.CreateXor(flag(2),flag(3)));
    case 14:return builder.CreateOr(flag(1),builder.CreateXor(flag(2),flag(3)));
    case 15:return builder.CreateNot(builder.CreateOr(flag(1),builder.CreateXor(flag(2),flag(3))));
    default:error="unsupported condition code";return nullptr;
    }
  }
  unsigned registerNumber(StringRef name) {
    for (unsigned i=1;i<decoder.registers->getNumRegs();++i)
      if (name==decoder.registers->getName(i)) return i;
    return 0;
  }
  Value *memoryAddress(const MCInst &inst,unsigned first) {
    if (inst.getNumOperands()<first+5 || !inst.getOperand(first).isReg() ||
        !inst.getOperand(first+1).isImm() || !inst.getOperand(first+2).isReg() ||
        !inst.getOperand(first+3).isImm() || !inst.getOperand(first+4).isReg() ||
        inst.getOperand(first+4).getReg()) {
      error="symbolic/segmented memory needs typed machine context";return nullptr;
    }
    unsigned base=inst.getOperand(first).getReg(),index=inst.getOperand(first+2).getReg();
    int64_t scale=inst.getOperand(first+1).getImm();
    if (scale!=1 && scale!=2 && scale!=4 && scale!=8) {error="invalid memory scale";return nullptr;}
    auto baseInfo=base?machineRegister(decoder.registers->getName(base)):std::optional<MachineRegister>();
    auto indexInfo=index?machineRegister(decoder.registers->getName(index)):std::optional<MachineRegister>();
    if ((base && !baseInfo) || (index && !indexInfo)) {
      error="non-general-purpose memory base requires typed data binding";return nullptr;
    }
    if ((baseInfo && baseInfo->index==4) || (indexInfo && indexInfo->index==4)) {
      error="architectural stack memory requires an execution-context type";return nullptr;
    }
    Value *value=builder.getInt64(inst.getOperand(first+3).getImm());
    for (auto [reg,multiplier]:{std::pair<unsigned,int64_t>{base,1},{index,scale}}) {
      if (!reg) continue;
      Value *part=read(reg);if (!part) return nullptr;
      part=builder.CreateZExtOrTrunc(part,builder.getInt64Ty());
      value=builder.CreateAdd(value,builder.CreateMul(part,builder.getInt64(multiplier)));
    }
    return value;
  }
public:
  FunctionEmitter(Function &function,ObjectDecoder &decoder):
    function(function),decoder(decoder),builder(function.getContext()) {}
  bool emit(ArrayRef<FunctionInstruction> instructions,const FunctionRegisterABI &abi,
            std::string &failure) {
    auto fail=[&](Twine why) {failure=why.str(); function.deleteBody();return false;};
    if (abi.inputs.size()!=function.arg_size() || function.isVarArg())
      return fail("ABI does not match function type");
    std::set<uint64_t> boundaries{0};
    std::map<uint64_t,unsigned> indices;
    for (unsigned i=0;i<instructions.size();++i) {
      const auto &item=instructions[i];indices[item.offset]=i;
      auto &desc=decoder.opcodes->get(item.inst.getOpcode());
      if (item.branch) boundaries.insert(*item.branch);
      if ((desc.isBranch() || desc.isReturn()) && i+1<instructions.size())
        boundaries.insert(instructions[i+1].offset);
      if (desc.isCall()) return fail("call requires a linked register ABI");
      if (desc.isBranch() && !item.branch)
        return fail(Twine("unresolved external/indirect branch: ")+item.relocationTarget);
      if (item.hasRelocation && !desc.isBranch())
        return fail("symbolic data relocation requires typed data binding");
    }
    for (auto offset:boundaries) if (!indices.count(offset))
      return fail("branch target is not an instruction boundary");
    BasicBlock *entry=BasicBlock::Create(function.getContext(),"machine.entry",&function);
    builder.SetInsertPoint(entry);
    for (auto &slot:registers) {
      slot=builder.CreateAlloca(builder.getInt64Ty());
      builder.CreateStore(builder.CreateFreeze(PoisonValue::get(builder.getInt64Ty()),"unbound.register"),slot);
    }
    for (auto &slot:flags) {
      slot=builder.CreateAlloca(builder.getInt1Ty());
      builder.CreateStore(builder.CreateFreeze(PoisonValue::get(builder.getInt1Ty()),"unbound.flag"),slot);
    }
    for (unsigned i=0;i<64;++i) stack.push_back(builder.CreateAlloca(builder.getInt64Ty()));
    for (auto &arg:function.args()) {
      if ((!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth()>64) &&
          !arg.getType()->isPointerTy()) return fail("unsupported input ABI type");
      unsigned number=registerNumber(abi.inputs[arg.getArgNo()]);
      Value *value=arg.getType()->isPointerTy()?builder.CreatePtrToInt(&arg,builder.getInt64Ty()):&arg;
      if (!number || !write(number,value)) return fail("invalid input ABI register");
      auto reg=*machineRegister(abi.inputs[arg.getArgNo()]);
      initialWidths[reg.index]=arg.getType()->isPointerTy()?64:arg.getType()->getIntegerBitWidth();
    }
    for (auto offset:boundaries) blocks[offset]=BasicBlock::Create(
        function.getContext(),"pc."+std::to_string(offset),&function);
    builder.CreateBr(blocks[0]);
    // Propagate stack depth through the decoded CFG. Reject ambiguous stack
    // joins or unbalanced returns; local save slots are not an architectural
    // entry stack or a mechanism for execution-context changes.
    depths[0]=0;std::vector<uint64_t> work{0};std::set<uint64_t> reached;
    while (!work.empty()) {
      uint64_t offset=work.back();work.pop_back();
      if (!reached.insert(offset).second) continue;
      int depth=depths[offset]; unsigned i=indices[offset];
      std::vector<uint64_t> successors;
      for (;i<instructions.size();++i) {
        const auto &item=instructions[i];
        if (item.offset!=offset && boundaries.count(item.offset)) {successors.push_back(item.offset);break;}
        StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
        auto &desc=decoder.opcodes->get(item.inst.getOpcode());
        if (opcode=="PUSH64r") ++depth;
        if (opcode=="POP64r") --depth;
        if (depth<0 || depth>64) return fail("unsupported save-stack extent");
        if (desc.isReturn()) {if (depth) return fail("unbalanced save stack");break;}
        if (desc.isBranch()) {
          successors.push_back(*item.branch);
          if (desc.isConditionalBranch() && i+1<instructions.size())
            successors.push_back(instructions[i+1].offset);
          break;
        }
      }
      for (auto successor:successors) {
        auto found=depths.find(successor);
        if (found!=depths.end() && found->second!=depth) return fail("inconsistent save-stack depth at CFG join");
        if (found==depths.end()) {depths[successor]=depth;work.push_back(successor);}
      }
    }
    for (auto &[offset,block]:blocks) {
      builder.SetInsertPoint(block);
      // Conservatively reset narrow incoming aliases at every block. A later
      // revision can carry defined high bits through joins; it must never
      // invent high bits from a narrow fixed-register input.
      boundWidths=initialWidths;
      if (!reached.count(offset)) {builder.CreateUnreachable();continue;}
      int depth=depths[offset];
      for (unsigned i=indices[offset];i<instructions.size();++i) {
        const auto &item=instructions[i]; const MCInst &inst=item.inst;
        if (item.offset!=offset && boundaries.count(item.offset)) {builder.CreateBr(blocks[item.offset]);break;}
        StringRef opcode=decoder.opcodes->getName(inst.getOpcode());
        const auto &desc=decoder.opcodes->get(inst.getOpcode());
        if (inst.getFlags()) return fail(Twine("instruction prefixes require semantics: ")+opcode);
        if (opcode=="RET64") {
          Type *ret=function.getReturnType();
          if (ret->isVoidTy()) builder.CreateRetVoid();
          else if ((ret->isIntegerTy() || ret->isPointerTy()) && abi.outputs.size()==1) {
            Value *value=read(registerNumber(abi.outputs[0]));
            if (!value) return fail(error);
            builder.CreateRet(ret->isPointerTy()?builder.CreateIntToPtr(value,ret):builder.CreateZExtOrTrunc(value,ret));
          } else if (auto *structure=dyn_cast<StructType>(ret)) {
            if (abi.outputs.size()!=structure->getNumElements()) return fail("result ABI mismatch");
            Value *result=PoisonValue::get(ret);
            for (unsigned j=0;j<abi.outputs.size();++j) {
              Value *value=read(registerNumber(abi.outputs[j]));
              Type *element=structure->getElementType(j);
              if (!value || (!element->isIntegerTy() && !element->isPointerTy())) return fail("unsupported result ABI type");
              result=builder.CreateInsertValue(result,element->isPointerTy()?builder.CreateIntToPtr(value,element):builder.CreateZExtOrTrunc(value,element),j);
            }
            builder.CreateRet(result);
          } else return fail("unsupported result ABI");
          break;
        }
        if (desc.isBranch()) {
          if (desc.isConditionalBranch()) {
            if (opcode!="JCC_1" && opcode!="JCC_4") return fail("unsupported conditional branch opcode");
            if (i+1>=instructions.size()) return fail("branch falls past function extent");
            Value *test=condition(inst.getOperand(1).getImm());
            if (!test) return fail(error);
            builder.CreateCondBr(test,blocks[*item.branch],blocks[instructions[i+1].offset]);
          } else builder.CreateBr(blocks[*item.branch]);
          break;
        }
        if (opcode=="NOOP" || opcode=="NOOPL" || opcode=="NOOPW" || opcode=="ENDBR64") continue;
        if (opcode=="PUSH64r") {
          Value *value=read(inst.getOperand(0).getReg());if (!value) return fail(error);
          builder.CreateStore(value,stack[depth++]);
          builder.CreateStore(builder.CreateSub(builder.CreateLoad(builder.getInt64Ty(),registers[4]),builder.getInt64(8)),registers[4]);
          continue;
        }
        if (opcode=="POP64r") {
          if (!write(inst.getOperand(0).getReg(),builder.CreateLoad(builder.getInt64Ty(),stack[--depth]))) return fail(error);
          builder.CreateStore(builder.CreateAdd(builder.CreateLoad(builder.getInt64Ty(),registers[4]),builder.getInt64(8)),registers[4]);
          continue;
        }
        bool done=false;
        for (unsigned bits:{8U,16U,32U,64U}) {
          std::string width=std::to_string(bits);
          if (opcode=="MOV"+width+"rm" || opcode=="MOV"+width+"mr" ||
              opcode=="LEA"+width+"r") {
            bool store=opcode.ends_with("mr"),lea=opcode.starts_with("LEA");
            Value *address=memoryAddress(inst,store?0:1);if (!address) return fail(error);
            Value *pointer=builder.CreateIntToPtr(address,builder.getPtrTy());
            if (store) {
              Value *value=read(inst.getOperand(5).getReg());if (!value) return fail(error);
              builder.CreateAlignedStore(value,pointer,Align(1));
            } else {
              Value *value=lea?builder.CreateZExtOrTrunc(address,builder.getIntNTy(bits)):
                  builder.CreateAlignedLoad(builder.getIntNTy(bits),pointer,Align(1));
              if (!write(inst.getOperand(0).getReg(),value)) return fail(error);
            }
            done=true;break;
          }
          for (unsigned sourceBits:{8U,16U,32U}) {
            if (sourceBits>=bits) continue;
            bool memory=opcode=="MOVZX"+width+"rm"+std::to_string(sourceBits);
            bool registerMove=opcode=="MOVZX"+width+"rr"+std::to_string(sourceBits);
            if (!memory && !registerMove) continue;
            Value *value=nullptr;
            if (memory) {
              Value *address=memoryAddress(inst,1);if (!address) return fail(error);
              value=builder.CreateAlignedLoad(builder.getIntNTy(sourceBits),builder.CreateIntToPtr(address,builder.getPtrTy()),Align(1));
            } else value=read(inst.getOperand(1).getReg());
            if (!value || !write(inst.getOperand(0).getReg(),builder.CreateZExt(value,builder.getIntNTy(bits)))) return fail(error);
            done=true;break;
          }
          if (done) break;
          if (opcode=="INC"+width+"r" || opcode=="DEC"+width+"r") {
            Value *left=read(inst.getOperand(1).getReg());if (!left) return fail(error);
            Value *one=builder.getIntN(bits,1),*carry=flag(0);
            bool subtract=opcode.starts_with("DEC");
            Value *result=subtract?builder.CreateSub(left,one):builder.CreateAdd(left,one);
            arithmeticFlags(left,one,result,subtract);flag(0,carry);
            if (!write(inst.getOperand(0).getReg(),result)) return fail(error);
            done=true;break;
          }
          if (opcode=="MOV"+width+"rr" || opcode=="MOV"+width+"ri" || opcode=="MOV"+width+"ri32") {
            Value *value=operand(inst.getOperand(1),bits);
            if (!value || !write(inst.getOperand(0).getReg(),value)) return fail(error);
            done=true;break;
          }
          for (StringRef operation:{"ADD","SUB","AND","OR","XOR","IMUL","SHR","SAR","SHL","CMP","TEST"}) {
            bool shift=operation=="SHR" || operation=="SAR" || operation=="SHL";
            bool compare=operation=="CMP" || operation=="TEST";
            bool accumulator=opcode==operation.str()+width+"i"+(bits==64?"32":width);
            if (!accumulator && opcode!=operation.str()+width+"rr" && opcode!=operation.str()+width+"ri" &&
                opcode!=operation.str()+width+"ri8" && opcode!=operation.str()+width+"rri" &&
                opcode!=operation.str()+width+"rri8" && !(shift && opcode==operation.str()+width+"r1")) continue;
            unsigned leftIndex=compare?0:1;
            unsigned destination=accumulator?registerNumber(bits==64?"RAX":bits==32?"EAX":bits==16?"AX":"AL"):inst.getOperand(0).getReg();
            Value *left=accumulator?read(destination):operand(inst.getOperand(leftIndex),bits);
            Value *right=accumulator?operand(inst.getOperand(0),bits):
                shift && opcode.ends_with("r1")?builder.getIntN(bits,1):operand(inst.getOperand(leftIndex+1),bits);
            if (!accumulator && !(shift && opcode.ends_with("r1")) &&
                inst.getOperand(leftIndex).isReg() && inst.getOperand(leftIndex+1).isReg() &&
                inst.getOperand(leftIndex).getReg()==inst.getOperand(leftIndex+1).getReg())
              right=left; // the two MC operands read the same register state
            if (!left || !right) return fail(error);
            Value *result=nullptr;
            if (operation=="ADD") {result=builder.CreateAdd(left,right);arithmeticFlags(left,right,result,false);}
            else if (operation=="SUB" || operation=="CMP") {result=builder.CreateSub(left,right);arithmeticFlags(left,right,result,true);}
            else if (operation=="IMUL") {
              result=builder.CreateMul(left,right);
              Type *wide=builder.getIntNTy(bits*2);
              Value *product=builder.CreateMul(builder.CreateSExt(left,wide),builder.CreateSExt(right,wide));
              Value *overflow=builder.CreateICmpNE(product,builder.CreateSExt(result,wide));
              flag(0,overflow);flag(3,overflow);
              for (unsigned n:{1U,2U,4U}) flag(n,undefinedFlag());
            } else if (!shift) {
              result=operation=="AND" || operation=="TEST"?builder.CreateAnd(left,right):
                  operation=="OR"?builder.CreateOr(left,right):builder.CreateXor(left,right);
              resultFlags(result);flag(0,builder.getFalse());flag(3,builder.getFalse());
            } else {
              Value *count=builder.CreateAnd(right,builder.getIntN(bits,bits==64?63:31));
              Value *zero=builder.CreateICmpEQ(count,builder.getIntN(bits,0));
              Value *large=builder.CreateICmpUGE(count,builder.getIntN(bits,bits));
              Value *safe=builder.CreateAnd(count,builder.getIntN(bits,bits-1));
              Value *oldCF=flag(0),*oldOF=flag(3),*oldZF=flag(1),*oldSF=flag(2),*oldPF=flag(4);
              result=operation=="SHL"?builder.CreateShl(left,safe):operation=="SHR"?builder.CreateLShr(left,safe):builder.CreateAShr(left,safe);
              Value *fill=operation=="SAR"?builder.CreateAShr(left,builder.getIntN(bits,bits-1)):builder.getIntN(bits,0);
              result=builder.CreateSelect(large,fill,result);
              Value *carryShift=operation=="SHL"?builder.CreateSub(builder.getIntN(bits,bits),count):builder.CreateSub(count,builder.getIntN(bits,1));
              Value *carryBit=builder.CreateTrunc(builder.CreateLShr(left,builder.CreateAnd(carryShift,builder.getIntN(bits,bits-1))),builder.getInt1Ty());
              Value *largeCarry=operation=="SAR"?builder.CreateICmpSLT(left,builder.getIntN(bits,0)):
                  undefinedFlag();
              carryBit=builder.CreateSelect(large,largeCarry,carryBit);
              flag(0,builder.CreateSelect(zero,oldCF,carryBit));
              Value *overflow=operation=="SAR"?builder.getFalse():operation=="SHR"?
                  builder.CreateICmpSLT(left,builder.getIntN(bits,0)):
                  builder.CreateXor(builder.CreateICmpSLT(result,builder.getIntN(bits,0)),carryBit);
              overflow=builder.CreateSelect(builder.CreateICmpEQ(count,builder.getIntN(bits,1)),overflow,undefinedFlag());
              flag(3,builder.CreateSelect(zero,oldOF,overflow));
              resultFlags(result);
              flag(1,builder.CreateSelect(zero,oldZF,flag(1)));
              flag(2,builder.CreateSelect(zero,oldSF,flag(2)));
              flag(4,builder.CreateSelect(zero,oldPF,flag(4)));
            }
            if (!compare && !write(destination,result)) return fail(error);
            done=true;break;
          }
          if (done) break;
        }
        if (!done) return fail(Twine("unsupported opcode (semantics or KOperation required): ")+opcode);
      }
      if (!block->getTerminator()) return fail("function falls past its symbol extent");
    }
    DominatorTree tree(function);SmallVector<AllocaInst *> promote;
    for (auto &slot:registers) promote.push_back(slot);
    for (auto &slot:flags) promote.push_back(slot);
    for (auto &slot:stack) promote.push_back(slot);
    PromoteMemToReg(promote,tree);
    bool deleted;
    do {
      deleted=false;
      SimplifyQuery query(function.getParent()->getDataLayout());
      query.DT=&tree;query.CanUseUndef=false;
      for (auto &block:function) for (auto &inst:make_early_inc_range(block))
        if (!isa<FreezeInst>(inst)) {
          // SSA exposes x86 zero-register idioms such as XOR EAX,EAX. Fold
          // identities, but never choose a value for an unbound freeze.
          if (Value *value=simplifyInstruction(&inst,query.getWithInstruction(&inst))) {
            if (value!=&inst) {inst.replaceAllUsesWith(value);deleted=true;}
          }
          if (isInstructionTriviallyDead(&inst)) {inst.eraseFromParent();deleted=true;}
        } else if (inst.use_empty()) {inst.eraseFromParent();deleted=true;}
    } while (deleted);
    for (auto &block:function) for (auto &inst:block)
      if (isa<FreezeInst>(inst) && !inst.use_empty())
        return fail(inst.getName().starts_with("undefined.flag")?
            "function uses architecturally undefined flags":
            "function reads incoming state not bound by its caller ABI");
    if (verifyFunction(function,&errs())) return fail("invalid lifted IR");
    return true;
  }
};

inline bool liftObjectFunction(Function &function,const object::ObjectFile &object,
                               object::SymbolRef symbol,const FunctionRegisterABI &abi,
                               ObjectDecoder &decoder,std::string &failure) {
  if (!function.isDeclaration()) {failure="existing body is not replaced";return false;}
  if (!isa<object::ELF64LEObjectFile>(object) || object.getArch()!=Triple::x86_64) {
    failure="whole-function decoder requires x86-64 ELF";return false;
  }
  auto instructions=decodeObjectFunction(object,symbol,decoder);
  if (!instructions) {failure=toString(instructions.takeError());return false;}
  auto *declarationDebug=function.getSubprogram();
  function.setSubprogram(nullptr); // a declaration's non-distinct node is not a definition
  FunctionEmitter emitter(function,decoder);
  if (emitter.emit(*instructions,abi,failure)) return true;
  function.setSubprogram(declarationDebug);
  return false;
}
} // namespace asm_lifter
