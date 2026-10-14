// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Object/ELFObjectFile.h"
#include <map>
#include <string>
namespace ebpfos::native_set {
// Resolve file-local allocation identity once per compiler invocation. C
// visibility changes no lifetime, but duplicate ELF names cannot be bound
// through a name-based typed ksym. Keep the existing extent/section checks.
class StaticDataIdentities {
  struct Entry { unsigned count=0; uint64_t bytes=0; bool valid=false; };
  std::map<std::string,Entry> symbols;
  bool valid=false;
public:
  explicit StaticDataIdentities(const char *path) {
    using namespace llvm;
    if(!path || !*path)return;
    auto image=object::ObjectFile::createObjectFile(path);
    if(!image){consumeError(image.takeError());return;}
    auto *elf=dyn_cast<object::ELFObjectFileBase>(image->getBinary());
    if(!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN))return;
    for(auto symbol:elf->symbols()) {
      auto name=symbol.getName();
      if(!name){consumeError(name.takeError());return;}
      auto &entry=symbols[name->str()];++entry.count;
      object::ELFSymbolRef native(symbol);
      auto section=symbol.getSection();
      if(!section){consumeError(section.takeError());return;}
      entry.bytes=native.getSize();
      if(native.getBinding()!=ELF::STB_LOCAL || native.getELFType()!=ELF::STT_OBJECT ||
          *section==elf->section_end())continue;
      auto flags=object::ELFSectionRef(**section).getFlags();
      entry.valid=(flags&ELF::SHF_ALLOC) && !(flags&(ELF::SHF_TLS|ELF::SHF_EXECINSTR));
    }
    valid=true;
  }
  bool contains(llvm::StringRef name,uint64_t bytes)const {
    auto found=symbols.find(name.str());
    return valid && bytes && found!=symbols.end() && found->second.count==1 &&
        found->second.valid && found->second.bytes==bytes;
  }
};
inline bool uniqueStaticDataIdentity(const char *path,llvm::StringRef name,uint64_t bytes) {
  return StaticDataIdentities(path).contains(name,bytes);
}
} // namespace ebpfos::native_set
