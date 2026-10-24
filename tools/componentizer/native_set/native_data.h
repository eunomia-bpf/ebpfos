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
  !isa<DISubprogram>(source->getScope()) ? source : nullptr;
}
struct NativeDataScalar {
 unsigned bits,encoding;std::vector<unsigned> qualifiers;
 bool operator==(const NativeDataScalar &other)const {
  return bits==other.bits && encoding==other.encoding && qualifiers==other.qualifiers;
 }
};
inline std::optional<NativeDataScalar> nativeDataScalar(llvm::GlobalVariable &global) {
 using namespace llvm;
 auto *source=nativeDataSource(global);auto *physical=dyn_cast<IntegerType>(global.getValueType());
 if(!source || !physical || global.isConstant() || global.isThreadLocal() ||
    global.getAddressSpace() || global.isExternallyInitialized() || global.hasSection())return {};
 unsigned bits=physical->getBitWidth();if(bits!=8&&bits!=16&&bits!=32&&bits!=64)return {};
 NativeDataScalar result{bits,0,{}};DIType *type=source->getType();
 for(unsigned depth=0;depth<32;++depth){
  auto *derived=dyn_cast_or_null<DIDerivedType>(type);if(!derived)break;
  unsigned tag=derived->getTag();if(!derived->getAnnotations().empty())return {};
  if(tag==dwarf::DW_TAG_typedef){} // The underlying C type is the storage contract.
  else if(tag==dwarf::DW_TAG_const_type || tag==dwarf::DW_TAG_volatile_type ||
          tag==dwarf::DW_TAG_restrict_type)result.qualifiers.push_back(tag);
  else return {};
  type=derived->getBaseType();
 }
 auto *basic=dyn_cast_or_null<DIBasicType>(type);if(!basic || basic->getSizeInBits()!=bits)return {};
 result.encoding=basic->getEncoding();
 if(result.encoding!=dwarf::DW_ATE_signed && result.encoding!=dwarf::DW_ATE_unsigned &&
    result.encoding!=dwarf::DW_ATE_signed_char && result.encoding!=dwarf::DW_ATE_unsigned_char)return {};
 return result;
}
inline llvm::GlobalVariable *nativeDataAlias(llvm::GlobalAlias &alias) {
 auto *global=llvm::dyn_cast<llvm::GlobalVariable>(alias.getAliasee());
 return alias.hasExternalLinkage() && !alias.isInterposable() && global &&
  alias.getValueType()==global->getValueType() &&
  alias.getAddressSpace()==global->getAddressSpace() ? global : nullptr;
}
} // namespace ebpfos::native_set
