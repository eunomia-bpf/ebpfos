// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/STLExtras.h"
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/CFG.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "asm_inline_constraints.h"
#include "koperation_emitter.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/Support/KnownBits.h"
// Include after asm_lifter.h. Non-LOCK x86 bit-string updates, decoded by MC.
namespace asm_lifter {
struct BoundBitUpdate {
  InlineBindings binding;
  bool set=false,clear=false;
  unsigned bits=0;
  Value *memory=nullptr,*index=nullptr;
  unsigned immediateBit=0;
};
// This single MC instruction consumes its address, returns only scalar flags,
// and cannot publish that address. Share this decoding with the escape check.
static std::optional<BoundBitUpdate> decodeBitUpdate(CallBase *call,InlineAsm *assembly,
                                                    bool requireMemoryClobber=true) {
  if (!isa<CallInst>(call) || assembly->canThrow() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || call->getNumOperandBundles()) return {};
  InlineBindings binding;
  if (!binding.bind(*call,*assembly) ||
      (requireMemoryClobber && !binding.memoryClobber) ||
      (!assembly->hasSideEffects() && !binding.memoryClobber)) return {};
  for (unsigned output=0;output<binding.abi.outputs.size();++output) {
    auto flag=binding.abi.conditionOutputs.find(output);
    if (flag==binding.abi.conditionOutputs.end() ||
        (flag->second!=2 && flag->second!=3)) return {};
  }
  std::string expanded;
  if (!expand(assembly->getAsmString(), binding.operands, expanded,true)) return {};
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded, instructions, registers, opcodes, {}, true) || instructions.size() != 1)
    return {};
  const MCInst &instruction = instructions[0];
  StringRef opcode = opcodes->getName(instruction.getOpcode());
  bool set = opcode == "BTS64mr" || opcode == "BTS32mr" ||
             opcode == "BTS64mi8" || opcode == "BTS32mi8";
  bool clear = opcode == "BTR64mr" || opcode == "BTR32mr" ||
               opcode == "BTR64mi8" || opcode == "BTR32mi8";
  bool toggle = opcode == "BTC64mr" || opcode == "BTC32mr" ||
                opcode == "BTC64mi8" || opcode == "BTC32mi8";
  unsigned bits = opcode.contains("64") ? 64 : 32;
  if ((!set && !clear && !toggle) || instruction.getFlags() ||
      instruction.getNumOperands() != 6 ||
      !instruction.getOperand(0).isReg() ||
      !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() ||
      !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() ||
      !instruction.getOperand(4).isReg() || instruction.getOperand(4).getReg()) return {};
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
      memory->getType()->getPointerAddressSpace()) return {};
  Value *index=nullptr;
  const auto &encoded=instruction.getOperand(5);
  if (encoded.isReg()) {
    index=boundRegister(encoded.getReg());
    if (!index || !index->getType()->isIntegerTy(bits)) return {};
  } else if (!encoded.isImm()) return {};
  return BoundBitUpdate{std::move(binding),set,clear,bits,memory,index,
      encoded.isImm()?unsigned(encoded.getImm()&(bits-1)):0};
}
// Shared unlocked updates remain one instruction. The original bit64
// recipes 4/5 return zero; separate carry/toggle descriptors return the old bit.
// Binding that descriptor by name prevents an old image from receiving an
// unsupported recipe merely because its original bit64 ABI matches.
static bool liftLocalMemoryBitUpdate(CallBase *call,InlineAsm *assembly,
                                     std::string *requirement=nullptr) {
  auto decoded=decodeBitUpdate(call,assembly,false);
  if (!decoded || decoded->bits!=64) return false;
  bool flags=!decoded->binding.abi.outputs.empty();
  bool toggle=!(decoded->set || decoded->clear);
  StringRef operation=toggle?"local_btc64":flags?"local_bit64_carry":"bit64";
  Value *memory=decoded->memory;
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
  unsigned descriptor=koperation_data::descriptorId(*call->getModule(),operation);
  if (!descriptor) {
    if (requirement) *requirement="KOperation binding missing: "+operation.str();
    return false;
  }
  if (requirement) return true;
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *barrier=InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true);
  if (decoded->binding.memoryClobber) builder.CreateCall(barrier);
  Value *index=decoded->index?decoded->index:builder.getInt64(decoded->immediateBit);
  Value *old=koperation_data::emitLocalBit64(builder,descriptor,memory,index,
                                           decoded->clear,flags,toggle);
  Value *result=call->getType()->isStructTy()?PoisonValue::get(call->getType()):nullptr;
  for (unsigned i=0;i<decoded->binding.abi.outputs.size();++i) {
    Value *carry=builder.CreateTrunc(old,builder.getInt1Ty());
    Value *flag=decoded->binding.abi.conditionOutputs.at(i)==2?carry:builder.CreateNot(carry);
    Type *type=call->getType()->isStructTy()?call->getType()->getStructElementType(i):call->getType();
    flag=builder.CreateZExtOrTrunc(flag,type);
    result=call->getType()->isStructTy()?builder.CreateInsertValue(result,flag,i):flag;
  }
  if (decoded->binding.memoryClobber) builder.CreateCall(barrier);
  if (result) call->replaceAllUsesWith(result);
  call->eraseFromParent();return true;
}
// Volatile address operands conservatively count as capture in LLVM. The
// loads/stores emitted for an already-proved private update do not publish
// that address. Retain precisely those facts for later updates in this pass;
// MC-decoded bit-memory operands do not publish their base address either,
// including later updates reachable through a loop. Other source operations
// and actual escapes remain conservative.
class BitUpdateCapture final : public CaptureTracker {
  const Instruction *before;
  const DominatorTree &dominators;
  const SmallPtrSetImpl<const Instruction *> &generated;
public:
  bool escaped = false;
  BitUpdateCapture(const Instruction *before, const DominatorTree &dominators,
                   const SmallPtrSetImpl<const Instruction *> &generated)
      : before(before), dominators(dominators), generated(generated) {}
  void tooManyUses() override { escaped = true; }
  bool captured(const Use *use) override {
    auto *instruction = cast<Instruction>(use->getUser());
    if (instruction == before ||
        !isPotentiallyReachable(instruction, before, nullptr, &dominators))
      return false;
    if (generated.contains(instruction)) {
      if (isa<LoadInst>(instruction) &&
          use->getOperandNo() == LoadInst::getPointerOperandIndex()) return false;
      if (isa<StoreInst>(instruction) &&
          use->getOperandNo() == StoreInst::getPointerOperandIndex()) return false;
    }
    if (auto *call=dyn_cast<CallBase>(instruction))
      if (auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand()))
        if (auto update=decodeBitUpdate(call,assembly))
          if (call->isArgOperand(use) && use->get()==update->memory) return false;
    escaped = true;
    return true;
  }
};
static bool liftMemoryBitUpdate(CallBase *call, InlineAsm *assembly,
    SmallPtrSetImpl<const Instruction *> *generated = nullptr) {
  auto decoded=decodeBitUpdate(call,assembly);if (!decoded) return false;
  auto &binding=decoded->binding;
  unsigned bits=decoded->bits;bool set=decoded->set,clear=decoded->clear;
  Value *memory=decoded->memory,*index=decoded->index;
  // Splitting one instruction into BPF operations is only justified for
  // naturally aligned private stack storage: an interrupt between the load
  // and store must not introduce a race with another observer of the word.
  auto *allocation = dyn_cast<AllocaInst>(getUnderlyingObject(memory));
  const DataLayout &layout = call->getModule()->getDataLayout();
  if (!allocation || getKnownAlignment(memory, layout, call).value() < bits / 8)
    return false;
  DominatorTree dominators(*call->getFunction());
  // The effective word must remain inside this same private allocation.
  // A private base alone cannot justify splitting an arbitrary bit-string
  // offset: it could reach another, published stack object.
  APInt baseOffset(64,0);
  if (layout.getIndexSizeInBits(0)!=64 ||
      memory->stripAndAccumulateConstantOffsets(layout,baseOffset,false)!=allocation ||
      !allocation->getAllocatedType()->isSized()) return false;
  auto size=layout.getTypeAllocSize(allocation->getAllocatedType());
  auto *count=dyn_cast<ConstantInt>(allocation->getArraySize());
  if (size.isScalable() || !count || count->getValue().getActiveBits()>64) return false;
  APInt extent=APInt(128,size.getFixedValue())*APInt(128,count->getZExtValue());
  APInt low=baseOffset.sext(128),high=low;
  if (index) {
    auto range=computeConstantRange(index,true,true,nullptr,call,&dominators).intersectWith(
        ConstantRange::fromKnownBits(computeKnownBits(index,layout,0,nullptr,call,&dominators),true),
        ConstantRange::Signed);
    if (range.isEmptySet()) return false;
    low+=range.getSignedMin().ashr(bits==64?6:5).sext(128)*APInt(128,bits/8);
    high+=range.getSignedMax().ashr(bits==64?6:5).sext(128)*APInt(128,bits/8);
  }
  if (low.isNegative() || high.isNegative() || (high+APInt(128,bits/8)).ugt(extent)) return false;
  if (generated) {
    BitUpdateCapture tracker(call, dominators, *generated);
    PointerMayBeCaptured(allocation, &tracker);
    if (tracker.escaped) return false;
  } else if (PointerMayBeCapturedBefore(allocation, true, true, call, &dominators))
      return false;
  IRBuilder<> builder(call);
  // An LLVM memory-clobber barrier retains source compiler ordering, while
  // generating no hardware opcode. The decoded instruction's accesses are
  // the explicit volatile load and store below.
  auto *barrier = InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                               "", "~{memory}", true);
  builder.CreateCall(barrier);
  Value *address=memory,*bit=nullptr;
  if (!index) bit=builder.getIntN(bits,decoded->immediateBit);
  else {
    Value *wordIndex = builder.CreateAShr(index, bits == 64 ? 6 : 5);
    wordIndex = builder.CreateSExtOrTrunc(wordIndex, builder.getInt64Ty());
    Value *offset = builder.CreateMul(wordIndex, builder.getInt64(bits / 8));
    address = builder.CreateGEP(builder.getInt8Ty(), memory, offset);
    bit = builder.CreateAnd(index, builder.getIntN(bits, bits - 1));
  }
  Value *mask = builder.CreateShl(builder.getIntN(bits, 1), bit);
  auto *old = builder.CreateLoad(builder.getIntNTy(bits), address, true);
  old->setAlignment(Align(bits / 8));
  Value *updated = set ? builder.CreateOr(old, mask) : clear
      ? builder.CreateAnd(old, builder.CreateNot(mask)) : builder.CreateXor(old, mask);
  auto *store = builder.CreateStore(updated, address, true);
  store->setAlignment(Align(bits / 8));
  if (generated) { generated->insert(old); generated->insert(store); }
  Value *carry=builder.CreateICmpNE(builder.CreateAnd(old,mask),builder.getIntN(bits,0));
  Value *result=call->getType()->isStructTy()?PoisonValue::get(call->getType()):nullptr;
  for (unsigned i=0;i<binding.abi.outputs.size();++i) {
    Value *flag=binding.abi.conditionOutputs.at(i)==2?carry:builder.CreateNot(carry);
    Type *type=call->getType()->isStructTy()?call->getType()->getStructElementType(i):call->getType();
    flag=builder.CreateZExtOrTrunc(flag,type);
    result=call->getType()->isStructTy()?builder.CreateInsertValue(result,flag,i):flag;
  }
  builder.CreateCall(barrier);
  if (result) call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}
} // namespace asm_lifter
