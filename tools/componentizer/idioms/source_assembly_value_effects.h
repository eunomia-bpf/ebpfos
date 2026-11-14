// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_barrier.h"
#include "../plan/asm_inline_constraints.h"
#include "llvm/ADT/DenseSet.h"
#include "../plan/mc_instruction_stream.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCAsmBackend.h"
#include "llvm/MC/MCFixupKindInfo.h"

namespace ebpfos {
namespace source_assembly_detail {
// A locked identity update of the native stack's red zone assigns no new
// source value. An unlocked read/modify/write can overwrite a concurrent
// change. Arbitrary addresses remain unknown: MMIO write effects can differ
// from their representation bits. No ordering, fault or lifetime fact follows.
inline bool stackIdentity(const llvm::MCInst &instruction,
    const llvm::MCInstrInfo &opcodes,const llvm::MCRegisterInfo &registers) {
  using namespace llvm;
  StringRef opcode=opcodes.getName(instruction.getOpcode());
  bool mask=opcode.consume_front("AND");
  if(!mask && !opcode.consume_front("ADD") && !opcode.consume_front("SUB") &&
      !opcode.consume_front("OR") && !opcode.consume_front("XOR"))return false;
  unsigned bits=0;
  if(opcode.consumeInteger(10,bits) ||
      !((bits==8 && opcode=="mi") ||
        ((bits==16 || bits==32) && (opcode=="mi" || opcode=="mi8")) ||
        (bits==64 && (opcode=="mi32" || opcode=="mi8"))) ||
      instruction.getNumOperands()!=6)return false;
  for(unsigned i:{0u,2u,4u})if(!instruction.getOperand(i).isReg())return false;
  for(unsigned i:{1u,3u,5u})if(!instruction.getOperand(i).isImm())return false;
  if(StringRef(registers.getName(instruction.getOperand(0).getReg()))!="RSP" ||
      instruction.getOperand(1).getImm()!=1 || instruction.getOperand(2).getReg() ||
      instruction.getOperand(4).getReg())return false;
  int64_t displacement=instruction.getOperand(3).getImm();
  if(displacement < -128 || displacement > -int64_t(bits/8))return false;
  APInt value(bits,instruction.getOperand(5).getImm());
  return mask ? value.isAllOnes() : value.isZero();
}
// Effect analysis only: unresolved data operands never become executable
// bytes or KOperation bindings. Inherit the strict stream's directive/section
// refusals, while keeping placeholder bytes separate from emitted code.
struct ValueStreamer final : koperation_data::EncodingStreamer {
  llvm::MCAsmBackend &backend;
  llvm::MCDisassembler &decoder;
  llvm::SmallVector<uint8_t> effectBytes;
  llvm::SmallDenseSet<uint64_t,8> stackIdentityEnds;
  const llvm::MCRegisterInfo &registers;
  ValueStreamer(llvm::MCContext &context,const llvm::MCInstrInfo &info,
      const llvm::Target &target,llvm::MCAsmBackend &backend,
      llvm::MCDisassembler &decoder,const llvm::MCRegisterInfo &registers):
      EncodingStreamer(context,info,target),backend(backend),decoder(decoder),registers(registers) {}
  void emitInstruction(const llvm::MCInst &instruction,
      const llvm::MCSubtargetInfo &subtarget) override {
    using namespace llvm;
    SmallVector<char> encoded;SmallVector<MCFixup> fixups;
    emitter->encodeInstruction(instruction,encoded,fixups,subtarget);
    if(!fixups.empty()) {
      // X86 displacement/immediate data fields occupy a trailing, whole
      // 32/64-bit operand. No opcode/prefix bit may be relocated. The original
      // MC opcode and the complete decoded placeholder must agree exactly.
      if(fixups.size()!=1){unresolved=true;return;}
      const auto &fixup=fixups.front();const auto &kind=backend.getFixupKindInfo(fixup.getKind());
      if(kind.TargetOffset || (kind.TargetSize!=32 && kind.TargetSize!=64) ||
          (kind.Flags&~MCFixupKindInfo::FKF_IsPCRel) ||
          uint64_t(fixup.getOffset())+kind.TargetSize/8!=encoded.size()) {
        unresolved=true;return;
      }
      SmallVector<uint8_t> bytes;
      for(unsigned char byte:encoded)bytes.push_back(byte);
      MCInst decoded;uint64_t size=0;
      if(decoder.getInstruction(decoded,size,bytes,0,nulls())!=MCDisassembler::Success ||
          size!=bytes.size() || decoded.getOpcode()!=instruction.getOpcode()) {
        unresolved=true;return;
      }
    }
    // A placeholder relocation must not turn an unknown immediate into zero.
    // Record only fully concrete stack identities; decoded instruction ends
    // match both joined LOCK flags and separately emitted LOCK prefixes.
    if(fixups.empty() && stackIdentity(instruction,info,registers))
      stackIdentityEnds.insert(effectBytes.size()+encoded.size());
    for(unsigned char byte:encoded)effectBytes.push_back(byte);
  }
};
} // namespace source_assembly_detail
// Prove absence of synchronous source-memory assignments, not absence of
// ordering, faults, publication, CPU-state or lifetime obligations. Preserve
// the original assembly, constraints and attributes. Unknown effects refuse.
inline bool sourceAssemblyPreservesValues(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly || !isa<CallInst>(call) || call.hasOperandBundles() ||
      assembly->canThrow() || assembly->isAlignStack() ||
      assembly->getDialect()!=InlineAsm::AD_ATT)return false;
  // Empty source barriers emit no instruction on any target. Operand escapes
  // still need the consumer's ordinary use graph; clobbers retain ordering.
  if(ebpfos::emptyAssemblyTemplate(assembly->getAsmString()))return true;
  if(Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64)return false;
  for(const auto &constraint:assembly->ParseConstraints()) {
    if(constraint.isMultipleAlternative || constraint.Type==InlineAsm::isLabel)return false;
    if(constraint.Type==InlineAsm::isClobber)continue;
    for(StringRef code:constraint.Codes) {
      unsigned tied;
      if(constraint.isIndirect) {
        if(code!="m" && code!="o" && code!="V")return false;
      } else if(code.getAsInteger(10,tied) && code!="r" && code!="q" && code!="R" && code!="l" &&
          code!="i" && code!="n" && code!="e" && code!="I" && code!="J" && code!="K" && code!="N" &&
          !(code.starts_with("{") && code.ends_with("}")))return false;
    }
  }
  asm_lifter::InlineBindings bindings;std::string expanded;
  if(!bindings.bind(call,*assembly) ||
      !asm_lifter::expand(assembly->getAsmString(),bindings.operands,expanded,true))return false;
  static const bool initialized=[] {
    LLVMInitializeX86TargetInfo();LLVMInitializeX86TargetMC();LLVMInitializeX86AsmParser();
    LLVMInitializeX86Disassembler();return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)return false;
  auto registers=std::unique_ptr<MCRegisterInfo>(target->createMCRegInfo(triple.str()));
  auto instructions=std::unique_ptr<MCInstrInfo>(target->createMCInstrInfo());
  auto info=std::unique_ptr<MCAsmInfo>(target->createMCAsmInfo(*registers,triple.str(),options));
  auto subtarget=std::unique_ptr<MCSubtargetInfo>(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  SourceMgr sources;sources.setDiagHandler([](const SMDiagnostic &,void *) {});
  sources.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy((Twine(".text\n")+expanded+"\n").str()),SMLoc());
  MCContext context(triple,info.get(),registers.get(),subtarget.get(),&sources,&options);
  auto objectInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  auto backend=std::unique_ptr<MCAsmBackend>(target->createMCAsmBackend(*subtarget,*registers,options));
  auto decoder=std::unique_ptr<MCDisassembler>(target->createMCDisassembler(*subtarget,context));
  if(!backend || !decoder)return false;
  source_assembly_detail::ValueStreamer stream(context,*instructions,*target,*backend,*decoder,*registers);
  auto parser=std::unique_ptr<MCAsmParser>(createMCAsmParser(sources,context,stream,*info));
  auto targetParser=std::unique_ptr<MCTargetAsmParser>(target->createMCAsmParser(*subtarget,*parser,*instructions,options));
  parser->setTargetParser(*targetParser);
  // Symbolic data operands change no opcode or instruction boundary. All
  // literal bytes, layout directives, alternate sections, explicit relocations
  // and exception continuations still prevent a complete effect proof.
  if(parser->Run(false) || stream.unresolved || !stream.literalBytes.empty())return false;
  const auto &bytes=stream.effectBytes;
  bool pendingLock=false;
  for(uint64_t offset=0;offset<bytes.size();) {
    MCInst instruction;uint64_t size=0;
    if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).drop_front(offset),offset,nulls())
        !=MCDisassembler::Success || !size || size>bytes.size()-offset)return false;
    const auto &description=instructions->get(instruction.getOpcode());
    StringRef opcode=instructions->getName(instruction.getOpcode());
    constexpr unsigned lockPrefix=0x10;
    if(opcode=="LOCK_PREFIX") {
      if(pendingLock || instruction.getFlags() || instruction.getNumOperands())return false;
      pendingLock=true;offset+=size;continue;
    }
    // LLVM 18 retains operand-size override as flag 0x1; the decoded
    // opcode supplies its actual width. Other semantic prefixes stay unknown.
    constexpr unsigned operandSize=0x1;
    bool identity=(pendingLock || (instruction.getFlags()&lockPrefix)) &&
        !(instruction.getFlags()&~(lockPrefix|operandSize)) &&
        stream.stackIdentityEnds.contains(offset+size) &&
        source_assembly_detail::stackIdentity(instruction,*instructions,*registers);
    if(pendingLock && !identity)return false;
    pendingLock=false;
    // MC's unmodeled flag is significant here: callback-storage summaries of
    // CPU/port/descriptor operations cannot prove arbitrary field invariants.
    // Calls, branches, implicit stack writes and unknown instructions stay open.
    if((description.mayStore() && !identity) || description.hasUnmodeledSideEffects() ||
        description.isCall() || description.isBranch() || description.isReturn() ||
        description.isTrap())return false;
    // A register-only RSP assignment changes the compiler's frame/address
    // model. It needs a separate context proof even without an immediate store.
    auto changesStack=[&](unsigned number) {
      if(!number)return false;
      for(MCRegAliasIterator alias(number,registers.get(),true);alias.isValid();++alias)
        if(registers->getDwarfRegNum(*alias,true)==7)return true;
      return false;
    };
    for(unsigned index=0;index<description.getNumDefs() && index<instruction.getNumOperands();++index)
      if(instruction.getOperand(index).isReg() && changesStack(instruction.getOperand(index).getReg()))return false;
    for(auto number:description.implicit_defs())if(changesStack(number))return false;
    offset+=size;
  }
  return !pendingLock;
}
} // namespace ebpfos
