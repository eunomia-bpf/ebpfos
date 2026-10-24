// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <llvm/IR/GlobalAlias.h>
#include <llvm/IR/GlobalVariable.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/ADT/SmallVector.h>
#include <optional>
#include <vector>
namespace ebpfos::native_set {
inline llvm::DIGlobalVariable *nativeDataSource(llvm::GlobalVariable &global) {
 using namespace llvm;
 SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
 if(descriptions.size()!=1 || descriptions[0]->getExpression()->getNumElements())return nullptr;
 auto *source=descriptions[0]->getVariable();
 return source && source->isDefinition() && source->getFile() &&
  !isa_and_nonnull<DISubprogram>(source->getScope()) ? source : nullptr;
}
struct NativeDataScalar {
 unsigned bits,encoding;std::vector<unsigned> qualifiers;
 bool operator==(const NativeDataScalar &other)const {
  return bits==other.bits && encoding==other.encoding && qualifiers==other.qualifiers;
 }
};
struct NativeDataStorage {
 NativeDataScalar element;std::vector<uint64_t> dimensions;
 bool operator==(const NativeDataStorage &other)const {
  return element==other.element && dimensions==other.dimensions;
 }
};
inline std::optional<NativeDataStorage> nativeDataStorage(llvm::GlobalVariable &global) {
 using namespace llvm;
 auto *source=nativeDataSource(global);Type *physical=global.getValueType();
 if(!source || global.isConstant() || global.isThreadLocal() ||
    global.getAddressSpace() || global.isExternallyInitialized() ||
    (global.hasSection()&&global.getSection()!=".data..read_mostly"))return {};
 NativeDataStorage storage{{0,0,{}},{}};auto &result=storage.element;
 DIType *type=source->getType();
 for(unsigned depth=0;depth<32;++depth){
  if(auto *array=dyn_cast_or_null<DICompositeType>(type)){
   if(array->getTag()!=dwarf::DW_TAG_array_type ||
      (array->getFlags()&DINode::FlagVector) || array->getElements().empty())return {};
   // Keep every source dimension, including equal-sized but reshaped arrays.
   // Dynamic bounds, custom strides and nonzero lower bounds have no C import.
   result.qualifiers.push_back(dwarf::DW_TAG_array_type);
   for(auto *element:array->getElements()){
    auto *range=dyn_cast<DISubrange>(element);if(!range)return {};
    auto *count=range->getCount().dyn_cast<ConstantInt *>();
    auto lower=range->getLowerBound();auto *zero=lower.dyn_cast<ConstantInt *>();
    auto *layout=dyn_cast<ArrayType>(physical);
    if(!count || count->isNegative() || count->isZero() || count->getValue().getActiveBits()>63 ||
       (!lower.isNull()&&(!zero||!zero->isZero())) ||
       !range->getUpperBound().isNull() || !range->getStride().isNull() ||
       !layout || layout->getNumElements()!=count->getZExtValue())return {};
    storage.dimensions.push_back(layout->getNumElements());physical=layout->getElementType();
   }
   type=array->getBaseType();continue;
  }
  auto *derived=dyn_cast_or_null<DIDerivedType>(type);if(!derived)break;
  unsigned tag=derived->getTag();if(!derived->getAnnotations().empty())return {};
  if(tag==dwarf::DW_TAG_typedef){} // The underlying C type is the storage contract.
  else if(tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type ||
          tag==dwarf::DW_TAG_restrict_type)result.qualifiers.push_back(tag);
  else return {};
  type=derived->getBaseType();
 }
 auto *integer=dyn_cast<IntegerType>(physical);if(!integer)return {};
 unsigned bits=integer->getBitWidth();if(bits!=8&&bits!=16&&bits!=32&&bits!=64)return {};
 result.bits=bits;
 auto *basic=dyn_cast_or_null<DIBasicType>(type);if(!basic || basic->getSizeInBits()!=bits)return {};
 result.encoding=basic->getEncoding();
 if(result.encoding!=dwarf::DW_ATE_signed && result.encoding!=dwarf::DW_ATE_unsigned &&
    result.encoding!=dwarf::DW_ATE_signed_char && result.encoding!=dwarf::DW_ATE_unsigned_char)return {};
 return storage;
}
inline llvm::GlobalVariable *nativeDataAlias(llvm::GlobalAlias &alias) {
 auto *global=llvm::dyn_cast<llvm::GlobalVariable>(alias.getAliasee());
 return alias.hasExternalLinkage() && !alias.isInterposable() && global &&
  alias.getValueType()==global->getValueType() &&
  alias.getAddressSpace()==global->getAddressSpace() ? global : nullptr;
}
} // namespace ebpfos::native_set
