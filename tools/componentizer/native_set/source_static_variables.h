// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "../debug_linkage.h"
#include "native_dwarf_image.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/ADT/StringSet.h"
#include "static_data_identity.h"
#include "program_storage.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/DebugInfo/DWARF/DWARFDebugLine.h"
#include "llvm/DebugInfo/DWARF/DWARFDie.h"
#include "llvm/DebugInfo/DWARF/DWARFDataExtractor.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalAlias.h"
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
    std::set<std::string> unresolved,unknownArrayTypes;
    std::map<std::string,std::set<std::string>> unresolvedTypes;
    std::map<std::string,std::map<llvm::object::SectionedAddress,std::set<std::string>>> arrayTypes;
  };
  std::map<Key,Declaration> addresses;
  std::set<std::string> nativeUnits;
  bool loaded=false;
  struct BindingIndex {
    const llvm::Module *module=nullptr;size_t globals=0;
    std::map<Key,std::vector<llvm::GlobalVariable *>> plain,path;
  };
  BindingIndex bindingIndexes[2][2];
  BindingIndex &bindingIndex(llvm::Module &module,bool matchExtent,bool external) {
    auto &index=bindingIndexes[matchExtent][external];
    if(index.module==&module && index.globals==module.global_size())return index;
    index=BindingIndex{&module,module.global_size(),{},{}};
    for(auto &other:module.globals()) {
      if(auto key=bindingKey(other,!matchExtent,false,external))index.plain[*key].push_back(&other);
      if(!matchExtent)if(auto key=bindingKey(other,true,true,external))index.path[*key].push_back(&other);
    }
    return index;
  }
  static std::optional<std::string> filePath(llvm::StringRef name,llvm::StringRef directory) {
    if(name.empty())return {};
    auto path=ebpfos::sourceFilePath(directory, name);
    if(!llvm::sys::path::is_absolute(path))return {};
    return "path:"+path;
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
  static std::optional<Key> bindingKey(llvm::GlobalVariable &global,bool expression,
      bool pathIdentity,bool external=false) {
    llvm::SmallVector<llvm::DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    return sourceKey(descriptions,expression,external?global.getName():llvm::StringRef{},pathIdentity);
  }
  // A source position may contain several anonymous arrays. Their declared
  // bounds and primitive element type distinguish them before byte validation.
  static std::optional<std::string> arrayIdentity(uint64_t count,uint64_t bits,
      uint64_t encoding,llvm::StringRef name) {
    if(!count || !bits || bits%8 || count>UINT64_MAX/bits || !encoding || name.empty())return {};
    return "array:"+std::to_string(count)+":"+std::to_string(bits)+":"+
        std::to_string(encoding)+":"+name.str();
  }
  static std::optional<std::string> sourceArrayIdentity(llvm::DIType *type,bool pointerArray=false) {
    using namespace llvm;
    auto *array=dyn_cast_or_null<DICompositeType>(type);
    if(!array || array->getTag()!=dwarf::DW_TAG_array_type || (array->getFlags()&DINode::FlagVector) ||
        !array->getAnnotations().empty() || array->getElements().size()!=1)return {};
    auto *element=dyn_cast_or_null<DIBasicType>(array->getBaseType());
    auto *pointer=dyn_cast_or_null<DIDerivedType>(array->getBaseType());
    bool pointerType=pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        !pointer->getDWARFAddressSpace() && pointer->getAnnotations().empty();
    auto *range=dyn_cast<DISubrange>(array->getElements()[0]);
    if((pointerArray?!pointerType:!element) || !range || range->getRawUpperBound() || range->getRawStride())return {};
    auto *count=mdconst::dyn_extract_or_null<ConstantInt>(range->getRawCountNode());
    auto *lower=mdconst::dyn_extract_or_null<ConstantInt>(range->getRawLowerBound());
    if(!count || count->isNegative() || (range->getRawLowerBound() && (!lower || !lower->isZero())))return {};
    auto n=count->getLimitedValue(),bits=pointerArray?pointer->getSizeInBits():element->getSizeInBits();
    auto key=arrayIdentity(n,bits,pointerArray?dwarf::DW_ATE_address:element->getEncoding(),
        pointerArray?llvm::StringRef("pointer"):element->getName());
    if(key && pointerArray)*key="pointer:"+*key;
    return key && array->getSizeInBits()==n*bits?key:std::nullopt;
  }
  static bool distinctArrayType(unsigned tag) {
    using namespace llvm;
    return tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type ||
          tag==dwarf::DW_TAG_restrict_type || tag==dwarf::DW_TAG_pointer_type ||
          tag==dwarf::DW_TAG_reference_type || tag==dwarf::DW_TAG_rvalue_reference_type ||
          tag==dwarf::DW_TAG_structure_type || tag==dwarf::DW_TAG_union_type ||
          tag==dwarf::DW_TAG_class_type || tag==dwarf::DW_TAG_enumeration_type;
  }
  static std::optional<std::string> nativeArrayIdentity(llvm::DWARFDie type) {
    using namespace llvm;
    if(!type)return {};
    // These explicit type constructors cannot be the unqualified primitive
    // array being sought. Missing/opaque types remain unknown, never absent.
    if(type.getTag()!=dwarf::DW_TAG_array_type)
      return distinctArrayType(type.getTag()) || type.getTag()==dwarf::DW_TAG_base_type?
          std::optional<std::string>("nonarray"):std::nullopt;
    if(auto vector=type.find(dwarf::DW_AT_GNU_vector))
      return dwarf::toUnsigned(vector)==std::optional<uint64_t>(1)?
          std::optional<std::string>("vector"):std::nullopt;
    if(type.find(dwarf::DW_AT_byte_stride) || type.find(dwarf::DW_AT_bit_stride))return {};
    auto element=type.getAttributeValueAsReferencedDie(dwarf::DW_AT_type);
    bool pointer=element && element.getTag()==dwarf::DW_TAG_pointer_type;
    if(element && distinctArrayType(element.getTag()) && !pointer)return "nonprimitive-element";
    if(!element || (!pointer && element.getTag()!=dwarf::DW_TAG_base_type) || element.hasChildren())return {};
    if(pointer && element.find(dwarf::DW_AT_address_class))return {};
    auto bytes=dwarf::toUnsigned(element.find(dwarf::DW_AT_byte_size));
    if(pointer && !bytes)bytes=element.getDwarfUnit()->getAddressByteSize();
    auto encoding=pointer?std::optional<uint64_t>(dwarf::DW_ATE_address):
        dwarf::toUnsigned(element.find(dwarf::DW_AT_encoding));
    auto *name=pointer?"pointer":element.getName(DINameKind::ShortName);
    if(!bytes || *bytes>UINT64_MAX/8 || !encoding || !name)return {};
    std::optional<uint64_t> count;
    for(auto range:type.children()) {
      if(count || range.getTag()!=dwarf::DW_TAG_subrange_type || range.hasChildren() ||
          range.find(dwarf::DW_AT_byte_stride) || range.find(dwarf::DW_AT_bit_stride))return {};
      auto lower=range.find(dwarf::DW_AT_lower_bound);
      if(lower && dwarf::toUnsigned(lower)!=std::optional<uint64_t>(0))return {};
      auto size=range.find(dwarf::DW_AT_count);auto upper=range.find(dwarf::DW_AT_upper_bound);
      if(size)count=dwarf::toUnsigned(size);
      else if(auto bound=dwarf::toUnsigned(upper);bound && *bound<UINT64_MAX)count=*bound+1;
      if(!count || (upper && dwarf::toUnsigned(upper)!=std::optional<uint64_t>(*count-1)))return {};
    }
    if(!count)return {};
    auto key=arrayIdentity(*count,*bytes*8,*encoding,name);
    if(key && pointer)*key="pointer:"+*key;
    auto size=type.find(dwarf::DW_AT_byte_size);
    return key && (!size || dwarf::toUnsigned(size)==std::optional<uint64_t>((*count)*(*bytes)))?key:std::nullopt;
  }
  // Every recorded origin of a pooled anonymous constant must resolve to
  // the same original native object. Equal bytes cannot select an origin.
  using Origin=std::pair<Key,std::string>;
  static std::set<Origin> anonymousOrigins(llvm::GlobalVariable &global,bool pathIdentity,bool arrayType=false) {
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
      std::string shape;
      if(arrayType) {
        auto type=sourceArrayIdentity(variable->getType());if(!type)return {};
        shape=*type;
      }
      result.emplace(Key{*identity,variable->getLine(),"",shape},unit.value_or(""));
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
  // A named C initializer supplies a binding point, not a live pointer read.
  // Resolve its exact original/native allocation and pointer-array layout,
  // then use the same source slot in the linked ELF initializer. Validate the
  // complete table's values only after those coordinates establish identity.
  std::optional<llvm::object::SectionedAddress> initializerReference(llvm::GlobalVariable &target) {
    using namespace llvm;
    using namespace llvm::ELF;
    if(anonymousOrigins(target,true).empty())return {};
    auto image=object::ObjectFile::createObjectFile(path);
    if(!image){consumeError(image.takeError());return {};}
    auto *elf=dyn_cast<object::ELFObjectFileBase>(image->getBinary());
    auto &layout=target.getParent()->getDataLayout();auto pointerBytes=layout.getPointerSize();
    if(!elf || elf->getEType()!=ET_EXEC || pointerBytes!=elf->getBytesInAddress() ||
        layout.isLittleEndian()!=elf->isLittleEndian())return {};
    std::set<object::SectionedAddress> references;
    for(auto &root:target.getParent()->globals()) {
      if(&root==&target || !root.hasInitializer())continue;
      SmallVector<DIGlobalVariableExpression *,2> descriptions;sourceGlobalDebug(root,descriptions);
      if(descriptions.empty())continue;
      SmallVector<Constant *,16> pending{root.getInitializer()};SmallPtrSet<Constant *,32> seen;
      bool refers=false;
      while(!pending.empty()) {
        auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
        if(value==&target){refers=true;break;}
        if(auto *alias=dyn_cast<GlobalAlias>(value))pending.push_back(alias->getAliasee());
        else if(!isa<GlobalValue>(value))for(auto &operand:value->operands())
          if(auto *constant=dyn_cast<Constant>(operand))pending.push_back(constant);
      }
      if(!refers)continue;
      auto *array=dyn_cast<ArrayType>(root.getValueType());
      if(!array || !array->getElementType()->isPointerTy() || array->getElementType()->getPointerAddressSpace() ||
          root.isInterposable() || root.getAddressSpace() || root.isThreadLocal() || root.isExternallyInitialized() ||
          (!bindingKey(root,false,false,true) && !bindingKey(root,false,true,true)))return {};
      auto expected=arrayIdentity(array->getNumElements(),pointerBytes*8,dwarf::DW_ATE_address,"pointer");
      if(!expected)return {};
      *expected="pointer:"+*expected;
      for(auto *description:descriptions)
        if(!description->getVariable()->isDefinition() || description->getExpression()->getNumElements() ||
            !description->getVariable()->getAnnotations().empty() ||
            sourceArrayIdentity(description->getVariable()->getType(),true)!=expected)return {};
      std::optional<StaticAllocation> storage;
      if(!find(root,false,&storage,/*external=*/true) || !storage)return {};
      auto bytes=layout.getTypeAllocSize(root.getValueType());
      if(bytes.isScalable() || storage->bytes!=bytes.getFixedValue() ||
          !allocations.namedAllocation(storage->name,storage->bytes))return {};
      auto key=bindingKey(root,true,false,true);
      if(!key || !addresses.count(*key))key=bindingKey(root,true,true,true);
      if(!key || !addresses.count(*key))return {};
      auto &declaration=addresses.at(*key);auto unit=sourceUnit(root);
      auto instance=declaration.instances.find(unit);
      if(instance==declaration.instances.end()) {
        if((!unit.empty() && nativeUnits.count(unit)) || declaration.instances.size()!=1)return {};
        instance=declaration.instances.begin();
      }
      if(instance->second.size()!=1 || declaration.unknownArrayTypes.count(instance->first))return {};
      auto types=declaration.arrayTypes.find(instance->first);if(types==declaration.arrayTypes.end())return {};
      auto shapes=types->second.find(*instance->second.begin());
      if(shapes==types->second.end() || !shapes->second.count(*expected))return {};
      std::optional<StringRef> contents;
      for(auto section:elf->sections()) {
        auto name=section.getName();if(!name){consumeError(name.takeError());return {};}
        if(*name!=storage->section)continue;
        if(contents)return {};
        auto data=section.getContents();if(!data){consumeError(data.takeError());return {};}
        if(section.getAddress()+storage->offset!=instance->second.begin()->Address)return {};
        contents=*data;
      }
      if(!contents || storage->offset>contents->size() || storage->bytes>contents->size()-storage->offset)return {};
      DataExtractor data(*contents,elf->isLittleEndian(),pointerBytes);uint64_t at=storage->offset;
      for(uint64_t i=0;i<array->getNumElements();++i) {
        auto *element=root.getInitializer()->getAggregateElement(unsigned(i));if(!element)return {};
        auto value=data.getAddress(&at);
        if(isa<ConstantPointerNull>(element)){if(value)return {};continue;}
        auto *leaf=dyn_cast<GlobalVariable>(element->stripPointerCasts());
        if(!leaf || !leaf->isConstant() || !leaf->hasInitializer() || leaf->isInterposable() ||
            leaf->isThreadLocal() || leaf->getAddressSpace() || leaf->isExternallyInitialized() ||
            !isa<ConstantDataSequential>(leaf->getInitializer()))return {};
        auto size=layout.getTypeAllocSize(leaf->getValueType());if(size.isScalable())return {};
        object::SectionedAddress address{value};
        auto object=allocations.allocationAt(address,size.getFixedValue());
        if(!object || !anonymousRepresentation(*leaf,*object))return {};
        if(leaf==&target)references.insert(address);
      }
    }
    return references.size()==1?std::optional<object::SectionedAddress>(*references.begin()):std::nullopt;
  }
  std::optional<std::string> findAnonymous(llvm::GlobalVariable &global,bool matchExtent,
      std::optional<StaticAllocation> *storage,bool arrayType=false,
      std::optional<llvm::object::SectionedAddress> reference={}) {
    auto origins=anonymousOrigins(global,false,arrayType);
    auto paths=matchExtent?std::set<Origin>{}:anonymousOrigins(global,true,arrayType);
    if(origins.empty() && paths.empty())return {};
    if(!loaded)load(*global.getParent());
    if(!matchExtent && (origins.empty() || llvm::any_of(origins,[&](auto &origin) {
      auto key=origin.first;if(arrayType)std::get<3>(key).clear();
      return !addresses.count(key);
    })))origins=std::move(paths);
    if(origins.empty())return {};
    // Several literals can share a macro expansion's file and line. Their
    // complete origin sets distinguish them; identical sets still conflict.
    for(auto &other:global.getParent()->globals())if(&other!=&global)
      for(bool pathIdentity:{false,true}) {
        auto otherOrigins=anonymousOrigins(other,pathIdentity,arrayType);
        auto compared=origins;
        if(arrayType && otherOrigins.empty()) {
          llvm::SmallVector<llvm::DIGlobalVariableExpression *,2> descriptions;
          ebpfos::sourceGlobalDebug(other,descriptions);
          bool distinct=llvm::all_of(descriptions,[](auto *description) {
            auto *type=description->getVariable()->getType();if(!type)return false;
            if(auto *array=llvm::dyn_cast<llvm::DICompositeType>(type);
                array && array->getTag()==llvm::dwarf::DW_TAG_array_type)type=array->getBaseType();
            return type && distinctArrayType(type->getTag());
          });
          if(!distinct) {
            otherOrigins=anonymousOrigins(other,pathIdentity);
            compared.clear();
            for(auto origin:origins) {
              std::get<3>(origin.first).clear();compared.insert(std::move(origin));
            }
          }
        }
        if(otherOrigins.size()==compared.size() && llvm::all_of(compared,[&](auto &origin) {
          return llvm::any_of(otherOrigins,[&](auto &otherOrigin) {
            return origin.first==otherOrigin.first && (origin.second.empty() ||
                otherOrigin.second.empty() || origin.second==otherOrigin.second);
          });
        })) {
          auto otherReference=reference?initializerReference(other):std::nullopt;
          if(!otherReference || (otherReference->Address==reference->Address &&
              otherReference->SectionIndex==reference->SectionIndex))return {};
        }
      }
    std::optional<std::set<llvm::object::SectionedAddress>> candidates;
    for(auto &[key,unit]:origins) {
      auto locationKey=key;if(arrayType)std::get<3>(locationKey).clear();
      auto found=addresses.find(locationKey);if(found==addresses.end())return {};
      auto &declaration=found->second;auto instance=declaration.instances.find(unit);
      bool unknownUnit=instance==declaration.instances.end();
      if(unknownUnit && !unit.empty() && nativeUnits.count(unit))return {};
      std::optional<std::set<llvm::object::SectionedAddress>> agreed;
      auto collect=[&](auto &entry) {
        auto &nativeUnit=entry.first;auto locations=entry.second;
        if(arrayType) {
          if(declaration.unknownArrayTypes.count(nativeUnit) ||
              declaration.unresolvedTypes[nativeUnit].count(std::get<3>(key)))return false;
          auto types=declaration.arrayTypes.find(nativeUnit);
          for(auto at=locations.begin();at!=locations.end();) {
            auto shapes=types==declaration.arrayTypes.end()?nullptr:&types->second;
            if(!shapes || !shapes->count(*at) || !shapes->at(*at).count(std::get<3>(key)))at=locations.erase(at);
            else ++at;
          }
          // A fully described different type is not this declaration.
          if(unknownUnit && locations.empty())return true;
        } else if(declaration.unresolved.count(nativeUnit))return false;
        if(locations.empty())return false;
        if(!agreed)agreed=std::move(locations);
        else if(agreed->size()!=locations.size() || !llvm::all_of(locations,[&](auto address) {
          return agreed->count(address);
        }))return false;
        return true;
      };
      if(unknownUnit) {
        // Lost CU membership cannot choose one header instance. Every
        // compatible native unit must describe the same complete locations.
        for(auto &entry:declaration.instances)if(!collect(entry))return {};
      } else if(!collect(*instance))return {};
      if(!agreed)return {};
      auto locations=std::move(*agreed);
      if(!candidates)candidates=std::move(locations);
      else for(auto at=candidates->begin();at!=candidates->end();)
        if(!locations.count(*at))at=candidates->erase(at);else ++at;
      if(candidates->empty())return {};
    }
    // An independently proved C initializer can distinguish tied origins.
    if(reference) {
      if(!candidates->count(*reference))return {};
      candidates=std::set<llvm::object::SectionedAddress>{*reference};
    }
    // Uniqueness follows from source evidence, before inspecting bytes.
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
  // Each compile unit of the image with its identity, line table and, for a
  // unit without file checksums, its file names. These depend on the image
  // alone: one inventory serves every module and instance in this
  // invocation. units keeps the DWARF order.
  struct NativeUnit {
    llvm::DWARFUnit *unit;
    llvm::DWARFDie root;
    std::string identity;
    const llvm::DWARFDebugLine::LineTable *line;
    bool pathIdentity;
    // A path-identity unit's files: each name's last component and index.
    std::vector<std::pair<llvm::StringRef,uint64_t>> files;
    bool irregular=false;
  };
  struct NativeUnits {
    NativeDwarfImage *image=nullptr;
    std::vector<NativeUnit> units;
    std::set<std::string> identities;
    // Regular last component -> path-identity units with such a file.
    llvm::StringMap<std::vector<unsigned>> named;
  };
  // A path identity is the file's name joined to its directories with dots
  // removed and a virtual root mapped, so it ends in the name's own last
  // component, except where that component is empty, "." or "..", or is a
  // virtual root's last component ("source", "build"), which mapping the
  // root alone can replace. Such names are irregular: always spelled.
  static bool irregularName(llvm::StringRef last) {
    return last.empty() || last=="." || last==".." || last=="source" || last=="build";
  }
  static const NativeUnits &nativeUnitInventory(const char *path) {
    using namespace llvm;
    static std::map<std::string,std::unique_ptr<NativeUnits>> inventories;
    auto &inventory=inventories[path];
    if(inventory)return *inventory;
    inventory=std::make_unique<NativeUnits>();
    inventory->image=nativeDwarfImage(path);
    if(!inventory->image)return *inventory;
    auto &context=*inventory->image->context;
    for(auto &unit:context.compile_units()) {
      auto root=unit->getUnitDIE();
      const char *name=root.getName(DINameKind::ShortName);
      const char *directory=unit->getCompilationDir();
      auto unitIdentity=filePath(name?name:"",directory?directory:"").value_or("");
      inventory->identities.insert(unitIdentity);
      auto *line=inventory->image->prologue(unit.get());
      bool pathIdentity=line && !line->Prologue.ContentTypes.HasMD5;
      unsigned position=inventory->units.size();
      auto &entry=inventory->units.emplace_back(NativeUnit{unit.get(),root,std::move(unitIdentity),line,pathIdentity,{},false});
      if(pathIdentity)
        for(uint64_t index=0;index<=line->Prologue.FileNames.size();++index) {
          // Prologue::getFileNameByIndex spells no file without these.
          if(!line->Prologue.hasFileAtIndex(index))continue;
          auto name=dwarf::toString(line->Prologue.getFileNameEntry(index).Name);
          if(!name)continue;
          StringRef last=sys::path::filename(*name);
          entry.files.push_back({last,index});
          if(irregularName(last))entry.irregular=true;
          else if(auto &units=inventory->named[last];units.empty() || units.back()!=position)
            units.push_back(position);
        }
    }
    return *inventory;
  }
  void load(llvm::Module &module) {
    using namespace llvm;
    loaded=true;if(!path || !*path)return;
    const auto &inventory=nativeUnitInventory(path);
    if(!inventory.image)return;
    auto *object=&inventory.image->file;
    // Only declarations in this input can bind. In particular, automatic
    // locals in the image must not populate a whole-kernel location cache.
    std::set<Key> requested;
    for(auto &global:module.globals())for(bool pathIdentity:{false,true})
      if(auto key=bindingKey(global,true,pathIdentity,true))requested.insert(*key);
      else for(auto &[key,unit]:anonymousOrigins(global,pathIdentity))requested.insert(key);
    std::set<std::string> requestedFiles;
    for(const auto &key:requested)requestedFiles.insert(std::get<0>(key));
    std::set<std::array<uint8_t,16>> requestedDigests;
    for(const auto &file:requestedFiles)if(auto digest=md5Digest(file))requestedDigests.insert(*digest);
    std::set<std::pair<unsigned,std::string>> requestedLines;
    for(const auto &key:requested)requestedLines.insert({std::get<1>(key),std::get<2>(key)});
    nativeUnits=inventory.identities;
    // Spell a path-identity unit's files only where a requested path ends
    // in the file's last component (or that component is irregular).
    StringSet<> requestedNames;
    for(const auto &file:requestedFiles)
      if(StringRef(file).starts_with("path:"))requestedNames.insert(sys::path::filename(StringRef(file).drop_front(5)));
    std::vector<bool> named(inventory.units.size());
    for(const auto &name:requestedNames)
      if(auto found=inventory.named.find(name.getKey());found!=inventory.named.end())
        for(unsigned position:found->second)named[position]=true;
    std::vector<const NativeUnit *> selected;
    for(const auto &entry:inventory.units) {
      auto *line=entry.line;
      if(!line)continue;
      bool pathIdentity=entry.pathIdentity;
      // Keep the complete unit inventory, but materialize a DIE tree only
      // when one of its source files can occur in an existing requested key.
      bool relevant=false;
      if(pathIdentity) {
        if(entry.irregular || named[&entry-inventory.units.data()])
          for(auto [last,index]:entry.files)
            if(irregularName(last) || requestedNames.count(last))
              if(auto file=nativeFile(entry.root,line,index,true);file && requestedFiles.count(*file)) {
                relevant=true;break;
              }
      } else {
        for(uint64_t index=0;index<=line->Prologue.FileNames.size() && !relevant;++index)
          relevant=line->Prologue.hasFileAtIndex(index) &&
              requestedDigests.count(line->Prologue.getFileNameEntry(index).Checksum);
      }
      if(relevant)selected.push_back(&entry);
    }
    // Each relevant unit's DIE tree fills its own map; the maps merge below in DWARF order.
    // (Reading units on workers corrupted the heap in LLVM's DWARF reader: it stays serial.)
    auto scan=[&](const NativeUnit &entry,std::map<Key,Declaration> &local) {
      DWARFUnit *unit=entry.unit;
      const std::string &unitIdentity=entry.identity;
      auto *line=entry.line;
      bool pathIdentity=entry.pathIdentity;
      std::function<void(DWARFDie,unsigned)> visit=[&](DWARFDie die,unsigned depth) {
        if(depth>128)return;
        // Native and BPF frontends need not both emit a static variable's
        // linkage name. Join the same C declaration through either retained
        // linkage or its enclosing C function, with the source/name/line
        // and existing unique-allocation requirements unchanged.
        // Every nativeKey key carries the variable's declaration line and
        // name; a DIE whose pair no requested key has cannot match.
        auto number=die.getTag()==dwarf::DW_TAG_variable ?
            dwarf::toUnsigned(die.find(dwarf::DW_AT_decl_line)) : std::nullopt;
        auto *declaredName=number && *number<=UINT32_MAX ? die.getName(DINameKind::ShortName) : nullptr;
        if(number && *number<=UINT32_MAX &&
            requestedLines.count({unsigned(*number),declaredName?declaredName:""}))
        for(bool linkageScope:{true,false})
        if(auto key=nativeKey(die,line,linkageScope,pathIdentity,true);key && requested.count(*key)) {
            // Header statics can have this same declaration key in distinct
            // translation units. An optimized-out or encoded instance must
            // not disappear and leave another unit's allocation as a match.
            auto &declaration=local[*key];
            auto &instance=declaration.instances[unitIdentity];
            std::optional<std::string> arrayShape;
            arrayShape=nativeArrayIdentity(die.getAttributeValueAsReferencedDie(dwarf::DW_AT_type));
            if(!arrayShape)declaration.unknownArrayTypes.insert(unitIdentity);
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
                if(arrayShape)declaration.arrayTypes[unitIdentity][*address].insert(*arrayShape);
              }
            }
            if(!exact) {
              declaration.unresolved.insert(unitIdentity);
              if(arrayShape)declaration.unresolvedTypes[unitIdentity].insert(*arrayShape);
            }
        }
        for(auto child:die.children())visit(child,depth+1);
      };
      visit(unit->getUnitDIE(false),0);
    };
    std::vector<std::map<Key,Declaration>> locals(selected.size());
    for(size_t item=0;item<selected.size();++item)scan(*selected[item],locals[item]);
    for(auto &local:locals)for(auto &[key,declaration]:local) {
      auto &target=addresses[key];
      for(auto &[unit,instance]:declaration.instances)target.instances[unit].insert(instance.begin(),instance.end());
      for(auto &[unit,names]:declaration.linkageNames)target.linkageNames[unit].insert(names.begin(),names.end());
      target.unresolved.insert(declaration.unresolved.begin(),declaration.unresolved.end());
      target.unknownArrayTypes.insert(declaration.unknownArrayTypes.begin(),declaration.unknownArrayTypes.end());
      for(auto &[unit,types]:declaration.unresolvedTypes)target.unresolvedTypes[unit].insert(types.begin(),types.end());
      for(auto &[unit,shapes]:declaration.arrayTypes)for(auto &[address,names]:shapes)
        target.arrayTypes[unit][address].insert(names.begin(),names.end());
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
  // Read the native DWARF now (otherwise the first find does), so a caller can time it apart.
  void prepare(llvm::Module &module) {if(!loaded)load(module);}
  using LayoutMatch=llvm::function_ref<bool(llvm::Type *,llvm::StringRef,llvm::DIType *)>;
  // A retained object may already be a relocation when a new native link
  // renumbers file-local objects. Recover only the spelling of a missing
  // symbol. The original declaration, type and access permissions stay intact.
  std::optional<std::string> retainedSymbol(llvm::GlobalVariable &global,LayoutMatch matches) {
    using namespace llvm;
    auto *type=global.getValueType();
    if(matches) {
      if(!type->isSized() || (!type->isIntegerTy() && !type->isPointerTy() &&
          !type->isStructTy() && !type->isArrayTy()))return {};
    } else {
      auto *array=dyn_cast<ArrayType>(type);
      if(!array || !array->getElementType()->isIntegerTy(8) || !global.isConstant())return {};
    }
    if(!global.isDeclaration() || !global.hasExternalLinkage() || global.isThreadLocal() ||
        global.getAddressSpace() || !allocations.absent(global.getName()))return {};
    SmallVector<DIGlobalVariableExpression *,2> source;
    global.getDebugInfo(source);
    if(source.size()!=1 || !sourceKey(source,false,{},true))return {};
    auto *variable=source.front()->getVariable();
    if(!variable->isDefinition() || variable->getLinkageName()!=global.getName())return {};
    std::optional<StaticAllocation> storage;
    auto name=find(global,/*matchExtent=*/false,&storage);
    auto size=global.getParent()->getDataLayout().getTypeAllocSize(type);
    if(!name || !storage || size.isScalable() || storage->bytes!=size.getFixedValue() ||
        !allocations.contains(*name,storage->bytes))return {};
    if(global.isConstant()) {
      if(storage->section!=".rodata")return {};
    } else if(storage->section!=".data" && storage->section!=".bss" &&
        !(storage->section==".rodata" && allocations.readonlyAfterInit(*name,storage->bytes)))return {};
    if(matches && (!variable->getAnnotations().empty() ||
        !matches(type,*name,variable->getType())))return {};
    return name;
  }
  template<class Eligible>
  llvm::DenseMap<llvm::GlobalVariable *,std::string> bindNames(llvm::Module &module,
      Eligible eligible,LayoutMatch matches=nullptr) {
    using namespace llvm;
    DenseMap<GlobalVariable *,std::string> targets,originals;
    std::map<std::string,unsigned> claims;
    for(GlobalVariable &global:module.globals())
      // Extraction can promote C statics to weak/ODR linkage. The source
      // declaration and unique native allocation, not LLVM linkage, bind them.
      if(eligible(global))
        if(auto native=global.getSection()==".ksyms" ? retainedSymbol(global,matches) :
            find(global,/*matchExtent=*/false);native && *native!=global.getName()) {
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
    for(auto &row:bindingIndexes)for(auto &index:row)index=BindingIndex{};
    return originals;
  }
  std::optional<std::string> find(llvm::GlobalVariable &global,bool matchExtent=true,
      std::optional<StaticAllocation> *storage=nullptr,bool external=false) {
    if(matchExtent && (global.getAddressSpace() || global.isThreadLocal() ||
        !global.getValueType()->isSized()))return {};
    auto key=bindingKey(global,!matchExtent,false,external);
    auto pathKey=matchExtent?std::optional<Key>{}:bindingKey(global,true,true,external);
    if(!key && !pathKey) {
      if(auto name=findAnonymous(global,matchExtent,storage))return name;
      if(auto name=findAnonymous(global,matchExtent,storage,/*arrayType=*/true))return name;
      if(auto reference=initializerReference(global)) {
        if(auto name=findAnonymous(global,matchExtent,storage,false,reference))return name;
        return findAnonymous(global,matchExtent,storage,true,reference);
      }
      return {};
    }
    if(!loaded)load(*global.getParent());
    // DWARF 4 has no file digests. Its recorded absolute source path and C
    // scope can still recover an ordinary symbol. This supplies no typed
    // storage proof, and never bypasses a native checksum that is present.
    if(!matchExtent && (!key || !addresses.count(*key)))key=pathKey;
    if(!key)return {};
    auto unit=sourceUnit(global);
    // Another global with the same binding key makes this one ambiguous unless it is
    // from a different source unit. The keys of every global are indexed once per module
    // and mode, not recomputed for all globals on each call.
    auto &keys=bindingIndex(*global.getParent(),matchExtent,external);
    auto ambiguous=[&](const std::map<Key,std::vector<llvm::GlobalVariable *>> &table) {
      auto candidates=table.find(*key);
      if(candidates!=table.end())
        for(auto *other:candidates->second)
          if(other!=&global) {
            auto otherUnit=sourceUnit(*other);
            if(unit.empty() || otherUnit.empty() || unit==otherUnit)return true;
          }
      return false;
    };
    if(ambiguous(keys.plain) || (!matchExtent && ambiguous(keys.path)))return {};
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
      // Objcopy can rename the ELF object without rewriting its DWARF
      // linkage name. Prefer the allocation at the recorded address; the
      // source spelling below remains the fallback for optimized-out data.
      if(instance->second.size()==1 && !declaration.unresolved.count(instance->first))
        if(auto object=allocations.allocationAt(*instance->second.begin()))
          return object->name;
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
