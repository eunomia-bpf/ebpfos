// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/Operator.h"
#include <functional>

namespace ebpfos {
// An outlined worker can reload an object from an erased capture frame. Its
// original aggregate GEP still describes the source write, even though the
// capture supplies no type, lifetime or writable-pointer proof. Recover only
// write coordinates; every actual register and stored value remains checked.
class SourceAccessStorage {
  ImageTypes &types;
  std::function<bool(llvm::Type *,unsigned)> physical;
  llvm::StringMap<llvm::SmallVector<llvm::DICompositeType *,2>> declarations;
  llvm::DenseMap<llvm::StructType *,unsigned> roots;
  unsigned root(llvm::StructType *record) {
    using namespace llvm;
    auto found=roots.find(record);
    if(found!=roots.end())return found->second;
    unsigned result=0;
    if(!record->isOpaque() && record->hasName()) {
      StringRef name=record->getName();
      if(name.consume_front("struct.")) {
        auto source=declarations.find(name);
        auto ids=types.image.find(BTF_KIND_STRUCT,name);
        if(source!=declarations.end() && ids.size()==1 &&
            !types.declarationTags.count(ids.front()) && physical(record,ids.front())) {
          bool valid=true;
          for(auto *description:source->second) {
            auto *scope=description->getScope();
            valid &= (!scope || isa<DIFile>(scope)) &&
                objectParameterLayout(types,ids.front(),description);
          }
          if(valid)result=ids.front();
        }
      }
    }
    roots[record]=result;return result;
  }
public:
  SourceAccessStorage(llvm::Module &module,ImageTypes &types,
      std::function<bool(llvm::Type *,unsigned)> physical)
      :types(types),physical(std::move(physical)) {
    llvm::DebugInfoFinder debug;debug.processModule(module);
    for(auto *type:debug.types())
      if(auto *record=llvm::dyn_cast<llvm::DICompositeType>(type);
          record && record->getTag()==llvm::dwarf::DW_TAG_structure_type &&
          !record->isForwardDecl() && !record->getName().empty())
        declarations[record->getName()].push_back(record);
  }
  llvm::SmallVector<Address,4> writes(llvm::Value *address,unsigned bytes) {
    using namespace llvm;
    SmallVector<Address,4> result;
    if(!bytes || bytes>8 || !address->getType()->isPointerTy() ||
        address->getType()->getPointerAddressSpace() ||
        types.layout.getIndexSizeInBits(0)!=64)return result;
    // Symbols keep their independent allocation, mutability and native VAR
    // binding requirements. An aggregate spelling cannot replace those
    // checks, including when a PHI/select has another non-symbol arm.
    SmallVector<const Value *,4> objects;
    getUnderlyingObjects(address,objects,nullptr,0);
    if(any_of(objects,[](const Value *value){return isa<GlobalValue>(value);}))return result;
    APInt displacement(64,0);SmallPtrSet<Value *,8> seen;
    while(seen.insert(address).second) {
      if(auto *gep=dyn_cast<GEPOperator>(address)) {
        APInt offset(64,0);
        if(gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(types.layout,offset))break;
        displacement+=offset;
        if(auto *record=dyn_cast<StructType>(gep->getSourceElementType()))
          if(unsigned id=root(record);id && !displacement.isNegative()) {
            uint64_t at=displacement.getZExtValue();auto *native=types.image.type(id);
            if(at<native->size && bytes<=native->size-at) {
              Address item{id,int64_t(at)};
              if(!is_contained(result,item))result.push_back(item);
            }
          }
        address=gep->getPointerOperand();continue;
      }
      if(auto *cast=dyn_cast<BitCastOperator>(address)) {
        address=cast->getOperand(0);
        if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())break;
        continue;
      }
      break;
    }
    return result;
  }
};
} // namespace ebpfos
