// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_import_names.h"
#include "native_dwarf_image.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"
#include "llvm/Object/ObjectFile.h"
#include <algorithm>
#include <functional>
#include <map>
#include <set>
#include <tuple>

namespace ebpfos::native_set {
// LTO ordinals belong to one compilation, not to a C declaration. Recover
// the actual ELF spelling through the source declaration and native DWARF.
// An absent or ambiguous match leaves the ordinary unresolved relocation;
// this lookup never rejects a body or changes its prototype or instructions.
inline unsigned bindSourceStaticFunctions(llvm::Module &module,const char *image) {
  using namespace llvm;
  using Key=std::tuple<std::string,unsigned,std::string>;
  auto key=[](const DISubprogram *scope)->std::optional<Key> {
    auto *file=scope?scope->getFile():nullptr;
    auto checksum=file?file->getChecksum():std::nullopt;
    if(!scope || scope->getName().empty() || !scope->getLine() || !checksum ||
        checksum->Kind!=DIFile::CSK_MD5)return {};
    return Key{checksum->Value.str(),scope->getLine(),scope->getName().str()};
  };
  std::set<Key> requested;
  for(Function &function:module)
    if(function.isDeclaration() && !function.isIntrinsic())
      if(auto source=key(function.getSubprogram()))requested.insert(*source);
  if(requested.empty() || !image || !*image)return 0;
  std::set<std::string> requestedFiles;
  for(const auto &source:requested)requestedFiles.insert(std::get<0>(source));
  auto *native=nativeDwarfImage(image);
  if(!native)return 0;
  auto *object=&native->file;
  std::map<std::string,uint64_t> symbols;
  std::map<uint64_t,std::set<std::string>> addresses;
  bool symbolsRead=false;
  auto readSymbols=[&] {
    if(symbolsRead)return;
    symbolsRead=true;
    for(auto symbol:object->getBinary()->symbols()) {
      auto type=symbol.getType();
      if(!type){consumeError(type.takeError());continue;}
      if(*type!=object::SymbolRef::ST_Function)continue;
      auto name=symbol.getName();auto address=symbol.getAddress();
      if(!name || !address) {
        if(!name)consumeError(name.takeError());
        if(!address)consumeError(address.takeError());
        continue;
      }
      symbols.emplace(name->str(),*address);
      addresses[*address].insert(name->str());
    }
  };
  std::set<std::array<uint8_t,16>> requestedDigests;
  for(const auto &file:requestedFiles)if(auto digest=md5Digest(file))requestedDigests.insert(*digest);
  auto &context=native->context;
  std::map<Key,std::set<std::string>> matches;
  std::set<Key> unresolved;
  for(auto &unit:context->compile_units()) {
    auto *line=native->prologue(unit.get());
    if(!line || !line->Prologue.ContentTypes.HasMD5)continue;
    // No declaration key can match a file absent from this line table.
    // Leave unrelated compilation units' DIE trees lazy in LLVM.
    if(std::none_of(line->Prologue.FileNames.begin(),line->Prologue.FileNames.end(),
        [&](const auto &file) {
          return requestedDigests.count(file.Checksum);
        }))continue;
    std::function<void(DWARFDie)> visit=[&](DWARFDie die) {
      if(die.getTag()==dwarf::DW_TAG_subprogram &&
          !dwarf::toUnsigned(die.find(dwarf::DW_AT_declaration),0)) {
        auto file=dwarf::toUnsigned(die.findRecursively({dwarf::DW_AT_decl_file}));
        auto number=dwarf::toUnsigned(die.findRecursively({dwarf::DW_AT_decl_line}));
        auto *name=die.getName(DINameKind::ShortName);
        if(file && number && *number<=UINT32_MAX && name &&
            line->Prologue.hasFileAtIndex(*file)) {
          Key source{line->Prologue.getFileNameEntry(*file).Checksum.digest().str().str(),
              unsigned(*number),name};
          if(requested.count(source)) {
            readSymbols();
            uint64_t low,high,section;
            auto *linkage=die.getName(DINameKind::LinkageName);
            auto found=linkage?symbols.find(linkage):symbols.end();
            if(die.getLowAndHighPC(low,high,section)) {
              if(found!=symbols.end() && found->second==low)
                matches[source].insert(found->first);
              else if(auto at=addresses.find(low);at!=addresses.end() && at->second.size()==1)
                matches[source].insert(*at->second.begin());
              else unresolved.insert(source);
            } else unresolved.insert(source);
          }
        }
      }
      for(auto child:die.children())visit(child);
    };
    visit(unit->getUnitDIE(false));
  }
  unsigned changed=0;
  for(Function &function:module) {
    if(!function.isDeclaration() || function.isIntrinsic())continue;
    auto source=key(function.getSubprogram());if(!source)continue;
    auto found=matches.find(*source);
    if(found==matches.end() || found->second.size()!=1 || unresolved.count(*source))continue;
    const auto &actual=*found->second.begin();
    if(nativeEssentialName(function.getName())==actual || module.getNamedValue(actual))continue;
    auto spelling=nativeImportName(module,actual,function.getFunctionType());
    renameNativeImport(function,spelling,actual);++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
