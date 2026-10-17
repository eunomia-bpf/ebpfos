// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_inline_constraints.h"
#include "../plan/mc_instruction_stream.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"

namespace ebpfos {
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
  if(StringRef(assembly->getAsmString()).trim().empty())return true;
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
  koperation_data::EncodingStreamer stream(context,*instructions,*target);
  auto parser=std::unique_ptr<MCAsmParser>(createMCAsmParser(sources,context,stream,*info));
  auto targetParser=std::unique_ptr<MCTargetAsmParser>(target->createMCAsmParser(*subtarget,*parser,*instructions,options));
  parser->setTargetParser(*targetParser);
  // Do not discard bytes, relocations, alignment, alternate sections or
  // exception continuations while establishing a complete instruction stream.
  if(parser->Run(false) || stream.unresolved || !stream.literalBytes.empty())return false;
  SmallVector<uint8_t> bytes;
  for(const auto &instruction:stream.instructions)bytes.append(instruction.bytes);
  auto decoder=std::unique_ptr<MCDisassembler>(target->createMCDisassembler(*subtarget,context));
  if(!decoder)return false;
  for(uint64_t offset=0;offset<bytes.size();) {
    MCInst instruction;uint64_t size=0;
    if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).drop_front(offset),offset,nulls())
        !=MCDisassembler::Success || !size || size>bytes.size()-offset)return false;
    const auto &description=instructions->get(instruction.getOpcode());
    // MC's unmodeled flag is significant here: callback-storage summaries of
    // CPU/port/descriptor operations cannot prove arbitrary field invariants.
    // Calls, branches, implicit stack writes and unknown instructions stay open.
    if(description.mayStore() || description.hasUnmodeledSideEffects() ||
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
  return true;
}
} // namespace ebpfos
