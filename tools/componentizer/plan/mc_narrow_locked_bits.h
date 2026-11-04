// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_barrier.h"
#include "asm_lifter.h"
#include <limits>

namespace asm_lifter {
// A LOCK byte update inside one proved integer region has a word-atomic
// representation. Shift the byte mask; OR/XOR leave every other bit alone,
// and AND sets every other mask bit. The same atomic linearization and full
// ordering apply, including concurrent writes to neighboring bytes. Require
// the containing field and its alignment rather than touching arbitrary
// memory outside the source operand. Unbound spans need their KOperation.
struct IntegerCell {uint64_t start=0,size=0;};
struct IntegerWord {Value *base=nullptr;uint64_t offset=0;unsigned shift=0;};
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
    // LLVM can represent an integer union member as a byte array. An
    // explicitly initialized array of small integers also supplies an
    // initialized scalar span; it has no padding or pointer-valued cells.
    // Reject undef/poison elements rather than inventing neighboring bytes.
    Type *element=array->getElementType();
    if ((element->isIntegerTy(8) || element->isIntegerTy(16)) &&
        layout.getTypeAllocSize(element)==element->getIntegerBitWidth()/8 &&
        (isa<ConstantAggregateZero>(initial) || isa<ConstantDataArray>(initial) ||
         (isa<ConstantArray>(initial) && llvm::all_of(initial->operands(),
           [](const Use &value) {return isa<ConstantInt>(value.get());})))) {
      uint64_t size=layout.getTypeAllocSize(type);
      if (offset<size) return IntegerCell{start,size};
    }
    uint64_t stride=layout.getTypeAllocSize(element);
    if (!stride || offset/stride>=array->getNumElements() ||
        offset/stride>std::numeric_limits<unsigned>::max()) return {};
    auto *value=initial->getAggregateElement(unsigned(offset/stride));if (!value) return {};
    return initializedIntegerCell(array->getElementType(),value,offset%stride,layout,start+offset/stride*stride);
  }
  return {};
}

// A dominating full-width scalar access (including RMW/CMPXCHG), or a
// full-width read guaranteed on every continuation before any write, requires the initialized
// region and its alignment. Reuse that source fact only at constant offsets
// of the identical SSA base. The verifier still checks the original access and the
// atomic word; no pointer contract or object extent is added.
inline std::optional<IntegerWord> sourceIntegerWord(Value *memory,CallBase *call) {
  const auto &layout=call->getModule()->getDataLayout();
  if (layout.getIndexSizeInBits(0)!=64) return {};
  // Plain GEPs have the same constant-offset address calculation. Require
  // the observed full-word access, not LLVM's optional inbounds promise.
  // Offsets stay at the source pointer index width; difference and extent
  // checks below still confine the update to that original scalar access.
  APInt byteOffset(64,0);
  auto *base=memory->stripAndAccumulateConstantOffsets(layout,byteOffset,true);
  // Known global types retain the existing scalar-cell check. An ordinary
  // integer load through a cast must not bypass a pointer-valued template.
  if (isa<GlobalVariable>(getUnderlyingObject(base))) return {};
  DominatorTree dominators(*call->getFunction());
  std::map<uint64_t, SmallPtrSet<Instruction *, 8>> followingReads;
  std::map<uint64_t, unsigned> shifts;
  for (auto &instruction:instructions(*call->getFunction())) {
    Value *address=nullptr;Type *type=nullptr;Align alignment(1);
    if (auto *load=dyn_cast<LoadInst>(&instruction)) {
      address=load->getPointerOperand();type=load->getType();alignment=load->getAlign();
    } else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
      address=store->getPointerOperand();type=store->getValueOperand()->getType();alignment=store->getAlign();
    } else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) {
      address=atomic->getPointerOperand();type=atomic->getValOperand()->getType();alignment=atomic->getAlign();
    } else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
      address=atomic->getPointerOperand();type=atomic->getCompareOperand()->getType();alignment=atomic->getAlign();
    }
    if (!address || address->getType()->getPointerAddressSpace() ||
        (!type->isIntegerTy(32) && !type->isIntegerTy(64)) ||
        (!dominators.dominates(&instruction,call) && !isa<LoadInst>(instruction) &&
         !isa<AtomicRMWInst>(instruction) && !isa<AtomicCmpXchgInst>(instruction))) continue;
    APInt accessOffset(64,0);
    if (address->stripAndAccumulateConstantOffsets(layout,accessOffset,true)!=base) continue;
    APInt difference=byteOffset-accessOffset;
    unsigned bytes=type->getIntegerBitWidth()/8;
    if (difference.isNegative() || difference.uge(bytes)) continue;
    uint64_t offset=difference.getZExtValue()/4*4;
    if (commonAlignment(alignment,offset)<Align(4)) continue;
    uint64_t start=(accessOffset+APInt(64,offset)).getZExtValue();
    unsigned shift=unsigned(difference.getZExtValue()%4*8);
    if (dominators.dominates(&instruction,call)) return IntegerWord{base,start,shift};
    followingReads[start].insert(&instruction);
    shifts[start]=shift;
  }
  for (const auto &entry:followingReads)
    if (guaranteedFollowingAccess(call,entry.second,true))
      return IntegerWord{base,entry.first,shifts.at(entry.first)};
  return {};
}

inline bool liftNarrowLockedBits(CallBase *call,InlineAsm *assembly,
    IntegerWord *footprint=nullptr) {
  if (!isa<CallInst>(call) ||
      (!call->getType()->isVoidTy() && !call->getType()->isIntegerTy(8)) ||
      !assembly->hasSideEffects() || assembly->canThrow() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || call->getNumOperandBundles()) return false;
  Value *memory=nullptr,*duplicate=nullptr,*mask=nullptr;
  bool output=false,clobber=false,immediate=false,signFlag=false,zeroFlag=false;
  unsigned argument=0;
  std::vector<BoundOperand> bound;
  for (const auto &constraint:assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative) return false;
    if (constraint.Type==InlineAsm::isClobber) {
      if (constraint.Codes.size()!=1) return false;
      StringRef code=constraint.Codes.front();
      if (code=="{memory}") clobber=true;
      else if ((!ebpfos::asmPseudoClobber(code) || code == "{memory}")) return false;
      continue;
    }
    if (constraint.Type==InlineAsm::isOutput && !constraint.isIndirect &&
        constraint.Codes.size()==1 && !signFlag && !zeroFlag &&
        call->getType()->isIntegerTy(8)) {
      StringRef code=constraint.Codes.front();
      if (code!="{@ccs}" && code!="{@ccz}" && code!="{@cce}") return false;
      signFlag=code=="{@ccs}";zeroFlag=!signFlag;
      bound.emplace_back();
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
  if (!output || !memory || !duplicate || !mask ||
      (signFlag || zeroFlag)!=call->getType()->isIntegerTy(8) || argument!=call->arg_size() ||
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
  std::optional<IntegerWord> word;
  if (global) {
    if (global->isConstant() || global->isThreadLocal() || !global->hasInitializer() ||
        global->getSection().starts_with(".data..percpu") || offset<0) return false;
    auto cell=initializedIntegerCell(global->getValueType(),global->getInitializer(),offset,layout);
    if (!cell) return false;
    uint64_t start=cell->start+(uint64_t(offset)-cell->start)/4*4;
    if (start%4 || start<cell->start || start+4>cell->start+cell->size ||
        getKnownAlignment(global,layout,call).value()<4) return false;
    word=IntegerWord{global,start,unsigned((uint64_t(offset)-start)*8)};
  } else word=sourceIntegerWord(memory,call);
  if (!word) return false;
  // The authority reader needs the same proved containing scalar word as
  // emission, without adding instructions or bypassing the source proof.
  if (footprint) {*footprint=*word;return true;}
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  unsigned shift=word->shift;
  Value *byte=immediate?static_cast<Value *>(builder.getInt8(inst.getOperand(5).getImm())):
      builder.CreateTruncOrBitCast(mask,builder.getInt8Ty());
  Value *wide=builder.CreateShl(builder.CreateZExt(byte,builder.getInt32Ty()),shift);
  if (operation==AtomicRMWInst::And) wide=builder.CreateOr(wide,builder.getInt32(~(0xffU<<shift)));
  Value *address=builder.CreateGEP(builder.getInt8Ty(),word->base,builder.getInt64(word->offset));
  auto *barrier=InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true);
  // LOCK supplies full machine ordering independently of a compiler memory
  // clobber. Preserve that clobber when present; the source may instead name
  // just its read/write byte (as Linux's constant-bit clear/change forms do).
  if (clobber) builder.CreateCall(barrier);
  Value *updated=x86_effects::emitLockedArithmetic(builder,operation,address,wide,Align(4)).newValue;
  if (clobber) builder.CreateCall(barrier);
  if (signFlag || zeroFlag) {
    // SF/ZF belong to the byte instruction, not its containing atomic word.
    Value *result=builder.CreateTrunc(builder.CreateLShr(updated,shift),builder.getInt8Ty());
    Value *flag=x86_effects::arithmeticFlag(builder,result,signFlag);
    call->replaceAllUsesWith(builder.CreateZExt(flag,builder.getInt8Ty()));
  }
  call->eraseFromParent();return true;
}
} // namespace asm_lifter
