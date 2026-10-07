// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/STLExtras.h"
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/CFG.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
// Include after asm_lifter.h. Non-LOCK x86 bit-string updates, decoded by MC.
namespace asm_lifter {
// Volatile address operands conservatively count as capture in LLVM. The
// loads/stores emitted for an already-proved private update do not publish
// that address. Retain precisely those facts for later updates in this pass;
// original volatile accesses and actual escapes remain conservative.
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
    escaped = true;
    return true;
  }
};
static bool liftMemoryBitUpdate(CallBase *call, InlineAsm *assembly,
    SmallPtrSetImpl<const Instruction *> *generated = nullptr) {
  if (!isa<CallInst>(call) || !call->getType()->isVoidTy() ||
      !assembly->hasSideEffects() || call->arg_size() != 2) return false;
  Value *memory = call->getArgOperand(0), *index = call->getArgOperand(1);
  if (!memory->getType()->isPointerTy() ||
      cast<PointerType>(memory->getType())->getAddressSpace() != 0 ||
      (!index->getType()->isIntegerTy(32) && !index->getType()->isIntegerTy(64)))
    return false;
  std::vector<BoundOperand> operands;
  unsigned argument = 0;
  bool memoryClobber = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative || constraint.Codes.empty()) return false;
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes[0] != "{memory}" && constraint.Codes[0] != "{dirflag}" &&
           constraint.Codes[0] != "{fpsr}" && constraint.Codes[0] != "{flags}" &&
           constraint.Codes[0] != "{cc}")) return false;
      memoryClobber |= constraint.Codes[0] == "{memory}";
      continue;
    }
    if (constraint.Type != InlineAsm::isInput) return false;
    BoundOperand operand;
    if (argument == 0 && constraint.isIndirect && constraint.Codes.size() == 1 &&
        constraint.Codes[0] == "m") {
      operand.text = "(%r11)";
    } else if (argument == 1 && !constraint.isIndirect &&
               llvm::is_contained(constraint.Codes, std::string("r"))) {
      operand.text = index->getType()->isIntegerTy(64) ? "%r12" : "%r12d";
    } else return false;
    operands.push_back(std::move(operand));
    ++argument;
  }
  if (argument != 2 || !memoryClobber) return false;
  std::string expanded;
  if (!expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded, instructions, registers, opcodes) || instructions.size() != 1)
    return false;
  const MCInst &instruction = instructions[0];
  StringRef opcode = opcodes->getName(instruction.getOpcode());
  bool set = opcode == "BTS64mr" || opcode == "BTS32mr";
  bool clear = opcode == "BTR64mr" || opcode == "BTR32mr";
  bool toggle = opcode == "BTC64mr" || opcode == "BTC32mr";
  unsigned bits = opcode.contains("64") ? 64 : 32;
  if ((!set && !clear && !toggle) || instruction.getFlags() ||
      instruction.getNumOperands() != 6 ||
      !instruction.getOperand(0).isReg() ||
      StringRef(registers->getName(instruction.getOperand(0).getReg())) != "R11" ||
      !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm() != 1 ||
      !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() ||
      !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() ||
      !instruction.getOperand(4).isReg() || instruction.getOperand(4).getReg() ||
      !instruction.getOperand(5).isReg() ||
      StringRef(registers->getName(instruction.getOperand(5).getReg())) !=
          (bits == 64 ? "R12" : "R12D") ||
      !index->getType()->isIntegerTy(bits)) return false;
  // Splitting one instruction into BPF operations is only justified for
  // naturally aligned private stack storage: an interrupt between the load
  // and store must not introduce a race with another observer of the word.
  auto *allocation = dyn_cast<AllocaInst>(getUnderlyingObject(memory));
  const DataLayout &layout = call->getModule()->getDataLayout();
  if (!allocation || getKnownAlignment(memory, layout, call).value() < bits / 8)
    return false;
  DominatorTree dominators(*call->getFunction());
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
  Value *wordIndex = builder.CreateAShr(index, bits == 64 ? 6 : 5);
  wordIndex = builder.CreateSExtOrTrunc(wordIndex, builder.getInt64Ty());
  Value *offset = builder.CreateMul(wordIndex, builder.getInt64(bits / 8));
  Value *address = builder.CreateGEP(builder.getInt8Ty(), memory, offset);
  Value *bit = builder.CreateAnd(index, builder.getIntN(bits, bits - 1));
  Value *mask = builder.CreateShl(builder.getIntN(bits, 1), bit);
  auto *old = builder.CreateLoad(builder.getIntNTy(bits), address, true);
  old->setAlignment(Align(bits / 8));
  Value *updated = set ? builder.CreateOr(old, mask) : clear
      ? builder.CreateAnd(old, builder.CreateNot(mask)) : builder.CreateXor(old, mask);
  auto *store = builder.CreateStore(updated, address, true);
  store->setAlignment(Align(bits / 8));
  if (generated) { generated->insert(old); generated->insert(store); }
  builder.CreateCall(barrier);
  call->eraseFromParent();
  return true;
}
} // namespace asm_lifter
