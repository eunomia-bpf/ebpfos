// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "source_write_identity.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/ADT/ScopeExit.h"
#include <optional>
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
  SourceWriteIdentity nominalWrites;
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
      :types(types),physical(std::move(physical)),nominalWrites(module) {
    llvm::DebugInfoFinder debug;debug.processModule(module);
    for(auto *type:debug.types())
      if(auto *record=llvm::dyn_cast<llvm::DICompositeType>(type);
          record && record->getTag()==llvm::dwarf::DW_TAG_structure_type &&
          !record->isForwardDecl() && !record->getName().empty())
        declarations[record->getName()].push_back(record);
  }
  // Option F needs the types named by an actual source write even when its
  // index or width has no exact field permission. This is a type inventory,
  // not a memory-access proof. Do not follow a loaded pointer through its
  // storage address: the containing object is not its pointee. The ordinary
  // write resolver below still decides exact source coordinates separately.
  std::set<unsigned> writeTypes(llvm::Value *address) {
    using namespace llvm;
    std::set<unsigned> result;
    SmallPtrSet<Value *,32> seen;
    SmallVector<Value *,16> pending{address};
    while(!pending.empty()) {
      Value *value=pending.pop_back_val();
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !seen.insert(value).second)continue;
      if(auto *gep=dyn_cast<GEPOperator>(value)) {
        Type *source=gep->getSourceElementType();
        while(auto *array=dyn_cast<ArrayType>(source))source=array->getElementType();
        if(auto *record=dyn_cast<StructType>(source))
          // This inventory can widen authority under F. A conflicting source
          // argument and GEP name must not authorize either an inferred cast
          // or a layout alias. Exact field declarations use the same filter.
          if(!nominalWrites.conflictingRecord(address,record,types.layout))
            if(unsigned id=root(record))result.insert(id);
        pending.push_back(gep->getPointerOperand());
      } else if(auto *cast=dyn_cast<BitCastOperator>(value))
        pending.push_back(cast->getOperand(0));
      else if(auto *phi=dyn_cast<PHINode>(value))
        append_range(pending,phi->incoming_values());
      else if(auto *select=dyn_cast<SelectInst>(value)) {
        pending.push_back(select->getTrueValue());
        pending.push_back(select->getFalseValue());
      }
    }
    return result;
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
    // Joins select real source destinations; every arm must describe its
    // complete access. This union is authority for this store only, never a
    // field invariant or a proof about the pointer carried by the join.
    SmallPtrSet<Value *,16> active;
    std::function<std::optional<SmallVector<Address,4>>(Value *,APInt)> visit;
    visit=[&](Value *value,APInt displacement)
        -> std::optional<SmallVector<Address,4>> {
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !active.insert(value).second)return {};
      auto leave=make_scope_exit([&]{active.erase(value);});
      SmallVector<Address,4> found;
      auto append=[&](ArrayRef<Address> items) {
        for(auto item:items)if(!is_contained(found,item))found.push_back(item);
      };
      SmallVector<Value *,4> incoming;
      if(auto *phi=dyn_cast<PHINode>(value))
        incoming.append(phi->incoming_values().begin(),phi->incoming_values().end());
      else if(auto *select=dyn_cast<SelectInst>(value))
        incoming={select->getTrueValue(),select->getFalseValue()};
      if(!incoming.empty()) {
        for(Value *arm:incoming) {
          auto fields=visit(arm,displacement);
          if(!fields || fields->empty())return {};
          append(*fields);
        }
        return found;
      }
      if(auto *gep=dyn_cast<GEPOperator>(value)) {
        APInt offset(64,0);
        if(gep->getPointerAddressSpace() ||
            !gep->accumulateConstantOffset(types.layout,offset))return {};
        bool overflow=false;
        displacement=displacement.sadd_ov(offset,overflow);
        if(overflow)return {};
        // A matching physical layout does not resolve a conflicting original
        // argument type. Withhold this fallback's coordinates; independent
        // argument/global bindings are still handled by the ordinary resolver.
        if(auto *record=dyn_cast<StructType>(gep->getSourceElementType());
            record && !nominalWrites.conflictingRecord(address,record,types.layout))
          if(unsigned id=root(record);id && !displacement.isNegative()) {
            uint64_t at=displacement.getZExtValue();auto *native=types.image.type(id);
            if(at<native->size && bytes<=native->size-at)
              found.push_back({id,int64_t(at)});
          }
        auto parents=visit(gep->getPointerOperand(),displacement);
        if(parents)append(*parents);
      } else if(auto *cast=dyn_cast<BitCastOperator>(value)) {
        auto parents=visit(cast->getOperand(0),displacement);
        if(parents)append(*parents);
      }
      return found;
    };
    if(auto fields=visit(address,APInt(64,0)))result=*fields;
    return result;
  }
};
} // namespace ebpfos
