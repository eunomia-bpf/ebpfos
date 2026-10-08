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
// Accesses name architectural register banks, never another call's IR values.
// The expanded instruction stream can therefore be cached independently of
// the source operands which gave those registers their values.
struct AssemblyMemoryAccess {
  unsigned bank,bytes;
  int64_t offset;
  bool reads,writes,perCpu;
};
struct AssemblyMemoryEffects {
  bool reads, writes;
  std::vector<AssemblyMemoryAccess> accesses;
  bool unknownReads=false,unknownWrites=false;
};

// A constraint-only memory clobber orders accesses; it does not assign a
// callback. Establish actual accesses from the complete MC instruction stream.
inline bool assemblyMemoryEffectsEligible(llvm::CallBase &call) {
  using namespace llvm;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly || !isa<CallInst>(call) ||
     call.getNumOperandBundles() || assembly->canThrow() || assembly->isAlignStack() ||
     assembly->getDialect()!=InlineAsm::AD_ATT ||
     Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64)return false;
  // Bind explicit memory addresses too. Do not choose the register alternative
  // of a constraint which also permits memory.
  for(auto &constraint:assembly->ParseConstraints()) {
    if(constraint.isMultipleAlternative ||
       constraint.Type==InlineAsm::isLabel)return false;
    if(constraint.Type==InlineAsm::isClobber)continue;
    for(StringRef code:constraint.Codes) {
      unsigned tied;
      if(constraint.isIndirect) {
        if(code!="m" && code!="o" && code!="V")return false;
        continue;
      }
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
inline unsigned assemblyMemoryWidth(llvm::StringRef opcode) {
  // These MC opcode families access exactly one scalar word. Bit-string,
  // vector, string and implicit-stack accesses require their own footprints.
  for(unsigned bits:{8U,16U,32U,64U}) {
    auto width=std::to_string(bits);
    for(llvm::StringRef operation:{"MOV","ADD","SUB","ADC","SBB","AND","OR","XOR","CMP","TEST"})
      for(llvm::StringRef form:{"rm","mr","mi","mi8","mi32"})
        if(opcode==(operation+width+form).str())return bits/8;
    for(llvm::StringRef operation:{"INC","DEC","NEG","NOT"})
      if(opcode==(operation+width+"m").str())return bits/8;
    for(llvm::StringRef operation:{"XADD","CMPXCHG","XCHG"})
      if(opcode==(operation+width+"rm").str() || opcode==(operation+width+"mr").str())return bits/8;
  }
  for(unsigned destination:{16U,32U,64U})for(unsigned source:{8U,16U,32U})
    for(llvm::StringRef operation:{"MOVZX","MOVSX"})
      if(source<destination && opcode==(operation+std::to_string(destination)+"rm"+std::to_string(source)).str())
        return source/8;
  return 0;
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
  AssemblyMemoryEffects effects{false,false,{}};
  std::set<unsigned> changed;
  for(uint64_t offset=0;offset<bytes.size();) {
    MCInst instruction;uint64_t size=0;
    if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).drop_front(offset),offset,nulls())
         !=MCDisassembler::Success || !size || size>bytes.size()-offset)return {};
    const auto &description=instructions->get(instruction.getOpcode());
    if(description.hasUnmodeledSideEffects() || description.isBranch() || description.isCall() ||
       description.isReturn() || description.isTrap())return {};
    bool reads=description.mayLoad(),writes=description.mayStore();
    effects.reads|=reads;effects.writes|=writes;
    bool attributed=false;
    unsigned width=assemblyMemoryWidth(instructions->getName(instruction.getOpcode()));
    if((reads || writes) && width) {
      std::optional<AssemblyMemoryAccess> access;bool ambiguous=false;
      for(unsigned first=0;first+5<=instruction.getNumOperands();++first) {
        auto &base=instruction.getOperand(first);auto &scale=instruction.getOperand(first+1);
        auto &index=instruction.getOperand(first+2);auto &displacement=instruction.getOperand(first+3);
        auto &segment=instruction.getOperand(first+4);
        if(!base.isReg() || !scale.isImm() || !index.isReg() || !displacement.isImm() || !segment.isReg())continue;
        auto reg=asm_lifter::machineRegister(registers->getName(base.getReg()));
        if(!reg || reg->bits!=64 || reg->index==4 || changed.count(reg->index) ||
           index.getReg() || scale.getImm()!=1)continue;
        bool perCpu=segment.getReg() && llvm::StringRef(registers->getName(segment.getReg()))=="GS";
        if(segment.getReg() && !perCpu)continue;
        if(access){ambiguous=true;break;}
        access=AssemblyMemoryAccess{reg->index,width,displacement.getImm(),reads,writes,perCpu};
      }
      if(access && !ambiguous){effects.accesses.push_back(*access);attributed=true;}
    }
    if(!attributed){effects.unknownReads|=reads;effects.unknownWrites|=writes;}
    // Any definition, including a subregister or implicit definition, loses
    // the input address. Do not attribute a later access to its old value.
    auto changedRegister=[&](unsigned number) {
      if(auto reg=asm_lifter::machineRegister(registers->getName(number)))changed.insert(reg->index);
    };
    for(unsigned i=0;i<description.getNumDefs() && i<instruction.getNumOperands();++i)
      if(instruction.getOperand(i).isReg())changedRegister(instruction.getOperand(i).getReg());
    for(auto number:description.implicit_defs())changedRegister(number);
    offset+=size;
  }
  return effects;
}
inline std::optional<AssemblyMemoryEffects> assemblyMemoryEffects(llvm::CallBase &call) {
  auto source=assemblyMemoryEffectsSource(call);
  return source?assemblyMemoryEffectsFromSource(*source):std::nullopt;
}
} // namespace ebpfos
