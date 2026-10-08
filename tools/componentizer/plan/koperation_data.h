// SPDX-License-Identifier: GPL-2.0-only
#pragma once

// Shared by the instruction lifter and its data-emission pass. Runtime
// descriptor expansion and native emission remain in the L1 substrate.
#include "asm_lifter.h"
#include "koperation_binding.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/ADT/StringSwitch.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicsX86.h"
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCFixup.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SHA256.h"
#include "llvm/Support/FormatVariadic.h"
#include <vector>
#include <map>
#include <cstdlib>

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

inline std::vector<EncodedInstruction> encode(StringRef assembly) {
  static const bool initialized = [] {
    InitializeAllTargetInfos(); InitializeAllTargetMCs(); InitializeAllAsmParsers();
    InitializeAllDisassemblers();
    return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");
  std::string error;
  const Target *target = TargetRegistry::lookupTarget(triple.str(), error);
  if (!target) report_fatal_error(Twine("KOperation target: ") + error);
  MCTargetOptions options;
  auto registers = std::unique_ptr<MCRegisterInfo>(target->createMCRegInfo(triple.str()));
  auto info = std::unique_ptr<MCInstrInfo>(target->createMCInstrInfo());
  auto asmInfo = std::unique_ptr<MCAsmInfo>(target->createMCAsmInfo(*registers, triple.str(), options));
  auto subtarget = std::unique_ptr<MCSubtargetInfo>(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
  SourceMgr source;
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(assembly), SMLoc());
  MCContext context(triple, asmInfo.get(), registers.get(), subtarget.get(), &source, &options);
  auto objectInfo = std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context, false));
  context.setObjectFileInfo(objectInfo.get());
  EncodingStreamer streamer(context, *info, *target);
  auto parser = std::unique_ptr<MCAsmParser>(createMCAsmParser(source, context, streamer, *asmInfo));
  auto targetParser = std::unique_ptr<MCTargetAsmParser>(target->createMCAsmParser(*subtarget, *parser, *info, options));
  parser->setTargetParser(*targetParser);
  if (parser->Run(false) || streamer.unresolved)
    report_fatal_error(Twine("unbound KOperation assembly: ") + assembly);
  if (!streamer.literalBytes.empty()) {
    if (!streamer.instructions.empty())
      report_fatal_error("mixed literal bytes and instructions require source lifting");
    auto decoder = std::unique_ptr<MCDisassembler>(target->createMCDisassembler(*subtarget, context));
    MCInst instruction;
    uint64_t size = 0;
    if (!decoder || decoder->getInstruction(instruction, size, streamer.literalBytes, 0, nulls()) != MCDisassembler::Success ||
        size != streamer.literalBytes.size())
      report_fatal_error("literal bytes do not decode to one MC instruction");
    streamer.instructions.push_back({info->getName(instruction.getOpcode()).str(), std::move(streamer.literalBytes)});
  }
  if (streamer.instructions.empty())
    report_fatal_error(Twine("empty KOperation instruction: ") + assembly);
  return std::move(streamer.instructions);
}

inline SmallVector<uint8_t> nativeBytes(StringRef assembly) {
  SmallVector<uint8_t> result;
  for (const auto &instruction : encode(assembly))
    result.append(instruction.bytes.begin(), instruction.bytes.end());
  return result;
}

inline std::string hex(ArrayRef<uint8_t> bytes) {
  return toHex(bytes, true);
}
inline std::string cBytes(ArrayRef<uint8_t> bytes) {
  std::string result;
  raw_string_ostream out(result);
  for (unsigned i = 0; i < bytes.size(); ++i) {
    if (i) out << ", ";
    out << "0x" << hex(bytes.slice(i, 1));
  }
  return result;
}
inline std::array<uint8_t, 32> digest(StringRef semantic) {
  return SHA256::hash(arrayRefFromStringRef(semantic));
}
inline std::string banner() {
  return "/* SPDX-License-Identifier: GPL-2.0-only */\n"
         "/* Generated by the C++ p-x86-koperation-data pass. */\n";
}
inline void write(StringRef directory, StringRef name, StringRef text) {
  SmallString<256> path(directory); sys::path::append(path, name);
  std::error_code error;
  raw_fd_ostream out(path, error);
  if (error) report_fatal_error(Twine("KOperation output: ") + error.message());
  out << text;
  out.close();
  if (out.has_error()) report_fatal_error("KOperation output write failed");
}

// Keep source spelling intact while preserving TSV column/row boundaries.
inline void writeTsvRow(raw_ostream &out, ArrayRef<StringRef> fields) {
  for (unsigned i = 0; i < fields.size(); ++i) {
    if (i) out << '\t';
    StringRef field = fields[i];
    bool quote = field.find_first_of("\t\r\n\"") != StringRef::npos;
    if (quote) out << '"';
    for (char character : field) {
      if (quote && character == '"') out << '"';
      out << character;
    }
    if (quote) out << '"';
  }
  out << '\n';
}

struct OpcodeRecipe {
  StringRef id, opcode, instruction, native, semantic, kfunc, abi;
  StringRef guard = "true", requirement = "bind_recipe_abi";
  bool x86Only = false;
};

// Each entry supplies reviewed semantics and a fixed native ABI. Bytes come
// exclusively from MCInst encoding. Existence is not source readiness:
// e.g. MOV64cr below cannot accept an arbitrary new CR3 value.
inline ArrayRef<OpcodeRecipe> opcodeRecipes() {
  static const OpcodeRecipe rows[] = {
    {"PAUSE", "PAUSE", "pause", "pause\nxor %eax, %eax", "kop-pause-v1:no-architectural-state-change;spin-wait-hint", "compiler_barrier", "void()"},
    {"PUSHF64", "PUSHF64", "pushfq", "pushfq\npopq %rax", "kop-pushf64-v1:u64=RFLAGS;stack-push-by-lifter", "pushf64", "u64()", "true", "modeled_stack_push"},
    {"CLI", "CLI", "cli", "pushfq\npopq %rax\nmovq %rax, (%rdi)\ncli", "kop-cli-save-v1:void=save-RFLAGS-and-disable-IF;token=*flags", "cli_save", "void(unsigned long*)", "true", "matched_irq_save_restore_region", true},
    {"POPF64", "POPF64", "popfq", "movq (%rdi), %rax\npushq %rax\npopfq", "kop-popf64-restore-v1:void=restore-RFLAGS-from-verified-irq-token", "popf64_restore", "void(unsigned long*)", "true", "same_verified_irq_token", true},
    {"STI", "STI", "sti", "sti\nmovl $0, %eax", "kop-sti-restore-v1:void=enable-IF-from-verified-irq-token;requires-initial-IF=1", "sti_restore", "void(unsigned long*)", "true", "same_verified_irq_token_and_initial_IF_enabled", true},
    {"MOV64rc", "MOV64rc", "mov %cr3, %rax", "mov %cr3, %rax", "kop-read-cr3-v1:u64=CR3;source=cr3;destination=rax", "read_cr3", "u64()", "true", "bind_recipe_abi", true},
    {"READ_CR0", "MOV64rc", "mov %cr0, %rax", "mov %cr0, %rax", "kop-read-cr0-v1:u64=CR0;source=cr0;destination=rax", "read_cr0", "u64()", "true", "bind_recipe_abi", true},
    {"READ_CR2", "MOV64rc", "mov %cr2, %rax", "mov %cr2, %rax", "kop-read-cr2-v1:u64=CR2;source=cr2;destination=rax", "read_cr2", "u64()", "true", "bind_recipe_abi", true},
    {"READ_CR4", "MOV64rc", "mov %cr4, %rax", "mov %cr4, %rax", "kop-read-cr4-v1:u64=CR4;source=cr4;destination=rax", "read_cr4", "u64()", "true", "bind_recipe_abi", true},
    {"RELOAD_CR3", "MOV64cr", "mov %rax, %cr3", "mov %cr3, %rax\nmov %rax, %cr3\nxor %eax, %eax", "kop-reload-cr3-v1:write-current-CR3;return=0", "reload_cr3", "u64()", "true", "adjacent_CR3_read_value_only", true},
    {"RDTSC", "RDTSC", "rdtsc", "rdtsc\nshlq $32, %rdx\norq %rdx, %rax", "kop-rdtsc-v1:u64=rdtsc()", "rdtsc", "u64()"},
    {"RDTSCP", "RDTSCP", "rdtscp", "rdtscp\nmovl %ecx, (%rdi)\nshlq $32, %rdx\norq %rdx, %rax", "kop-rdtscp-v1:u64=rdtscp();*aux=TSC_AUX", "rdtscp", "u64(u32*)", "EBPFOS_KOP_HOST_RDTSCP"},
    {"RDSEED64", "RDSEED64r", "rdseed %rax", "rdseed %rax\nsetc (%rdi)", "kop-rdseed64-v1:u64=rdseed();*success=CF", "rdseed64", "u64(u8*)", "EBPFOS_KOP_HOST_RDSEED"},
    {"CPUID", "CPUID", "cpuid", "pushq %rbx\nmovl %edi, %eax\nmovl %esi, %ecx\nmovq %rdx, %r8\ncpuid\nshlq $32, %rbx\norq %rbx, %rax\nshlq $32, %rdx\norq %rdx, %rcx\nmovq %rcx, (%r8)\npopq %rbx", "kop-cpuid-v1:u64=(EBX:EAX);*out=(EDX:ECX);in=(leaf,subleaf)", "cpuid", "u64(u32,u32,u64*)"},
    {"CLFLUSH", "CLFLUSH", "clflush (%rdi)", "clflush (%rdi)\nxor %eax, %eax", "kop-clflush-v1:clflush(*ptr);return=0", "clflush", "u64(u8*)", "EBPFOS_KOP_HOST_CLFLUSH"},
    {"CLFLUSHOPT", "CLFLUSHOPT", "clflushopt (%rdi)", "clflushopt (%rdi)\nxor %eax, %eax", "kop-clflushopt-v1:clflushopt(*ptr);return=0", "clflushopt", "u64(u8*)", "boot_cpu_has(X86_FEATURE_CLFLUSHOPT)", "bind_recipe_abi", true},
    {"CLWB", "CLWB", "clwb (%rdi)", "clwb (%rdi)\nxor %eax, %eax", "kop-clwb-v1:clwb(*ptr);return=0", "clwb", "u64(u8*)", "boot_cpu_has(X86_FEATURE_CLWB)", "bind_recipe_abi", true},
    {"INVLPG", "INVLPG", "invlpg (%rdi)", "invlpg (%rdi)\nxor %eax, %eax", "kop-invlpg-address-v2:invlpg(addr);return=0", "invlpg", "u64(u64)", "true", "address_scalar_preserved", true},
    {"PREFETCHT0", "PREFETCHT0", "prefetcht0 (%rdi)", "prefetcht0 (%rdi)\nxor %eax, %eax", "kop-prefetcht0-v1:prefetcht0(*ptr);return=0", "prefetcht0", "u64(u8*)", "true", "bind_recipe_abi", true},
    {"PREFETCHW", "PREFETCHW", "prefetchw (%rdi)", "prefetchw (%rdi)\nxor %eax, %eax", "kop-prefetchw-v1:prefetchw(*ptr);return=0", "prefetchw", "u64(u8*)", "boot_cpu_has(X86_FEATURE_3DNOWPREFETCH)", "bind_recipe_abi", true},
    {"LFENCE", "LFENCE", "lfence", "lfence\nxor %eax, %eax", "kop-lfence-v1:source-load-and-execution-ordering;source-registers-and-RFLAGS-preserved;abi-return=0", "lfence", "u64()", "boot_cpu_has(X86_FEATURE_XMM2)", "bind_recipe_abi", true},
  };
  return rows;
}

// MC identities for the immutable reviewed ABI catalog. Keep only encoded
// values, never MCInst/MCExpr objects belonging to a destroyed MCContext.
// Data emission and source lookup consume the same identities.
inline ArrayRef<EncodedInstruction> opcodeEncodings() {
  static const std::vector<EncodedInstruction> instructions = [] {
    std::vector<EncodedInstruction> result;
    for (const auto &row : opcodeRecipes()) {
      auto encoded = encode(row.instruction);
      if (encoded.size() != 1 || encoded[0].opcode != row.opcode)
        report_fatal_error(Twine("KOperation opcode/ABI mismatch: ") + row.id);
      result.push_back(std::move(encoded[0]));
    }
    return result;
  }();
  return instructions;
}

// P calls this only after normalizing the source to the reviewed native ABI.
// The returned requirement still needs a source proof; a matching encoding
// alone cannot authorize CR3 writes, IRQ transitions, or stack operations.
inline const OpcodeRecipe *lookupBoundOpcode(const EncodedInstruction &instruction) {
  auto recipes = opcodeRecipes();
  auto encodings = opcodeEncodings();
  for (unsigned i = 0; i < recipes.size(); ++i) {
    const auto &row = recipes[i];
    if (row.opcode != instruction.opcode) continue;
    if (encodings[i].bytes == instruction.bytes) return &row;
  }
  return nullptr;
}

// A null result is an unreviewed opcode/operand encoding; an Error is an
// unresolved native instruction. Neither result grants a source binding.
inline Expected<const OpcodeRecipe *> bindMCInstruction(
    const MCInst &instruction, const MCInstrInfo &info, MCCodeEmitter &emitter,
    const MCSubtargetInfo &subtarget) {
  auto encoded = encodeInstruction(instruction, info, emitter, subtarget);
  if (!encoded) return encoded.takeError();
  return lookupBoundOpcode(*encoded);
}

inline bool physicalRegister(StringRef reg) {
  return StringSwitch<bool>(reg)
      .Cases("rax", "rbx", "rcx", "rdx", true)
      .Cases("rdi", "rsi", "rbp", "rsp", true)
      .Cases("r8", "r9", "r10", "r11", true)
      .Cases("r12", "r13", "r14", "r15", true).Default(false);
}

inline EncodedInstruction registerIntrinsic(Intrinsic::ID id, StringRef reg) {
  if (!physicalRegister(reg)) report_fatal_error("unsupported physical register intrinsic");
  std::string assembly;
  if (id == Intrinsic::read_register) assembly = "mov %" + reg.str() + ", %rax";
  else if (id == Intrinsic::write_register) assembly = "mov %rdi, %" + reg.str();
  else report_fatal_error("not a register intrinsic");
  return encode(assembly).front();
}

// LLVM intrinsic identities, rather than names or printed IR, select the
// machine instruction. These are instruction ABIs, not source-readiness
// claims: aggregate results, implicit registers, xstate size/ownership and
// feature guards still need their source binding before any call is lowered.
inline StringRef intrinsicAssembly(Intrinsic::ID id) {
  switch (id) {
  case Intrinsic::x86_rdtsc: return "rdtsc";
  case Intrinsic::x86_rdtscp: return "rdtscp";
  case Intrinsic::x86_sse2_pause: return "pause";
  case Intrinsic::x86_sse2_clflush: return "clflush (%rdi)";
  case Intrinsic::x86_clflushopt: return "clflushopt (%rdi)";
  case Intrinsic::x86_clwb: return "clwb (%rdi)";
  case Intrinsic::x86_rdseed_16: return "rdseed %ax";
  case Intrinsic::x86_rdseed_32: return "rdseed %eax";
  case Intrinsic::x86_rdseed_64: return "rdseed %rax";
  case Intrinsic::x86_rdrand_16: return "rdrand %ax";
  case Intrinsic::x86_rdrand_32: return "rdrand %eax";
  case Intrinsic::x86_rdrand_64: return "rdrand %rax";
  case Intrinsic::x86_fxsave: return "fxsave (%rdi)";
  case Intrinsic::x86_fxsave64: return "fxsave64 (%rdi)";
  case Intrinsic::x86_fxrstor: return "fxrstor (%rdi)";
  case Intrinsic::x86_fxrstor64: return "fxrstor64 (%rdi)";
  case Intrinsic::x86_xsave: return "xsave (%rdi)";
  case Intrinsic::x86_xsave64: return "xsave64 (%rdi)";
  case Intrinsic::x86_xrstor: return "xrstor (%rdi)";
  case Intrinsic::x86_xrstor64: return "xrstor64 (%rdi)";
  case Intrinsic::x86_xsaveopt: return "xsaveopt (%rdi)";
  case Intrinsic::x86_xsaveopt64: return "xsaveopt64 (%rdi)";
  case Intrinsic::x86_xsavec: return "xsavec (%rdi)";
  case Intrinsic::x86_xsavec64: return "xsavec64 (%rdi)";
  case Intrinsic::x86_xsaves: return "xsaves (%rdi)";
  case Intrinsic::x86_xsaves64: return "xsaves64 (%rdi)";
  case Intrinsic::x86_xrstors: return "xrstors (%rdi)";
  case Intrinsic::x86_xrstors64: return "xrstors64 (%rdi)";
  case Intrinsic::x86_xgetbv: return "xgetbv";
  case Intrinsic::x86_xsetbv: return "xsetbv";
  case Intrinsic::x86_rdpkru: return "rdpkru";
  case Intrinsic::x86_wrpkru: return "wrpkru";
  case Intrinsic::x86_sse3_monitor: return "monitor";
  case Intrinsic::x86_sse3_mwait: return "mwait";
  default: return {};
  }
}

inline StringRef intrinsicRegister(const CallBase &call) {
  if (call.arg_empty()) return {};
  auto *value = dyn_cast<MetadataAsValue>(call.getArgOperand(0));
  auto *node = value ? dyn_cast<MDNode>(value->getMetadata()) : nullptr;
  auto *label = node && node->getNumOperands() == 1 ?
      dyn_cast<MDString>(node->getOperand(0)) : nullptr;
  return label ? label->getString() : StringRef();
}

struct IntrinsicBinding {
  const OpcodeRecipe *recipe = nullptr;
  unsigned btfId = 0;
  uint64_t payload = 0;
  unsigned outputBits = 0;
  explicit operator bool() const { return recipe && btfId; }
};

// These source ABIs are completely specified by the LLVM intrinsic.
// Other matches in the inventory still need argument/ownership bindings.
inline IntrinsicBinding bindIntrinsic(const CallBase &call) {
  const Function *callee = call.getCalledFunction();
  if (!isa<CallInst>(call) || !callee || !callee->isIntrinsic()) return {};
  auto id = callee->getIntrinsicID();
  unsigned outputBits = 0;
  switch (id) {
  case Intrinsic::x86_rdtsc:
    if (!call.arg_empty() || !call.getType()->isIntegerTy(64)) return {};
    break;
  case Intrinsic::x86_rdtscp:
  case Intrinsic::x86_rdseed_64: {
    auto *type = dyn_cast<StructType>(call.getType());
    if (!call.arg_empty() || !type || type->getNumElements() != 2 ||
        !type->getElementType(0)->isIntegerTy(64) ||
        !type->getElementType(1)->isIntegerTy(32)) return {};
    outputBits = id == Intrinsic::x86_rdtscp ? 32 : 8;
    break;
  }
  case Intrinsic::x86_sse2_pause:
    if (!call.arg_empty() || !call.getType()->isVoidTy()) return {};
    break;
  case Intrinsic::x86_sse2_clflush:
  case Intrinsic::x86_clflushopt:
  case Intrinsic::x86_clwb:
    if (!call.getType()->isVoidTy() || call.arg_size() != 1 ||
        !call.getArgOperand(0)->getType()->isPointerTy() ||
        call.getArgOperand(0)->getType()->getPointerAddressSpace() != 0) return {};
    break;
  default: return {};
  }
  const auto *recipe = lookupBoundOpcode(encode(intrinsicAssembly(id)).front());
  if (!recipe) return {};
  unsigned btfId = descriptorId(*call.getModule(), recipe->kfunc);
  uint64_t payload = id == Intrinsic::x86_sse2_pause ?
      (uint64_t(btfId) << 8) | 2 : btfId;
  return {recipe, btfId, payload, outputBits};
}

inline void emitIntrinsicSites(Module &module, StringRef directory) {
  std::string text; raw_string_ostream out(text);
  out << "function\tintrinsic\tregister\tmc_opcode\tencoding_hex\trecipe_id\tsource_requirement\tlowering_status\n";
  std::map<std::pair<Intrinsic::ID, std::string>, EncodedInstruction> encodings;
  const bool x86 = Triple(module.getTargetTriple()).getArch() == Triple::x86_64;
  for (const Function &function : module)
    for (const Instruction &instruction : instructions(function)) {
      auto *call = dyn_cast<CallBase>(&instruction);
      const Function *callee = call ? call->getCalledFunction() : nullptr;
      if (!callee || !callee->isIntrinsic()) continue;
      auto id = callee->getIntrinsicID();
      bool reg = id == Intrinsic::read_register || id == Intrinsic::write_register;
      if (!reg && !callee->getName().starts_with("llvm.x86.")) continue;
      StringRef physical = reg ? intrinsicRegister(*call) : StringRef();
      // Named-register intrinsics are overloaded on integer width. The
      // reviewed register ABI uses whole 64-bit GPRs; narrower/wider values
      // need their own binding rather than borrowing this MC encoding.
      bool registerWidthBound = !reg ||
          (id == Intrinsic::read_register ? call->getType() :
                                           call->getArgOperand(1)->getType())->isIntegerTy(64);
      StringRef assembly = intrinsicAssembly(id);
      const EncodedInstruction *encoded = nullptr;
      if (x86 && ((!reg && !assembly.empty()) ||
                  (reg && registerWidthBound && physicalRegister(physical)))) {
        auto key = std::make_pair(id, physical.str());
        auto found = encodings.find(key);
        if (found == encodings.end())
          found = encodings.emplace(key, reg ? registerIntrinsic(id, physical) :
                                               encode(assembly).front()).first;
        encoded = &found->second;
      }
      const OpcodeRecipe *recipe = encoded ? lookupBoundOpcode(*encoded) : nullptr;
      StringRef requirement = !x86 ? "x86_64_source_required" : !registerWidthBound ?
          "register_width_requires_binding" : reg ?
          (physical == "rsp" ? "stack_ownership_and_continuation_proof" :
                               "physical_register_value_and_continuation_proof") : recipe ?
          "bind_intrinsic_arguments_results_and_feature_guard" :
          "semantic_proof_needed";
      writeTsvRow(out, {function.getName(), callee->getName(), physical,
          encoded ? StringRef(encoded->opcode) : StringRef(),
          encoded ? hex(encoded->bytes) : std::string(),
          recipe ? recipe->id : StringRef(), requirement, "not_lowered"});
    }
  write(directory, "intrinsic-opcodes.tsv", text);
}

inline void emitCandidates(StringRef directory, StringRef input) {
  auto buffer = MemoryBuffer::getFile(input);
  if (!buffer) report_fatal_error("cannot read KOperation candidate report input");
  auto parsed = json::parse((*buffer)->getBuffer());
  if (!parsed) report_fatal_error(Twine("KOperation candidates: ") + toString(parsed.takeError()));
  auto *rows = parsed->getAsArray();
  if (!rows) report_fatal_error("KOperation candidates must be an array");
  std::string text; raw_string_ostream out(text);
  out << "family\tsource_kind\tsource_name\tbound_register\tbound_assembly\tmc_opcode\tencoding_hex\tdescriptor_status\tsource_requirement\n";
  for (const auto &value : *rows) {
    auto *row = value.getAsObject();
    if (!row) report_fatal_error("KOperation candidate must be an object");
    auto family = row->getString("family");
    if (!family) report_fatal_error("KOperation candidate has no family");
    auto intrinsic = row->getString("intrinsic");
    auto reg = row->getString("register");
    auto assembly = row->getString("bound_assembly");
    std::string intrinsicAssembly;
    EncodedInstruction instruction;
    if (intrinsic) {
      if (!reg) report_fatal_error("register intrinsic needs its physical register");
      Intrinsic::ID id = *intrinsic == "llvm.read_register.i64" ? Intrinsic::read_register :
                         *intrinsic == "llvm.write_register.i64" ? Intrinsic::write_register : Intrinsic::not_intrinsic;
      instruction = registerIntrinsic(id, *reg);
      intrinsicAssembly = id == Intrinsic::read_register ? "mov %"+reg->str()+", %rax" : "mov %rdi, %"+reg->str();
      assembly = intrinsicAssembly;
    } else {
      if (!assembly) report_fatal_error("KOperation candidate has no bound assembly");
      auto encoded = encode(*assembly);
      if (encoded.size()!=1) report_fatal_error("candidate needs one MC instruction");
      instruction = std::move(encoded[0]);
    }
    auto source = row->getString("source_form");
    if (source) {
      auto original = encode(*source);
      if (original.size()!=1 || original[0].opcode!=instruction.opcode || original[0].bytes!=instruction.bytes)
        report_fatal_error("source bytes disagree with bound instruction");
    }
    if (auto expected = row->getString("source_encoding_hex"))
      if (!expected->equals_insensitive(hex(instruction.bytes))) report_fatal_error("declared source encoding disagrees with instruction");
    const auto *recipe = lookupBoundOpcode(instruction);
    StringRef requirement = recipe ? recipe->requirement : intrinsic ? "stack_ownership_and_continuation_proof" : "semantic_proof_needed";
    StringRef status = !recipe ? "semantic_proof_needed" : requirement == "bind_recipe_abi" ? "ready" : "source_proof_required";
    writeTsvRow(out, {*family, intrinsic ? "intrinsic" : "asm",
        intrinsic ? *intrinsic : source ? *source : *assembly,
        intrinsic ? *reg : StringRef(), *assembly, instruction.opcode,
        hex(instruction.bytes), status, requirement});
  }
  write(directory, "candidate-opcodes.tsv", text);
}

inline void emitOpcodes(StringRef directory) {
  std::string header = banner(), manifest;
  raw_string_ostream out(header), report(manifest);
  out << "/* Include after linux/bpf.h and crypto/sha2.h. */\nenum ebpfos_kop_opcode_index {\n";
  unsigned index = 0;
  for (const auto &row : opcodeRecipes())
    out << "\tEBPFOS_KOP_OPCODE_" << row.id << " = " << index++ << ",\n";
  out << "};\nenum ebpfos_kop_opcode_proof_kind {\n\tEBPFOS_KOP_PROOF_RETURN_ZERO = 1,\n\tEBPFOS_KOP_PROOF_TYPED_EFFECT = 2,\n};\n"
      << "struct ebpfos_kop_opcode_spec {\n\tconst char *opcode;\n\tu8 native_len;\n\tu8 native[48];\n\tu8 semantic_sha256[SHA256_DIGEST_SIZE];\n\tu8 proof_kind;\n\tu8 proof_len;\n\tstruct bpf_insn proof[8];\n};\n"
      << "static const struct ebpfos_kop_opcode_spec ebpfos_kop_opcode_specs[] = {\n";
  report << "recipe_id\tmc_opcode\tabi_asm\tinstruction_hex\tnative_hex\tproof\tsemantic_sha256\tkfunc_name\tkfunc_abi\tsource_requirement\thost_guard\n";
  for (unsigned i = 0; i < opcodeRecipes().size(); ++i) {
    const auto &row = opcodeRecipes()[i];
    const auto &instruction = opcodeEncodings()[i];
    auto native = nativeBytes(row.native);
    if (native.size() > 48) report_fatal_error("KOperation native exceeds descriptor");
    bool pause = row.id == "PAUSE";
    out << "\t{\n\t\t.opcode = \"" << row.opcode << "\",\n\t\t.native_len = " << native.size()
        << ",\n\t\t.native = { " << cBytes(native) << " },\n\t\t.semantic_sha256 = { " << cBytes(digest(row.semantic))
        << " },\n\t\t.proof_kind = EBPFOS_KOP_PROOF_" << (pause ? "RETURN_ZERO" : "TYPED_EFFECT")
        << ",\n\t\t.proof_len = 1,\n\t\t.proof = { "
        << (pause ? "BPF_MOV64_IMM(BPF_REG_0, 0)" : "BPF_RAW_INSN(BPF_JMP | BPF_CALL, 0, BPF_PSEUDO_KFUNC_CALL, 0, 0)")
        << " },\n\t},\n";
    report << row.id << '\t' << row.opcode << '\t' << row.instruction << '\t' << hex(instruction.bytes)
           << '\t' << hex(native) << '\t' << (pause ? "return_zero" : "typed_effect") << '\t' << hex(digest(row.semantic))
           << "\tbpf_ebpfos_kop_" << row.kfunc << '\t' << row.abi << '\t' << row.requirement << '\t' << row.guard << '\n';
  }
  out << "};\n#ifdef CONFIG_X86\n#define EBPFOS_KOP_HOST_RDTSCP boot_cpu_has(X86_FEATURE_RDTSCP)\n#define EBPFOS_KOP_HOST_RDSEED boot_cpu_has(X86_FEATURE_RDSEED)\n#define EBPFOS_KOP_HOST_CLFLUSH boot_cpu_has(X86_FEATURE_CLFLUSH)\n#else\n#define EBPFOS_KOP_HOST_RDTSCP false\n#define EBPFOS_KOP_HOST_RDSEED false\n#define EBPFOS_KOP_HOST_CLFLUSH false\n#endif\n";
  for (bool x86 : {false, true}) {
    out << "#define EBPFOS_KOP_TYPED_" << (x86 ? "X86" : "PORTABLE") << "_ROWS(X) \\\n";
    SmallVector<const OpcodeRecipe *> selected;
    for (const auto &row : opcodeRecipes())
      if (row.id != "PAUSE" && row.x86Only == x86) selected.push_back(&row);
    for (unsigned i = 0; i < selected.size(); ++i) {
      const auto &row = *selected[i];
      out << "\tX(" << row.kfunc << ", " << row.id << ", " << row.guard << ");";
      out << (i + 1 == selected.size() ? "\n" : " \\\n");
    }
  }
  write(directory, "koperation_opcode.generated.h", header);
  write(directory, "opcode-manifest.tsv", manifest);
}

struct AtomicRecipe { StringRef name, meaning, assembly; };
inline void emitPointerTagBtfBinding(raw_ostream &out);
inline void emitCoreBtfBindings(StringRef directory) {
  static const StringRef operations[] = {
      "xadd64", "atomic64", "atomic32", "bit64", "compiler_barrier",
      "tzcnt64", "load32", "current_task", "cmp_mask", "local_add32", "local_add64",
      "local_cmpxchg32", "local_cmpxchg64"};
  std::string text;
  raw_string_ostream out(text);
  out << "operation\tdescriptor\n";
  for (StringRef operation : operations)
    out << operation << "\tbpf_ebpfos_kop_" << operation << '\n';
  write(directory, "core-btf-bindings.tsv", text);
}
// Compiler-emitted descriptor/service bindings. The source binder still
// establishes the recipe's requirement; a BTF match alone grants no scope.
inline void emitBtfBindings(StringRef directory) {
  std::string text; raw_string_ostream out(text);
  out << "recipe_id\tmc_opcode\tencoding_hex\toperation\tdescriptor\tservice\tabi\n";
  for (unsigned i = 0; i < opcodeRecipes().size(); ++i) {
    const auto &row = opcodeRecipes()[i];
    // PAUSE uses the compiler-barrier descriptor's hint payload, rather
    // than a separately registered typed-effect descriptor.
    if (row.id == "PAUSE") continue;
    const auto &instruction = opcodeEncodings()[i];
    std::string service = "bpf_ebpfos_x86_" + row.kfunc.str();
    if (row.id == "CLI") service = "bpf_local_irq_save";
    if (row.id == "POPF64" || row.id == "STI") service = "bpf_local_irq_restore";
    out << row.id << '\t' << instruction.opcode << '\t'
        << hex(instruction.bytes) << '\t' << row.kfunc << '\t'
        << "bpf_ebpfos_kop_" << row.kfunc << '\t' << service << '\t'
        << row.abi << '\n';
  }
  emitPointerTagBtfBinding(out);
  write(directory, "btf-bindings.tsv", text);
  emitCoreBtfBindings(directory);
}

inline void emitAtomic(StringRef directory, unsigned bits) {
  std::string family = "atomic" + std::to_string(bits), size = std::to_string(bits);
  std::string src = bits == 64 ? "%rsi" : "%esi", dst = bits == 64 ? "%rax" : "%eax";
  std::string suffix = bits == 64 ? "q" : "l", word = "u" + size;
  std::string cmpSource = bits == 64 ? "%rdx" : "%edx";
  std::vector<std::array<std::string, 3>> owned;
  auto add = [&](StringRef name, std::string meaning, std::string assembly) {
    owned.push_back({name.str(), std::move(meaning), std::move(assembly)});
  };
  add("xchg", "old=atomic_exchange_"+word+"(ptr,value)", "mov"+suffix+" "+src+", "+dst+"\nxchg"+suffix+" "+dst+", (%rdi)");
  add("cmpxchg", "old=atomic_cmpxchg_"+word+"(ptr,expected,value)", "mov"+suffix+" "+cmpSource+", "+dst+"\nlock cmpxchg"+suffix+" "+src+", (%rdi)");
  add("add", "old=atomic_fetch_add_"+word+"(ptr,value)", "mov"+suffix+" "+src+", "+dst+"\nlock xadd"+suffix+" "+dst+", (%rdi)");
  for (auto item : {std::make_pair("inc", "1"), std::make_pair("dec", "-1")})
    add(item.first, "old=atomic_fetch_add_"+word+"(ptr,"+item.second+")", "mov"+suffix+" $"+item.second+", "+dst+"\nlock xadd"+suffix+" "+dst+", (%rdi)");
  for (StringRef operation : {StringRef("and"), StringRef("or")})
    add(operation, "atomic_"+operation.str()+"_"+word+"(ptr,value);return=0", "lock "+operation.str()+suffix+" "+src+", (%rdi)\nxor %eax, %eax");
  std::string text = banner(); raw_string_ostream out(text);
  out << "enum ebpfos_kop_" << family << "_op {\n";
  for (unsigned i=0;i<owned.size();++i) out << "\tEBPFOS_KOP_" << StringRef(family).upper() << '_' << StringRef(owned[i][0]).upper() << " = " << i+1 << ",\n";
  out << "};\nstruct ebpfos_kop_" << family << "_spec {\n\tu8 op;\n\tu8 native_len;\n\tu8 native[12];\n\tu8 semantic_sha256[SHA256_DIGEST_SIZE];\n};\nstatic const struct ebpfos_kop_" << family << "_spec ebpfos_kop_" << family << "_specs[] = {\n";
  for (unsigned i=0;i<owned.size();++i) {
    const auto &row=owned[i];
    std::string semantic="kop-"+family+"-v1:"+row[0]+":seqcst:"+row[1];
    auto native=nativeBytes(row[2]);
    if (native.size()>12) report_fatal_error("atomic native exceeds descriptor");
    out << "\t/* " << semantic << " */\n\t{\n\t\t.op = " << i+1 << ", .native_len = " << native.size()
        << ",\n\t\t.native = { " << cBytes(native) << " },\n\t\t.semantic_sha256 = { " << cBytes(digest(semantic)) << " },\n\t},\n";
  }
  out << "};\n"; write(directory, "koperation_"+family+".generated.h", text);
}

inline void emitBits(StringRef directory) {
  static const AtomicRecipe rows[] = {
    {"test", "old=bit_load_u64(base,index)", "btq %rsi, (%rdi)\nsetc %al\nmovzbl %al, %eax\nxor %edx, %edx\nxor %ecx, %ecx"},
    {"set", "old=atomic_bit_set_u64(base,index)", "lock btsq %rsi, (%rdi)\nsetc %al\nmovzbl %al, %eax\nxor %edx, %edx\nxor %ecx, %ecx"},
    {"reset", "old=atomic_bit_reset_u64(base,index)", "lock btrq %rsi, (%rdi)\nsetc %al\nmovzbl %al, %eax\nxor %edx, %edx\nxor %ecx, %ecx"},
    {"reset_nolock", "non_atomic_bit_reset_u64(base,index)", "btrq %rsi, (%rdi)\nxor %eax, %eax\nxor %edx, %edx\nxor %ecx, %ecx"},
    {"set_nolock", "non_atomic_bit_set_u64(base,index)", "btsq %rsi, (%rdi)\nxor %eax, %eax\nxor %edx, %edx\nxor %ecx, %ecx"},
  };
  std::string text=banner(); raw_string_ostream out(text);
  out << "enum ebpfos_kop_bit64_op {\n";
  for (unsigned i=0;i<std::size(rows);++i) out << "\tEBPFOS_KOP_BIT64_" << rows[i].name.upper() << " = " << i+1 << ",\n";
  out << "};\nstruct ebpfos_kop_bit64_spec {\n\tu8 op;\n\tu8 native_len;\n\tu8 native[15];\n\tu8 semantic_sha256[SHA256_DIGEST_SIZE];\n};\nstatic const struct ebpfos_kop_bit64_spec ebpfos_kop_bit64_specs[] = {\n";
  for (unsigned i=0;i<std::size(rows);++i) {
    std::string semantic="kop-bit64-v1:"+rows[i].name.str()+":"+rows[i].meaning.str();
    auto native=nativeBytes(rows[i].assembly);
    if (native.size()>15) report_fatal_error("bit native exceeds descriptor");
    out << "\t/* " << semantic << " */\n\t{\n\t\t.op = " << i+1 << ", .native_len = " << native.size()
        << ",\n\t\t.native = { " << cBytes(native) << " },\n\t\t.semantic_sha256 = { " << cBytes(digest(semantic)) << " },\n\t},\n";
  }
  out << "};\n"; write(directory, "koperation_bit64.generated.h", text);
}

inline std::string macro(StringRef name, StringRef semantic, ArrayRef<uint8_t> bytes, bool prefix=false) {
  return "/* "+semantic.str()+" */\n#define EBPFOS_KOP_"+name.str()+"_SEMANTIC_SHA256 { "+cBytes(digest(semantic))+" }\n#define EBPFOS_KOP_"+name.str()+ (prefix ? "_NATIVE_PREFIX" : "_NATIVE_BYTES")+" { "+cBytes(bytes)+" }\n";
}
inline void emitSimple(StringRef directory) {
  for (unsigned bits : {32u, 64u}) {
    std::string width = std::to_string(bits), family = "local_add" + width;
    std::string suffix = bits == 32 ? "l" : "q";
    std::string input = bits == 32 ? "%esi" : "%rsi", result = bits == 32 ? "%eax" : "%rax";
    write(directory, "koperation_" + family + ".generated.h", banner() +
        macro(StringRef(family).upper(), "kop-" + family + "-v1:local-interruption-atomic;remote-nonatomic:old=*ptr;*ptr=old+delta",
              nativeBytes("mov" + suffix + " " + input + ", " + result + "\nxadd" + suffix + " " + result + ", (%rdi)")));
    family = "local_cmpxchg" + width;
    std::string expected = bits == 32 ? "%edx" : "%rdx";
    write(directory, "koperation_" + family + ".generated.h", banner() +
        macro(StringRef(family).upper(), "kop-" + family + "-v1:local-interruption-atomic;remote-nonatomic:old=*ptr;*ptr=old==expected?desired:old",
              nativeBytes("mov" + suffix + " " + expected + ", " + result + "\ncmpxchg" + suffix + " " + input + ", (%rdi)")));
  }
  write(directory,"koperation_xadd64.generated.h",banner()+macro("XADD64","kop-xadd64-v1:seqcst:old=atomic_fetch_add_u64(ptr,delta)",nativeBytes("movq %rsi, %rax\nlock xaddq %rax, (%rdi)"))+
        "#define EBPFOS_KOP_XADD64_PROOF0 BPF_MOV64_REG(BPF_REG_0, BPF_REG_2)\n#define EBPFOS_KOP_XADD64_PROOF1 BPF_ATOMIC_OP(BPF_DW, BPF_ADD | BPF_FETCH, BPF_REG_1, BPF_REG_0, 0)\n");
  write(directory,"koperation_compiler_barrier.generated.h",banner()+
        macro("COMPILER_BARRIER","kop-compiler-barrier-v1:compile-order-only",nativeBytes("xor %eax, %eax"))+
        macro("PAUSE","kop-pause-v1:no-architectural-state-change;spin-wait-hint",nativeBytes("pause\nxor %eax, %eax")));
  write(directory,"koperation_tzcnt64.generated.h",banner()+macro("TZCNT64","kop-tzcnt64-v1:zero=64;otherwise=trailing-zero-count-u64",nativeBytes("tzcntq %rdi, %rax")));
  write(directory,"koperation_load32.generated.h",banner()+macro("LOAD32","kop-load32-v1:value=load-u32(ptr)",nativeBytes("movl (%rdi), %eax")));
  // L1 substitutes the linked per-CPU relocation. Keep the MC-encoded prefix
  // preceding the disp32; no compiler-specific hard-coded instruction bytes.
  auto current=nativeBytes("movq %gs:0, %rax");
  if (current.size()!=9) report_fatal_error("current-task relocation form changed");
  current.resize(current.size()-4);
  write(directory,"koperation_current_task.generated.h",banner()+macro("CURRENT_TASK","kop-current-task-v1:trusted-task-ptr=get-current-task-btf()",current,true));
  std::string compare=banner();
  for (unsigned bits : {32U,64U})
    compare+=macro("CMP_MASK"+std::to_string(bits),"kop-cmp-mask"+std::to_string(bits)+"-v1:result=-1-if-unsigned-right-less-than-left-else-0",
                   nativeBytes(bits==32 ? "cmpl %edi, %esi\nsbbq %rax, %rax" : "cmpq %rdi, %rsi\nsbbq %rax, %rax"));
  write(directory,"koperation_cmp_mask.generated.h",compare);
}

struct PointerTagRecipe {
  unsigned mask;
  std::vector<EncodedInstruction> instructions;
  SmallVector<uint8_t> native;
  std::string semantic;
  std::vector<std::string> proof;
  StringRef requirement = "separate_typed_pointer_and_scalar_flags";
};

// The AND acts on the scalar half in RCX. The native ABI keeps the input
// pointer unchanged; a source AND on a raw pointer grants no typed binding.
inline ArrayRef<PointerTagRecipe> pointerTagRecipes() {
  static const std::vector<PointerTagRecipe> rows = [] {
    std::vector<PointerTagRecipe> result;
    for (unsigned mask : {1U, 3U, 7U}) {
      PointerTagRecipe row;
      row.mask = mask;
      std::string assembly = "movq %rdi, %rax\nmovq %rsi, %rcx\nandq $" +
          std::to_string(mask) + ", %rcx\nmovq %rcx, (%rdx)";
      row.instructions = encode(assembly);
      if (row.instructions.size() != 4 || row.instructions[2].opcode != "AND64ri8")
        report_fatal_error("pointer/tag opcode changed");
      for (const auto &instruction : row.instructions)
        row.native.append(instruction.bytes.begin(), instruction.bytes.end());
      if (row.native.size() > 15)
        report_fatal_error("pointer/tag native exceeds descriptor");
      row.semantic = "ptr-tag-parts-v1:pointer-out=pointer-in;flags-out=flags-in&" +
          std::to_string(mask);
      row.proof = {"BPF_MOV64_REG(BPF_REG_0, BPF_REG_1)",
                   "BPF_MOV64_REG(BPF_REG_4, BPF_REG_2)",
                   "BPF_ALU64_IMM(BPF_AND, BPF_REG_4, " + std::to_string(mask) + ")",
                   "BPF_STX_MEM(BPF_DW, BPF_REG_3, BPF_REG_4, 0)"};
      result.push_back(std::move(row));
    }
    return result;
  }();
  return rows;
}

inline const PointerTagRecipe *lookupPointerTagOpcode(
    const EncodedInstruction &instruction) {
  if (instruction.opcode != "AND64ri8") return nullptr;
  for (const auto &row : pointerTagRecipes()) {
    const auto &bound = row.instructions[2];
    if (instruction.bytes == bound.bytes) return &row;
  }
  return nullptr;
}

inline void emitPointerTagBtfBinding(raw_ostream &out) {
  // One descriptor accepts the three mask payloads. It expands directly to
  // vanilla BPF, so there is no separate simulation-service kfunc.
  out << "PTR_TAG_PARTS\tAND64ri8\t";
  bool first = true;
  for (const auto &row : pointerTagRecipes()) {
    if (!first) out << ',';
    first = false;
    out << hex(row.instructions[2].bytes);
  }
  out << "\tptr_tag_parts\tbpf_ebpfos_kop_ptr_tag_parts\t-\tvoid*(void*,u64,u64*)\n";
}

// Call while the MCContext is alive, after binding the scalar half to RCX
// and establishing the separate typed pointer/flags representation.
inline Expected<const PointerTagRecipe *> bindPointerTagMCInstruction(
    const MCInst &instruction, const MCInstrInfo &info, MCCodeEmitter &emitter,
    const MCSubtargetInfo &subtarget) {
  auto encoded = encodeInstruction(instruction, info, emitter, subtarget);
  if (!encoded) return encoded.takeError();
  return lookupPointerTagOpcode(*encoded);
}

inline void emitPointerTags(StringRef directory) {
  std::string text=banner(); raw_string_ostream out(text);
  out << "struct ebpfos_ptr_tag_spec {\n\tu8 mask, native_len;\n\tu8 native[15], digest[SHA256_DIGEST_SIZE];\n\tstruct bpf_insn proof[4];\n};\nstatic const struct ebpfos_ptr_tag_spec ebpfos_ptr_tag_specs[] = {\n";
  json::Array manifest;
  for (const auto &row : pointerTagRecipes()) {
    const auto &native = row.native;
    const auto &semantic = row.semantic;
    const auto &proof = row.proof;
    unsigned mask = row.mask;
    json::Array encoded;
    for (const auto &instruction : row.instructions)
      encoded.push_back(json::Object{{"opcode",instruction.opcode},{"encoding",hex(instruction.bytes)}});
    out << "\t{\n\t\t.mask = " << mask << ",\n\t\t.native_len = " << native.size() << ",\n\t\t.native = { " << cBytes(native) << " },\n\t\t.digest = { " << cBytes(digest(semantic)) << " },\n\t\t.proof = { ";
    json::Array proofJson;
    for (unsigned i=0;i<proof.size();++i) { if (i) out << ", "; out << proof[i]; proofJson.push_back(proof[i]); }
    out << " },\n\t},\n";
    manifest.push_back(json::Object{{"mask",mask},{"opcode","AND64ri8"},{"native",hex(native)},{"instructions",std::move(encoded)},{"semantic",semantic},{"semantic_sha256",hex(digest(semantic))},{"signature","ptr(ptr pointer,u64 flags,u64 *flags_out)"},{"source_requirement",row.requirement},{"proof",std::move(proofJson)}});
  }
  out << "};\n";
  write(directory,"pointer_tag.generated.h",text);
  write(directory,"pointer-tag-manifest.json",formatv("{0:2}\n",json::Value(std::move(manifest))).str());
}

inline void emitAll(StringRef directory) {
  if (std::error_code error=sys::fs::create_directories(directory))
    report_fatal_error(Twine("KOperation directory: ")+error.message());
  emitOpcodes(directory); emitAtomic(directory,64); emitAtomic(directory,32);
  emitBits(directory); emitSimple(directory); emitPointerTags(directory);
  emitBtfBindings(directory);
}
} // namespace koperation_data
