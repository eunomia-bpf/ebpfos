// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "source_argument_storage.h"
#include "scalar_write_region.h"
#include "union_representation_writes.h"
#include "../native_set/global_storage_views.h"
#include "percpu_area_types.h"
#include "percpu_selection.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"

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
// Optional layout roots for the existing stock per-CPU selectors. Resolve
// the original symbol in image BTF; metadata alone supplies no layout. This
// changes width retention only, never CPU bounds, pointer or write authority.
inline DenseMap<Value *,unsigned> scalarStoreSelectedRoots(Module &module,
    ImageTypes &types, DenseMap<Value *,unsigned> roots) {
  auto area = cpuAreaView(types.image);
  for (Function &function : module)
    for (Instruction &instruction : instructions(function)) {
      auto *call = dyn_cast<CallInst>(&instruction);
      if (!call || call->isInlineAsm() || call->hasOperandBundles() ||
          call->getCallingConv() != CallingConv::C ||
          !call->getType()->isPointerTy() || call->getType()->getPointerAddressSpace() ||
          (call->arg_size() != 1 && call->arg_size() != 2)) continue;
      auto *callee = dyn_cast<ConstantExpr>(call->getCalledOperand());
      auto *number = callee && callee->getOpcode() == Instruction::IntToPtr ?
          dyn_cast<ConstantInt>(callee->getOperand(0)) : nullptr;
      bool selector = number && number->getType()->isIntegerTy(64) &&
          ((number->getZExtValue() == 154 && call->arg_size() == 1) ||
           (number->getZExtValue() == 153 && call->arg_size() == 2 &&
            call->getArgOperand(1)->getType()->isIntegerTy(32)));
      auto *symbol = selector ? dyn_cast<GlobalVariable>(call->getArgOperand(0)) : nullptr;
      if (!symbol || !cpuSelectionSymbol(*symbol)) continue;
      unsigned root = roots.lookup(symbol);
      if (!root && area && symbol->getMetadata("ebpfos.percpu.area.root") &&
          symbol->getName() == types.image.name(area->variable)) root = area->type;
      if (root) roots[call] = root;
    }
  return roots;
}
// A short memset normally becomes eight-byte target stores. Retain native
// scalar field boundaries before that choice is made. Opaque parts keep the
// original aligned transfer windows and still require ordinary verification;
// this supplies no union, pointer, padding or write-authority permission.
inline unsigned lowerTypedScalarBulkSets(Module &module,ImageTypes &types,
    const DenseMap<Value *,unsigned> &storageRoots=DenseMap<Value *,unsigned>()) {
  struct Piece {unsigned offset,bytes;bool scalar;};
  unsigned count=0;
  for(Function &function:module) {
    DenseMap<Value *,unsigned> roots(storageRoots);
    for(Argument &argument:function.args())
      if(unsigned root=sourceArgumentStorage(argument,types,true))roots[&argument]=root;
    SmallVector<MemSetInst *,8> sets;
    for(Instruction &instruction:instructions(function))
      if(auto *set=dyn_cast<MemSetInst>(&instruction))sets.push_back(set);
    for(MemSetInst *set:sets) {
      auto *length=dyn_cast<ConstantInt>(set->getLength());
      if(set->isVolatile() || set->getDestAddressSpace() || !length ||
          length->isZero() || length->getValue().ugt(128*8))continue;
      int64_t offset=0;
      Value *base=GetPointerBaseWithConstantOffset(set->getRawDest(),offset,types.layout);
      unsigned root=roots.lookup(base),bytes=length->getZExtValue();
      int64_t size=root ? btf__resolve_size(types.image.data,root):0;
      if(offset<0 || size<=0 || uint64_t(offset)>uint64_t(size) ||
          bytes>uint64_t(size)-offset)continue;
      Align alignment=set->getDestAlign().valueOrOne();
      SmallVector<Piece,16> pieces;bool split=false;
      for(unsigned at=0;at<bytes;) {
        unsigned original=8;
        while(original>bytes-at || original>commonAlignment(alignment,at).value())original/=2;
        unsigned width=original;
        while(width) {
          std::set<unsigned> active;
          if(scalarWriteRegion(types.image,root,offset+at,width,active))break;
          width/=2;
        }
        bool scalar=width!=0;
        if(!width)width=original;
        split|=width!=original;pieces.push_back({at,width,scalar});at+=width;
      }
      if(!split || pieces.size()>128)continue;
      IRBuilder<> ir(set);ir.SetCurrentDebugLocation(set->getDebugLoc());
      auto owner=set->getMetadata("ebpfos.source.write.function");
      for(auto piece:pieces) {
        Value *address=ir.CreateGEP(ir.getInt8Ty(),set->getRawDest(),ir.getInt64(piece.offset));
        Instruction *write;
        auto *byte=dyn_cast<ConstantInt>(set->getValue());
        bool zeroWord=!piece.scalar && byte && byte->isZero() &&
            piece.bytes==types.layout.getPointerSize(0) &&
            unionRepresentationWrite(types.image,root,offset+piece.offset,piece.bytes) &&
            completeZeroPointerWords(types.image,root,offset+piece.offset,piece.bytes);
        if(piece.scalar || zeroWord) {
          auto *type=ir.getIntNTy(piece.bytes*8);
          uint64_t pattern=UINT64_MAX/255;
          Value *value=ir.CreateZExtOrTrunc(set->getValue(),type);
          if(piece.bytes>1)value=ir.CreateMul(value,ConstantInt::get(type,pattern));
          auto *store=ir.CreateStore(value,address);
          store->setAlignment(commonAlignment(alignment,piece.offset));
          // Prevent subsequent store merging from recreating the crossed
          // field access. The source bulk operation promised no scalar
          // atomicity or particular transfer width. Every original byte
          // is written once, including bytes left in opaque windows.
          store->setVolatile(true);write=store;
        } else write=ir.CreateMemSet(address,set->getValue(),piece.bytes,
                                     commonAlignment(alignment,piece.offset),false);
        if(owner)write->setMetadata("ebpfos.source.write.function",owner);
      }
      set->eraseFromParent();++count;
    }
  }
  return count;
}
// Keep separate source stores when merging them would cross a native BTF
// field boundary. Volatile here retains the existing access widths/counts;
// it adds no access, fence, atomicity, pointer fact or stronger source ABI.
// Atomic/volatile operations already have their own indivisible semantics.
inline unsigned preserveTypedScalarStoreWidths(Module &module,ImageTypes &types,
    const DenseMap<Value *,unsigned> &storageRoots=DenseMap<Value *,unsigned>()) {
  struct Write {StoreInst *store;Value *base;unsigned root;int64_t offset;unsigned bytes;};
  SmallPtrSet<StoreInst *,16> retain;
  unsigned split=0;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    DenseMap<Value *,unsigned> roots(storageRoots);
    for(Argument &argument:function.args())
      if(unsigned root=sourceArgumentStorage(argument,types,true))roots[&argument]=root;
    // The native frontend may already have combined a record assignment into
    // an integer store. Recover only scalar field boundaries of that exact
    // source-written span. Every byte must belong to a scalar leaf: padding,
    // pointer slots, pointer-bearing unions, bitfields and unknown roots keep the old store.
    SmallVector<StoreInst *,8> combined;
    for(Instruction &instruction:instructions(function))
      if(auto *store=dyn_cast<StoreInst>(&instruction))combined.push_back(store);
    for(StoreInst *store:combined) {
      auto *integer=dyn_cast<IntegerType>(store->getValueOperand()->getType());
      if(!integer || (integer->getBitWidth()!=16 && integer->getBitWidth()!=32 &&
          integer->getBitWidth()!=64) || store->isVolatile() || store->isAtomic() ||
          store->getPointerAddressSpace())continue;
      int64_t offset=0;
      Value *base=GetPointerBaseWithConstantOffset(store->getPointerOperand(),offset,types.layout);
      unsigned root=roots.lookup(base),bytes=integer->getBitWidth()/8;
      int64_t size=root ? btf__resolve_size(types.image.data,root):0;
      if(offset<0 || size<=0 || uint64_t(offset)>uint64_t(size) ||
          bytes>uint64_t(size)-offset)continue;
      std::set<unsigned> active;
      if(scalarWriteRegion(types.image,root,offset,bytes,active))continue;
      bool scalar=true;
      for(unsigned at=0;at<bytes;++at) {
        active.clear();
        scalar &= scalarWriteRegion(types.image,root,offset+at,1,active);
      }
      if(!scalar)continue;
      SmallVector<std::pair<unsigned,unsigned>,8> pieces;
      for(unsigned at=0;at<bytes;) {
        unsigned width=bytes;
        while(width>bytes-at || width>commonAlignment(store->getAlign(),at).value())width/=2;
        while(width) {
          active.clear();
          if(scalarWriteRegion(types.image,root,offset+at,width,active))break;
          width/=2;
        }
        assert(width);pieces.push_back({at,width});at+=width;
      }
      IRBuilder<> ir(store);ir.SetCurrentDebugLocation(store->getDebugLoc());
      for(auto [at,width]:pieces) {
        unsigned shift=8*(types.layout.isLittleEndian()?at:bytes-at-width);
        Value *value=store->getValueOperand();
        if(shift)value=ir.CreateLShr(value,shift);
        value=ir.CreateTrunc(value,ir.getIntNTy(width*8));
        auto *address=ir.CreateGEP(ir.getInt8Ty(),store->getPointerOperand(),ir.getInt64(at));
        auto *part=ir.CreateStore(value,address);
        part->setAlignment(commonAlignment(store->getAlign(),at));
        part->setVolatile(true);
        if(auto *owner=store->getMetadata("ebpfos.source.write.function"))
          part->setMetadata("ebpfos.source.write.function",owner);
      }
      store->eraseFromParent();++split;
    }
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
  return retain.size()+split;
}
} // namespace ebpfos
