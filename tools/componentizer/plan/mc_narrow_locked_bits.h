// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_lifter.h"
#include <limits>

namespace asm_lifter {
// A LOCK byte update inside one initialized integer field has a word-atomic
// representation. Shift the byte mask; OR/XOR leave every other bit alone,
// and AND sets every other mask bit. The same atomic linearization and full
// ordering apply, including concurrent writes to neighboring bytes. Require
// the containing field and its alignment rather than touching arbitrary
// memory outside the source operand. Unbound spans need their KOperation.
struct IntegerCell {uint64_t start=0,size=0;};
inline std::optional<IntegerCell> initializedIntegerCell(Type *type,
    Constant *initial,uint64_t offset,const DataLayout &layout,uint64_t start=0) {
  if (!type->isSized() || layout.getTypeAllocSize(type).isScalable()) return {};
  if (type->isIntegerTy(32) || type->isIntegerTy(64)) {
    uint64_t size=layout.getTypeAllocSize(type);
    if (offset<size && isa<ConstantInt>(initial)) return IntegerCell{start,size};
  } else if (auto *record=dyn_cast<StructType>(type)) {
    const auto *fields=layout.getStructLayout(record);
    for (unsigned i=0;i<record->getNumElements();++i) {
      uint64_t field=fields->getElementOffset(i),size=layout.getTypeAllocSize(record->getElementType(i));
      if (offset<field || offset-field>=size) continue;
      auto *value=initial->getAggregateElement(i);if (!value) return {};
      return initializedIntegerCell(record->getElementType(i),value,offset-field,layout,start+field);
    }
  } else if (auto *array=dyn_cast<ArrayType>(type)) {
    uint64_t stride=layout.getTypeAllocSize(array->getElementType());
    if (!stride || offset/stride>=array->getNumElements() ||
        offset/stride>std::numeric_limits<unsigned>::max()) return {};
    auto *value=initial->getAggregateElement(unsigned(offset/stride));if (!value) return {};
    return initializedIntegerCell(array->getElementType(),value,offset%stride,layout,start+offset/stride*stride);
  }
  return {};
}

inline bool liftNarrowLockedBits(CallBase *call,InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !call->getType()->isVoidTy() ||
      !assembly->hasSideEffects() || assembly->canThrow() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || call->getNumOperandBundles()) return false;
  Value *memory=nullptr,*duplicate=nullptr,*mask=nullptr;
  bool output=false,clobber=false,immediate=false;unsigned argument=0;
  std::vector<BoundOperand> bound;
  for (const auto &constraint:assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative) return false;
    if (constraint.Type==InlineAsm::isClobber) {
      if (constraint.Codes.size()!=1) return false;
      StringRef code=constraint.Codes.front();
      if (code=="{memory}") clobber=true;
      else if (code!="{flags}" && code!="{cc}" && code!="{dirflag}" && code!="{fpsr}") return false;
      continue;
    }
    if (argument>=call->arg_size()) return false;
    Value *value=call->getArgOperand(argument++);BoundOperand operand;
    if (constraint.isIndirect && constraint.Codes.size()==1 && constraint.Codes.front()=="m") {
      if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !call->getParamElementType(argument-1) || !call->getParamElementType(argument-1)->isIntegerTy(8)) return false;
      if (constraint.Type==InlineAsm::isOutput && !output) {output=true;memory=value;}
      else if (constraint.Type==InlineAsm::isInput && !duplicate) duplicate=value;
      else return false;
      operand.text="(%r11)";
    } else if (constraint.Type==InlineAsm::isInput && !constraint.isIndirect && !mask &&
        value->getType()->isIntegerTy() && value->getType()->getIntegerBitWidth()<=64 &&
        !constraint.Codes.empty() && llvm::all_of(constraint.Codes,[](StringRef code) {
          return code=="i" || code=="r" || code=="q";
        })) {
      mask=value;
      if (isa<ConstantInt>(value))
        immediate=llvm::is_contained(constraint.Codes,std::string("i"));
      if (immediate) operand.text="$"+std::to_string(cast<ConstantInt>(value)->getSExtValue());
      else {
        if (!llvm::is_contained(constraint.Codes,std::string("r")) &&
            !llvm::is_contained(constraint.Codes,std::string("q"))) return false;
        unsigned bits=value->getType()->getIntegerBitWidth();
        if (bits!=8 && bits!=16 && bits!=32 && bits!=64) return false;
        operand.reg="R12";
        operand.text=registerText(12,bits);
      }
    } else return false;
    bound.push_back(std::move(operand));
  }
  if (!output || !memory || !duplicate || !mask || !clobber || argument!=call->arg_size() ||
      memory->stripPointerCasts()!=duplicate->stripPointerCasts()) return false;
  std::string text;if (!expand(assembly->getAsmString(),bound,text,true)) return false;
  SmallVector<MCInst> instructions;std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(text,instructions,registers,opcodes,{},false,true)) return false;
  joinSingleLockPrefix(instructions,*opcodes);
  if (instructions.size()!=1) return false;
  const auto &inst=instructions.front();StringRef opcode=opcodes->getName(inst.getOpcode());
  AtomicRMWInst::BinOp operation=opcode=="OR8mi" || opcode=="OR8mr" ? AtomicRMWInst::Or :
      opcode=="AND8mi" || opcode=="AND8mr" ? AtomicRMWInst::And :
      opcode=="XOR8mi" || opcode=="XOR8mr" ? AtomicRMWInst::Xor : AtomicRMWInst::BAD_BINOP;
  auto reg=[&](unsigned n,StringRef name) {return inst.getOperand(n).isReg() && inst.getOperand(n).getReg() &&
      StringRef(registers->getName(inst.getOperand(n).getReg()))==name;};
  if (operation==AtomicRMWInst::BAD_BINOP || inst.getFlags()!=0x10 || inst.getNumOperands()!=6 ||
      !reg(0,"R11") || !inst.getOperand(1).isImm() || inst.getOperand(1).getImm()!=1 ||
      !inst.getOperand(2).isReg() || inst.getOperand(2).getReg() ||
      !inst.getOperand(3).isImm() || inst.getOperand(3).getImm() ||
      !inst.getOperand(4).isReg() || inst.getOperand(4).getReg()) return false;
  if (immediate ? !inst.getOperand(5).isImm() : !reg(5,"R12B")) return false;
  const auto &layout=call->getModule()->getDataLayout();int64_t offset=0;
  auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(memory,offset,layout));
  if (!global || global->isConstant() || global->isThreadLocal() || !global->hasInitializer() ||
      global->getSection().starts_with(".data..percpu") || offset<0) return false;
  auto cell=initializedIntegerCell(global->getValueType(),global->getInitializer(),offset,layout);
  if (!cell) return false;
  uint64_t word=cell->start+(uint64_t(offset)-cell->start)/4*4;
  if (word%4 || word<cell->start || word+4>cell->start+cell->size ||
      getKnownAlignment(global,layout,call).value()<4) return false;
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  unsigned shift=(uint64_t(offset)-word)*8;
  Value *byte=immediate?static_cast<Value *>(builder.getInt8(inst.getOperand(5).getImm())):
      builder.CreateTruncOrBitCast(mask,builder.getInt8Ty());
  Value *wide=builder.CreateShl(builder.CreateZExt(byte,builder.getInt32Ty()),shift);
  if (operation==AtomicRMWInst::And) wide=builder.CreateOr(wide,builder.getInt32(~(0xffU<<shift)));
  Value *address=builder.CreateGEP(builder.getInt8Ty(),global,builder.getInt64(word));
  auto *barrier=InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true);
  builder.CreateCall(barrier);
  x86_effects::emitLockedArithmetic(builder,operation,address,wide,Align(4));
  builder.CreateCall(barrier);call->eraseFromParent();return true;
}
} // namespace asm_lifter
