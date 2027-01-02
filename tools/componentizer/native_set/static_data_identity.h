// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/ADT/StringMap.h"
#include "llvm/Object/ELFObjectFile.h"
#include <algorithm>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <vector>
namespace ebpfos::native_set {
struct StaticAllocation { std::string name,section; uint64_t offset,bytes; };
// Resolve file-local allocation identity once per compiler invocation. C
// visibility changes no lifetime, but duplicate ELF names cannot be bound
// through a name-based typed ksym. Keep the existing extent/section checks.
class StaticDataIdentities {
  struct Entry { unsigned count=0,binding=0; uint64_t bytes=0,address=0,offset=0,sectionIndex=0; std::string section; bool valid=false,allocated=false; };
  llvm::StringMap<Entry> symbols;
  struct Area { unsigned count=0; uint64_t bytes=0; bool allocated=false; };
  std::map<std::string,Area> areas;
  struct Interval { std::string name; uint64_t address,bytes,sectionIndex; std::string section; uint64_t offset; };
  std::vector<Interval> intervals;
  std::map<uint64_t,std::vector<std::string>> localAddresses;
  bool valid=false,staticSymbols=false,relocatable=false;
public:
  explicit StaticDataIdentities(const char *path) {
    using namespace llvm;
    if(!path || !*path)return;
    auto image=object::ObjectFile::createObjectFile(path);
    if(!image){consumeError(image.takeError());return;}
    auto *elf=dyn_cast<object::ELFObjectFileBase>(image->getBinary());
    if(!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN &&
        elf->getEType()!=ELF::ET_REL))return;
    for(auto section:elf->sections()) {
      auto name=section.getName();
      if(!name){consumeError(name.takeError());return;}
      auto &area=areas[name->str()];++area.count;area.bytes=section.getSize();
      auto flags=object::ELFSectionRef(section).getFlags();
      if(object::ELFSectionRef(section).getType()==ELF::SHT_SYMTAB && section.getSize())
        staticSymbols=true;
      area.allocated=(flags&ELF::SHF_ALLOC) && !(flags&(ELF::SHF_TLS|ELF::SHF_EXECINSTR));
    }
    for(auto symbol:elf->symbols()) {
      auto name=symbol.getName();
      if(!name){consumeError(name.takeError());return;}
      auto &entry=symbols[*name];++entry.count;
      object::ELFSymbolRef native(symbol);
      entry.binding=native.getBinding();
      unsigned kind=native.getELFType();
      auto address=symbol.getAddress();
      if(!address){consumeError(address.takeError());return;}
      entry.address=*address;
      auto section=symbol.getSection();
      if(!section){consumeError(section.takeError());return;}
      entry.bytes=native.getSize();
      if((kind!=ELF::STT_OBJECT && kind!=ELF::STT_NOTYPE) ||
          *section==elf->section_end())continue;
      auto flags=object::ELFSectionRef(**section).getFlags();
      auto sectionName=(**section).getName();
      if(!sectionName){consumeError(sectionName.takeError());return;}
      entry.section=sectionName->str();
      entry.sectionIndex=(**section).getIndex();
      uint64_t start=(**section).getAddress(),size=(**section).getSize();
      if(*address<start || *address-start>size || entry.bytes>size-(*address-start))continue;
      entry.offset=*address-start;
      entry.allocated=(flags&ELF::SHF_ALLOC) && !(flags&(ELF::SHF_TLS|ELF::SHF_EXECINSTR)) &&
          (kind==ELF::STT_OBJECT || !entry.bytes);
      entry.valid=entry.allocated && kind==ELF::STT_OBJECT && native.getBinding()==ELF::STB_LOCAL;
      if(entry.allocated && kind==ELF::STT_OBJECT && entry.bytes)intervals.push_back({name->str(),entry.address,entry.bytes,entry.sectionIndex,entry.section,entry.offset});
    }
    // Each address keeps its names in name order.
    for(const auto &item:symbols)
      if(const auto &entry=item.second;entry.valid && entry.count==1 && entry.bytes)
        localAddresses[entry.address].push_back(item.first().str());
    for(auto &[address,names]:localAddresses)std::sort(names.begin(),names.end());
    // Object offsets are not absolute addresses. They can establish a named
    // allocation in its section, while address-based queries need a link.
    relocatable=elf->getEType()==ELF::ET_REL;valid=!relocatable;
  }
  // Exact resident storage can distinguish same-named local ELF objects.
  // This grants no typed ksym permission or representation compatibility.
  std::optional<StaticAllocation> storageAt(llvm::object::SectionedAddress where)const {
    if(!valid && !relocatable)return {};
    std::optional<StaticAllocation> result;
    for(const auto &entry:intervals)
      if(entry.address==where.Address && (!relocatable || entry.sectionIndex==where.SectionIndex)) {
        if(result)return {};
        result=StaticAllocation{entry.name,entry.section,entry.offset,entry.bytes};
      }
    return result;
  }
  bool contains(llvm::StringRef name,uint64_t bytes)const {
    auto found=symbols.find(name);
    return valid && bytes && found!=symbols.end() && found->second.count==1 &&
        found->second.valid && found->second.bytes==bytes;
  }
  // A stripped image supplies no usable inventory of local names. Keep an
  // absent name distinct from a present but ambiguous or changed allocation.
  bool absent(llvm::StringRef name)const {
    return valid && staticSymbols && !name.empty() && symbols.find(name)==symbols.end();
  }
  // A zero-sized strong linker symbol can name one complete allocation,
  // rather than a new object. Require the actual ELF base, extent, section
  // and unique backing object; never infer an interior/subobject alias.
  std::optional<StaticAllocation> linkerAlias(llvm::StringRef name,uint64_t bytes,uint64_t alignment=1)const {
    using namespace llvm;
    auto found=symbols.find(name);
    if(!valid || !bytes || found==symbols.end())return {};
    const auto &alias=found->second;
    if(!alignment || alias.address%alignment || alias.count!=1 || alias.binding!=ELF::STB_GLOBAL || alias.bytes ||
        !alias.allocated ||
        StringRef(alias.section).starts_with(".init") || StringRef(alias.section).starts_with(".exit") ||
        StringRef(alias.section).contains("percpu"))return {};
    std::optional<StaticAllocation> result;
    for(const auto &item:symbols) {
      llvm::StringRef target=item.first();const Entry &entry=item.second;
      // Positive allocated extents are OBJECTs; zero extents may also be
      // NOTYPE labels. Keep that distinction without changing Entry's layout.
      if(!entry.allocated || !entry.bytes ||
          entry.address!=alias.address || entry.section!=alias.section)continue;
      if(result || entry.count!=1 || entry.bytes!=bytes ||
          (entry.binding!=ELF::STB_LOCAL && entry.binding!=ELF::STB_GLOBAL))return {};
      auto object=namedAllocation(target,bytes);
      if(!object)return {};
      result=std::move(object);
    }
    return result;
  }
  bool matches(llvm::StringRef name,llvm::StringRef section,uint64_t offset,uint64_t bytes)const {
    auto found=symbols.find(name);
    return contains(name,bytes) && found->second.section==section && found->second.offset==offset;
  }
  bool sectionExtent(llvm::StringRef name,uint64_t &bytes)const {
    auto found=areas.find(name.str());
    if(!valid || found==areas.end() || found->second.count!=1 ||
        !found->second.allocated || !found->second.bytes)return false;
    bytes=found->second.bytes;return true;
  }
  // Retained BTF keeps nominal IDs, but a subsequent native link can move
  // allocations within a section. Resolve coordinates from the actual ELF.
  bool location(llvm::StringRef name,llvm::StringRef section,uint64_t bytes,uint64_t &offset)const {
    auto found=symbols.find(name);
    if(!valid || !bytes || found==symbols.end() || found->second.count!=1 ||
        !found->second.allocated || found->second.bytes!=bytes ||
        found->second.section!=section)return false;
    offset=found->second.offset;return true;
  }
  std::optional<StaticAllocation> namedAllocation(llvm::StringRef name,uint64_t bytes)const {
    auto found=symbols.find(name);
    if((!valid && !relocatable) || !bytes || found==symbols.end() || found->second.count!=1 ||
        !found->second.allocated || found->second.bytes!=bytes)return {};
    auto &entry=found->second;
    for(auto &other:intervals)
      if(other.name!=name && (!relocatable || other.sectionIndex==entry.sectionIndex) &&
          entry.address<other.address+other.bytes &&
          other.address<entry.address+bytes)return {};
    return StaticAllocation{name.str(),entry.section,entry.offset,bytes};
  }
  std::optional<StaticAllocation> namedAllocation(llvm::StringRef name)const {
    auto found=symbols.find(name);
    if(found==symbols.end())return {};
    return namedAllocation(name,found->second.bytes);
  }
  std::optional<StaticAllocation> externalAllocation(llvm::StringRef name,uint64_t bytes,
      uint64_t alignment=1)const {
    auto found=symbols.find(name);
    if(!valid || !bytes || !alignment || found==symbols.end() || found->second.count!=1 ||
        found->second.address%alignment ||
        found->second.binding!=llvm::ELF::STB_GLOBAL || !found->second.allocated ||
        found->second.bytes!=bytes)return {};
    auto &entry=found->second;
    // A local linker alias with identical bounds names these same bytes.
    // Publish only the strong external object; partial overlaps and other
    // exported or weak identities cannot establish one allocation.
    for(auto &other:intervals)if(other.name!=name && entry.address<other.address+other.bytes &&
        other.address<entry.address+bytes) {
      auto alias=symbols.find(other.name);
      if(other.address!=entry.address || other.bytes!=bytes || alias==symbols.end() ||
          alias->second.count!=1 || alias->second.binding!=llvm::ELF::STB_LOCAL)return {};
    }
    return StaticAllocation{name.str(),entry.section,entry.offset,bytes};
  }
  std::optional<StaticAllocation> externalAllocation(llvm::StringRef name)const {
    auto found=symbols.find(name);
    if(found==symbols.end())return {};
    return externalAllocation(name,found->second.bytes);
  }
  std::optional<StaticAllocation> allocationAt(llvm::object::SectionedAddress where,uint64_t bytes)const {
    if((!valid && !relocatable) || !bytes)return {};
    uint64_t address=where.Address;
    std::optional<StaticAllocation> result;
    auto found=localAddresses.find(address);if(found==localAddresses.end())return {};
    for(auto &name:found->second)if(auto &entry=symbols.at(name);entry.bytes==bytes &&
        (!relocatable || entry.sectionIndex==where.SectionIndex)) {
      if(result)return {};
      result=StaticAllocation{name,entry.section,entry.offset,bytes};
    }
    if(result)for(auto &other:intervals)
      if(other.name!=result->name && (!relocatable || other.sectionIndex==where.SectionIndex) &&
          address<other.address+other.bytes &&
          other.address<address+bytes)return {};
    return result;
  }
  std::optional<StaticAllocation> allocationAt(llvm::object::SectionedAddress where)const {
    if(!valid && !relocatable)return {};
    auto found=localAddresses.find(where.Address);
    if(found==localAddresses.end())return {};
    const Entry *entry=nullptr;
    for(auto &name:found->second)if(auto &candidate=symbols.at(name);
        !relocatable || candidate.sectionIndex==where.SectionIndex) {
      if(entry)return {};
      entry=&candidate;
    }
    if(!entry)return {};
    // Resolve the actual ELF extent, retaining the existing identity and
    // overlap checks. The caller must separately prove its storage layout.
    return allocationAt(where,entry->bytes);
  }
  std::optional<StaticAllocation> allocationAt(uint64_t address,uint64_t bytes)const {
    return allocationAt(llvm::object::SectionedAddress{address},bytes);
  }
  std::optional<StaticAllocation> allocationAt(uint64_t address)const {
    return allocationAt(llvm::object::SectionedAddress{address});
  }
  bool readonlyAfterInit(llvm::StringRef name,uint64_t bytes)const {
    auto first=symbols.find("__start_ro_after_init"),last=symbols.find("__end_ro_after_init");
    auto object=symbols.find(name);
    if(!valid || !bytes || first==symbols.end() || last==symbols.end() || object==symbols.end() ||
        first->second.count!=1 || last->second.count!=1 || object->second.count!=1 ||
        !object->second.allocated || object->second.bytes!=bytes)return false;
    uint64_t start=first->second.address,end=last->second.address,address=object->second.address;
    return start<end && address>=start && address<end && bytes<=end-address;
  }
};
// The table depends on the image alone and is never changed after it is
// built, so every user of one image path in this invocation shares it.
inline const StaticDataIdentities &sharedStaticDataIdentities(const char *path) {
  static std::map<std::string,std::unique_ptr<StaticDataIdentities>> images;
  auto &image=images[path ? path : ""];
  if(!image)image=std::make_unique<StaticDataIdentities>(path);
  return *image;
}
} // namespace ebpfos::native_set
