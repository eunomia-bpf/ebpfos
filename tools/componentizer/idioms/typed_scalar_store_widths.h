// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_argument_storage.h"
#include "scalar_write_region.h"
#include "../native_set/global_storage_views.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos {
// Native VAR identity and exact physical layout locate scalar boundaries for
// width retention only. No symbol is exposed and no write is authorized here.
template<class StorageMatches>
inline DenseMap<Value *,unsigned> scalarStoreSymbolRoots(Module &module,
    ImageTypes &types,StorageMatches matches) {
  DenseMap<Value *,unsigned> roots;
  for(GlobalVariable &global:module.globals()) {
    if(global.getAddressSpace() || global.isThreadLocal() || global.isConstant())continue;
    auto ids=types.image.storageVariables(global.getName());
    if(ids.size()!=1)continue;
    unsigned root=types.image.type(ids.front())->type;
    if(unsigned value=native_set::globalStorageValue(types.image.data,root))root=value;
    if(matches(global.getValueType(),root))roots[&global]=root;
  }
  return roots;
}
// Keep separate source stores when merging them would cross a native BTF
// field boundary. Volatile here retains the existing access widths/counts;
// it adds no access, fence, atomicity, pointer fact or stronger source ABI.
// Atomic/volatile operations already have their own indivisible semantics.
inline unsigned preserveTypedScalarStoreWidths(Module &module,ImageTypes &types,
    const DenseMap<Value *,unsigned> &storageRoots=DenseMap<Value *,unsigned>()) {
  struct Write {StoreInst *store;Value *base;unsigned root;int64_t offset;unsigned bytes;};
  SmallPtrSet<StoreInst *,16> retain;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    DenseMap<Value *,unsigned> roots(storageRoots);
    for(Argument &argument:function.args())
      if(unsigned root=sourceArgumentStorage(argument,types,true))roots[&argument]=root;
    for(BasicBlock &block:function) {
      SmallVector<Write,8> writes;
      for(Instruction &instruction:block)if(auto *store=dyn_cast<StoreInst>(&instruction)) {
        auto *integer=dyn_cast<IntegerType>(store->getValueOperand()->getType());
        if(!integer || (integer->getBitWidth()!=8 && integer->getBitWidth()!=16 &&
            integer->getBitWidth()!=32) || store->isVolatile() || store->isAtomic() ||
            store->getPointerAddressSpace())continue;
        int64_t offset=0;Value *base=GetPointerBaseWithConstantOffset(store->getPointerOperand(),offset,types.layout);
        unsigned root=roots.lookup(base);
        unsigned bytes=integer->getBitWidth()/8;std::set<unsigned> active;
        if(!root || offset<0 || !scalarWriteRegion(types.image,root,offset,bytes,active))continue;
        writes.push_back({store,base,root,offset,bytes});
      }
      for(unsigned i=0;i<writes.size();++i)for(unsigned j=i+1;j<writes.size();++j) {
        auto a=writes[i],b=writes[j];
        if(a.base!=b.base || a.root!=b.root)continue;
        if(a.offset>b.offset)std::swap(a,b);
        unsigned bytes=a.bytes+b.bytes;
        if(a.offset>INT64_MAX-a.bytes || a.offset+a.bytes!=b.offset ||
            (bytes!=2 && bytes!=4 && bytes!=8))continue;
        std::set<unsigned> active;
        if(scalarWriteRegion(types.image,a.root,a.offset,bytes,active))continue;
        retain.insert(a.store);retain.insert(b.store);
      }
    }
  }
  for(StoreInst *store:retain)store->setVolatile(true);
  return retain.size();
}
} // namespace ebpfos
