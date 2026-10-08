// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_lifter.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/MC/MCParser/AsmLexer.h"

namespace x86_effects {
// Establish storage identity on the complete image, before cutting units.
// MC, rather than source spelling, proves every use of this template is a
// GS memory operand. Unknown aliases/CPU-offset arithmetic remain unresolved.
inline bool onlyGsMemory(CallBase &call, GlobalVariable &global, StringMap<bool> &cache) {
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly) return false;
  std::vector<asm_lifter::BoundOperand> operands;
  unsigned argument = 0, output = 0, next = 12;
  bool used = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) continue;
    bool registerImmediate = constraint.Codes.size() == 2 &&
        ((constraint.Codes[0] == "r" && constraint.Codes[1] == "e") ||
         (constraint.Codes[0] == "e" && constraint.Codes[1] == "r"));
    if (constraint.isMultipleAlternative ||
        (constraint.Codes.size() != 1 && !registerImmediate)) return false;
    StringRef code = constraint.Codes.front();
    if (registerImmediate) code = "r";
    asm_lifter::BoundOperand operand;
    Value *value = nullptr;
    if (constraint.Type == InlineAsm::isInput || constraint.isIndirect) {
      if (argument == call.arg_size()) return false;
      value = call.getArgOperand(argument++);
    }
    int64_t offset = 0;
    bool source = value && GetPointerBaseWithConstantOffset(value, offset,
        call.getModule()->getDataLayout()) == &global;
    if (source) {
      if (constraint.isIndirect && code == "m") operand.text = "(%r11)";
      else if (!constraint.isIndirect && code == "i") {
        operand.address = "__cpu_source"; operand.text = "$__cpu_source";
      } else return false;
      used = true;
    } else if (constraint.isIndirect && code == "m") {
      if (next > 15) return false;
      operand.text = "(" + asm_lifter::registerText(next++, 64) + ")";
    } else if (constraint.Type == InlineAsm::isInput &&
               code.size() == 1 && code.front() >= '0' && code.front() <= '9') {
      unsigned tied = code.front() - '0';
      if (tied >= operands.size()) return false;
      operand = operands[tied];
    } else if (code == "i" || code == "n" || code == "I") {
      auto *integer = dyn_cast_or_null<ConstantInt>(value);
      if (!integer || integer->getBitWidth() > 64) return false;
      operand.text = "$" + std::to_string(integer->getSExtValue());
    } else {
      Type *type = value ? value->getType() : call.getType();
      if (auto *record = dyn_cast<StructType>(type)) {
        if (output >= record->getNumElements()) return false;
        type = record->getElementType(output);
      }
      unsigned bits = type->isIntegerTy() ? type->getIntegerBitWidth() : 64;
      if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
      if (code == "{ax}") operand.text = asm_lifter::registerText(0, bits);
      else if (code == "{cx}") operand.text = asm_lifter::registerText(1, bits);
      else if (code == "r" || code == "q" || code == "er" || code.starts_with("{@cc")) {
        if (next > 15) return false;
        operand.reg = "R" + std::to_string(next);
        operand.text = asm_lifter::registerText(next++, bits);
      } else return false;
    }
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect) ++output;
    operands.push_back(std::move(operand));
  }
  if (!used || argument != call.arg_size()) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded, true)) return false;
  auto cached = cache.find(expanded);
  if (cached != cache.end()) return cached->second;
  bool valid = true, observed = false;
  SmallVector<MCInst, 4> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> info;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &opcodes,
                     const MCRegisterInfo &registers, MCContext &,
                     const MCSubtargetInfo &, const Target &) {
    for (unsigned i = 0; i < instruction.getNumOperands(); ++i) {
      const auto &operand = instruction.getOperand(i);
      bool base = operand.isReg() && operand.getReg() &&
          StringRef(registers.getName(operand.getReg())) == "R11";
      bool symbol = false;
      if (operand.isExpr()) {
        auto *reference = dyn_cast<MCSymbolRefExpr>(operand.getExpr());
        symbol = reference && reference->getSymbol().getName() == "__cpu_source";
      }
      if (!base && !symbol) continue;
      // LEA accepts a segment spelling but ignores its base. It is an
      // escaping template address, not a CPU-relative memory access.
      valid &= opcodes.get(instruction.getOpcode()).mayLoad() ||
               opcodes.get(instruction.getOpcode()).mayStore();
      // X86 MC memory tuple: base, scale, index, displacement, segment.
      unsigned segment = base ? i + 4 : i + 1;
      if (segment >= instruction.getNumOperands()) { valid = false; continue; }
      const auto &part = instruction.getOperand(segment);
      valid &= part.isReg() && part.getReg() &&
          StringRef(registers.getName(part.getReg())) == "GS";
      observed = true;
    }
  };
  bool result = asm_lifter::parse(expanded, instructions, registers, info, inspect,
                                 false, true) && valid && observed;
  cache[expanded] = result; return result;
}

inline void analyzeCpuStorage(Module &module) {
  if (!module.getNamedMetadata("ebpfos.cpu.instances")) {
    unsigned count = cpuInstances(module);
    if (count) module.getOrInsertNamedMetadata("ebpfos.cpu.instances")->addOperand(
        MDNode::get(module.getContext(), ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(module.getContext()), count))));
  }
  // Inline/file asm can name a symbol without an LLVM operand/use edge.
  // Such addresses need relocation-aware storage lowering; do not create a
  // second instance object while a literal symbol still selects the old one.
  StringMap<SmallVector<GlobalVariable *, 1>> symbols;
  for (auto &global : module.globals()) if (global.getSection().starts_with(".data..percpu")) {
    symbols[global.getName()].push_back(&global);
    SmallVector<DIGlobalVariableExpression *, 1> info; global.getDebugInfo(info);
    for (auto *description : info) {
      auto *variable = description->getVariable();
      if (!variable->getName().empty()) symbols[variable->getName()].push_back(&global);
      if (!variable->getLinkageName().empty()) symbols[variable->getLinkageName()].push_back(&global);
    }
  }
  InitializeAllTargetInfos(); InitializeAllTargetMCs();
  std::string error; const Target *target = TargetRegistry::lookupTarget("x86_64-pc-linux-gnu", error);
  if (!target) report_fatal_error(Twine(error));
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo("x86_64-pc-linux-gnu"));
  std::unique_ptr<MCAsmInfo> info(target->createMCAsmInfo(*registers, "x86_64-pc-linux-gnu", MCTargetOptions()));
  SmallPtrSet<GlobalVariable *, 16> literal;
  auto scan = [&](StringRef text) {
    AsmLexer lexer(*info); lexer.setBuffer(text);
    while (!lexer.Lex().is(AsmToken::Eof)) {
      if (!lexer.getTok().is(AsmToken::Identifier)) continue;
      auto found = symbols.find(lexer.getTok().getString());
      if (found != symbols.end()) for (auto *global : found->second) literal.insert(global);
    }
  };
  scan(module.getModuleInlineAsm());
  for (auto &function : module) for (auto &block : function) for (auto &instruction : block)
    if (auto *call = dyn_cast<CallBase>(&instruction))
      if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) scan(assembly->getAsmString());
  unsigned eligible = 0, unresolved = 0;
  StringMap<bool> cache;
  for (GlobalVariable &global : module.globals()) {
    if (!global.getSection().starts_with(".data..percpu")) continue;
    global.setMetadata("ebpfos.percpu.gs-only", nullptr);
    bool valid = global.hasInitializer() && !global.isConstant() && !literal.contains(&global) && closedGsStorage(global);
    SmallPtrSet<User *, 16> seen;
    SmallVector<User *, 16> pending(global.users());
    while (valid && !pending.empty()) {
      auto *user = pending.pop_back_val();
      if (!seen.insert(user).second) continue;
      if (auto *call = dyn_cast<CallBase>(user)) valid = onlyGsMemory(*call, global, cache);
      else if (!isa<GlobalVariable>(user)) append_range(pending, user->users());
    }
    if (valid) {
      global.setMetadata("ebpfos.percpu.gs-only", MDNode::get(module.getContext(), {}));
      ++eligible;
    } else ++unresolved;
  }
  errs() << "U_PERCPU_STORAGE gs_only=" << eligible << " unresolved=" << unresolved << '\n';
}
}
