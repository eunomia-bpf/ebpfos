// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/mc_instruction_stream.h"
#include "../plan/asm_inline_constraints.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/TargetParser/Triple.h"
#include <optional>

namespace ebpfos {
struct AssemblyMemoryEffects { bool reads, writes; };

// A constraint-only memory clobber orders accesses; it does not assign a
// callback. Establish actual accesses from the complete MC instruction stream.
inline bool assemblyMemoryEffectsEligible(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly || !isa<CallInst>(call) ||
     call.getNumOperandBundles() || assembly->canThrow() || assembly->isAlignStack() ||
     assembly->getDialect()!=InlineAsm::AD_ATT ||
     Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64)return false;
  // A register allocation cannot introduce a memory operand. Do not choose
  // the register alternative of a constraint which also permits memory.
  for(auto &constraint:assembly->ParseConstraints()) {
    if(constraint.isIndirect || constraint.isMultipleAlternative ||
       constraint.Type==InlineAsm::isLabel)return false;
    if(constraint.Type==InlineAsm::isClobber)continue;
    for(StringRef code:constraint.Codes) {
      unsigned tied;
      if(code.getAsInteger(10,tied) && code!="r" && code!="q" && code!="R" && code!="l" &&
         code!="i" && code!="n" && code!="e" && code!="I" && code!="J" && code!="K" && code!="N" &&
         !(code.starts_with("{") && code.ends_with("}")))return false;
    }
  }
  return true;
}
inline std::optional<std::string> assemblyMemoryEffectsSource(llvm::CallBase &call) {
  using namespace llvm;
  if(!assemblyMemoryEffectsEligible(call))return {};
  auto *assembly=cast<InlineAsm>(call.getCalledOperand());
  asm_lifter::InlineBindings bindings;
  std::string expanded;
  if(!bindings.bind(call,*assembly) ||
     !asm_lifter::expand(assembly->getAsmString(),bindings.operands,expanded,true))return {};
  return expanded;
}
inline std::optional<AssemblyMemoryEffects> assemblyMemoryEffectsFromSource(llvm::StringRef expanded) {
  using namespace llvm;
  static const bool initialized=[] {
    LLVMInitializeX86TargetInfo();LLVMInitializeX86TargetMC();LLVMInitializeX86AsmParser();
    LLVMInitializeX86Disassembler();return true;
  }();
  (void)initialized;
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)return {};
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
  std::unique_ptr<MCInstrInfo> instructions(target->createMCInstrInfo());
  std::unique_ptr<MCAsmInfo> assemblyInfo(target->createMCAsmInfo(*registers,triple.str(),options));
  std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  SourceMgr source;source.setDiagHandler([](const SMDiagnostic &,void *) {});
  source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy((Twine(".text\n")+expanded+"\n").str()),SMLoc());
  MCContext context(triple,assemblyInfo.get(),registers.get(),subtarget.get(),&source,&options);
  std::unique_ptr<MCObjectFileInfo> objectInfo(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(objectInfo.get());
  koperation_data::EncodingStreamer streamer(context,*instructions,*target);
  std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source,context,streamer,*assemblyInfo));
  std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(*subtarget,*parser,*instructions,options));
  parser->setTargetParser(*targetParser);
  if(parser->Run(false) || streamer.unresolved || !streamer.literalBytes.empty())return {};
  // Decode the complete byte stream: prefixes can change the following
  // instruction, so an assembler pseudo-instruction is not an effect proof.
  SmallVector<uint8_t> bytes;
  for(auto &instruction:streamer.instructions)bytes.append(instruction.bytes);
  std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*subtarget,context));
  if(!decoder)return {};
  AssemblyMemoryEffects effects{false,false};
  for(uint64_t offset=0;offset<bytes.size();) {
    MCInst instruction;uint64_t size=0;
    if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).drop_front(offset),offset,nulls())
         !=MCDisassembler::Success || !size || size>bytes.size()-offset)return {};
    const auto &description=instructions->get(instruction.getOpcode());
    if(description.hasUnmodeledSideEffects() || description.isBranch() || description.isCall() ||
       description.isReturn() || description.isTrap())return {};
    effects.reads|=description.mayLoad();effects.writes|=description.mayStore();offset+=size;
  }
  return effects;
}
inline std::optional<AssemblyMemoryEffects> assemblyMemoryEffects(llvm::CallBase &call) {
  auto source=assemblyMemoryEffectsSource(call);
  return source?assemblyMemoryEffectsFromSource(*source):std::nullopt;
}
} // namespace ebpfos
