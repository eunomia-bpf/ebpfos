// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_object_assembler.h"

namespace ebpfos {
// Recover a direct call from MC instructions and its ELF relocation. This is
// an effect dependency, not a translation of the caller or its machine code.
// An entire template must be one CALL; literals and mixed streams stay opaque.
inline std::optional<std::string> assemblyBodyCallSymbol(llvm::StringRef source) {
  using namespace llvm;
  auto text=(Twine(".text\n")+source+"\n").str();
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  // The instruction parser initializes .text itself; adding a second section
  // directive would correctly fail its instructions-only section check.
  if(!asm_lifter::parse(source,instructions,registers,opcodes,{},true) ||
     instructions.size()!=1 ||
     opcodes->getName(instructions.front().getOpcode())!="CALL64pcrel32")return {};
  auto assembled=asm_lifter::assembleTemplate(text);
  if(!assembled){consumeError(assembled.takeError());return {};}
  auto &object=*assembled->getBinary();std::optional<object::SectionRef> code;
  for(auto section:object.sections()) {
    auto name=section.getName();if(!name){consumeError(name.takeError());return {};}
    auto flags=object::ELFSectionRef(section).getFlags();
    if(*name==".text") {
      if(code || !(flags & ELF::SHF_EXECINSTR) || (flags & ELF::SHF_WRITE))return {};
      code=section;
    } else if(section.getSize() && (flags & (ELF::SHF_ALLOC|ELF::SHF_EXECINSTR)))return {};
  }
  if(!code)return {};
  auto contents=code->getContents();if(!contents){consumeError(contents.takeError());return {};}
  asm_lifter::ObjectDecoder decoder;MCInst instruction;uint64_t bytes=0;
  if(contents->size()!=5 || !decoder.decode(arrayRefFromStringRef(*contents),0,instruction,bytes) ||
     bytes!=5 || decoder.opcodes->getName(instruction.getOpcode())!="CALL64pcrel32")return {};
  std::optional<std::string> target;
  for(auto section:object.sections()) {
    auto relocated=section.getRelocatedSection();
    if(!relocated){consumeError(relocated.takeError());return {};}
    for(auto relocation:section.relocations()) {
      auto symbol=relocation.getSymbol();
      if(target || *relocated==object.section_end() || **relocated!=*code ||
         relocation.getOffset()!=1 || symbol==object.symbol_end() ||
         (relocation.getType()!=ELF::R_X86_64_PLT32 && relocation.getType()!=ELF::R_X86_64_PC32))return {};
      auto name=symbol->getName();auto residence=symbol->getSection();
      auto addend=object::ELFRelocationRef(relocation).getAddend();
      if(!name){consumeError(name.takeError());return {};}
      if(!residence){consumeError(residence.takeError());return {};}
      if(!addend){consumeError(addend.takeError());return {};}
      if(*residence!=object.section_end() || *addend!=-4)return {};
      target=name->str();
    }
  }
  return target;
}
} // namespace ebpfos
