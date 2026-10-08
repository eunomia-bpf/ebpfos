// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCFixup.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/Error.h"
#include <memory>
#include <optional>
#include <string>
#include <vector>

namespace koperation_data {
using namespace llvm;

struct EncodedInstruction {
  std::string opcode;
  SmallVector<uint8_t> bytes;
};

// Called while MCContext and expression operands are alive. P can pass the
// already-parsed instruction directly, after normalizing its operand ABI.
inline Expected<EncodedInstruction> encodeInstruction(
    const MCInst &instruction, const MCInstrInfo &info, MCCodeEmitter &emitter,
    const MCSubtargetInfo &subtarget) {
  SmallVector<char> bytes;
  SmallVector<MCFixup> fixups;
  emitter.encodeInstruction(instruction, bytes, fixups, subtarget);
  if (!fixups.empty())
    return createStringError(inconvertibleErrorCode(),
                             "KOperation instruction has unresolved fixups");
  EncodedInstruction result{info.getName(instruction.getOpcode()).str(), {}};
  for (unsigned char byte : bytes) result.bytes.push_back(byte);
  return result;
}

// Encode while the parser's MCContext (and any MCExpr operands) is alive.
// Relocations are not native instructions bound to a concrete ABI.
struct EncodingStreamer final : MCStreamer {
  const MCInstrInfo &info;
  std::unique_ptr<MCCodeEmitter> emitter;
  std::vector<EncodedInstruction> instructions;
  bool unresolved = false;
  SmallVector<uint8_t> literalBytes;
  EncodingStreamer(MCContext &context, const MCInstrInfo &info,
                   const Target &target)
      : MCStreamer(context), info(info),
        emitter(target.createMCCodeEmitter(info, context)) {}
  bool emitSymbolAttribute(MCSymbol *, MCSymbolAttr) override { return true; }
  void emitCommonSymbol(MCSymbol *, uint64_t, Align) override { unresolved = true; }
  void emitZerofill(MCSection *, MCSymbol *, uint64_t, Align, SMLoc) override {
    unresolved = true;
  }
  void changeSection(MCSection *section, const MCExpr *subsection) override {
    // The bound native sequence is one text stream. Instructions/data in
    // another section or subsection need section-convention lifting first.
    if (section != getContext().getObjectFileInfo()->getTextSection() || subsection)
      unresolved = true;
  }
  void emitBytes(StringRef bytes) override {
    for (unsigned char byte : bytes) literalBytes.push_back(byte);
  }
  // The base streamer silently ignores layout/fill directives and symbolic
  // values. They contribute bytes to the source stream, so dropping them can
  // falsely bind a larger sequence to a single opcode. Binding requires a
  // concrete instruction stream; layout-dependent data needs source lifting.
  void emitValueImpl(const MCExpr *, unsigned, SMLoc) override {
    unresolved = true;
  }
  void emitFill(const MCExpr &, uint64_t, SMLoc) override {
    unresolved = true;
  }
  void emitFill(const MCExpr &, int64_t, int64_t, SMLoc) override {
    unresolved = true;
  }
  void emitNops(int64_t, int64_t, SMLoc, const MCSubtargetInfo &) override {
    unresolved = true;
  }
  void emitValueToAlignment(Align, int64_t, unsigned, unsigned) override {
    unresolved = true;
  }
  void emitCodeAlignment(Align, const MCSubtargetInfo *, unsigned) override {
    unresolved = true;
  }
  void emitValueToOffset(const MCExpr *, unsigned char, SMLoc) override {
    unresolved = true;
  }
  void emitULEB128Value(const MCExpr *) override { unresolved = true; }
  void emitSLEB128Value(const MCExpr *) override { unresolved = true; }
  std::optional<std::pair<bool, std::string>> emitRelocDirective(
      const MCExpr &, StringRef, const MCExpr *, SMLoc,
      const MCSubtargetInfo &) override {
    // Unlike an instruction operand fixup, .reloc reaches only this
    // callback. Its default implementation discards the relocation.
    unresolved = true;
    return std::nullopt;
  }
  void emitInstruction(const MCInst &instruction,
                       const MCSubtargetInfo &subtarget) override {
    auto encoded = encodeInstruction(instruction, info, *emitter, subtarget);
    if (!encoded) {
      consumeError(encoded.takeError());
      unresolved = true;
      return;
    }
    instructions.push_back(std::move(*encoded));
  }
};

} // namespace koperation_data
