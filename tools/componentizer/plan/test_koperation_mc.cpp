// SPDX-License-Identifier: GPL-2.0-only
// Test direct MCInst binding without assembly text or the MC parser.
#include "koperation_data.h"
#include "llvm/MC/MCExpr.h"
#include <iostream>

using namespace llvm;

int main() {
  InitializeAllTargetInfos();
  InitializeAllTargetMCs();
  InitializeAllAsmParsers();
  Triple triple("x86_64-pc-linux-gnu");
  std::string error;
  const Target *target = TargetRegistry::lookupTarget(triple.str(), error);
  if (!target) return 1;
  MCTargetOptions options;
  auto registers = std::unique_ptr<MCRegisterInfo>(target->createMCRegInfo(triple.str()));
  auto info = std::unique_ptr<MCInstrInfo>(target->createMCInstrInfo());
  auto asmInfo = std::unique_ptr<MCAsmInfo>(target->createMCAsmInfo(*registers, triple.str(), options));
  auto subtarget = std::unique_ptr<MCSubtargetInfo>(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
  MCContext context(triple, asmInfo.get(), registers.get(), subtarget.get());
  auto emitter = std::unique_ptr<MCCodeEmitter>(target->createMCCodeEmitter(*info, context));
  auto opcode = [&](StringRef name) {
    for (unsigned i = 0; i < info->getNumOpcodes(); ++i)
      if (info->getName(i) == name) return i;
    report_fatal_error(Twine("test opcode missing: ") + name);
  };
  auto reg = [&](StringRef name) {
    for (unsigned i = 1; i < registers->getNumRegs(); ++i)
      if (registers->getName(i) == name) return i;
    report_fatal_error(Twine("test register missing: ") + name);
  };
  auto bind = [&](MCInst &instruction, StringRef expected, StringRef requirement) {
    auto result = koperation_data::bindMCInstruction(instruction, *info, *emitter, *subtarget);
    if (!result) { errs() << toString(result.takeError()) << '\n'; return false; }
    if (expected.empty()) return *result == nullptr;
    return *result && (*result)->id == expected && (*result)->requirement == requirement;
  };
  MCInst timestamp;
  timestamp.setOpcode(opcode("RDTSC"));
  if (!bind(timestamp, "RDTSC", "bind_recipe_abi")) return 1;
  auto encoded = koperation_data::encodeInstruction(timestamp, *info, *emitter, *subtarget);
  if (!encoded) { consumeError(encoded.takeError()); return 1; }
  if (encoded->opcode != "RDTSC" || koperation_data::hex(encoded->bytes) != "0f31") return 1;

  // MOV64rc is shared by the control-register reads. Operand encodings must
  // distinguish the reviewed CR0/2/3/4 rows from the unreviewed CR8 read.
  for (unsigned number : {0U, 2U, 3U, 4U, 8U}) {
    MCInst read;
    read.setOpcode(opcode("MOV64rc"));
    read.addOperand(MCOperand::createReg(reg("RAX")));
    read.addOperand(MCOperand::createReg(reg("CR" + std::to_string(number))));
    std::string expected = number == 8 ? "" : number == 3 ? "MOV64rc" : "READ_CR" + std::to_string(number);
    if (!bind(read, expected, "bind_recipe_abi")) return 1;
  }
  MCInst write;
  write.setOpcode(opcode("MOV64cr"));
  write.addOperand(MCOperand::createReg(reg("CR3")));
  write.addOperand(MCOperand::createReg(reg("RAX")));
  if (!bind(write, "RELOAD_CR3", "adjacent_CR3_read_value_only")) return 1;
  write.getOperand(0).setReg(reg("CR4"));
  if (!bind(write, "", "")) return 1;

  MCInst relocation;
  relocation.setOpcode(opcode("CALL64pcrel32"));
  relocation.addOperand(MCOperand::createExpr(
      MCSymbolRefExpr::create(context.getOrCreateSymbol("unresolved_target"), context)));
  auto result = koperation_data::bindMCInstruction(relocation, *info, *emitter, *subtarget);
  if (result) return 1;
  std::string failure = toString(result.takeError());
  if (failure.find("unresolved fixups") == std::string::npos) return 1;

  // Source effect analysis can reason about a symbolic load, but concrete
  // KOperation encoding/binding must still reject that unresolved address.
  MCInst symbolicRead;
  symbolicRead.setOpcode(opcode("MOV64rm"));
  symbolicRead.addOperand(MCOperand::createReg(reg("RAX")));
  symbolicRead.addOperand(MCOperand::createReg(reg("RIP")));
  symbolicRead.addOperand(MCOperand::createImm(1));
  symbolicRead.addOperand(MCOperand::createReg(0));
  symbolicRead.addOperand(MCOperand::createExpr(
      MCSymbolRefExpr::create(context.getOrCreateSymbol("source_data"),context)));
  symbolicRead.addOperand(MCOperand::createReg(0));
  auto symbolicEncoded=koperation_data::encodeInstruction(symbolicRead,*info,*emitter,*subtarget);
  if(symbolicEncoded)return 1;
  if(toString(symbolicEncoded.takeError()).find("unresolved fixups")==std::string::npos)return 1;
  koperation_data::EncodingStreamer strict(context,*info,*target);
  strict.emitInstruction(symbolicRead,*subtarget);
  if(!strict.unresolved || !strict.instructions.empty())return 1;
  std::cout << "SYMBOLIC_READ_CONCRETE_BINDING_REJECTED\n";

  // Pointer/tag binding selects the existing mask by concrete AND encoding.
  // It never accepts a different width, scratch register or mask by name.
  auto tagInstruction = [&](StringRef name, StringRef scratch, int64_t mask) {
    MCInst instruction;
    instruction.setOpcode(opcode(name));
    instruction.addOperand(MCOperand::createReg(reg(scratch)));
    instruction.addOperand(MCOperand::createReg(reg(scratch)));
    instruction.addOperand(MCOperand::createImm(mask));
    return instruction;
  };
  auto bindTag = [&](const MCInst &instruction, unsigned expectedMask) {
    auto result = koperation_data::bindPointerTagMCInstruction(
        instruction, *info, *emitter, *subtarget);
    if (!result) { errs() << toString(result.takeError()) << '\n'; return false; }
    if (!expectedMask) return *result == nullptr;
    return *result && (*result)->mask == expectedMask &&
        (*result)->requirement == "separate_typed_pointer_and_scalar_flags" &&
        (*result)->proof.size() == 4;
  };
  for (unsigned mask : {1U, 3U, 7U})
    if (!bindTag(tagInstruction("AND64ri8", "RCX", mask), mask)) return 1;
  for (int64_t mask : {0, 2, 15, -1})
    if (!bindTag(tagInstruction("AND64ri8", "RCX", mask), 0)) return 1;
  for (StringRef scratch : {"RAX", "RSI"})
    if (!bindTag(tagInstruction("AND64ri8", scratch, 1), 0)) return 1;
  if (!bindTag(tagInstruction("AND32ri8", "ECX", 1), 0)) return 1;
  auto tagRelocation = koperation_data::bindPointerTagMCInstruction(
      relocation, *info, *emitter, *subtarget);
  if (tagRelocation) return 1;
  if (toString(tagRelocation.takeError()).find("unresolved fixups") == std::string::npos)
    return 1;
  std::cout << "MCINST_BINDING_PASS reviewed=6 unreviewed=2 relocation_rejected=1\n";
  std::cout << "POINTER_TAG_MCINST_PASS reviewed=3 unreviewed=7 relocation_rejected=1\n";
}
