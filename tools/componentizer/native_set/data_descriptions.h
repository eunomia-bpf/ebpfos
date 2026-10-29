// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "read_globals.h"
#include "global_storage_views.h"
#include "source_array_storage.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <set>
#include <map>

namespace ebpfos::native_set {
inline bool scalarDataDescription(llvm::DIType *type,std::set<llvm::DIType *> seen={}) {
  using namespace llvm;
  if(!type || !seen.insert(type).second)return false;
  if(auto *d=dyn_cast<DIDerivedType>(type))
    return d->getAnnotations().empty() && (d->getTag()==dwarf::DW_TAG_typedef ||
        d->getTag()==dwarf::DW_TAG_const_type || d->getTag()==dwarf::DW_TAG_volatile_type) && scalarDataDescription(d->getBaseType(),seen);
  if(auto *b=dyn_cast<DIBasicType>(type))return
      (b->getSizeInBits()==8 || b->getSizeInBits()==16 || b->getSizeInBits()==32 || b->getSizeInBits()==64) &&
      (b->getEncoding()==dwarf::DW_ATE_signed || b->getEncoding()==dwarf::DW_ATE_unsigned ||
       b->getEncoding()==dwarf::DW_ATE_signed_char || b->getEncoding()==dwarf::DW_ATE_unsigned_char);
  auto *r=dyn_cast<DICompositeType>(type);
  if(!r || !r->getAnnotations().empty() || r->isForwardDecl())return false;
  if(r->getTag()==dwarf::DW_TAG_array_type)return scalarDataDescription(r->getBaseType(),seen);
  if(r->getTag()!=dwarf::DW_TAG_structure_type || r->getElements().empty())return false;
  for(auto *node:r->getElements()) {
    auto *m=dyn_cast<DIDerivedType>(node);
    if(!m || m->getTag()!=dwarf::DW_TAG_member || m->isStaticMember() || m->isBitField() ||
        !m->getAnnotations().empty() || !scalarDataDescription(m->getBaseType(),seen))return false;
  }
  return true;
}

// Matching-image BTF supplies a C data declaration, never an allocation or
// permission. Ordinary layout and complete-use checks still decide imports.
inline uint64_t scalarDataBits(llvm::DIType *type) {
  std::set<llvm::DIType *> seen;
  while(auto *derived=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
    if(!seen.insert(type).second || (derived->getTag()!=llvm::dwarf::DW_TAG_typedef &&
        derived->getTag()!=llvm::dwarf::DW_TAG_const_type && derived->getTag()!=llvm::dwarf::DW_TAG_volatile_type))return 0;
    type=derived->getBaseType();
  }
  return type?type->getSizeInBits():0;
}
// C permits const on an array element rather than on the array itself. Keep
// that qualifier when completing a read-only extern from its actual image
// declaration; a mutable native object cannot supply a const source promise.
inline bool constantDataDescription(llvm::DIType *type,
    std::set<llvm::DIType *> seen={}) {
  using namespace llvm;
  if(!type || !seen.insert(type).second)return false;
  if(auto *derived=dyn_cast<DIDerivedType>(type)) {
    if(!derived->getAnnotations().empty())return false;
    if(derived->getTag()==dwarf::DW_TAG_const_type)return true;
    return (derived->getTag()==dwarf::DW_TAG_typedef ||
        derived->getTag()==dwarf::DW_TAG_volatile_type) &&
        constantDataDescription(derived->getBaseType(),seen);
  }
  auto *array=dyn_cast<DICompositeType>(type);
  return array && array->getTag()==dwarf::DW_TAG_array_type &&
      constantDataDescription(array->getBaseType(),seen);
}
inline bool sameScalarDataStorage(llvm::Type *source,llvm::Type *capture,
    const llvm::DataLayout &layout,bool incomplete=false) {
  using namespace llvm;
  if(auto *a=dyn_cast<IntegerType>(source)) {
    unsigned bits=a->getBitWidth();
    return (bits==8 || bits==16 || bits==32 || bits==64) && capture->isIntegerTy(bits);
  }
  if(auto *a=dyn_cast<ArrayType>(source)) {
    auto *b=dyn_cast<ArrayType>(capture);
    return b && (a->getNumElements()==b->getNumElements() || (incomplete && !a->getNumElements())) &&
        sameScalarDataStorage(a->getElementType(),b->getElementType(),layout);
  }
  auto *a=dyn_cast<StructType>(source),*b=dyn_cast<StructType>(capture);
  if(!a || !b || a->isOpaque() || b->isOpaque() || a->isPacked() || b->isPacked() ||
      !a->getNumElements() || a->getNumElements()!=b->getNumElements())return false;
  auto *left=layout.getStructLayout(a),*right=layout.getStructLayout(b);
  if(left->getSizeInBytes()!=right->getSizeInBytes())return false;
  for(unsigned i=0;i<a->getNumElements();++i)
    if(left->getElementOffset(i)!=right->getElementOffset(i) ||
        !sameScalarDataStorage(a->getElementType(i),b->getElementType(i),layout))return false;
  return true;
}
template<class DebugTypes,class StorageMatches>
inline unsigned materializeImageDataDescriptions(llvm::Module &module,
    ebpfos::ImageTypes &types,StorageMatches storageMatches) {
  using namespace llvm;
  auto *units=module.getNamedMetadata("llvm.dbg.cu");if(!units || !units->getNumOperands())return 0;
  auto *unit=cast<DICompileUnit>(units->getOperand(0));
  SmallVector<DIGlobalVariableExpression *,8> added;
  std::map<DIGlobalVariableExpression *,DICompileUnit *> declaredScopes;
  SmallPtrSet<DIGlobalVariableExpression *,8> removed;
  DIBuilder debug(module,true);unsigned changed=0;
  auto *file=debug.createFile("matching-image-native-data",".");
  auto allocated=persistentGlobalVariables(types);
  SmallVector<GlobalVariable *,16> globals;for(auto &g:module.globals())globals.push_back(&g);
  for(auto *global:globals) {
    if(!global->isDeclaration() || global->use_empty() ||
        global->isThreadLocal() || global->getAddressSpace() ||
        !global->hasExternalLinkage() || global->getSection()==".ksyms" ||
        global->getSection().contains("percpu"))continue;
    SmallVector<DIGlobalVariableExpression *,2> old;ebpfos::sourceGlobalDebug(*global,old);
    // Line-zero definitions synthesized from LLVM storage are not source C
    // declarations. Preserve genuine source descriptions and every annotation.
    bool physical=true;
    for(auto *value:old) {
      auto *v=value->getVariable();
      physical &= !value->getExpression()->getNumElements() && !v->getLine() &&
          v->isDefinition() && v->getLinkageName()==global->getName() &&
          v->getAnnotations().empty() && scalarDataDescription(v->getType());
    }
    // A complete source array already states its extent. Reattaching an image
    // description must preserve it rather than report another completion.
    if(!physical)if(auto *array=dyn_cast<ArrayType>(global->getValueType()))
      if(array->getNumElements() && array->isSized() &&
          llvm::all_of(old,[&](auto *value) {
            return scalarDataBits(value->getVariable()->getType())==
                module.getDataLayout().getTypeAllocSize(array)*8;
          }))continue;
    bool declaredArray=!physical && isa<ArrayType>(global->getValueType());
    if(!physical && !declaredArray)continue;
    auto ids=types.image.storageVariables(global->getName());if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);
    if(!allocated.count(variable) || btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED ||
        types.declarationTags.count(ids[0]))continue;
    unsigned valueType=globalStorageValue(types.image.data,variable->type);
    if(!valueType)valueType=variable->type;
    if(declaredArray) {
      auto bytes=btf__resolve_size(types.image.data,valueType);
      if(bytes<=0)continue;
      std::vector<SourceArrayStorage> complete;bool compatible=true;
      for(auto *value:old) {
        auto *v=value->getVariable();
        auto array=sourceArrayStorage(global->getValueType(),v->getType(),bytes,
            module.getDataLayout(),debug);
        std::set<std::pair<unsigned,DIType *>> seen;
        if(value->getExpression()->getNumElements() || !array ||
            !storageMatches(array->storage,valueType) ||
            !types.describes(valueType,array->description,seen,false,true)) {compatible=false;break;}
        complete.push_back(std::move(*array));
      }
      if(!compatible || complete.empty())continue;
      if(global->getValueType()!=complete[0].storage) {
        auto *next=new GlobalVariable(module,complete[0].storage,global->isConstant(),
            GlobalValue::ExternalLinkage,nullptr,"");
        next->copyAttributesFrom(global);SmallVector<std::pair<unsigned,MDNode *>,8> metadata;
        global->getAllMetadata(metadata);for(auto [kind,node]:metadata)next->setMetadata(kind,node);
        next->takeName(global);global->replaceAllUsesWith(next);global->eraseFromParent();global=next;
      }
      global->eraseMetadata(LLVMContext::MD_dbg);
      for(unsigned i=0;i<old.size();++i) {
        auto *v=old[i]->getVariable();
        auto *next=debug.createGlobalVariableExpression(v->getScope(),v->getName(),v->getLinkageName(),
            v->getFile(),v->getLine(),complete[i].description,v->isLocalToUnit(),v->isDefinition(),
            old[i]->getExpression(),v->getStaticDataMemberDeclaration(),nullptr,
            v->getAlignInBits(),v->getAnnotations());
        global->addDebugInfo(next);removed.insert(old[i]);
        auto *owner=dyn_cast_or_null<DICompileUnit>(v->getScope());
        declaredScopes[next]=owner?owner:unit;
      }
      ++changed;continue;
    }
    DebugTypes descriptions(types,debug,file,true);
    auto *type=dyn_cast_or_null<DIType>(descriptions.get(valueType));
    if(!descriptions.supported || !scalarDataDescription(type) ||
        (global->isConstant() && !constantDataDescription(type)))continue;
    Type *storage=global->getValueType();
    if(auto *array=dyn_cast<ArrayType>(storage);array && !array->getNumElements()) {
      auto *actual=types.image.type(types.image.strip(valueType));
      if(!actual || !btf_is_array(actual) || !btf_array(actual)->nelems)continue;
      storage=ArrayType::get(array->getElementType(),btf_array(actual)->nelems);
    }
    if(!sameScalarDataStorage(global->getValueType(),storage,module.getDataLayout(),true) ||
        !storageMatches(storage,valueType) || !type || scalarDataBits(type)!=
          module.getDataLayout().getTypeAllocSize(storage)*8)continue;
    // Complete only an extern declaration; do not create source storage.
    if(storage!=global->getValueType()) {
      auto *next=new GlobalVariable(module,storage,global->isConstant(),
          GlobalValue::ExternalLinkage,nullptr,"");
      next->copyAttributesFrom(global);
      SmallVector<std::pair<unsigned,MDNode *>,8> metadata;global->getAllMetadata(metadata);
      for(auto [kind,node]:metadata)next->setMetadata(kind,node);
      next->takeName(global);global->replaceAllUsesWith(next);global->eraseFromParent();global=next;
    }
    auto *value=debug.createGlobalVariableExpression(unit,global->getName(),global->getName(),
        file,1,type,false,false);
    for(auto *value:old)removed.insert(value);
    global->eraseMetadata(LLVMContext::MD_dbg);global->addDebugInfo(value);added.push_back(value);++changed;
  }
  debug.finalize();
  if(changed)for(auto *node:units->operands()) {
    auto *cu=cast<DICompileUnit>(node);SmallVector<Metadata *,16> retained;
    for(auto *value:cu->getGlobalVariables())if(!removed.contains(value)) {
      auto where=declaredScopes.find(value);
      if(where==declaredScopes.end() || where->second==cu)retained.push_back(value);
    }
    if(cu==unit)for(auto *value:added)if(!is_contained(retained,value))retained.push_back(value);
    for(auto [value,owner]:declaredScopes)if(owner==cu && !is_contained(retained,value))retained.push_back(value);
    cu->replaceGlobalVariables(MDTuple::get(module.getContext(),retained));
  }
  return changed;
}
} // namespace ebpfos::native_set
