// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_sections.h"

namespace asm_lifter {
struct RuntimePatchSite {
  SectionLocation immediate;
  std::string group;
};

// These PC-relative records patch instruction immediates at boot. They do
// not make the assembly-time value a constant of the running kernel.
// Linked images merge the records into init data; retain the group extents
// from their linker symbols as well as named sections in relocatable input.
inline Expected<std::vector<RuntimePatchSite>> readRuntimePatchSites(
    const object::ObjectFile &file) {
  std::vector<RuntimePatchSite> sites;
  auto group=[](StringRef name) {
    return (name.starts_with("runtime_ptr_") && name.size()>12) ||
           (name.starts_with("runtime_shift_") && name.size()>14);
  };
  auto append=[&](object::SectionRef section,uint64_t begin,uint64_t end,
                  StringRef name)->Error {
    if (end<begin || end>section.getSize() || (end-begin)%4)
      return createStringError(inconvertibleErrorCode(),"partial runtime-constant patch record");
    for (uint64_t offset=begin;offset<end;offset+=4) {
      auto site=relativeSectionField(file,section,offset,4);
      if (!site) return site.takeError();
      if (site->offset>=site->section.getSize())
        return createStringError(inconvertibleErrorCode(),"runtime-constant patch outside instruction section");
      sites.push_back({*site,name.str()});
    }
    return Error::success();
  };
  for (auto section:file.sections()) {
    auto name=section.getName();if (!name) return name.takeError();
    if (!group(*name)) continue;
    auto elf=object::ELFSectionRef(section);
    if (elf.getType()!=ELF::SHT_PROGBITS || elf.getFlags()!=ELF::SHF_ALLOC)
      return createStringError(inconvertibleErrorCode(),"invalid runtime-constant patch section");
    if (auto error=append(section,0,section.getSize(),*name)) return std::move(error);
  }
  if (file.isRelocatableObject()) return sites;
  std::map<std::string,object::SymbolRef> stops;
  for (auto symbol:file.symbols()) {
    auto name=symbol.getName();if (!name) return name.takeError();
    if (name->starts_with("__stop_runtime_")) stops.emplace(name->str(),symbol);
  }
  for (auto symbol:file.symbols()) {
    auto name=symbol.getName();if (!name) return name.takeError();
    if (!name->consume_front("__start_") || !group(*name)) continue;
    auto stop=stops.find("__stop_"+name->str());
    if (stop==stops.end())
      return createStringError(inconvertibleErrorCode(),"runtime-constant patch group has no end");
    auto section=symbol.getSection(),endSection=stop->second.getSection();
    if (!section) return section.takeError();
    if (!endSection) return endSection.takeError();
    if (*section==file.section_end() || *endSection!=*section)
      return createStringError(inconvertibleErrorCode(),"runtime-constant patch group crosses sections");
    auto begin=symbol.getAddress(),end=stop->second.getAddress();
    if (!begin) return begin.takeError();
    if (!end) return end.takeError();
    if (*begin<(*section)->getAddress() || *end<(*section)->getAddress())
      return createStringError(inconvertibleErrorCode(),"runtime-constant patch group outside section");
    if (auto error=append(**section,*begin-(*section)->getAddress(),
        *end-(*section)->getAddress(),*name)) return std::move(error);
  }
  return sites;
}
} // namespace asm_lifter
