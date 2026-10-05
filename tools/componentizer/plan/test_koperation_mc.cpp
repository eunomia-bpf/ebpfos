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
  std::cout << "MCINST_BINDING_PASS reviewed=6 unreviewed=2 relocation_rejected=1\n";
}
