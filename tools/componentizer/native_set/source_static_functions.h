// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../native_import_names.h"
#include "kernel_symbol_addresses.h"
#include "native_dwarf_image.h"
#include "llvm/ADT/StringSet.h"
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
  using Key=std::tuple<std::string,unsigned,std::string,std::string>;
  auto key=[](const DISubprogram *scope)->std::optional<Key> {
    auto *file=scope?scope->getFile():nullptr;
    auto checksum=file?file->getChecksum():std::nullopt;
    if(!scope || scope->getName().empty() || !scope->getLine() || !checksum ||
        checksum->Kind!=DIFile::CSK_MD5)return {};
    return Key{checksum->Value.str(),scope->getLine(),scope->getName().str(),""};
  };
  std::set<Key> requested;
  for(Function &function:module)
    if(function.isDeclaration() && !function.isIntrinsic())
      if(auto source=key(function.getSubprogram()))requested.insert(*source);
  // A scalar address has no callable prototype. Only its original defining
  // unit, file, line and C name can identify it in a DWARF 4 image.
  std::map<GlobalVariable *,Key> retained;
  std::set<std::string> units;
  StringSet<> missing,stems;
  auto numbered=[](StringRef target,StringRef name) {
    auto [stem,number]=target.rsplit('.');
    return stem==name && !number.empty() && number.find_first_not_of("0123456789")==StringRef::npos;
  };
  if(const char *input=std::getenv("EBPFOS_RETAINED_ADDRESSES")) {
    auto parsed=json::parse(input);
    if(!parsed)consumeError(parsed.takeError());
    else if(auto *records=parsed->getAsObject())for(auto &entry:*records) {
      auto *global=module.getNamedGlobal(entry.first);
      auto *record=entry.second.getAsObject();
      if(!global || !record || !global->isDeclaration() || !global->getValueType()->isIntegerTy(8) ||
         global->getSection()!=".ksyms" || global->getName()!=nativeFunctionAddressName(nativeImportTarget(*global)))continue;
      auto unit=record->getString("unit"),file=record->getString("file"),name=record->getString("name");
      auto line=record->getInteger("line");
      if(!unit || !file || !name || name->empty() || !line || *line<=0 || *line>UINT32_MAX ||
         !sys::path::is_absolute(*file) || !sys::path::is_absolute(*unit) ||
         !numbered(nativeImportTarget(*global),*name))continue;
      Key source{file->str(),unsigned(*line),name->str(),unit->str()};
      retained.emplace(global,source);requested.insert(source);units.insert(unit->str());
      missing.insert(nativeImportTarget(*global));stems.insert(*name);
    }
  }
  if(requested.empty() || !image || !*image)return 0;
  std::set<std::string> requestedFiles;
  for(const auto &source:requested)requestedFiles.insert(std::get<0>(source));
  auto *native=nativeDwarfImage(image);
  if(!native)return 0;
  auto *object=&native->file;
  std::map<std::string,uint64_t> symbols;
  std::map<uint64_t,std::set<std::string>> addresses;
  StringSet<> local;
  bool symbolsRead=false;
  auto readSymbols=[&] {
    if(symbolsRead)return;
    symbolsRead=true;
    for(auto symbol:object->getBinary()->symbols()) {
      if(!missing.empty()) {
        auto name=symbol.getName();
        if(!name)consumeError(name.takeError());
        else missing.erase(*name);
      }
      auto type=symbol.getType();
      if(!type){consumeError(type.takeError());continue;}
      if(*type!=object::SymbolRef::ST_Function)continue;
      auto name=symbol.getName();auto address=symbol.getAddress();
      if(!name || !address) {
        if(!name)consumeError(name.takeError());
        if(!address)consumeError(address.takeError());
        continue;
      }
      bool unique=symbols.emplace(name->str(),*address).second;
      addresses[*address].insert(name->str());
      if(stems.contains(name->rsplit('.').first)) {
        if(!unique){local.erase(*name);continue;}
        auto flags=symbol.getFlags();
        if(!flags)consumeError(flags.takeError());
        else if(!(*flags & (object::SymbolRef::SF_Global | object::SymbolRef::SF_Undefined)))
          local.insert(*name);
      }
    }
  };
  std::set<std::array<uint8_t,16>> requestedDigests;
  for(const auto &file:requestedFiles)if(auto digest=md5Digest(file))requestedDigests.insert(*digest);
  auto &context=native->context;
  std::map<Key,std::set<std::string>> matches;
  std::set<Key> unresolved;
  for(auto &unit:context->compile_units()) {
    auto *line=native->prologue(unit.get());
    if(!line)continue;
    std::string origin;
    if(!line->Prologue.ContentTypes.HasMD5) {
      if(units.empty())continue;
      auto *file=unit->getUnitDIE().getName(DINameKind::ShortName);
      auto *dir=unit->getCompilationDir();
      if(!file || !dir)continue;
      origin=sourceFilePath(dir,file);
      if(!units.count(origin))continue;
    }
    // No declaration key can match a file absent from this line table.
    // Leave unrelated compilation units' DIE trees lazy in LLVM.
    if(origin.empty() && std::none_of(line->Prologue.FileNames.begin(),line->Prologue.FileNames.end(),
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
          std::string identity;
          if(origin.empty())identity=line->Prologue.getFileNameEntry(*file).Checksum.digest().str().str();
          else line->getFileNameByIndex(*file,unit->getCompilationDir(),
              DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath,identity);
          Key source{identity,unsigned(*number),name,origin};
          if(requested.count(source)) {
            readSymbols();
            uint64_t low,high,section;
            auto *linkage=die.getName(DINameKind::LinkageName);
            auto found=linkage?symbols.find(linkage):symbols.end();
            if(die.getLowAndHighPC(low,high,section)) {
              if(!origin.empty() && (found==symbols.end() || found->second!=low ||
                  !local.contains(found->first) || !numbered(found->first,name) || addresses[low].size()!=1))
                unresolved.insert(source);
              else if(found!=symbols.end() && found->second==low)
                matches[source].insert(found->first);
              else if(auto at=addresses.find(low);at!=addresses.end() && at->second.size()==1)
                matches[source].insert(*at->second.begin());
              else unresolved.insert(source);
            } else {
              // A compiler may emit an abstract description for inlined
              // uses beside the out-of-line definition. Only the latter
              // supplies an address. Keep incomplete code ranges ambiguous.
              auto inlining=dwarf::toUnsigned(die.find(dwarf::DW_AT_inline));
              if(origin.empty() ||
                 (inlining!=dwarf::DW_INL_inlined && inlining!=dwarf::DW_INL_declared_inlined) ||
                 die.find(dwarf::DW_AT_low_pc) || die.find(dwarf::DW_AT_high_pc) ||
                 die.find(dwarf::DW_AT_entry_pc) || die.find(dwarf::DW_AT_ranges))
                unresolved.insert(source);
            }
          }
        }
      }
      for(auto child:die.children())visit(child);
    };
    visit(unit->getUnitDIE(false));
  }
  unsigned changed=0;
  for(auto &[global,source]:retained) {
    auto found=matches.find(source);
    if(found==matches.end() || found->second.size()!=1 || unresolved.count(source) ||
       !missing.contains(nativeImportTarget(*global)))continue;
    const auto &actual=*found->second.begin();
    auto name=nativeFunctionAddressName(actual);
    SmallVector<DIGlobalVariableExpression *,1> descriptions;
    global->getDebugInfo(descriptions);
    if(module.getNamedValue(name) || descriptions.size()!=1)continue;
    auto *old=descriptions.front()->getVariable();
    if(old->getAnnotations().size()!=1 || !nativeImportAnnotation(old->getRawAnnotations()))continue;
    auto &ctx=module.getContext();
    auto *tag=MDTuple::get(ctx,{MDString::get(ctx,"btf_decl_tag"),MDString::get(ctx,"ksym:name:"+actual)});
    auto *revised=DIGlobalVariable::getDistinct(ctx,old->getScope(),name,name,old->getFile(),
        old->getLine(),old->getType(),old->isLocalToUnit(),old->isDefinition(),
        old->getStaticDataMemberDeclaration(),old->getTemplateParams(),old->getAlignInBits(),MDTuple::get(ctx,{tag}));
    descriptions.front()->replaceOperandWith(0,revised);
    global->setName(name);++changed;
  }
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
