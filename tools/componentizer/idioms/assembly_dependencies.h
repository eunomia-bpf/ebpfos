// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// MC-discovered source dependencies. This does not bind or lower a call ABI.
#include "llvm/BinaryFormat/ELF.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCExpr.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCSectionELF.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/MCSymbol.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/TargetParser/Triple.h"
#include <memory>
#include <set>
#include <vector>

namespace assembly_dependencies {
using namespace llvm;
struct Transfer {
  std::string kind, opcode, target, expression;
  bool temporary = false, local = false;
};
struct Decoded {
  std::vector<Transfer> transfers;
  std::set<std::string> runtimeStorage;
  bool failed = false;
  unsigned diagnostics = 0, instructions = 0, dataEmissions = 0;
};
struct Streamer final : MCStreamer {
  const MCInstrInfo &opcodes;
  Decoded result;
  std::set<std::string> labels;
  Streamer(MCContext &context, const MCInstrInfo &info) : MCStreamer(context), opcodes(info) {}
  void changeSection(MCSection *section, const MCExpr *subsection) override {
    MCStreamer::changeSection(section, subsection);
    auto *elf = dyn_cast_or_null<MCSectionELF>(section);
    if (!elf || elf->getFlags() != ELF::SHF_ALLOC ||
        elf->getType() != ELF::SHT_PROGBITS) return;
    StringRef name = elf->getName();
    if ((name.consume_front("runtime_ptr_") ||
         name.consume_front("runtime_shift_")) && !name.empty())
      result.runtimeStorage.insert(name.str());
    // This is conservative dependency discovery, including partially parsed
    // operand templates. The runtime-constant lowering separately checks the
    // instruction, patch record and relocation before replacing anything.
  }
  bool emitSymbolAttribute(MCSymbol *, MCSymbolAttr) override { return true; }
  void emitCommonSymbol(MCSymbol *, uint64_t, Align) override { ++result.dataEmissions; }
  void emitZerofill(MCSection *, MCSymbol *, uint64_t, Align, SMLoc) override { ++result.dataEmissions; }
  void emitBytes(StringRef) override { ++result.dataEmissions; }
  void emitValueImpl(const MCExpr *, unsigned, SMLoc = SMLoc()) override { ++result.dataEmissions; }
  void emitLabel(MCSymbol *symbol, SMLoc loc = SMLoc()) override {
    labels.insert(symbol->getName().str()); MCStreamer::emitLabel(symbol, loc);
  }
  void emitInstruction(const MCInst &instruction, const MCSubtargetInfo &) override {
    ++result.instructions;
    const auto &description = opcodes.get(instruction.getOpcode());
    if (!description.isCall() && !description.isBranch()) return;
    Transfer transfer{description.isCall() ? "call" : description.isConditionalBranch() ?
        "conditional_branch" : "unconditional_branch", opcodes.getName(instruction.getOpcode()).str(), "", ""};
    bool symbolic = instruction.getNumOperands() && instruction.getOperand(0).isExpr();
    if (description.isCall()) symbolic &= instruction.getNumOperands() == 1;
    else for (unsigned i = 1; i < instruction.getNumOperands(); ++i)
      symbolic &= instruction.getOperand(i).isImm();
    if (symbolic) {
      const MCExpr *expression = instruction.getOperand(0).getExpr();
      raw_string_ostream text(transfer.expression); expression->print(text, nullptr);
      if (auto *symbol = dyn_cast<MCSymbolRefExpr>(expression)) {
        StringRef name = symbol->getSymbol().getName();
        transfer.temporary = symbol->getSymbol().isTemporary();
        if (!name.contains('$') && !name.contains('{') && !name.contains('}'))
          transfer.target = name.str();
      }
    }
    result.transfers.push_back(std::move(transfer));
  }
};
class Decoder {
  Triple triple{"x86_64-pc-linux-gnu"};
  const Target *target;
  MCTargetOptions options;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCAsmInfo> assembly;
  std::unique_ptr<MCInstrInfo> opcodes;
  std::unique_ptr<MCSubtargetInfo> subtarget;
public:
  Decoder() {
    static const bool initialized = [] {
      InitializeAllTargetInfos(); InitializeAllTargetMCs(); InitializeAllAsmParsers(); return true;
    }();
    (void)initialized;
    std::string error; target = TargetRegistry::lookupTarget(triple.str(), error);
    if (!target) report_fatal_error("missing x86 MC target");
    registers.reset(target->createMCRegInfo(triple.str()));
    assembly.reset(target->createMCAsmInfo(*registers, triple.str(), options));
    opcodes.reset(target->createMCInstrInfo());
    subtarget.reset(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
    if (!assembly || !opcodes || !subtarget) report_fatal_error("missing x86 MC facilities");
  }
  Decoded decode(StringRef text, unsigned dialect) {
    SourceMgr source;
    unsigned diagnostics = 0;
    source.setDiagHandler([](const SMDiagnostic &, void *count) {
      ++*static_cast<unsigned *>(count);
    }, &diagnostics);
    source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text), SMLoc());
    MCContext context(triple, assembly.get(), registers.get(), subtarget.get(), &source, &options);
    std::unique_ptr<MCObjectFileInfo> object(target->createMCObjectFileInfo(context, false));
    context.setObjectFileInfo(object.get());
    Streamer streamer(context, *opcodes);
    std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source, context, streamer, *assembly));
    std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget, *parser, *opcodes, options));
    if (!targetParser) report_fatal_error("missing x86 assembler parser");
    parser->setTargetParser(*targetParser); parser->setAssemblerDialect(dialect);
    streamer.result.failed = parser->Run(false);
    streamer.result.diagnostics = diagnostics;
    for (auto &transfer : streamer.result.transfers)
      transfer.local = streamer.labels.count(transfer.target) != 0;
    // Copy names and expression text while the MCContext is alive.
    return std::move(streamer.result);
  }
};
} // namespace assembly_dependencies
