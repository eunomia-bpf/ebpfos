// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "static_data_identity.h"
#include "program_storage.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"
#include "llvm/DebugInfo/DWARF/DWARFDataExtractor.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/Support/DataExtractor.h"
#include "llvm/Support/Path.h"
#include <functional>
#include <set>
#include <tuple>

namespace ebpfos::native_set {
// Compiler-local symbol suffixes are not C declaration identities. Match only
// a static declaration with its source identity, C name and line,
// including its enclosing function or retained native linkage. Typed binding
// separately checks the allocation, complete BTF/source type and extent.
// Calls, stores and escaping addresses do not change that identity. Their
// ordinary value, access, lifetime and writer checks remain separate.
class SourceStaticVariables {
public:
  using Key=std::tuple<std::string,unsigned,std::string,std::string>;
private:
  const char *path;
  const StaticDataIdentities &allocations;
  struct Declaration {
    std::map<std::string,std::set<llvm::object::SectionedAddress>> instances;
    std::map<std::string,std::set<std::string>> linkageNames;
    std::set<std::string> unresolved;
  };
  std::map<Key,Declaration> addresses;
  std::set<std::string> nativeUnits;
  bool loaded=false;
  static std::optional<std::string> filePath(llvm::StringRef name,llvm::StringRef directory) {
    using namespace llvm;
    if(name.empty())return {};
    SmallString<256> path(name);
    if(!sys::path::is_absolute(path)) {
      path=directory;sys::path::append(path,name);
    }
    if(!sys::path::is_absolute(path))return {};
    sys::path::remove_dots(path,true);return "path:"+path.str().str();
  }
  static std::optional<std::string> sourceFile(llvm::DIFile *file,bool pathIdentity) {
    using namespace llvm;
    if(!file || file->getFilename().empty())return {};
    if(!pathIdentity) {
      auto checksum=file->getChecksum();
      if(!checksum || checksum->Kind!=DIFile::CSK_MD5)return {};
      return checksum->Value.str();
    }
    return filePath(file->getFilename(),file->getDirectory());
  }
  static std::optional<std::string> nativeFile(llvm::DWARFDie die,
      const llvm::DWARFDebugLine::LineTable *line,uint64_t index,bool pathIdentity) {
    using namespace llvm;
    if(!line->Prologue.hasFileAtIndex(index))return {};
    if(!pathIdentity)return line->Prologue.getFileNameEntry(index).Checksum.digest().str().str();
    std::string name;
    const char *directory=die.getDwarfUnit()->getCompilationDir();
    if(!line->getFileNameByIndex(index,directory?directory:"",
        DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath,name))return {};
    return filePath(name,{});
  }
  static std::string sourceUnit(llvm::GlobalVariable &global) {
    using namespace llvm;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    std::optional<std::string> result;
    bool named=llvm::any_of(descriptions,[](auto *description) {
      auto *variable=description->getVariable();
      return !variable->getName().empty() || !variable->getLinkageName().empty();
    });
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();
      if(named && variable->getName().empty() && variable->getLinkageName().empty())continue;
      auto *scope=variable->getScope();auto *unit=dyn_cast_or_null<DICompileUnit>(scope);
      // Clang's anonymous constant descriptions have no scope, but remain
      // members of their original compile unit's global-description list.
      if(!scope && variable->getName().empty() && variable->getLinkageName().empty())
        if(auto *units=global.getParent()->getNamedMetadata("llvm.dbg.cu"))
          for(auto *node:units->operands()) {
            auto *candidate=dyn_cast<DICompileUnit>(node);if(!candidate)continue;
            for(auto *item:candidate->getGlobalVariables())if(item==description) {
              if(unit && unit!=candidate)return {};
              unit=candidate;
            }
          }
      if(auto *local=dyn_cast_or_null<DILocalScope>(scope))
        if(auto *function=local->getSubprogram())unit=function->getUnit();
      auto identity=unit?sourceFile(unit->getFile(),true):std::nullopt;
      if(!identity || (result && *result!=*identity))return {};
      result=std::move(identity);
    }
    return result.value_or("");
  }
  // Every recorded origin of a pooled anonymous constant must resolve to
  // the same original native object. Equal bytes cannot select an origin.
  using Origin=std::pair<Key,std::string>;
  static std::set<Origin> anonymousOrigins(llvm::GlobalVariable &global,bool pathIdentity) {
    using namespace llvm;
    if(!global.isConstant() || !global.hasInitializer() || global.isInterposable() ||
        !global.hasGlobalUnnamedAddr() || global.getAddressSpace() || global.isThreadLocal() ||
        global.isExternallyInitialized() || !isa<ConstantDataSequential>(global.getInitializer()))return {};
    SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(global,descriptions);
    std::set<Origin> result;
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();auto identity=sourceFile(variable->getFile(),pathIdentity);
      if(!variable->getName().empty() || !variable->getLinkageName().empty() ||
          !variable->isLocalToUnit() || !variable->isDefinition() || !variable->getLine() || !identity ||
          variable->getScope() || !variable->getAnnotations().empty() ||
          description->getExpression()->getNumElements())return {};
      std::optional<std::string> unit;
      if(auto *units=global.getParent()->getNamedMetadata("llvm.dbg.cu"))
        for(auto *node:units->operands()) {
          auto *candidate=dyn_cast<DICompileUnit>(node);if(!candidate)continue;
          for(auto *item:candidate->getGlobalVariables())if(item==description) {
            auto current=sourceFile(candidate->getFile(),true);
            if(!current || (unit && *unit!=*current))return {};
            unit=std::move(current);
          }
        }
      result.emplace(Key{*identity,variable->getLine(),"",""},unit.value_or(""));
    }
    return result;
  }
  bool anonymousRepresentation(llvm::GlobalVariable &global,const StaticAllocation &allocation)const {
    using namespace llvm;
    auto *data=dyn_cast<ConstantDataSequential>(global.getInitializer());
    auto &layout=global.getParent()->getDataLayout();
    auto size=layout.getTypeAllocSize(global.getValueType());
    if(!data || size.isScalable() || size.getFixedValue()!=allocation.bytes ||
        data->getRawDataValues().size()!=allocation.bytes ||
        !allocations.namedAllocation(allocation.name,allocation.bytes))return false;
    auto object=object::ObjectFile::createObjectFile(path);
    if(!object){consumeError(object.takeError());return false;}
    if(object->getBinary()->isLittleEndian()!=layout.isLittleEndian())return false;
    for(auto section:object->getBinary()->sections()) {
      auto name=section.getName();if(!name){consumeError(name.takeError());return false;}
      if(*name!=allocation.section)continue;
      auto contents=section.getContents();
      if(!contents){consumeError(contents.takeError());return false;}
      return allocation.offset<=contents->size() && allocation.bytes<=contents->size()-allocation.offset &&
          contents->substr(allocation.offset,allocation.bytes)==data->getRawDataValues();
    }
    return false;
  }
  std::optional<std::string> findAnonymous(llvm::GlobalVariable &global,bool matchExtent,
      std::optional<StaticAllocation> *storage) {
    auto origins=anonymousOrigins(global,false);
    auto paths=matchExtent?std::set<Origin>{}:anonymousOrigins(global,true);
    if(origins.empty() && paths.empty())return {};
    if(!loaded)load(*global.getParent());
    if(!matchExtent && (origins.empty() || llvm::any_of(origins,[&](auto &origin) {
      return !addresses.count(origin.first);
    })))origins=std::move(paths);
    if(origins.empty())return {};
    // Several literals can share a macro expansion's file and line. Their
    // complete origin sets distinguish them; identical sets still conflict.
    for(auto &other:global.getParent()->globals())if(&other!=&global)
      for(bool pathIdentity:{false,true}) {
        auto otherOrigins=anonymousOrigins(other,pathIdentity);
        if(otherOrigins.size()==origins.size() && llvm::all_of(origins,[&](auto &origin) {
          return llvm::any_of(otherOrigins,[&](auto &otherOrigin) {
            return origin.first==otherOrigin.first && (origin.second.empty() ||
                otherOrigin.second.empty() || origin.second==otherOrigin.second);
          });
        }))return {};
      }
    std::optional<std::set<llvm::object::SectionedAddress>> candidates;
    for(auto &[key,unit]:origins) {
      auto found=addresses.find(key);if(found==addresses.end())return {};
      auto &declaration=found->second;auto instance=declaration.instances.find(unit);
      if(instance==declaration.instances.end()) {
        if((!unit.empty() && nativeUnits.count(unit)) || declaration.instances.size()!=1)return {};
        instance=declaration.instances.begin();
      }
      if(instance->second.empty() || declaration.unresolved.count(instance->first))return {};
      if(!candidates)candidates=instance->second;
      else for(auto at=candidates->begin();at!=candidates->end();)
        if(!instance->second.count(*at))at=candidates->erase(at);else ++at;
      if(candidates->empty())return {};
    }
    // Uniqueness follows from every source origin, before inspecting bytes.
    if(candidates->size()!=1)return {};
    auto bytes=llvm::cast<llvm::ConstantDataSequential>(global.getInitializer())->getRawDataValues().size();
    auto object=allocations.allocationAt(*candidates->begin(),bytes);
    if(!object || !anonymousRepresentation(global,*object))return {};
    if(storage)*storage=object;
    return object->name;
  }
public:
  static std::optional<Key> sourceKey(llvm::GlobalVariable &global,bool valueExpression=false,
      bool pathIdentity=false) {
    llvm::SmallVector<llvm::DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    return sourceKey(descriptions,valueExpression,{},pathIdentity);
  }
  static std::optional<Key> sourceKey(llvm::ArrayRef<llvm::DIGlobalVariableExpression *> descriptions,
      bool valueExpression=false,llvm::StringRef externalSymbol={},bool pathIdentity=false) {
    using namespace llvm;
    std::optional<Key> result;
    for(auto *description:descriptions) {
      auto *variable=description->getVariable();auto *file=variable->getFile();
      // ConstantMerge can retain an anonymous literal's debug description
      // beside the named C declaration. It contributes no object identity;
      // every named or linkage-bearing declaration must still agree.
      if(variable->getName().empty() && variable->getLinkageName().empty())continue;
      auto identity=sourceFile(file,pathIdentity);
      // Representation matching may also identify an original external C
      // declaration which whole-image optimization has compressed. Unlike
      // static-symbol recovery, that use must retain its exact linkage name;
      // the caller separately checks the native allocation and value encoding.
      auto linkage=variable->getLinkageName().empty() ? variable->getName() : variable->getLinkageName();
      if((!variable->isLocalToUnit() &&
          (externalSymbol.empty() || linkage!=externalSymbol)) || variable->getName().empty() ||
          !variable->getLine() || !identity ||
          (!valueExpression && description->getExpression()->getNumElements()))return {};
      std::string function;
      if(auto *local=dyn_cast_or_null<DILocalScope>(variable->getScope())) {
        auto *scope=local->getSubprogram();auto *file=scope?scope->getFile():nullptr;
        auto scopeIdentity=sourceFile(file,pathIdentity);
        if(!scope || scope->getName().empty() || !scope->getLine() || !scopeIdentity)return {};
        function=variable->getLinkageName().empty() ?
            *scopeIdentity+":"+std::to_string(scope->getLine())+":"+scope->getName().str():
            "linkage:"+variable->getLinkageName().str();
      } else if(!isa_and_nonnull<DICompileUnit>(variable->getScope()) &&
          !isa_and_nonnull<DIFile>(variable->getScope()))return {};
      Key key{*identity,variable->getLine(),variable->getName().str(),function};
      if(result && *result!=key)return {};
      result=key;
    }
    return result;
  }
  static std::optional<Key> nativeKey(llvm::DWARFDie die,
      const llvm::DWARFDebugLine::LineTable *line,bool linkageScope=true,bool pathIdentity=false,bool anonymous=false) {
    using namespace llvm;
    if(!line || pathIdentity==line->Prologue.ContentTypes.HasMD5 ||
        die.getTag()!=dwarf::DW_TAG_variable || !die.getParent())return {};
    std::string function;
    auto scope=die.getParent();
    while(scope && scope.getTag()==dwarf::DW_TAG_lexical_block)scope=scope.getParent();
    if(scope && scope.getTag()==dwarf::DW_TAG_subprogram) {
      auto linkage=dwarf::toString(die.find(dwarf::DW_AT_linkage_name));
      if(linkageScope && linkage && *linkage && **linkage)function="linkage:"+std::string(*linkage);
      else {
        auto file=dwarf::toUnsigned(scope.findRecursively({dwarf::DW_AT_decl_file}));
        auto number=dwarf::toUnsigned(scope.findRecursively({dwarf::DW_AT_decl_line}));
        auto *name=scope.getName(DINameKind::ShortName);
        if(!file || !number || !*number || *number>UINT32_MAX || !name || !*name ||
            !line->Prologue.hasFileAtIndex(*file))return {};
        auto identity=nativeFile(scope,line,*file,pathIdentity);if(!identity)return {};
        function=*identity+
            ":"+std::to_string(*number)+":"+name;
      }
    } else if(!scope || scope.getTag()!=dwarf::DW_TAG_compile_unit)return {};
    else if(linkageScope) {
      // A native producer can retain the variable's exact linkage after
      // optimization removes its enclosing function's debug entry.
      auto linkage=dwarf::toString(die.find(dwarf::DW_AT_linkage_name));
      if(linkage && *linkage && **linkage)function="linkage:"+std::string(*linkage);
    }
    auto file=dwarf::toUnsigned(die.find(dwarf::DW_AT_decl_file));
    auto number=dwarf::toUnsigned(die.find(dwarf::DW_AT_decl_line));
    auto *name=die.getName(DINameKind::ShortName);
    if(!name && (!anonymous || !scope || scope.getTag()!=dwarf::DW_TAG_compile_unit))return {};
    if(!file || !number || !*number || *number>UINT32_MAX ||
        !line->Prologue.hasFileAtIndex(*file))return {};
    auto identity=nativeFile(die,line,*file,pathIdentity);if(!identity)return {};
    return Key{*identity,unsigned(*number),name?name:"",function};
  }
private:
  void load(llvm::Module &module) {
    using namespace llvm;
    loaded=true;if(!path || !*path)return;
    auto object=object::ObjectFile::createObjectFile(path);
    if(!object){consumeError(object.takeError());return;}
    auto context=DWARFContext::create(*object->getBinary());
    // Only declarations in this input can bind. In particular, automatic
    // locals in the image must not populate a whole-kernel location cache.
    std::set<Key> requested;
    for(auto &global:module.globals())for(bool pathIdentity:{false,true})
      if(auto key=sourceKey(global,true,pathIdentity))requested.insert(*key);
      else for(auto &[key,unit]:anonymousOrigins(global,pathIdentity))requested.insert(key);
    for(auto &unit:context->compile_units()) {
      const char *name=unit->getUnitDIE(false).getName(DINameKind::ShortName);
      const char *directory=unit->getCompilationDir();
      auto unitIdentity=filePath(name?name:"",directory?directory:"").value_or("");
      nativeUnits.insert(unitIdentity);
      auto *line=context->getLineTableForUnit(unit.get());
      if(!line)continue;
      bool pathIdentity=!line->Prologue.ContentTypes.HasMD5;
      std::function<void(DWARFDie,unsigned)> visit=[&](DWARFDie die,unsigned depth) {
        if(depth>128)return;
        // Native and BPF frontends need not both emit a static variable's
        // linkage name. Join the same C declaration through either retained
        // linkage or its enclosing C function, with the source/name/line
        // and existing unique-allocation requirements unchanged.
        for(bool linkageScope:{true,false})
        if(auto key=nativeKey(die,line,linkageScope,pathIdentity,true);key && requested.count(*key)) {
            // Header statics can have this same declaration key in distinct
            // translation units. An optimized-out or encoded instance must
            // not disappear and leave another unit's allocation as a match.
            auto &declaration=addresses[*key];
            auto &instance=declaration.instances[unitIdentity];
            auto linkage=dwarf::toString(die.findRecursively(
                {dwarf::DW_AT_linkage_name,dwarf::DW_AT_MIPS_linkage_name}));
            if(linkage && *linkage && **linkage)
              declaration.linkageNames[unitIdentity].insert(*linkage);
            bool exact=false;
            auto locations=die.getLocations(dwarf::DW_AT_location);
            if(!locations)consumeError(locations.takeError());
            else if(locations->size()==1 && !locations->front().Range) {
              ArrayRef<uint8_t> bytes=locations->front().Expr;
              // getLocations owns a copy. A direct attribute still points
              // into .debug_info, which is where its relocations are keyed.
              if(auto location=die.find(dwarf::DW_AT_location))
                if(auto block=location->getAsBlock())bytes=*block;
              DataExtractor::Cursor cursor(0);
              DataExtractor data(bytes,object->getBinary()->isLittleEndian(),unit->getAddressByteSize());
              auto op=data.getU8(cursor);std::optional<object::SectionedAddress> address;
              if(op==dwarf::DW_OP_addr) {
                address=object::SectionedAddress{data.getAddress(cursor)};
                // Keep the address's owning section when this expression is
                // relocated inside the native object. Different data sections
                // can all start at offset zero before the final link.
                auto info=unit->getInfoSection().Data;
                auto begin=reinterpret_cast<uintptr_t>(info.data());
                auto at=reinterpret_cast<uintptr_t>(bytes.data());
                if(at>=begin && bytes.size()<=info.size() && at-begin<=info.size()-bytes.size()) {
                  auto nativeData=unit->getDebugInfoExtractor();
                  DataExtractor::Cursor position(at-begin+1);
                  address->Address=nativeData.getRelocatedAddress(position,&address->SectionIndex);
                  if(auto error=position.takeError()) {consumeError(std::move(error));address.reset();}
                }
              }
              else if(op==dwarf::DW_OP_addrx) {
                uint64_t index=data.getULEB128(cursor);
                if(index<=UINT32_MAX)address=unit->getAddrOffsetSectionItem(index);
              }
              auto failure=cursor.takeError();
              if(failure)consumeError(std::move(failure));
              else if(address && cursor.tell()==bytes.size()) {
                instance.insert(*address);exact=true;
              }
            }
            if(!exact)declaration.unresolved.insert(unitIdentity);
        }
        for(auto child:die.children())visit(child,depth+1);
      };
      visit(unit->getUnitDIE(false),0);
    }
  }
public:
  // A merged byte literal is a representation, not another declaration of
  // the named C object. Keep every real declaration and any expression or
  // annotation that still needs checking.
  static void sourceDeclarations(llvm::GlobalVariable &global,
      llvm::SmallVectorImpl<llvm::DIGlobalVariableExpression *> &descriptions) {
    using namespace llvm;
    auto *array=dyn_cast<ArrayType>(global.getValueType());
    if(!global.isConstant() || !global.hasDefinitiveInitializer() ||
        global.isExternallyInitialized() || !array || !array->getElementType()->isIntegerTy(8) ||
        !llvm::any_of(descriptions,[](auto *description) {
          auto *v=description->getVariable();return !v->getName().empty() || !v->getLinkageName().empty();
        }))return;
    llvm::erase_if(descriptions,[&](auto *description) {
      auto *v=description->getVariable();auto *type=dyn_cast_or_null<DICompositeType>(v->getType());
      auto *byte=type?dyn_cast_or_null<DIBasicType>(type->getBaseType()):nullptr;
      return v->getName().empty() && v->getLinkageName().empty() && v->getAnnotations().empty() &&
          !description->getExpression()->getNumElements() && type && type->getAnnotations().empty() &&
          type->getTag()==dwarf::DW_TAG_array_type && type->getSizeInBits()==array->getNumElements()*8 &&
          byte && byte->getSizeInBits()==8 &&
          (byte->getEncoding()==dwarf::DW_ATE_signed_char || byte->getEncoding()==dwarf::DW_ATE_unsigned_char);
    });
  }
  SourceStaticVariables(const char *image,const StaticDataIdentities &objects):path(image),allocations(objects) {}
  template<class Eligible>
  llvm::DenseMap<llvm::GlobalVariable *,std::string> bindNames(llvm::Module &module,
      Eligible eligible) {
    using namespace llvm;
    DenseMap<GlobalVariable *,std::string> targets,originals;
    std::map<std::string,unsigned> claims;
    for(GlobalVariable &global:module.globals())
      // Extraction can promote C statics to weak/ODR linkage. The source
      // declaration and unique native allocation, not LLVM linkage, bind them.
      if(eligible(global))
        if(auto native=find(global,/*matchExtent=*/false);native && *native!=global.getName()) {
          targets[&global]=*native;++claims[*native];
        }
    // Resolve the entire naming permutation before changing LLVM's symbol
    // table. Otherwise another declaration's temporary compiler suffix can
    // suppress a valid binding or silently bind the wrong allocation.
    // Unresolved occupants keep their existing ordinary-symbol behavior.
    bool changed;
    do {
      changed=false;
      for(auto it=targets.begin();it!=targets.end();) {
        auto *occupied=module.getNamedValue(it->second);
        if(claims[it->second]!=1 || (occupied &&
            !targets.count(dyn_cast<GlobalVariable>(occupied)))) {
          auto removed=it++;targets.erase(removed);changed=true;
        } else ++it;
      }
    } while(changed);
    for(auto &[global,name]:targets) {
      originals[global]=global->getName().str();global->setName("");
    }
    for(auto &[global,name]:targets)global->setName(name);
    return originals;
  }
  std::optional<std::string> find(llvm::GlobalVariable &global,bool matchExtent=true,
      std::optional<StaticAllocation> *storage=nullptr) {
    if(matchExtent && (global.getAddressSpace() || global.isThreadLocal() ||
        !global.getValueType()->isSized()))return {};
    auto key=sourceKey(global,!matchExtent);
    auto pathKey=matchExtent?std::optional<Key>{}:sourceKey(global,true,true);
    if(!key && !pathKey)return findAnonymous(global,matchExtent,storage);
    if(!loaded)load(*global.getParent());
    // DWARF 4 has no file digests. Its recorded absolute source path and C
    // scope can still recover an ordinary symbol. This supplies no typed
    // storage proof, and never bypasses a native checksum that is present.
    if(!matchExtent && (!key || !addresses.count(*key)))key=pathKey;
    if(!key)return {};
    auto unit=sourceUnit(global);
    for(auto &other:global.getParent()->globals())
      if(&other!=&global && (sourceKey(other,!matchExtent)==key ||
          (!matchExtent && sourceKey(other,true,true)==key))) {
        auto otherUnit=sourceUnit(other);
        if(unit.empty() || otherUnit.empty() || unit==otherUnit)return {};
      }
    auto found=addresses.find(*key);
    if(found==addresses.end())return {};
    // A header declaration creates one object in each translation unit.
    // Prefer that original C file when it is present in native debug data;
    // its missing/optimized-out object cannot select another file's copy.
    auto &declaration=found->second;
    auto instance=declaration.instances.find(unit);
    if(instance==declaration.instances.end()) {
      if((!unit.empty() && nativeUnits.count(unit)) || declaration.instances.size()!=1)return {};
      instance=declaration.instances.begin();
    }
    // Native linkage identifies a symbol, not a typed allocation. Computed
    // or split debug locations, aliases, section flags and storage extents
    // cannot suppress this ordinary reference. If the symbol was optimized
    // away, the real linker reports it as missing under its original name.
    if(!matchExtent && !storage) {
      auto names=declaration.linkageNames.find(instance->first);
      if(names!=declaration.linkageNames.end() && names->second.size()==1)
        return *names->second.begin();
    }
    if(instance->second.size()!=1 || declaration.unresolved.count(instance->first))return {};
    if(storage && !matchExtent) {
      *storage=allocations.storageAt(*instance->second.begin());
      return *storage ? std::optional<std::string>((*storage)->name):std::nullopt;
    }
    std::optional<StaticAllocation> object;
    if(matchExtent) {
      auto &layout=global.getParent()->getDataLayout();
      auto bytes=layout.getTypeAllocSize(global.getValueType());
      if(bytes.isScalable())return {};
      object=allocations.allocationAt(*instance->second.begin(),bytes.getFixedValue());
    } else {
      // An untyped relocation needs the declaration's address, not a proof
      // that LLVM and native storage have the same representation. The
      // linker resolves it; no type, extent or lifetime is granted here.
      object=allocations.allocationAt(*instance->second.begin());
    }
    return object ? std::optional<std::string>(object->name):std::nullopt;
  }
};
} // namespace ebpfos::native_set
