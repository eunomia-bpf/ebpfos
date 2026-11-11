// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/StringRef.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDataExtractor.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFUnit.h"
#include "llvm/Object/ObjectFile.h"
#include <array>
#include <cstdint>
#include <map>
#include <memory>
#include <optional>
#include <string>

namespace ebpfos::native_set {
// The Native image and its DWARF reader, opened once per compiler invocation
// and shared by every reader of that image. The context keeps the DIE trees
// it has parsed; readers only query them.
struct NativeDwarfImage {
  llvm::object::OwningBinary<llvm::object::ObjectFile> file;
  std::unique_ptr<llvm::DWARFContext> context;
  // A unit's line table as DWARFContext::getLineTableForUnit finds it, with
  // only its prologue (file names, directories, checksums) decoded: readers
  // of source-file identities never use the row program. nullptr where that
  // lookup finds no table or the prologue does not parse.
  const llvm::DWARFDebugLine::LineTable *prologue(llvm::DWARFUnit *unit) {
    using namespace llvm;
    auto root=unit->getUnitDIE();
    if(!root)return nullptr;
    auto offset=dwarf::toSectionOffset(root.find(dwarf::DW_AT_stmt_list));
    if(!offset)return nullptr;
    uint64_t start=*offset+unit->getLineTableOffset();
    auto [entry,fresh]=prologues.try_emplace(start);
    if(!fresh || start>=unit->getLineSection().Data.size())return entry->second.get();
    DWARFDataExtractor data(context->getDWARFObj(),unit->getLineSection(),
        context->isLittleEndian(),unit->getAddressByteSize());
    auto table=std::make_unique<DWARFDebugLine::LineTable>();
    if(auto error=table->Prologue.parse(data,&start,context->getWarningHandler(),*context,unit)) {
      context->getWarningHandler()(std::move(error));
      return nullptr;
    }
    entry->second=std::move(table);
    return entry->second.get();
  }
private:
  std::map<uint64_t,std::unique_ptr<llvm::DWARFDebugLine::LineTable>> prologues;
};
// nullptr when the image is not an object file.
inline NativeDwarfImage *nativeDwarfImage(const char *path) {
  static std::map<std::string,std::unique_ptr<NativeDwarfImage>> images;
  auto [entry,fresh]=images.try_emplace(path ? path : "");
  if(fresh) {
    auto object=llvm::object::ObjectFile::createObjectFile(entry->first);
    if(!object)llvm::consumeError(object.takeError());
    else {
      entry->second=std::make_unique<NativeDwarfImage>();
      entry->second->file=std::move(*object);
      entry->second->context=llvm::DWARFContext::create(*entry->second->file.getBinary(),
          llvm::DWARFContext::ProcessDebugRelocations::Process,nullptr,"",llvm::WithColor::defaultErrorHandler,
          llvm::WithColor::defaultWarningHandler,/*ThreadSafe=*/true);
    }
  }
  return entry->second.get();
}
// A line-table file's checksum identity is its MD5 digest in lowercase hex
// (MD5Result::digest()). These are the digest bytes of such a spelling, so
// a file entry matches a spelling exactly when its checksum bytes are equal.
inline std::optional<std::array<uint8_t,16>> md5Digest(llvm::StringRef text) {
  if(text.size()!=32)return {};
  std::array<uint8_t,16> digest{};
  for(unsigned i=0;i<32;++i) {
    char c=text[i];
    unsigned value=c>='0' && c<='9' ? c-'0' : c>='a' && c<='f' ? c-'a'+10 : 16;
    if(value==16)return {};
    digest[i/2]|=i%2 ? value : value<<4;
  }
  return digest;
}
} // namespace ebpfos::native_set
