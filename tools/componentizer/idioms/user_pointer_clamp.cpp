// SPDX-License-Identifier: GPL-2.0-only
// Lift x86 unsigned pointer/word clipping without inventing memory provenance.
#include "../plan/asm_lifter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
namespace {
bool word(Type *type) {
  return type->isIntegerTy(64) ||
      (type->isPointerTy() && type->getPointerAddressSpace() == 0);
}
bool liftClamp(CallInst &call) {
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || assembly->hasSideEffects() || assembly->canThrow() ||
      assembly->getDialect() != InlineAsm::AD_ATT || !word(call.getType()) ||
      call.getModule()->getDataLayout().getPointerSizeInBits() != 64 ||
      call.isMustTailCall() || call.getNumOperandBundles()) return false;
  std::vector<asm_lifter::BoundOperand> operands;
  Value *input = nullptr, *limit = nullptr;
  unsigned argument = 0, output = 0;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative || constraint.isIndirect ||
        constraint.Codes.size() != 1) return false;
    StringRef code = constraint.Codes.front();
    if (constraint.Type == InlineAsm::isClobber) {
      if (code != "{dirflag}" && code != "{fpsr}" && code != "{flags}" &&
          code != "{cc}") return false;
      continue;
    }
    asm_lifter::BoundOperand bound;
    if (constraint.Type == InlineAsm::isOutput) {
      if (output++ || !operands.empty() || code != "r") return false;
      bound.text = "%r10";
    } else if (constraint.Type == InlineAsm::isInput) {
      if (argument >= call.arg_size()) return false;
      Value *value = call.getArgOperand(argument++);
      if (!word(value->getType())) return false;
      if (code == "0" && !input && value->getType() == call.getType()) {
        input = value;
        bound.text = "%r10";
      } else if (code == "r" && !limit) {
        limit = value;
        bound.text = "%r11";
      } else return false;
    } else return false;
    operands.push_back(std::move(bound));
  }
  if (output != 1 || operands.size() != 3 || argument != call.arg_size() ||
      !input || !limit) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes) ||
      instructions.size() != 2) return false;
  const MCInst &compare = instructions[0], &move = instructions[1];
  auto reg = [&](const MCInst &instruction, unsigned index, StringRef name) {
    const MCOperand &operand = instruction.getOperand(index);
    return operand.isReg() &&
        StringRef(registers->getName(operand.getReg())) == name;
  };
  if (compare.getFlags() || move.getFlags() ||
      opcodes->getName(compare.getOpcode()) != "CMP64rr" ||
      opcodes->getName(move.getOpcode()) != "CMOV64rr" ||
      compare.getNumOperands() != 2 || move.getNumOperands() != 4 ||
      !reg(compare, 0, "R10") || !reg(compare, 1, "R11") ||
      !reg(move, 0, "R10") || !reg(move, 1, "R10") || !reg(move, 2, "R11") ||
      !move.getOperand(3).isImm() || move.getOperand(3).getImm() != 7)
    return false; // X86::COND_A: unsigned above; equality retains the input.
  IRBuilder<> builder(&call);
  auto bits = [&](Value *value) {
    return value->getType()->isPointerTy() ?
        builder.CreatePtrToInt(value, builder.getInt64Ty()) : value;
  };
  Value *limitBits = bits(limit);
  Value *clipped = limit;
  if (clipped->getType() != input->getType())
    clipped = input->getType()->isPointerTy() ?
        builder.CreateIntToPtr(limitBits, input->getType()) : limitBits;
  Value *result = builder.CreateSelect(
      builder.CreateICmpUGT(bits(input), limitBits), clipped, input);
  call.replaceAllUsesWith(result);
  call.eraseFromParent();
  return true;
}
struct PointerClamp : PassInfoMixin<PointerClamp> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (Triple(module.getTargetTriple()).getArch() != Triple::x86_64)
      return PreservedAnalyses::all();
    SmallVector<CallInst *, 8> calls;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->isInlineAsm()) calls.push_back(call);
    unsigned lowered = 0;
    for (CallInst *call : calls) {
      std::string function = call->getFunction()->getName().str();
      if (liftClamp(*call)) {
        errs() << "user_pointer_clamp " << function << '\n';
        ++lowered;
      }
    }
    errs() << "user_pointer_clamps lowered=" << lowered << '\n';
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "user-pointer-clamp", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-user-pointer-clamp") return false;
        manager.addPass(PointerClamp());
        return true;
      });
    }};
}
