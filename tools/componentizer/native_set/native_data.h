// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/GlobalAlias.h>
#include <llvm/IR/GlobalVariable.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Module.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/ADT/SmallVector.h>
#include <llvm/ADT/SmallString.h>
#include <optional>
#include <set>
#include <map>
#include <string>
#include <vector>
#include "../component_link/unit_types.h"
#include "object_formals.h"
namespace ebpfos::native_set {
inline llvm::DIGlobalVariable *nativeDataSource(llvm::GlobalVariable &global) {
 using namespace llvm;
 SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
 if(descriptions.size()!=1 || descriptions[0]->getExpression()->getNumElements())return nullptr;
 auto *source=descriptions[0]->getVariable();
 return source && source->isDefinition() && source->getFile() &&
  !isa_and_nonnull<DISubprogram>(source->getScope()) ? source : nullptr;
}
// A source storage description, not effects or write authority. Compare field
// names/types as well as actual allocated cells: a same-sized field permutation
// must not silently bind a changed definition to a different original field.
inline std::optional<std::string> nativeDataType(llvm::DIType *source,llvm::Type *physical,
 const llvm::DataLayout &layout,std::set<llvm::DIType *> &active) {
 using namespace llvm;
 if(!source || !active.insert(source).second || !physical->isSized())return {};
 struct Cleanup {std::set<DIType *> &set;DIType *type;~Cleanup(){set.erase(type);}} cleanup{active,source};
 if(auto *derived=dyn_cast<DIDerivedType>(source)){
  if(!derived->getAnnotations().empty())return {};
  unsigned tag=derived->getTag();
  if(tag==dwarf::DW_TAG_pointer_type){
   auto *pointer=dyn_cast<PointerType>(physical);
   if(!pointer || pointer->getAddressSpace() ||
      derived->getSizeInBits()!=layout.getPointerSizeInBits() ||
      derived->getDWARFAddressSpace())return {};
   // This describes the stored address cell only. The complete pointee
   // source graph is compared separately before binding a changed version.
   return "p"+std::to_string(derived->getSizeInBits());
  }
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
     tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return {};
  auto child=nativeDataType(derived->getBaseType(),physical,layout,active);if(!child)return {};
  return tag==dwarf::DW_TAG_typedef?*child:"q"+std::to_string(tag)+"("+*child+")";
 }
 if(auto *basic=dyn_cast<DIBasicType>(source)){
  auto *integer=dyn_cast<IntegerType>(physical);if(!integer)return {};
  unsigned bits=integer->getBitWidth(),encoding=basic->getEncoding();
  // C _Bool occupies a byte in memory even though loads become i1 values.
  // Keep its encoding distinct from char; this describes the stored cell,
  // not a permission to read it or a proof that arbitrary bytes are Boolean.
  if(encoding==dwarf::DW_ATE_boolean)
   return bits==8 && basic->getSizeInBits()==8 ? std::optional<std::string>("b8") : std::nullopt;
  if((bits!=8&&bits!=16&&bits!=32&&bits!=64) || basic->getSizeInBits()!=bits ||
     (encoding!=dwarf::DW_ATE_signed && encoding!=dwarf::DW_ATE_unsigned &&
      encoding!=dwarf::DW_ATE_signed_char && encoding!=dwarf::DW_ATE_unsigned_char))return {};
  return "i"+std::to_string(bits)+":"+std::to_string(encoding);
 }
 auto *record=dyn_cast<DICompositeType>(source);
 if(!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
    record->getElements().empty() || (record->getFlags()&DINode::FlagVector))return {};
 auto bytes=layout.getTypeAllocSize(physical);if(bytes.isScalable() || record->getSizeInBits()!=bytes.getFixedValue()*8)return {};
 if(record->getTag()==dwarf::DW_TAG_enumeration_type){
  auto underlying=nativeDataType(record->getBaseType(),physical,layout,active);if(!underlying)return {};
  std::map<std::string,std::string> constants;
  for(auto *element:record->getElements()){
   auto *value=dyn_cast<DIEnumerator>(element);if(!value || value->getName().empty())return {};
   SmallString<40> number;value->getValue().toString(number,10,!value->isUnsigned());
   std::string description=std::to_string(value->getValue().getBitWidth())+":"+
    (value->isUnsigned()?"u":"s")+number.str().str();
   if(!constants.emplace(value->getName().str(),description).second)return {};
  }
  auto named=[](StringRef name){return std::to_string(name.size())+":"+name.str();};
  std::string result="e"+named(record->getName())+":"+
   std::to_string(bool(record->getFlags()&DINode::FlagEnumClass))+"("+*underlying+"){";
  for(auto &[name,value]:constants)result+=named(name)+"="+value+";";
  return result+"}";
 }
 if(record->getTag()==dwarf::DW_TAG_array_type){
  std::string result;
  for(auto *element:record->getElements()){
   auto *range=dyn_cast<DISubrange>(element);if(!range)return {};
   auto *count=range->getCount().dyn_cast<ConstantInt *>();
   auto lower=range->getLowerBound();auto *zero=lower.dyn_cast<ConstantInt *>();
   auto *array=dyn_cast<ArrayType>(physical);
   if(!count || count->isNegative() || count->isZero() || count->getValue().getActiveBits()>63 ||
      (!lower.isNull()&&(!zero||!zero->isZero())) || !range->getUpperBound().isNull() ||
      !range->getStride().isNull() || !array || array->getNumElements()!=count->getZExtValue())return {};
   result+="a"+std::to_string(array->getNumElements())+":";physical=array->getElementType();
  }
  auto child=nativeDataType(record->getBaseType(),physical,layout,active);if(!child)return {};
  return result+"("+*child+")";
 }
 if(record->getTag()!=dwarf::DW_TAG_structure_type)return {};
 auto *storage=dyn_cast<StructType>(physical);
 if(!storage || storage->isOpaque() || storage->getNumElements()!=record->getElements().size())return {};
 auto *offsets=layout.getStructLayout(storage);
 auto named=[](StringRef name){return std::to_string(name.size())+":"+name.str();};
 std::string result="s"+named(record->getName())+":"+std::to_string(record->getSizeInBits())+"{";
 for(unsigned index=0;index<storage->getNumElements();++index){
  auto *field=dyn_cast<DIDerivedType>(record->getElements()[index]);
  if(!field || field->getTag()!=dwarf::DW_TAG_member || field->isStaticMember() || field->isBitField() ||
     !field->getAnnotations().empty() || field->getOffsetInBits()!=offsets->getElementOffsetInBits(index))return {};
  auto *cell=storage->getElementType(index);
  if(!cell->isSized() || layout.getTypeAllocSize(cell).isScalable() ||
     field->getSizeInBits()!=layout.getTypeAllocSize(cell).getFixedValue()*8)return {};
  auto child=nativeDataType(field->getBaseType(),cell,layout,active);if(!child)return {};
  result+=named(field->getName())+":"+std::to_string(field->getOffsetInBits())+"("+*child+");";
 }
 return result+"}";
}
// Some C records contain explicit LLVM byte arrays for alignment padding.
// Map every C field to its actual cell, keeping the old field-type rules;
// additional cells must be byte arrays entirely in gaps between those fields.
inline std::optional<std::string> nativeDataRecordPadding(llvm::GlobalVariable &global) {
 using namespace llvm;
 auto *source=nativeDataSource(global);
 if(!source || global.isThreadLocal() || global.getAddressSpace() ||
    global.isExternallyInitialized() ||
    (global.hasSection()&&global.getSection()!=".data..read_mostly"))return {};
 DIType *type=source->getType();std::set<DIType *> seen;std::vector<unsigned> qualifiers;
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(!seen.insert(type).second || !derived->getAnnotations().empty() ||
     (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return {};
  if(tag!=dwarf::DW_TAG_typedef)qualifiers.push_back(tag);
  type=derived->getBaseType();
 }
 auto *record=dyn_cast_or_null<DICompositeType>(type);
 auto *storage=dyn_cast<StructType>(global.getValueType());
 if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->isForwardDecl() ||
    !record->getAnnotations().empty() || record->getElements().empty() ||
    (record->getFlags()&DINode::FlagVector) || !storage || !storage->isSized())return {};
 const auto &layout=global.getParent()->getDataLayout();auto bytes=layout.getTypeAllocSize(storage);
 if(bytes.isScalable() || bytes.getFixedValue()>UINT64_MAX/8 || record->getSizeInBits()!=bytes.getFixedValue()*8)return {};
 auto *offsets=layout.getStructLayout(storage);unsigned index=0,padding=0;
 auto named=[](StringRef name){return std::to_string(name.size())+":"+name.str();};
 std::string result="pad"+named(record->getName())+":"+std::to_string(record->getSizeInBits())+":"+
  std::to_string(storage->isPacked())+":"+std::to_string(layout.getABITypeAlign(storage).value())+"{";
 auto skip=[&](uint64_t limit) {
  while(index<storage->getNumElements() && offsets->getElementOffsetInBits(index)<limit) {
   auto *array=dyn_cast<ArrayType>(storage->getElementType(index));
   if(!array || !array->getElementType()->isIntegerTy(8) || !array->getNumElements())return false;
   uint64_t at=offsets->getElementOffsetInBits(index);
   if(at>limit || array->getNumElements()>(limit-at)/8)return false;
   result+="g"+std::to_string(at)+":"+std::to_string(array->getNumElements())+";";
   ++index;++padding;
  }
  return true;
 };
 uint64_t cursor=0;
 for(auto *element:record->getElements()) {
  auto *field=dyn_cast<DIDerivedType>(element);
  if(!field || field->getTag()!=dwarf::DW_TAG_member || field->isStaticMember() || field->isBitField() ||
     !field->getAnnotations().empty() || !field->getSizeInBits())return {};
  uint64_t at=field->getOffsetInBits(),bits=field->getSizeInBits();
  if(at<cursor || at>record->getSizeInBits() || bits>record->getSizeInBits()-at || !skip(at) ||
     index>=storage->getNumElements() || offsets->getElementOffsetInBits(index)!=at)return {};
  auto *cell=storage->getElementType(index++);
  if(!cell->isSized() || layout.getTypeAllocSize(cell).isScalable() ||
     bits!=layout.getTypeAllocSize(cell).getFixedValue()*8)return {};
  std::set<DIType *> active;auto child=nativeDataType(field->getBaseType(),cell,layout,active);
  if(!child)return {};
  result+=named(field->getName())+":"+std::to_string(at)+"("+*child+");";cursor=at+bits;
 }
 if(!skip(record->getSizeInBits()) || index!=storage->getNumElements() || !padding)return {};
 result+="}";
 for(auto i=qualifiers.rbegin();i!=qualifiers.rend();++i)result="q"+std::to_string(*i)+"("+result+")";
 return result;
}

// A union or a bitfield need not have one LLVM cell per C member. Its
// original C allocation can still be imported: retain complete physical
// storage and compare the entire source type at binding, including every
// union alternative and bitfield position. This marker is not a type
// fingerprint and must never replace that comparison.
inline constexpr char nativeDataRecordContract[]="source-record";
inline bool nativeDataRecordStorage(llvm::GlobalVariable &global) {
 using namespace llvm;
 auto *source=nativeDataSource(global);
 if(!source || global.isInterposable() ||
    (!global.hasLocalLinkage()&&!global.hasExternalLinkage()) ||
    global.isThreadLocal() || global.getAddressSpace() ||
    global.isExternallyInitialized() || !global.getValueType()->isSized() ||
    (global.hasSection()&&global.getSection()!=".data..read_mostly"))return false;
 DIType *type=source->getType();std::set<DIType *> qualifiers;
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(!qualifiers.insert(type).second || !derived->getAnnotations().empty() ||
     (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type))return false;
  type=derived->getBaseType();
 }
 auto *record=dyn_cast_or_null<DICompositeType>(type);
 auto &layout=global.getParent()->getDataLayout();
 auto bytes=layout.getTypeAllocSize(global.getValueType());
 if(!record || record->isForwardDecl() || !record->getAnnotations().empty() ||
    (record->getFlags()&DINode::FlagVector) || bytes.isScalable() ||
    bytes.getFixedValue()>UINT64_MAX/8 || !bytes.getFixedValue() ||
    record->getSizeInBits()!=bytes.getFixedValue()*8 ||
    !sameObjectStorage(global.getValueType(),global.getValueType(),layout))return false;
 std::set<DIType *> seen;
 auto contains=[&](DIType *value,auto &self)->bool {
  if(!value || !seen.insert(value).second)return false;
  if(auto *derived=dyn_cast<DIDerivedType>(value)) {
   // Pointees do not occupy this allocation. Their full types are checked
   // separately at binding, as they are for ordinary public definitions.
   if(derived->getTag()==dwarf::DW_TAG_pointer_type)return false;
   return derived->isBitField() || self(derived->getBaseType(),self);
  }
  auto *aggregate=dyn_cast<DICompositeType>(value);
  if(!aggregate)return false;
  if(aggregate->getTag()==dwarf::DW_TAG_union_type)return true;
  if(aggregate->getTag()==dwarf::DW_TAG_array_type)return self(aggregate->getBaseType(),self);
  if(aggregate->getTag()!=dwarf::DW_TAG_structure_type)return false;
  for(auto *member:aggregate->getElements())
   if(self(dyn_cast<DIType>(member),self))return true;
  return false;
 };
 return contains(type,contains);
}

inline std::optional<std::string> nativeDataStorage(llvm::GlobalVariable &global) {
 auto *source=nativeDataSource(global);
 if(!source || global.isThreadLocal() || global.getAddressSpace() ||
    global.isExternallyInitialized() ||
    (global.hasSection()&&global.getSection()!=".data..read_mostly"))return {};
 std::set<llvm::DIType *> active;
 if(auto known=nativeDataType(source->getType(),global.getValueType(),global.getParent()->getDataLayout(),active))return known;
 if(auto known=nativeDataRecordPadding(global))return known;
 if(nativeDataRecordStorage(global))return nativeDataRecordContract;
 return {};
}
// Opaque LLVM pointers cannot distinguish int *, char *, a changed record or
// callback prototype. Reuse the shared recursive source-type comparison; this
// supplies no dereference permission, lifetime fact or effects containment.
inline bool sameNativeDataPointers(llvm::DIType *a,llvm::DIType *b) {
 using namespace llvm;
 auto collect=[](DIType *type,std::vector<DIType *> &pointers,auto &self)->void {
  if(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
   if(derived->getTag()==dwarf::DW_TAG_pointer_type)pointers.push_back(type);
   else self(derived->getBaseType(),pointers,self);
  }else if(auto *record=dyn_cast_or_null<DICompositeType>(type)){
   if(record->getTag()==dwarf::DW_TAG_array_type)self(record->getBaseType(),pointers,self);
   else if(record->getTag()==dwarf::DW_TAG_structure_type)
    for(auto *element:record->getElements())self(dyn_cast<DIType>(element),pointers,self);
  }
 };
 std::vector<DIType *> left,right;collect(a,left,collect);collect(b,right,collect);
 if(left.size()!=right.size())return false;
 for(unsigned i=0;i<left.size();++i){
  std::set<std::pair<DIType *,DIType *>> seen;
  if(!::component_link::sameSourceType(left[i],right[i],seen,true,true))return false;
 }
 return true;
}
// Mutable imports retain live Linux state. Read-only imports must also retain
// the source value: discarding a changed initializer would hide that change.
inline bool sameNativeConstant(const llvm::Constant *a,const llvm::Constant *b) {
 using namespace llvm;
 if(!a||!b)return false;
 if(auto *integer=dyn_cast<ConstantInt>(a)){
  auto *other=dyn_cast<ConstantInt>(b);
  return other&&integer->getType()==other->getType()&&integer->getValue()==other->getValue();
 }
 uint64_t count=0;
 if(auto *array=dyn_cast<ArrayType>(a->getType())){
  auto *other=dyn_cast<ArrayType>(b->getType());if(!other||array->getNumElements()!=other->getNumElements())return false;
  count=array->getNumElements();
 }else if(auto *record=dyn_cast<StructType>(a->getType())){
  auto *other=dyn_cast<StructType>(b->getType());if(!other||record->getNumElements()!=other->getNumElements())return false;
  count=record->getNumElements();
 }else return false;
 for(uint64_t i=0;i<count;++i)if(!sameNativeConstant(a->getAggregateElement(i),b->getAggregateElement(i)))return false;
 return true;
}
inline llvm::GlobalVariable *nativeDataAlias(llvm::GlobalAlias &alias) {
 auto *global=llvm::dyn_cast<llvm::GlobalVariable>(alias.getAliasee());
 return alias.hasExternalLinkage() && !alias.isInterposable() && global &&
  alias.getValueType()==global->getValueType() &&
  alias.getAddressSpace()==global->getAddressSpace() ? global : nullptr;
}
} // namespace ebpfos::native_set
