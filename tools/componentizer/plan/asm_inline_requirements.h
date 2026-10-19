// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "mc_bit_update.h"
#include "asm_object_assembler.h"
#include "asm_sections.h"
#include "koperation_result.h"
#include "../idioms/checked_loop_backedges.h"
#include "llvm/IR/InstIterator.h"

namespace asm_lifter {
// The object decoder sees instruction bytes emitted by assembler directives,
// which the recording parser does not report as MCInsts. Keep the failed
// lifting attempt's diagnosis when that second parser has no instructions.
inline std::optional<std::string> decodedInlineRefusal(const CallBase &call) {
  auto *record=call.getMetadata("ebpfos.asm.mc-refusal");
  if (!record || record->getNumOperands()!=3) return std::nullopt;
  auto *opcode=dyn_cast<MDString>(record->getOperand(0));
  auto *reason=dyn_cast<MDString>(record->getOperand(1));
  auto *flags=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
  if (!opcode || !reason || !flags || reason->getString().empty()) return std::nullopt;
  if (opcode->getString().empty()) return reason->getString().str();
  return ((flags->getZExtValue()&0x10)?"locked opcode=":"opcode=")+
      opcode->getString().str()+"; "+reason->getString().str();
}

// Diagnose the actual MC instruction and Linux record before x86 constraints
// reach the BPF backend. This analysis leaves the source instruction intact.
inline std::string inlineAssemblyRequirement(CallBase &call, InlineAsm &assembly) {
  InlineBindings binding;
  if (!binding.bind(call, assembly)) return "constraints: " + binding.failure;
  std::string expanded;
  if (!expand(assembly.getAsmString(), binding.operands, expanded, true))
    return "template expansion required";
  std::string text = ".text\n.type __inline_mc_body,@function\n__inline_mc_body:\n" + expanded;
  text += "\n.text\nretq\n";
  for (unsigned i=1;i<=binding.labels;++i)
    text += "__inline_mc_exit_" + std::to_string(i) + ":\nretq\n";
  text += ".size __inline_mc_body,.-__inline_mc_body\n";
  auto assembled = assembleTemplate(text);
  if (!assembled) return "MC assembly: " + toString(assembled.takeError());
  auto &object = *assembled->getBinary();
  auto records = readLinuxSections(object);
  if (!records) return "Linux sections: " + toString(records.takeError());
  ObjectDecoder decoder;
  for (const auto &record : *records) {
    if (record.kind != "__ex_table") continue;
    // The lowering already decoded configured alternatives and their
    // exception edges. The original section bytes can name another opcode.
    if (auto refusal=decodedInlineRefusal(call)) return *refusal;
    auto contents = record.original.section.getContents();
    if (!contents) return toString(contents.takeError());
    if (record.original.offset >= contents->size()) return "exception instruction outside section";
    MCInst instruction; uint64_t length=0;
    ArrayRef<uint8_t> bytes(reinterpret_cast<const uint8_t *>(contents->data()), contents->size());
    if (!decoder.decode(bytes.drop_front(record.original.offset), record.original.offset,
                        instruction, length)) return "exception instruction cannot be decoded";
    return "exception opcode=" + decoder.opcodes->getName(instruction.getOpcode()).str() +
        " type=" + std::to_string(record.data & 255) + " data=" + std::to_string(record.data) +
        " fixup=" + cantFail(record.replacement.section.getName()).str() + ":" +
        std::to_string(record.replacement.offset) +
        (isa<CallBrInst>(call) ? "; recovery successor and register result require binding" :
                               "; recovery register state requires binding");
  }
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!parse(expanded,instructions,registers,opcodes)) {
    if (auto refusal=decodedInlineRefusal(call)) return *refusal;
    return "MC instruction parse failed";
  }
  for (const auto &instruction:instructions)
    for (const auto &operand:instruction)
      if (operand.isReg() && operand.getReg()) {
        StringRef reg=registers->getName(operand.getReg());
        if (reg=="GS" || reg=="FS")
          return "segmented opcode=" + opcodes->getName(instruction.getOpcode()).str() +
              "; typed CPU/context storage binding required";
      }
  std::string requirement;
  // These queries share the lowering's constraint and MC operand checks.
  // No emitted IR is needed to distinguish missing instruction bindings
  // from a source pointer contract or an unsupported instruction pattern.
  StringRef opcode = opcodes->getName(instructions.front().getOpcode());
  const auto &first=instructions.front();
  const auto &description=opcodes->get(first.getOpcode());
  // LOCK is an MC prefix flag, so an opcode-only report loses the
  // distinction between a local update and a remote atomic operation.
  // Preserve it even when the narrow instruction's effect has no rule.
  constexpr unsigned lockPrefix=0x10; // LLVM 18 X86 MC flag, also used by liftMemoryRmw.
  auto logicalMemoryOpcode=[](StringRef name) {
    for (StringRef operation:{"AND","OR","XOR"}) for (unsigned bits:{8U,16U,32U,64U})
      for (StringRef form:{"mr","mi","mi8","mi32"})
        if (name==operation.str()+std::to_string(bits)+form.str()) return true;
    return false;
  };
  bool logicalMemory=logicalMemoryOpcode(opcode);
  if (first.getFlags()==lockPrefix && logicalMemory && description.mayLoad() && description.mayStore())
    return "locked opcode="+opcode.str()+"; atomic memory update requires typed storage or instruction-result binding";
  if (opcode.starts_with("CMPXCHG")) liftCmpxchg(&call, &assembly, nullptr, &requirement);
  else if (opcode.starts_with("XCHG")) liftXchg(&call, &assembly, nullptr, &requirement);
  else if (opcode.starts_with("XADD")) liftXadd(&call, &assembly, nullptr, &requirement);
  else if (opcode.starts_with("INC") || opcode.starts_with("DEC") ||
           opcode.starts_with("ADD") || opcode.starts_with("SUB"))
    liftMemoryRmw(&call, &assembly, nullptr, &requirement);
  else if (opcode.starts_with("BTS") || opcode.starts_with("BTR") ||
           opcode.starts_with("BTC"))
    liftLocalMemoryBitUpdate(&call, &assembly, &requirement);
  // Reuse the actual failed lifting attempt. The first instruction in a
  // multi-instruction site can be supported while a later one refuses.
  // Keep the precise exception, segmented and atomic contracts above; a
  // whole-function SSA/ABI proof failure has no single refused opcode.
  if (auto *refusal=call.getMetadata("ebpfos.asm.mc-refusal"))
    if (refusal->getNumOperands()==3)
      if (auto *failed=dyn_cast<MDString>(refusal->getOperand(0)))
        if (auto *why=dyn_cast<MDString>(refusal->getOperand(1))) {
          if (auto *flags=mdconst::dyn_extract<ConstantInt>(refusal->getOperand(2)))
            if ((flags->getZExtValue()&lockPrefix) && logicalMemoryOpcode(failed->getString()))
              return "locked opcode="+failed->getString().str()+
                  "; atomic memory update requires typed storage or instruction-result binding";
          if (!failed->getString().empty() &&
              (failed->getString()!=opcode || requirement.empty()))
            return "opcode="+failed->getString().str()+"; "+why->getString().str();
          if (requirement.empty()) requirement=why->getString().str();
        }
  return "opcode=" + opcode.str() +
      "; " + (requirement.empty() ? "instruction or operand lowering required" : requirement);
}

struct RequireLoweredInlineAssembly : PassInfoMixin<RequireLoweredInlineAssembly> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    std::string requirements;
    CallBase *first=nullptr;
    for (Function &function:module) for (Instruction &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction); if (!call) continue;
      auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
      if (!assembly || assembly->getAsmString().empty() || ebpfos::koperationFunction(*call) ||
          ebpfos::protectedCallTarget(*call)) continue;
      // Retained BPF prefixes already contain the producer's stock escape.
      // A failed x86 lifting attempt with the same bytes is still source asm.
      if (Triple(module.getTargetTriple()).isBPF() &&
          !call->getMetadata("ebpfos.asm.mc-refusal") &&
          ebpfos::CheckedLoopBackedges::operation(*call)) continue;
      // This is a compiler diagnostic, not a replacement for the instruction
      // or its fault path. Existing KOperation proof bytes remain untouched.
      if (!first) first=call;
      if (!requirements.empty()) requirements+='\n';
      requirements+="unlowered x86 assembly: " + inlineAssemblyRequirement(*call,*assembly) +
          " in " + function.getName().str();
    }
    if (first) module.getContext().emitError(first,requirements);
    return PreservedAnalyses::all();
  }
};
} // namespace asm_lifter
