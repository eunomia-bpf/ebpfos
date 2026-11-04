// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../../../../tools/componentizer/plan/asm_object_assembler.h"
#include "../../../../tools/componentizer/plan/asm_sections.h"
#include "llvm/MC/MCSectionELF.h"
#include "llvm/MC/MCRegisterInfo.h"

namespace ebpfos {
inline bool assemblyAddresslessState(llvm::StringRef opcode) {
  // Scalar port I/O accesses the I/O address space and CPU registers, not
  // addressable source storage. String I/O (INS/OUTS) also touches memory
  // and deliberately does not qualify. Keep execution/ordering unchanged.
  for(unsigned width:{8U,16U,32U}) {
    auto bits=std::to_string(width);
    if(opcode=="IN"+bits+"ri" || opcode=="IN"+bits+"rr" ||
       opcode=="OUT"+bits+"ir" || opcode=="OUT"+bits+"rr")return true;
  }
  return opcode=="CLI" || opcode=="STI" || opcode=="STAC" || opcode=="CLAC" ||
    opcode=="PAUSE" || opcode=="LFENCE" || opcode=="MFENCE" || opcode=="SFENCE" ||
    opcode=="CPUID" || opcode=="RDTSC" || opcode=="RDTSCP" || opcode=="RDPMC" || opcode=="RDPKRUr" || opcode=="WRPKRUr" ||
    opcode=="MOV64rc"; // Read a control register into a general register.
}

inline bool assemblyDescriptorRead(llvm::StringRef opcode) {
  // These read source descriptors into CPU state: ten bytes for LGDT/LIDT,
  // sixteen for INVPCID. Reversed SIDT/SGDT instructions write source bytes.
  return opcode=="LIDT64m" || opcode=="LGDT64m" || opcode=="INVPCID64";
}

inline bool assemblyTranslationState(llvm::StringRef opcode) {
  // A control-register assignment and INVLPG change architectural state,
  // not the source bytes holding callback values. INVLPG's memory-form
  // operand supplies a linear address, without dereferencing that address.
  // Keep reads opaque: changing translation state grants no authority to
  // encode callable values in storage the CPU may subsequently observe.
  return opcode=="MOV64cr" || opcode=="INVLPG";
}

// Instructions and layout directives have different meanings. An executable
// byte directive qualifies only when the complete emitted object decodes to
// one architectural register instruction; other literal code remains opaque.
// Instruction streams and declared NOP padding use the ordinary section proof.
struct AssemblyControlStreamer final : llvm::MCStreamer {
  bool valid=true,literalExecutable=false;
  explicit AssemblyControlStreamer(llvm::MCContext &context):MCStreamer(context) {}
  bool executable() const {
    auto *section=llvm::dyn_cast_or_null<llvm::MCSectionELF>(getCurrentSectionOnly());
    return section && (section->getFlags() & llvm::ELF::SHF_EXECINSTR);
  }
  bool emitSymbolAttribute(llvm::MCSymbol *,llvm::MCSymbolAttr) override {return true;}
  void emitCommonSymbol(llvm::MCSymbol *,uint64_t,llvm::Align) override {valid=false;}
  void emitZerofill(llvm::MCSection *,llvm::MCSymbol *,uint64_t,llvm::Align,llvm::SMLoc) override {valid=false;}
  void changeSection(llvm::MCSection *section,const llvm::MCExpr *subsection) override {
    auto name=section->getName();
    valid &= !subsection && (name==".text" || name==".altinstr_replacement" || name==".altinstr_aux" ||
      name==".altinstructions" || name==".discard.annotate_data" || name=="__ex_table");
  }
  void emitBytes(llvm::StringRef) override {literalExecutable |= executable();}
  void emitValueImpl(const llvm::MCExpr *,unsigned,llvm::SMLoc) override {valid &= !executable();}
  void emitFill(const llvm::MCExpr &,uint64_t value,llvm::SMLoc) override {
    valid &= !executable() || value==0x90;
  }
  void emitFill(const llvm::MCExpr &,int64_t size,int64_t value,llvm::SMLoc) override {
    valid &= !executable() || (size==1 && value==0x90);
  }
  void emitCodeAlignment(llvm::Align,const llvm::MCSubtargetInfo *,unsigned) override {}
  void emitValueToAlignment(llvm::Align,int64_t value,unsigned size,unsigned) override {
    // Explicit fill can emit different bytes when this inline stream starts
    // at another code offset. Only all-NOP fill is independent of that offset.
    bool nops=size && size<=8;
    for(unsigned byte=0;byte<size && byte<8;++byte)
      nops &= (uint64_t(value)>>(byte*8) & 255)==0x90;
    valid &= !executable() || nops;
  }
  void emitNops(int64_t,int64_t,llvm::SMLoc,const llvm::MCSubtargetInfo &) override {}
  void emitValueToOffset(const llvm::MCExpr *,unsigned char,llvm::SMLoc) override {valid=false;}
  void emitULEB128Value(const llvm::MCExpr *) override {valid &= !executable();}
  void emitSLEB128Value(const llvm::MCExpr *) override {valid &= !executable();}
  std::optional<std::pair<bool,std::string>> emitRelocDirective(
      const llvm::MCExpr &,llvm::StringRef,const llvm::MCExpr *,llvm::SMLoc,
      const llvm::MCSubtargetInfo &) override {valid=false;return {};}
  void emitInstruction(const llvm::MCInst &,const llvm::MCSubtargetInfo &) override {valid &= executable();}
};

// Every alternative is examined, independent of configured feature values.
// This establishes callback memory effects only; it neither chooses nor
// lowers an alternative, a branch, a trap or a CPU-state instruction.
inline bool assemblyControlReadOnly(llvm::StringRef source,unsigned exitLabels,bool &reads) {
  using namespace llvm;
  reads=false;
  asm_lifter::ObjectDecoder decoder;
  Triple triple("x86_64-pc-linux-gnu");MCTargetOptions options;std::string error;
  auto *target=TargetRegistry::lookupTarget(triple.str(),error);if(!target)return false;
  auto assembly=std::unique_ptr<MCAsmInfo>(target->createMCAsmInfo(*decoder.registers,triple.str(),options));
  auto subtarget=std::unique_ptr<MCSubtargetInfo>(target->createMCSubtargetInfo(triple.str(),"x86-64",""));
  SourceMgr sources;sources.setDiagHandler([](const SMDiagnostic &,void *) {});
  auto text=(Twine(".text\n")+source+"\n").str();
  sources.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(text),SMLoc());
  MCContext context(triple,assembly.get(),decoder.registers.get(),subtarget.get(),&sources,&options);
  auto info=std::unique_ptr<MCObjectFileInfo>(target->createMCObjectFileInfo(context,false));
  context.setObjectFileInfo(info.get());AssemblyControlStreamer streamer(context);
  auto parser=std::unique_ptr<MCAsmParser>(createMCAsmParser(sources,context,streamer,*assembly));
  auto targetParser=std::unique_ptr<MCTargetAsmParser>(target->createMCAsmParser(*subtarget,*parser,*decoder.opcodes,options));
  parser->setTargetParser(*targetParser);
  if(parser->Run(false) || !streamer.valid)return false;
  auto assembled=asm_lifter::assembleTemplate(text);
  if(!assembled){consumeError(assembled.takeError());return false;}
  auto &object=*assembled->getBinary();
  auto records=asm_lifter::readLinuxSections(object);
  if(!records){consumeError(records.takeError());return false;}
  // Ordinary local control flow needs the same complete object proof as
  // annotated Linux assembly. Annotation records are optional: every decoded
  // instruction, relocation and branch destination is checked below.
  bool ordinaryControl=records->empty() && !exitLabels && !streamer.literalExecutable;
  // Linux's safe MSR handlers only change the saved register results and
  // continuation (arch/x86/mm/extable.c: ex_handler_msr, safe=true).
  // Unchecked and MCE handlers can log or invoke other code: retain their
  // unknown memory effects. The packed record's register selector is the
  // only permitted extra data; flags and immediates are different semantics.
  std::map<std::pair<object::SectionRef,uint64_t>,unsigned> safeMsrSites;
  for(auto &record:*records)if(record.kind=="__ex_table") {
    unsigned type=record.data&0xff,reg=(record.data>>8)&15;
    if((type!=10 && type!=11) || (record.data&~0x0fffU) || reg==4 ||
       !safeMsrSites.emplace(std::make_pair(record.original.section,record.original.offset),type).second)
      return false;
  }
  struct Instruction {object::SectionRef section;uint64_t offset,size;MCInst code;};
  std::vector<Instruction> instructions;
  std::map<object::SectionRef,std::set<uint64_t>> boundaries;
  std::optional<object::SectionRef> textSection,annotationSection;
  bool localBranches=false;
  for(auto section:object.sections()) {
    auto name=section.getName();if(!name){consumeError(name.takeError());return false;}
    auto flags=object::ELFSectionRef(section).getFlags();
    if(*name==".text" || *name==".altinstr_replacement" || *name==".altinstr_aux") {
      if((flags & ELF::SHF_WRITE) || !(flags & ELF::SHF_EXECINSTR))return false;
      if(*name==".text")textSection=section;
      auto contents=section.getContents();if(!contents){consumeError(contents.takeError());return false;}
      auto bytes=arrayRefFromStringRef(*contents);boundaries[section].insert(bytes.size());
      for(uint64_t offset=0;offset<bytes.size();) {
        MCInst code;uint64_t size=0;
        if(!decoder.decode(bytes.drop_front(offset),offset,code,size) || size>bytes.size()-offset)return false;
        auto &desc=decoder.opcodes->get(code.getOpcode());auto opcode=decoder.opcodes->getName(code.getOpcode());
        localBranches |= desc.isBranch();
        if(ordinaryControl) {
          auto changesStack=[&](unsigned number) {
            if(!number)return false;
            // x86-64 DWARF register 7 is RSP. Include definitions of its
            // subregisters without depending on the lifter's register parser.
            for(MCRegAliasIterator alias(number,decoder.registers.get(),true);alias.isValid();++alias)
              if(decoder.registers->getDwarfRegNum(*alias,true)==7)return true;
            return false;
          };
          for(unsigned index=0;index<desc.getNumDefs() && index<code.getNumOperands();++index)
            if(code.getOperand(index).isReg() && changesStack(code.getOperand(index).getReg()))return false;
          for(auto number:desc.implicit_defs())if(changesStack(number))return false;
        }
        auto fault=safeMsrSites.find({section,offset});
        bool safeMsr=fault!=safeMsrSites.end() &&
          opcode==(fault->second==10 ? "WRMSR" : "RDMSR");
        if(fault!=safeMsrSites.end() && !safeMsr)return false;
        bool translationState=assemblyTranslationState(opcode);
        bool state=assemblyAddresslessState(opcode) || translationState || opcode=="TRAP" || safeMsr;
        bool descriptorRead=assemblyDescriptorRead(opcode);
        if(desc.isCall() || desc.isReturn() || desc.isIndirectBranch() ||
           ((desc.hasUnmodeledSideEffects() || desc.isTrap() || desc.mayStore()) && !state && !descriptorRead))return false;
        reads|=translationState || descriptorRead || (!state && desc.mayLoad());
        boundaries[section].insert(offset);instructions.push_back({section,offset,size,code});offset+=size;
      }
    } else if(*name==".altinstructions") {
      if((flags & (ELF::SHF_WRITE|ELF::SHF_EXECINSTR)) || !section.getSize() || section.getSize()%14)return false;
    } else if(*name==".discard.annotate_data") {
      if((flags & (ELF::SHF_ALLOC|ELF::SHF_WRITE|ELF::SHF_EXECINSTR)) || section.getSize()%8)return false;
      annotationSection=section;
    } else if(*name=="__ex_table") {
      if((flags & (ELF::SHF_WRITE|ELF::SHF_EXECINSTR)) || !section.getSize() || section.getSize()%12)return false;
    } else if(section.getSize() && (flags & (ELF::SHF_ALLOC|ELF::SHF_EXECINSTR)))return false;
  }
  if(!textSection)return false;
  if(ordinaryControl && !localBranches)return false;
  // An executable byte directive can encode one architectural register
  // instruction. Decode the complete emitted object, never the source text
  // or separated instruction/byte buffers. Other literal code stays opaque.
  if(streamer.literalExecutable && (instructions.size()!=1 ||
     !assemblyAddresslessState(decoder.opcodes->getName(instructions.front().code.getOpcode()))))return false;
  auto boundary=[&](asm_lifter::SectionLocation location) {
    auto found=boundaries.find(location.section);
    return found!=boundaries.end() && found->second.count(location.offset);
  };
  for(auto &record:*records) {
    if(record.kind=="__ex_table") {
      if(record.original.section!=*textSection || record.replacement.section!=*textSection ||
         !boundary(record.original) || !boundary(record.replacement) ||
         record.original.offset==textSection->getSize())return false;
      continue;
    }
    if(record.kind!=".altinstructions" || record.original.section!=*textSection ||
       cantFail(record.replacement.section.getName())!=".altinstr_replacement" ||
       (record.data>>16)&~1U ||
       !boundary(record.original) || !boundary(record.replacement) ||
       record.originalLength>record.original.section.getSize()-record.original.offset ||
       record.replacementLength>record.replacement.section.getSize()-record.replacement.offset ||
       !boundary({record.original.section,record.original.offset+record.originalLength}) ||
       !boundary({record.replacement.section,record.replacement.offset+record.replacementLength}))return false;
    unsigned span=0;
    for(auto &other:*records)if(other.original==record.original)span=std::max(span,other.originalLength);
    if(record.replacementLength>span)return false;
  }
  // Internal branches cannot land in the middle of a replaced span: a
  // different feature choice could change its instruction boundaries.
  auto safeDestination=[&](asm_lifter::SectionLocation target) {
    if((target.section!=*textSection && cantFail(target.section.getName())!=".altinstr_aux") || !boundary(target))return false;
    for(auto &record:*records)if(target.section==record.original.section && target.offset>record.original.offset &&
       target.offset<record.original.offset+record.originalLength)return false;
    return true;
  };
  for(auto &record:*records)if(record.kind=="__ex_table" &&
      (!safeDestination(record.original) || !safeDestination(record.replacement)))return false;
  if(annotationSection)for(uint64_t offset=0;offset<annotationSection->getSize();offset+=8) {
    auto target=asm_lifter::relativeSectionField(object,*annotationSection,offset,4);
    if(!target){consumeError(target.takeError());return false;}
    if(!boundary(*target))return false;
  }
  std::map<std::pair<object::SectionRef,uint64_t>,object::RelocationRef> relocations;
  for(auto section:object.sections()) {
    auto relocated=section.getRelocatedSection();if(!relocated){consumeError(relocated.takeError());return false;}
    for(auto relocation:section.relocations()) {
      if(*relocated==object.section_end())return false;
      auto target=**relocated;auto name=cantFail(target.getName());auto offset=relocation.getOffset();
      if(name==".altinstructions" || name==".discard.annotate_data" || name=="__ex_table") {
        unsigned stride=name==".altinstructions"?14:name=="__ex_table"?12:8;
        if(relocation.getType()!=ELF::R_X86_64_PC32 ||
           (offset%stride!=0 && !((stride==14 || stride==12) && offset%stride==4)))return false;
      } else if(!boundaries.count(target) ||
                !relocations.emplace(std::make_pair(target,offset),relocation).second)return false;
    }
  }
  auto emitter=std::unique_ptr<MCCodeEmitter>(target->createMCCodeEmitter(*decoder.opcodes,context));
  // Prove a read relocation occupies the decoded address displacement, not
  // an opcode, prefix, branch operand or data byte masquerading as code.
  auto readDisplacement=[&](Instruction &instruction,object::RelocationRef relocation) {
    if(relocation.getType()!=ELF::R_X86_64_32S && relocation.getType()!=ELF::R_X86_64_PC32)return false;
    auto contents=instruction.section.getContents();if(!contents){consumeError(contents.takeError());return false;}
    auto native=arrayRefFromStringRef(*contents).slice(instruction.offset,instruction.size);
    for(unsigned n=0;n+5<=instruction.code.getNumOperands();++n) {
      auto &code=instruction.code;
      if(!code.getOperand(n).isReg() || !code.getOperand(n+1).isImm() ||
         !code.getOperand(n+2).isReg() || !code.getOperand(n+3).isImm() || !code.getOperand(n+4).isReg())continue;
      MCInst symbolic=code;symbolic.getOperand(n+3)=MCOperand::createExpr(
        MCSymbolRefExpr::create(context.getOrCreateSymbol("__control_read_displacement"),context));
      SmallVector<char> encoded;SmallVector<MCFixup> fixups;
      emitter->encodeInstruction(symbolic,encoded,fixups,*subtarget);
      if(encoded.size()!=native.size() || fixups.size()!=1 ||
         fixups.front().getOffset()+4>encoded.size() ||
         instruction.offset+fixups.front().getOffset()!=relocation.getOffset())continue;
      bool same=true;
      for(unsigned byte=0;byte<encoded.size();++byte)
        if(byte<fixups.front().getOffset() || byte>=fixups.front().getOffset()+4)
          same &= uint8_t(encoded[byte])==native[byte];
      if(same)return true;
    }
    return false;
  };
  for(auto &instruction:instructions) {
    auto &desc=decoder.opcodes->get(instruction.code.getOpcode());
    if(!desc.isBranch()) {
      for(auto it=relocations.lower_bound({instruction.section,instruction.offset});it!=relocations.end() &&
          it->first.first==instruction.section && it->first.second<instruction.offset+instruction.size;) {
        if(!desc.mayLoad() || !readDisplacement(instruction,it->second))return false;
        it=relocations.erase(it);
      }
      continue;
    }
    bool resolved=false;
    for(auto it=relocations.lower_bound({instruction.section,instruction.offset});it!=relocations.end() &&
        it->first.first==instruction.section && it->first.second<instruction.offset+instruction.size;) {
      auto relocation=it->second;auto symbol=relocation.getSymbol();
      if(resolved || symbol==object.symbol_end() || instruction.size<4 ||
         it->first.second!=instruction.offset+instruction.size-4 ||
         (relocation.getType()!=ELF::R_X86_64_PC32 && relocation.getType()!=ELF::R_X86_64_PLT32))return false;
      auto section=symbol->getSection();auto addend=object::ELFRelocationRef(relocation).getAddend();
      if(!section){consumeError(section.takeError());return false;}
      if(!addend){consumeError(addend.takeError());return false;}
      if(*section==object.section_end()) {
        auto name=symbol->getName();if(!name){consumeError(name.takeError());return false;}
        bool exit=false;
        for(unsigned n=1;n<=exitLabels;++n)exit|=*name=="__inline_mc_exit_"+std::to_string(n);
        if(!exit || *addend!=-4)return false;
      } else {
        int64_t offset=cantFail(symbol->getAddress())-(*section)->getAddress()+*addend+4;
        if(offset<0 || !safeDestination({**section,uint64_t(offset)}))return false;
      }
      resolved=true;it=relocations.erase(it);
    }
    if(!resolved) {
      uint64_t target;
      if(!decoder.analysis->evaluateBranch(instruction.code,instruction.offset,instruction.size,target) ||
         !safeDestination({instruction.section,target}))return false;
    }
  }
  return relocations.empty();
}
} // namespace ebpfos
