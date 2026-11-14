// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "koperation_emitter.h"
#include "../idioms/x86_locked_effects.h"

namespace asm_lifter {
// LOCK BTS/BTR/BTC change one naturally aligned word. CF is that same
// atomic operation's old bit, not a reload that can race another CPU.
struct LockedBitWriteFootprint { Value *memory; unsigned bytes; };
inline bool liftLockedMemoryBitUpdate(CallBase *call,InlineAsm *assembly,
                                     LockedBitWriteFootprint *footprint=nullptr) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      assembly->canThrow() || call->getNumOperandBundles() ||
      assembly->getDialect()!=InlineAsm::AD_ATT) return false;
  InlineBindings binding;
  if (!binding.bind(*call,*assembly)) return false;
  for (unsigned i=0;i<binding.abi.outputs.size();++i) {
    auto flag=binding.abi.conditionOutputs.find(i);
    if (flag==binding.abi.conditionOutputs.end() ||
        (flag->second!=2 && flag->second!=3)) return false;
  }
  std::string text;
  if (!expand(assembly->getAsmString(),binding.operands,text,true)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(text,instructions,registers,opcodes,{},false,true)) return false;
  joinSingleLockPrefix(instructions,*opcodes);
  if (instructions.size()!=1) return false;
  const auto &instruction=instructions.front();
  StringRef opcode=opcodes->getName(instruction.getOpcode());
  unsigned bits=0;AtomicRMWInst::BinOp operation=AtomicRMWInst::BAD_BINOP;
  for (unsigned width:{32U,64U}) {
    std::string suffix=std::to_string(width);
    for (std::string form:{"mr","mi8"}) {
      if (opcode=="BTS"+suffix+form) {bits=width;operation=AtomicRMWInst::Or;}
      if (opcode=="BTR"+suffix+form) {bits=width;operation=AtomicRMWInst::And;}
      if (opcode=="BTC"+suffix+form) {bits=width;operation=AtomicRMWInst::Xor;}
    }
  }
  if (!bits || instruction.getFlags()!=0x10 || instruction.getNumOperands()!=6 ||
      !instruction.getOperand(0).isReg() || !instruction.getOperand(1).isImm() ||
      instruction.getOperand(1).getImm()!=1 || !instruction.getOperand(2).isReg() ||
      instruction.getOperand(2).getReg() || !instruction.getOperand(3).isImm() ||
      instruction.getOperand(3).getImm() || !instruction.getOperand(4).isReg() ||
      instruction.getOperand(4).getReg()) return false;
  auto boundRegister=[&](unsigned number)->Value * {
    auto wanted=machineRegister(registers->getName(number));
    if (!wanted) return nullptr;
    for (unsigned i=0;i<binding.abi.inputs.size();++i) {
      auto actual=machineRegister(binding.abi.inputs[i]);
      if (actual && wanted->index==actual->index && wanted->bits==actual->bits)
        return binding.arguments[i];
    }
    return nullptr;
  };
  Value *memory=boundRegister(instruction.getOperand(0).getReg());
  if (!memory || !memory->getType()->isPointerTy() ||
      memory->getType()->getPointerAddressSpace())
    return false;
  Value *index=nullptr;
  const auto &encoded=instruction.getOperand(5);
  if (encoded.isReg()) {
    index=boundRegister(encoded.getReg());
    if (!index || !index->getType()->isIntegerTy(bits)) return false;
  } else if (!encoded.isImm()) return false;
  if(footprint) {
    // Register bit-string indices can select another word. The source table
    // names this word only when the actual constant index stays inside it.
    auto *constant=index ? dyn_cast<ConstantInt>(index) : nullptr;
    if(index && (!constant || constant->getValue().uge(bits)))return false;
    *footprint={memory,bits/8};return true;
  }
  bool native=sourceMemoryAlignment(memory,call,bits/8).value()<bits/8;
  unsigned descriptor=0;
  if (native) {
    // The existing bit64 recipes return CF from one LOCK BTS/BTR. They
    // contain no BTC or narrow-word recipe. Do not reinterpret pointer slots
    // as scalar storage or supply an IR alignment fact for the source.
    if (bits!=64 || operation==AtomicRMWInst::Xor) return false;
    descriptor=koperation_data::descriptorId(*call->getModule(),"bit64");
    if (!descriptor) return false;
    bool scalarMemory=false;
    for (unsigned i=0;i<call->arg_size();++i) {
      Value *argument=call->getArgOperand(i);
      if (!argument->getType()->isPointerTy() ||
          argument->stripPointerCasts()!=memory->stripPointerCasts()) continue;
      Type *element=call->getParamElementType(i);
      if (element && !element->isIntegerTy(64)) return false;
      scalarMemory|=element && element->isIntegerTy(64);
    }
    if (!scalarMemory) return false;
  }
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  Type *word=builder.getIntNTy(bits);
  Value *bit=nullptr;
  if (encoded.isImm()) bit=builder.getIntN(bits,encoded.getImm()&(bits-1));
  else if (!native) {
    // Register indices are signed bit-string offsets; immediate indices
    // wrap within the selected word. A GEP retains the input pointer.
    Value *offset=builder.CreateAShr(index,bits==64?6:5);
    memory=builder.CreateGEP(word,memory,builder.CreateSExtOrTrunc(offset,builder.getInt64Ty()));
    bit=builder.CreateAnd(index,builder.getIntN(bits,bits-1));
  }
  auto *barrier=InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true);
  if (binding.memoryClobber) builder.CreateCall(barrier);
  Value *carry;
  if (native) {
    Value *oldBit=koperation_data::emitLockedBit64(builder,descriptor,memory,
        encoded.isImm()?bit:index,operation==AtomicRMWInst::And);
    carry=builder.CreateTrunc(oldBit,builder.getInt1Ty());
  } else {
    Value *mask=builder.CreateShl(builder.getIntN(bits,1),bit);
    Value *operand=operation==AtomicRMWInst::And?builder.CreateNot(mask):mask;
    Value *old=x86_effects::emitLockedArithmetic(builder,operation,memory,operand,Align(bits/8)).oldValue;
    carry=builder.CreateICmpNE(builder.CreateAnd(old,mask),builder.getIntN(bits,0));
  }
  Value *result=call->getType()->isStructTy()?PoisonValue::get(call->getType()):nullptr;
  for (unsigned i=0;i<binding.abi.outputs.size();++i) {
    Value *flag=binding.abi.conditionOutputs.at(i)==2?carry:builder.CreateNot(carry);
    Type *type=call->getType()->isStructTy()?call->getType()->getStructElementType(i):call->getType();
    flag=builder.CreateZExtOrTrunc(flag,type);
    result=call->getType()->isStructTy()?builder.CreateInsertValue(result,flag,i):flag;
  }
  if (binding.memoryClobber) builder.CreateCall(barrier);
  if (result) call->replaceAllUsesWith(result);
  call->eraseFromParent();return true;
}
} // namespace asm_lifter
