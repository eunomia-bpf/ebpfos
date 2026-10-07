// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_object.h"

namespace asm_lifter {
struct SectionLocation {
  object::SectionRef section;
  uint64_t offset=0;
  bool operator==(const SectionLocation &other) const {
    return section==other.section && offset==other.offset;
  }
};
struct LinuxSectionRecord {
  std::string kind;
  SectionLocation original,replacement;
  uint64_t keyOffset=0;
  object::SectionRef keySection;
  uint32_t data=0;
  unsigned originalLength=0,replacementLength=0;
};
// Resolve the relative fields of Linux's packed records. ET_REL coordinates
// include the target section; a section-relative offset alone is ambiguous.
inline Expected<SectionLocation> relativeSectionField(
    const object::ObjectFile &file,object::SectionRef section,uint64_t field,
    unsigned width) {
  for (auto relocationSection:file.sections()) {
    auto relocated=relocationSection.getRelocatedSection();
    if (!relocated) return relocated.takeError();
    if (*relocated==file.section_end() || **relocated!=section) continue;
    for (auto relocation:relocationSection.relocations()) {
      if (relocation.getOffset()!=field) continue;
      if (relocation.getType()!=(width==4?2U:24U)) // R_X86_64_PC32/PC64
        return createStringError(inconvertibleErrorCode(),"unexpected Linux relative-field relocation");
      auto symbol=relocation.getSymbol();
      if (symbol==file.symbol_end())
        return createStringError(inconvertibleErrorCode(),"Linux section field has no symbol");
      auto target=symbol->getSection();if (!target) return target.takeError();
      if (*target==file.section_end())
        return createStringError(inconvertibleErrorCode(),"Linux section field has an undefined target");
      auto addend=object::ELFRelocationRef(relocation).getAddend();
      if (!addend) return addend.takeError();
      int64_t offset=cantFail(symbol->getAddress())-(*target)->getAddress()+*addend;
      if (offset<0 || uint64_t(offset)>(*target)->getSize())
        return createStringError(inconvertibleErrorCode(),"Linux section field is outside its target section");
      return SectionLocation{**target,uint64_t(offset)};
    }
  }
  auto contents=section.getContents();if (!contents) return contents.takeError();
  if (field>contents->size() || width>contents->size()-field)
    return createStringError(inconvertibleErrorCode(),"truncated Linux section field");
  const auto *bytes=reinterpret_cast<const uint8_t *>(contents->data()+field);
  int64_t relative=width==4?int32_t(support::endian::read32le(bytes)):
      int64_t(support::endian::read64le(bytes));
  uint64_t address=section.getAddress()+field+relative;
  if (file.isRelocatableObject()) {
    int64_t offset=int64_t(field)+relative;
    if (offset>=0 && uint64_t(offset)<=section.getSize())
      return SectionLocation{section,uint64_t(offset)};
  } else for (auto target:file.sections()) {
    if (address>=target.getAddress() && address-target.getAddress()<target.getSize())
      return SectionLocation{target,address-target.getAddress()};
  }
  return createStringError(inconvertibleErrorCode(),"unresolved Linux relative section field");
}
inline Expected<std::vector<LinuxSectionRecord>> readLinuxSections(const object::ObjectFile &file) {
  std::vector<LinuxSectionRecord> records;
  for (auto section:file.sections()) {
    StringRef name=cantFail(section.getName());
    unsigned stride=name==".altinstructions"?14:name=="__ex_table"?12:name=="__jump_table"?16:0;
    if (!stride) continue;
    auto contents=section.getContents();if (!contents) return contents.takeError();
    if (contents->size()%stride)
      return createStringError(inconvertibleErrorCode(),"partial Linux section record");
    for (uint64_t offset=0;offset<contents->size();offset+=stride) {
      auto original=relativeSectionField(file,section,offset,4);
      if (!original) return original.takeError();
      auto replacement=relativeSectionField(file,section,offset+4,4);
      if (!replacement) return replacement.takeError();
      LinuxSectionRecord record;record.kind=name.str();
      record.original=*original;record.replacement=*replacement;
      const auto *bytes=reinterpret_cast<const uint8_t *>(contents->data()+offset);
      if (stride==16) {
        auto key=relativeSectionField(file,section,offset+8,8);
        if (!key) return key.takeError();
        record.keySection=key->section;record.keyOffset=key->offset;
      } else record.data=support::endian::read32le(bytes+8);
      if (stride==14) {record.originalLength=bytes[12];record.replacementLength=bytes[13];}
      records.push_back(record);
    }
  }
  return records;
}
using MachineFeatures=std::map<unsigned,bool>;
inline Expected<MachineFeatures> readMachineFeatures(StringRef path) {
  std::ifstream file(path.str());
  if (!file) return createStringError(inconvertibleErrorCode(),"cannot read machine features");
  MachineFeatures features;std::string line;
  while (std::getline(file,line)) {
    if (line.empty() || line[0]=='#') continue;
    std::istringstream row(line);unsigned bit,value;
    if (!(row>>bit>>value) || value>1 || !features.emplace(bit,bool(value)).second)
      return createStringError(inconvertibleErrorCode(),"invalid machine feature row");
  }
  return features;
}
struct AlternativePatch {
  SectionLocation original,replacement;
  unsigned length=0,replacementLength=0;
  uint32_t featureFlags=0;
};
inline Expected<std::vector<AlternativePatch>> selectAlternatives(
    ArrayRef<LinuxSectionRecord> records,object::SectionRef section,uint64_t start,
    uint64_t length,const MachineFeatures *features) {
  std::vector<AlternativePatch> patches;
  // Same-site records are consecutive, as in alternative.c: max original
  // span, and the last eligible replacement wins (including nested padding).
  for (unsigned i=0;i<records.size();) {
    const auto &first=records[i];unsigned end=i+1;
    if (first.kind!=".altinstructions") {++i;continue;}
    while (end<records.size() && records[end].kind==first.kind && records[end].original==first.original) ++end;
    if (first.original.section!=section || first.original.offset<start || first.original.offset>=start+length) {i=end;continue;}
    if (!features) return createStringError(inconvertibleErrorCode(),"configured machine features required for alternatives");
    unsigned span=0;const LinuxSectionRecord *chosen=nullptr;
    for (;i<end;++i) {
      const auto &record=records[i];span=std::max(span,record.originalLength);
      unsigned feature=record.data&0xffff,flags=record.data>>16;
      auto value=features->find(feature);
      if (value==features->end())
        return createStringError(inconvertibleErrorCode(),"missing configured feature %u",feature);
      if (flags&~3U) return createStringError(inconvertibleErrorCode(),"unknown alternative flags");
      if (value->second!=bool(flags&1U)) chosen=&record; // ALT_FLAG_NOT
    }
    if (span>start+length-first.original.offset)
      return createStringError(inconvertibleErrorCode(),"alternative crosses function extent");
    if (!chosen) continue;
    if ((chosen->data>>16)&2U)
      return createStringError(inconvertibleErrorCode(),"ALT_FLAG_DIRECT_CALL requires typed target binding");
    if (chosen->replacementLength>span)
      return createStringError(inconvertibleErrorCode(),"alternative replacement exceeds original span");
    patches.push_back({first.original,chosen->replacement,span,chosen->replacementLength,chosen->data});
  }
  llvm::sort(patches,[](const auto &left,const auto &right){return left.original.offset<right.original.offset;});
  uint64_t end=start;
  for (const auto &patch:patches) {
    if (patch.original.offset<end)
      return createStringError(inconvertibleErrorCode(),"overlapping alternative sites");
    end=patch.original.offset+patch.length;
  }
  return patches;
}
} // namespace asm_lifter
