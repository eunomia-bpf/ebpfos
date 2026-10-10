// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_lifter.h"

namespace x86_effects {
// arch_raw_cpu_ptr in the pinned x86 header adds a GS read of this_cpu_off
// to a template address. This operand is an instance selector, not an integer
// that can authorize arbitrary address arithmetic. Static-call target analysis
// recognizes the exact MOV to follow the original template-address selection;
// recognition grants no memory capability and does not rebind storage.
inline llvm::CallInst *currentCpuOffset(llvm::Value *value, llvm::Module &module,
                                      llvm::StringMap<bool> &cache) {
  using namespace llvm;
  auto *call = dyn_cast<CallInst>(value);
  auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  auto *source = module.getGlobalVariable("this_cpu_off", true);
  if (!assembly || !source || !call->getType()->isIntegerTy(64) ||
      call->arg_size() != 1 || call->getNumOperandBundles() ||
      assembly->getDialect() != InlineAsm::AD_ATT || assembly->canThrow() ||
      source->getAddressSpace() || !source->hasInitializer() || source->isConstant() ||
      !source->getValueType()->isIntegerTy(64) ||
      !source->getSection().starts_with(".data..percpu") ||
      call->getArgOperand(0) != source ||
      call->getParamElementType(0) != source->getValueType()) return nullptr;
  unsigned output = 0, input = 0;
  std::vector<asm_lifter::BoundOperand> operands;
  for (auto constraint : assembly->ParseConstraints()) {
    if (constraint.isMultipleAlternative || constraint.Codes.size() != 1) return nullptr;
    StringRef code = constraint.Codes.front();
    if (constraint.Type == InlineAsm::isClobber) {
      // No memory barrier or observable flag/implicit register effects are
      // discarded when the last offset use disappears.
      if (code != "{dirflag}" && code != "{fpsr}" && code != "{flags}" &&
          code != "{cc}") return nullptr;
      continue;
    }
    asm_lifter::BoundOperand operand;
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect &&
        code == "r" && !output++ && !input) operand.text = "%r10";
    else if (constraint.Type == InlineAsm::isInput && constraint.isIndirect &&
             code == "m" && output == 1 && !input++) operand.text = "(%r11)";
    else return nullptr;
    operands.push_back(std::move(operand));
  }
  if (output != 1 || input != 1) return nullptr;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded)) return nullptr;
  std::string key = "current-offset:" + expanded;
  auto found = cache.find(key);
  if (found != cache.end()) return found->second ? call : nullptr;
  llvm::SmallVector<MCInst, 2> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> info;
  bool valid = asm_lifter::parse(expanded, instructions, registers, info) &&
      instructions.size() == 1;
  if (valid) {
    auto &instruction = instructions.front();
    auto reg = [&](unsigned i, StringRef name) {
      auto &operand = instruction.getOperand(i);
      return operand.isReg() && operand.getReg() &&
          StringRef(registers->getName(operand.getReg())) == name;
    };
    valid = !instruction.getFlags() && info->getName(instruction.getOpcode()) == "MOV64rm" &&
        instruction.getNumOperands() == 6;
    if (valid) valid = reg(0, "R10") && reg(1, "R11") && reg(5, "GS") &&
        instruction.getOperand(2).isImm() && instruction.getOperand(2).getImm() == 1 &&
        instruction.getOperand(3).isReg() && !instruction.getOperand(3).getReg() &&
        instruction.getOperand(4).isImm() && !instruction.getOperand(4).getImm();
  }
  cache[key] = valid;
  return valid ? call : nullptr;
}
} // namespace x86_effects
