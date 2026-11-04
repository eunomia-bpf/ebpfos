// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_control_effects.h"
#include "../../../../tools/componentizer/plan/mc_instruction_stream.h"
#include "../../../../tools/componentizer/plan/asm_inline_constraints.h"
#include "../../../../tools/componentizer/plan/asm_object_assembler.h"
#include "../../../../tools/componentizer/plan/asm_sections.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/STLFunctionalExtras.h"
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
  // A register bit offset selects a signed word displacement. Resolve its
  // range from this call's input, never from a cached assembly template.
  std::optional<unsigned> bitIndexBank={};
};
struct AssemblyMemoryRead {
  unsigned resultBank;
  AssemblyMemoryAccess access;
  std::string symbol={};
};
struct AssemblyMemoryEffects {
  bool reads, writes;
  std::vector<AssemblyMemoryAccess> accesses;
  bool unknownReads=false,unknownWrites=false;
  // Only a complete, single full-width MOV load transports a source pointer.
  std::optional<AssemblyMemoryRead> pointerRead={};
  // Balanced flag saves and bounded negative RSP accesses touch temporary
  // space below the entry RSP. The caller must establish a C frame with no
  // red zone and no explicit RSP operand before excluding those effects.
  bool requiresNoRedZone=false;
};

// A constraint-only memory clobber orders accesses; it does not assign a
// callback. Establish actual accesses from the complete MC instruction stream.
// A caller may also identify retained x86 source after BPF retargeting. The
// default remains native-x86 only; either path uses the same complete decode.
inline bool assemblyMemoryEffectsEligible(llvm::CallBase &call,bool retainedX86=false) {
  using namespace llvm;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly || (!isa<CallInst>(call) && !isa<CallBrInst>(call)) ||
     call.getNumOperandBundles() || assembly->canThrow() || assembly->isAlignStack() ||
     assembly->getDialect()!=InlineAsm::AD_ATT ||
     (Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64 && !retainedX86))return false;
  // Bind explicit memory addresses too. Do not choose the register alternative
  // of a constraint which also permits memory.
  for(auto &constraint:assembly->ParseConstraints()) {
    if(constraint.isMultipleAlternative)return false;
    if(constraint.Type==InlineAsm::isLabel)continue; // InlineBindings checks the actual callbr exits.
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
inline std::optional<std::string> assemblyMemoryEffectsSource(llvm::CallBase &call,unsigned *exitLabels=nullptr,bool retainedX86=false) {
  using namespace llvm;
  if(!assemblyMemoryEffectsEligible(call,retainedX86))return {};
  auto *assembly=cast<InlineAsm>(call.getCalledOperand());
  asm_lifter::InlineBindings bindings;
  std::string expanded;
  if(!bindings.bind(call,*assembly) ||
     !asm_lifter::expand(assembly->getAsmString(),bindings.operands,expanded,true))return {};
  if(exitLabels)*exitLabels=bindings.labels;
  return expanded;
}
inline unsigned assemblyMemoryWidth(llvm::StringRef opcode) {
  if(opcode=="INVPCID64")return 16;
  if(assemblyDescriptorRead(opcode) || opcode=="SIDT64m" || opcode=="SGDT64m")return 10;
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
inline unsigned assemblyBitStringWidth(llvm::StringRef opcode) {
  for(unsigned bits:{16U,32U,64U})
    for(llvm::StringRef operation:{"BT","BTS","BTR","BTC"})
      for(llvm::StringRef form:{"mr","mi8"})
        if(opcode==(operation+std::to_string(bits)+form).str())return bits/8;
  return 0;
}
// Linux's lock table names a single prefix byte with a signed relative
// 32-bit field. Patching LOCK to DS (or back) changes atomicity, not the
// accessed storage. Resolve the records with the shared section reader;
// never strip assembler lines or accept a section name as an effect proof.
inline std::optional<llvm::SmallVector<uint8_t>> assemblyLockMetadataBytes(
    llvm::StringRef expanded, llvm::ArrayRef<uint8_t> encoded,
    std::set<uint64_t> &lockOffsets) {
  using namespace llvm;
  auto assembled=asm_lifter::assembleTemplate((Twine(".text\n")+expanded+"\n").str());
  if(!assembled){consumeError(assembled.takeError());return {};}
  auto &object=*assembled->getBinary();
  std::optional<object::SectionRef> text,locks;
  for(auto section:object.sections()) {
    auto name=section.getName();if(!name){consumeError(name.takeError());return {};}
    if(*name==".text")text=section;
    if(*name==".smp_locks")locks=section;
  }
  if(!text || !locks || !locks->getSize() || locks->getSize()%4 ||
     (object::ELFSectionRef(*locks).getFlags() & (ELF::SHF_WRITE|ELF::SHF_EXECINSTR)))return {};
  auto contents=text->getContents();if(!contents){consumeError(contents.takeError());return {};}
  auto bytes=arrayRefFromStringRef(*contents);
  // The parser must have emitted every executable byte as an instruction.
  // This also refuses alignment/fill bytes and instruction relocations.
  if(bytes!=encoded)return {};
  std::set<uint64_t> fields;
  for(auto section:object.sections()) {
    auto relocated=section.getRelocatedSection();
    if(!relocated){consumeError(relocated.takeError());return {};}
    if(*relocated==object.section_end())continue;
    if(**relocated!=*locks && !section.relocations().empty())return {};
    if(**relocated==*locks)for(auto relocation:section.relocations()) {
      auto offset=relocation.getOffset();
      if(offset%4 || offset>=locks->getSize() || relocation.getType()!=ELF::R_X86_64_PC32 ||
         !fields.insert(offset).second)return {};
    }
  }
  // A table field must resolve to a text prefix, including fields whose
  // offsets happen to be constant rather than relocated in the ELF object.
  for(uint64_t offset=0;offset<locks->getSize();offset+=4) {
    auto target=asm_lifter::relativeSectionField(object,*locks,offset,4);
    if(!target){consumeError(target.takeError());return {};}
    if(target->section!=*text || target->offset>=bytes.size() || bytes[target->offset]!=0xf0)return {};
    lockOffsets.insert(target->offset);
  }
  return SmallVector<uint8_t>(bytes);
}
inline std::optional<AssemblyMemoryEffects> assemblySymbolPointerRead(
    llvm::StringRef expanded,const llvm::Target &target,llvm::MCSubtargetInfo &subtarget,
    llvm::MCContext &context,const llvm::MCInstrInfo &instructions,const llvm::MCRegisterInfo &registers) {
  using namespace llvm;
  auto assembled=asm_lifter::assembleTemplate((Twine(".text\n")+expanded+"\n").str());
  if(!assembled){consumeError(assembled.takeError());return {};}
  auto &object=*assembled->getBinary();std::optional<object::SectionRef> text;
  for(auto section:object.sections()) {
    auto name=section.getName();if(!name){consumeError(name.takeError());return {};}
    if(*name==".text")text=section;
    else if(section.getSize() && (object::ELFSectionRef(section).getFlags() & (ELF::SHF_ALLOC|ELF::SHF_EXECINSTR)))return {};
  }
  if(!text)return {};
  auto contents=text->getContents();if(!contents){consumeError(contents.takeError());return {};}
  auto bytes=arrayRefFromStringRef(*contents);
  MCInst instruction;uint64_t size=0;
  std::unique_ptr<MCDisassembler> decoder(target.createMCDisassembler(subtarget,context));
  if(!decoder || decoder->getInstruction(instruction,size,bytes,0,nulls())!=MCDisassembler::Success ||
     size!=bytes.size() || size<4 || instructions.getName(instruction.getOpcode())!="MOV64rm" ||
     instruction.getNumOperands()!=6)return {};
  auto &out=instruction.getOperand(0);auto &base=instruction.getOperand(1);
  auto &scale=instruction.getOperand(2);auto &index=instruction.getOperand(3);
  auto &displacement=instruction.getOperand(4);auto &segment=instruction.getOperand(5);
  if(!out.isReg() || !base.isReg() || base.getReg() || !scale.isImm() || scale.getImm()!=1 ||
     !index.isReg() || index.getReg() || !displacement.isImm() || displacement.getImm() || !segment.isReg())return {};
  auto result=asm_lifter::machineRegister(registers.getName(out.getReg()));
  bool perCpu=segment.getReg() && StringRef(registers.getName(segment.getReg()))=="GS";
  if(!result || result->bits!=64 || (segment.getReg() && !perCpu))return {};
  std::string symbol;unsigned relocations=0;
  for(auto section:object.sections()) {
    auto relocated=section.getRelocatedSection();if(!relocated){consumeError(relocated.takeError());return {};}
    for(auto relocation:section.relocations()) {
      if(*relocated==object.section_end() || **relocated!=*text || ++relocations!=1 ||
         relocation.getType()!=ELF::R_X86_64_32S || relocation.getOffset()!=size-4)return {};
      auto target=relocation.getSymbol();if(target==object.symbol_end())return {};
      auto name=target->getName();auto targetSection=target->getSection();
      auto addend=object::ELFRelocationRef(relocation).getAddend();
      if(!name){consumeError(name.takeError());return {};}
      if(!targetSection){consumeError(targetSection.takeError());return {};}
      if(!addend){consumeError(addend.takeError());return {};}
      if(*targetSection!=object.section_end() || *addend || !name->starts_with("__inline_operand_"))return {};
      symbol=name->str();
    }
  }
  if(relocations!=1)return {};
  AssemblyMemoryEffects effects{true,false,{}};effects.unknownReads=true;
  effects.pointerRead=AssemblyMemoryRead{result->index,{~0U,8,0,true,false,perCpu},symbol};
  return effects;
}
inline std::optional<AssemblyMemoryEffects> assemblyMemoryEffectsFromSource(llvm::StringRef expanded,unsigned exitLabels=0) {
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
  if(parser->Run(false))return {};
  bool controlReads=false;
  if((streamer.unresolved || !streamer.literalBytes.empty()) && assemblyControlReadOnly(expanded,exitLabels,controlReads))
    return AssemblyMemoryEffects{controlReads,false,{},controlReads,false};
  if(!streamer.literalBytes.empty())return {};
  // Decode the complete byte stream: prefixes can change the following
  // instruction, so an assembler pseudo-instruction is not an effect proof.
  SmallVector<uint8_t> bytes;
  for(auto &instruction:streamer.instructions)bytes.append(instruction.bytes);
  std::set<uint64_t> lockOffsets;
  if(streamer.unresolved) {
    // A symbolic address remains a source operand. Bind its actual ELF
    // relocation, not template text or a guessed register value.
    if(auto read=assemblySymbolPointerRead(expanded,*target,*subtarget,context,*instructions,*registers))return read;
    // The instruction recorder allows only text instructions and 32-bit
    // lock records. The object reader then checks their actual extents and
    // relocations. Other sections, data bytes and unresolved code stay open.
    SourceMgr metadataSource;metadataSource.setDiagHandler([](const SMDiagnostic &,void *) {});
    metadataSource.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy((Twine(".text\n")+expanded+"\n").str()),SMLoc());
    MCContext metadataContext(triple,assemblyInfo.get(),registers.get(),subtarget.get(),&metadataSource,&options);
    auto metadataInfo=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(metadataContext,false));
    metadataContext.setObjectFileInfo(metadataInfo.get());
    asm_lifter::RecordingStreamer recorded(metadataContext);
    std::unique_ptr<MCAsmParser> metadataParser(createMCAsmParser(metadataSource,metadataContext,recorded,*assemblyInfo));
    std::unique_ptr<MCTargetAsmParser> metadataTarget(target->createMCAsmParser(*subtarget,*metadataParser,*instructions,options));
    metadataParser->setTargetParser(*metadataTarget);
    if(metadataParser->Run(false) || !recorded.instructionMetadataValid)return {};
    auto resolved=assemblyLockMetadataBytes(expanded,bytes,lockOffsets);
    if(!resolved)return {};
    bytes=std::move(*resolved);
  }
  std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*subtarget,context));
  if(!decoder)return {};
  AssemblyMemoryEffects effects{false,false,{}};
  std::set<unsigned> changed;
  bool locked=false,flagsOnStack=false,stackChanged=false;
  for(uint64_t offset=0;offset<bytes.size();) {
    MCInst instruction;uint64_t size=0;
    if(decoder->getInstruction(instruction,size,ArrayRef<uint8_t>(bytes).drop_front(offset),offset,nulls())
         !=MCDisassembler::Success || !size || size>bytes.size()-offset)return {};
    lockOffsets.erase(offset);
    const auto &description=instructions->get(instruction.getOpcode());
    auto opcode=instructions->getName(instruction.getOpcode());
    // MC decodes LOCK as a separate prefix. Its following scalar memory
    // read-modify-write has the same footprint with LOCK or Linux's DS
    // replacement. This is not an atomicity or instruction-lowering rule.
    if(opcode=="LOCK_PREFIX") {
      if(locked)return {};
      locked=true;offset+=size;continue;
    }
    if(locked) {
      if((!assemblyMemoryWidth(opcode) && !assemblyBitStringWidth(opcode)) ||
         !description.mayLoad() || !description.mayStore())return {};
      locked=false;
    }
    // These architectural state/order operations have no addressable data
    // access. Keep their source instructions and LLVM ordering attributes.
    bool translationState=assemblyTranslationState(opcode);
    bool stateOnly=assemblyAddresslessState(opcode) || translationState;
    bool descriptorRead=assemblyDescriptorRead(opcode);
    // SIDT/SGDT store the complete 10-byte long-mode descriptor. They
    // change source storage, so keep the write and resolve its actual span;
    // the CPU-state marker does not imply another unknown memory writer.
    bool descriptorWrite=opcode=="SIDT64m" || opcode=="SGDT64m";
    // A decoded undefined-instruction trap has no addressable memory
    // effect. Preserve the source trap and its control/ordering semantics.
    bool trapOnly=opcode=="TRAP"; // LLVM X86's MC opcode for UD2.
    bool temporaryStack=false;
    if(flagsOnStack) {
      if(opcode!="POP64r" || instruction.getNumOperands()!=1 ||
         !instruction.getOperand(0).isReg())return {};
      auto output=asm_lifter::machineRegister(registers->getName(instruction.getOperand(0).getReg()));
      if(!output || output->bits!=64 || output->index==4)return {};
      flagsOnStack=false;temporaryStack=true;
    } else if(opcode=="PUSHF64") {
      if(stackChanged)return {};
      flagsOnStack=true;temporaryStack=true;
    }
    if(temporaryStack)effects.requiresNoRedZone=true;
    if((description.hasUnmodeledSideEffects() && !stateOnly && !descriptorRead && !descriptorWrite && !temporaryStack && !trapOnly) ||
       description.isBranch() || description.isCall() || description.isReturn() ||
       (description.isTrap() && !trapOnly))return {};
    // LLVM also marks fences/hints as memory effects to retain ordering.
    // Their architectural effect has no data address; do not copy that
    // conservative marker into the callback-storage write set.
    bool reads=descriptorRead || (!stateOnly && !descriptorWrite && !trapOnly && description.mayLoad());
    bool writes=descriptorWrite || (!stateOnly && !descriptorRead && !trapOnly && description.mayStore());
    effects.reads|=reads;effects.writes|=writes;
    // The descriptor publishes a table address to architectural state.
    // Retain opaque reads: its bounded descriptor footprint cannot authorize
    // encoding function values in storage subsequently observed by the CPU.
    effects.unknownReads |= descriptorRead || translationState;
    bool attributed=temporaryStack;
    unsigned width=assemblyMemoryWidth(opcode);
    unsigned bitWidth=assemblyBitStringWidth(opcode);
    std::optional<unsigned> bitIndexBank;
    if(bitWidth && instruction.getNumOperands()==6) {
      const auto &index=instruction.getOperand(5);
      if(index.isImm()) {
        // Immediate offsets wrap within this word. The decoded displacement
        // already includes any adjustment made by the source assembler.
        width=bitWidth;
      } else if(index.isReg()) {
        auto reg=asm_lifter::machineRegister(registers->getName(index.getReg()));
        if(reg && reg->bits==bitWidth*8 && reg->index!=4 && !changed.count(reg->index)) {
          width=bitWidth;bitIndexBank=reg->index;
        }
      }
    }
    if((reads || writes) && width) {
      std::optional<AssemblyMemoryAccess> access;bool ambiguous=false;
      for(unsigned first=0;first+5<=instruction.getNumOperands();++first) {
        auto &base=instruction.getOperand(first);auto &scale=instruction.getOperand(first+1);
        auto &index=instruction.getOperand(first+2);auto &displacement=instruction.getOperand(first+3);
        auto &segment=instruction.getOperand(first+4);
        if(!base.isReg() || !scale.isImm() || !index.isReg() || !displacement.isImm() || !segment.isReg())continue;
        auto reg=asm_lifter::machineRegister(registers->getName(base.getReg()));
        if(!reg || reg->bits!=64 || changed.count(reg->index) ||
           index.getReg() || scale.getImm()!=1)continue;
        bool perCpu=segment.getReg() && llvm::StringRef(registers->getName(segment.getReg()))=="GS";
        if(segment.getReg() && !perCpu)continue;
        if(reg->index==4) {
          // In the next machine word below an unchanged entry RSP, with no red zone, these bytes
          // cannot be a C local or an escaped callback object. Positive or
          // crossing spans can touch return addresses and source storage.
          int64_t end;
          if(stackChanged || bitIndexBank || segment.getReg() || displacement.getImm() < -8 || displacement.getImm()>=0 ||
             __builtin_add_overflow(displacement.getImm(),int64_t(width),&end) || end>0)continue;
          effects.requiresNoRedZone=true;attributed=true;continue;
        }
        if(access){ambiguous=true;break;}
        access=AssemblyMemoryAccess{reg->index,width,displacement.getImm(),reads,writes,perCpu,bitIndexBank};
      }
      if(access && !ambiguous){
        effects.accesses.push_back(*access);attributed=true;
        if(!offset && size==bytes.size() && opcode=="MOV64rm" &&
           description.getNumDefs()==1 && instruction.getNumOperands()==6 &&
           instruction.getOperand(0).isReg())
          if(auto result=asm_lifter::machineRegister(registers->getName(instruction.getOperand(0).getReg()));
             result && result->bits==64)
            effects.pointerRead=AssemblyMemoryRead{result->index,*access};
      }
    }
    if(!attributed){effects.unknownReads|=reads;effects.unknownWrites|=writes;}
    // Any definition, including a subregister or implicit definition, loses
    // the input address. Do not attribute a later access to its old value.
    auto changedRegister=[&](unsigned number) {
      if(auto reg=asm_lifter::machineRegister(registers->getName(number))) {
        if(reg->index==4) {
          if(!temporaryStack)stackChanged=true;
        } else changed.insert(reg->index);
      }
    };
    for(unsigned i=0;i<description.getNumDefs() && i<instruction.getNumOperands();++i)
      if(instruction.getOperand(i).isReg())changedRegister(instruction.getOperand(i).getReg());
    for(auto number:description.implicit_defs())changedRegister(number);
    offset+=size;
  }
  // A prefix in the middle of another decoded instruction is not a valid
  // patch site, even when its byte happens to equal LOCK.
  if(locked || flagsOnStack || !lockOffsets.empty())return {};
  return effects;
}
inline std::optional<AssemblyMemoryEffects> assemblyMemoryEffects(llvm::CallBase &call,bool retainedX86=false) {
  unsigned exitLabels=0;auto source=assemblyMemoryEffectsSource(call,&exitLabels,retainedX86);
  return source?assemblyMemoryEffectsFromSource(*source,exitLabels):std::nullopt;
}
inline llvm::Value *assemblyPointerReadAddress(llvm::CallBase &call,const AssemblyMemoryEffects &effects,
    llvm::function_ref<bool(llvm::Value *)> cpuDomain={}) {
  using namespace llvm;
  bool pointer=call.getType()->isPointerTy() && !call.getType()->getPointerAddressSpace();
  if((!pointer && !call.getType()->isIntegerTy(64)) ||
     !effects.pointerRead || effects.pointerRead->access.offset)return nullptr;
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  asm_lifter::InlineBindings bindings;
  if(!assembly || !bindings.bind(call,*assembly) || bindings.abi.outputs.size()!=1)return nullptr;
  auto result=asm_lifter::machineRegister(bindings.abi.outputs.front());
  if(!result || result->bits!=64 || result->index!=effects.pointerRead->resultBank)return nullptr;
  auto &access=effects.pointerRead->access;Value *address=nullptr;
  for(auto &operand:bindings.operands)
    if(operand.value && (effects.pointerRead->symbol.empty() ?
         operand.reg=="R"+std::to_string(access.bank) : operand.text=="$"+effects.pointerRead->symbol)) {
      if(address && address!=operand.value)return nullptr;
      address=operand.value;
    }
  if(!address || !address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())return nullptr;
  if(access.perCpu) {
    if(cpuDomain) {
      // The consumer verifies the original source VAR/layout after symbol
      // exposure. The descriptor-image marker alone supplies no source type.
      if(!cpuDomain(address))return nullptr;
    } else {
      int64_t offset=0;
      auto *base=GetPointerBaseWithConstantOffset(address,offset,call.getModule()->getDataLayout());
      auto *global=dyn_cast<GlobalVariable>(base);
      if(!global || !global->getSection().starts_with(".data..percpu"))return nullptr;
    }
  }
  return address;
}
} // namespace ebpfos
