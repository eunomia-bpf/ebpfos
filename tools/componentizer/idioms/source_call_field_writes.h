// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/ScopeExit.h"
#include "llvm/Analysis/AliasAnalysis.h"
#include "llvm/Analysis/MemorySSA.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/CFG.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "source_memory_effects.h"
#include <limits>
#include <functional>
#include <optional>

namespace ebpfos {
struct SourceFieldAddress {
  llvm::Value *root=nullptr;
  int64_t offset=0;
  std::optional<uint64_t> privateBytes;
  bool exact=true;
};
inline SourceFieldAddress sourceFieldAddress(llvm::Value *pointer,
                                            const llvm::DataLayout &layout) {
  using namespace llvm;
  if (!pointer || !pointer->getType()->isPointerTy() ||
      pointer->getType()->getPointerAddressSpace() ||
      layout.getIndexTypeSizeInBits(pointer->getType())!=64)return {};
  APInt delta(64,0);
  Value *root=pointer->stripAndAccumulateConstantOffsets(layout,delta,true);
  if (root!=getUnderlyingObject(pointer) || isa<PHINode>(root) || isa<SelectInst>(root)) {
    llvm::SmallVector<const Value *,4> objects;
    getUnderlyingObjects(pointer,objects);
    if (objects.size()!=1)return {};
    return {const_cast<Value *>(objects.front()),0,std::nullopt,false};
  }
  if (!delta.isSignedIntN(64))return {};
  return {root,delta.getSExtValue(),std::nullopt};
}
inline bool sourceNonzeroBeforeCall(llvm::Value *value,llvm::CallBase &site,
                                   llvm::DominatorTree &dominance) {
  using namespace llvm;
  for (BasicBlock &block:*site.getFunction()) {
    auto *branch=dyn_cast<BranchInst>(block.getTerminator());
    auto *test=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
    if (!test || !test->isEquality())continue;
    Value *other=test->getOperand(0)==value ? test->getOperand(1) :
        test->getOperand(1)==value ? test->getOperand(0) : nullptr;
    if (!isa_and_nonnull<ConstantPointerNull>(other))continue;
    unsigned edge=test->getPredicate()==ICmpInst::ICMP_NE ? 0 : 1;
    BasicBlockEdge selected(&block,branch->getSuccessor(edge));
    if (selected.isSingleEdge() && dominance.dominates(selected,site.getParent()))return true;
  }
  return false;
}
// Ordinary LLVM source confinement, not a verifier allocation or lifetime
// contract. Self-links in an unpublished returned object need not expose it
// to a later call. Reads of their bytes, address conversion, aliases passed
// to opaque helpers and publication into any other object remain unknown.
inline bool sourcePrivateObjectBeforeCall(llvm::CallBase &object,
    llvm::CallBase &site,const llvm::DataLayout &layout,
    const std::function<bool(llvm::CallBase &,llvm::MemoryLocation)> &accesses) {
  using namespace llvm;
  Function &owner=*site.getFunction();DominatorTree dominance(owner);LoopInfo loops(dominance);
  Function *destination=site.getCalledFunction();
  if (!destination || site.isInlineAsm() || site.hasOperandBundles() ||
      destination->isInterposable() || destination->isVarArg() ||
      site.getFunctionType()!=destination->getFunctionType() ||
      site.getCallingConv()!=destination->getCallingConv())return false;
  if (object.getFunction()!=&owner || !object.hasRetAttr(Attribute::NoAlias) ||
      !object.getType()->isPointerTy() || object.getType()->getPointerAddressSpace() ||
      loops.getLoopFor(object.getParent()) || loops.getLoopFor(site.getParent()) ||
      !dominance.dominates(&object,&site) || !sourceNonzeroBeforeCall(&object,site,dominance))return false;
  SmallVector<Value *,16> values{&object};SmallPtrSet<Value *,16> visited;
  SmallVector<StoreInst *,4> selfLinks;SmallVector<LoadInst *,4> reads;
  SmallPtrSet<CallBase *,4> helpers;
  auto before=[&](Instruction *instruction) {
    return instruction==&site || isPotentiallyReachable(instruction,&site,nullptr,&dominance,&loops);
  };
  for (unsigned i=0;i<values.size();++i) {
    Value *value=values[i];if (!visited.insert(value).second)continue;
    for (User *user:value->users()) {
      auto *instruction=dyn_cast<Instruction>(user);
      if (!instruction || instruction->getFunction()!=&owner)return false;
      if (!before(instruction) || isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *gep=dyn_cast<GetElementPtrInst>(instruction)) {
        if (!gep->isInBounds() || gep->getPointerOperand()!=value)return false;
        values.push_back(gep);continue;
      }
      if (auto *store=dyn_cast<StoreInst>(instruction)) {
        if (store->getValueOperand()==value) {
          auto address=sourceFieldAddress(store->getPointerOperand(),layout);
          if (store->isAtomic() || !address.exact || address.root!=&object ||
              address.offset<0 || !store->getValueOperand()->getType()->isPointerTy())return false;
          selfLinks.push_back(store);
        } else if (store->getPointerOperand()!=value)return false;
        continue;
      }
      if (auto *load=dyn_cast<LoadInst>(instruction)) {
        if (load->getPointerOperand()!=value || load->isAtomic() || load->isVolatile())return false;
        reads.push_back(load);continue;
      }
      if (auto *test=dyn_cast<ICmpInst>(instruction)) {
        if (!test->isEquality() || (!isa<ConstantPointerNull>(test->getOperand(0)) &&
                                  !isa<ConstantPointerNull>(test->getOperand(1))))return false;
        continue;
      }
      if (auto *call=dyn_cast<CallBase>(instruction)) {
        if (call==&site || call->isInlineAsm() || call->hasOperandBundles())return false;
        helpers.insert(call);continue;
      }
      // Includes pointer PHIs, integer/byte views, returns on a path that
      // can re-enter this call, and all other address-observing operations.
      return false;
    }
  }
  for (LoadInst *load:reads) {
    auto address=sourceFieldAddress(load->getPointerOperand(),layout);
    auto size=layout.getTypeStoreSize(load->getType());
    if (!address.exact || size.isScalable())return false;
    for (StoreInst *link:selfLinks) {
      auto cell=sourceFieldAddress(link->getPointerOperand(),layout);
      if (__int128(address.offset)<__int128(cell.offset)+layout.getPointerSize(0) &&
          __int128(cell.offset)<__int128(address.offset)+size.getFixedValue())return false;
    }
  }
  for (CallBase *call:helpers) {
    Function *callee=call->getCalledFunction();
    if (!callee || callee->isDeclaration() || callee->isDeclarationForLinker() ||
        callee->isInterposable() || callee->isVarArg() ||
        call->getFunctionType()!=callee->getFunctionType() ||
        call->getCallingConv()!=callee->getCallingConv() || !callee->getReturnType()->isVoidTy())return false;
    // Inspect source bodies rather than trusting formal nocapture: reloading
    // a self-link can export the same address through a different SSA value.
    for (Instruction &instruction:instructions(*callee)) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      if (isa<CallBase>(instruction) || isa<PtrToIntInst>(instruction) ||
          isa<IntToPtrInst>(instruction) || isa<AddrSpaceCastInst>(instruction))return false;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        if (!store->getValueOperand()->getType()->isIntegerTy() || store->isAtomic() || store->isVolatile())return false;
      } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
        if ((!load->getType()->isPointerTy() && !load->getType()->isIntegerTy()) ||
            load->isAtomic() || load->isVolatile())return false;
      } else if (instruction.mayWriteToMemory())return false;
    }
    for (StoreInst *link:selfLinks)if (accesses(*call,MemoryLocation::get(link)))return false;
  }
  return true;
}
// Does a direct source call possibly write this exact caller field? This
// supplies only a sequential effect, never allocation, lifetime, publication,
// concurrent stability or a permission to reload a stored pointer.
// The mapped form also serves a constructor instantiated at another call:
// its consumer supplies exact source-to-actual addresses and the AA owner.
// Unknown mappings must return an empty address, not an assumed allocation.
inline bool sourceCallMayWriteFieldMapped(llvm::CallBase &site,
    SourceFieldAddress target,uint64_t fieldBytes,llvm::Function &owner,
    llvm::AAResults &aliases,const llvm::DataLayout &layout,
    const std::function<SourceFieldAddress(llvm::Value *)> &actualAddress,
    const std::function<SourceFieldAddress(SourceFieldAddress)> &cellValue={},
    bool includeReads=false) {
  using namespace llvm;
  using Address=SourceFieldAddress;
  auto offset=[&](Value *pointer)->Address {
    return sourceFieldAddress(pointer,layout);
  };
  if (!target.root || !target.root->getType()->isPointerTy() ||
      target.root->getType()->getPointerAddressSpace() || target.privateBytes || !target.exact ||
      layout.getPointerSize(0)!=8 || layout.getIndexSizeInBits(0)!=64 ||
      fieldBytes>uint64_t(std::numeric_limits<int64_t>::max()))return true;
  if (__int128(target.offset)+fieldBytes>
      std::numeric_limits<int64_t>::max())return true;
  using Arguments=SmallVector<Address,8>;
  SmallPtrSet<Function *,8> active;
  std::unique_ptr<DominatorTree> sourceDominance;
  auto sourceNonzero=[&](Value *value) {
    if (site.getFunction()!=&owner)return false;
    if (!sourceDominance)sourceDominance=std::make_unique<DominatorTree>(owner);
    return sourceNonzeroBeforeCall(value,site,*sourceDominance);
  };
  std::function<Address(Value *,const Arguments &)> translate;
  llvm::SmallPtrSet<Value *,8> resolving;
  translate=[&](Value *pointer,const Arguments &arguments)->Address {
    Address address=offset(pointer);
    if (!address.root)return {};
    auto add=[&](Address actual)->Address {
      if (!actual.root)return {};
      if (!address.exact || !actual.exact) {actual.exact=false;actual.offset=0;return actual;}
      __int128 combined=__int128(actual.offset)+address.offset;
      if (combined<std::numeric_limits<int64_t>::min() ||
          combined>std::numeric_limits<int64_t>::max())return {};
      actual.offset=int64_t(combined);return actual;
    };
    if (auto *argument=dyn_cast<Argument>(address.root)) {
      if (argument->getArgNo()>=arguments.size())return {};
      return add(arguments[argument->getArgNo()]);
    }
    if (auto *load=dyn_cast<LoadInst>(address.root)) {
      if (!cellValue || !load->getType()->isPointerTy() || load->isVolatile() ||
          load->isAtomic() || !resolving.insert(load).second)return {};
      auto finish=make_scope_exit([&]{resolving.erase(load);});
      Address slot=translate(load->getPointerOperand(),arguments);
      return slot.root && slot.exact ? add(cellValue(slot)) : Address{};
    }
    if (auto *allocation=dyn_cast<AllocaInst>(address.root)) {
      auto bytes=allocation->isStaticAlloca() ? allocation->getAllocationSize(layout) : std::nullopt;
      if (!bytes || bytes->isScalable())return {};
      address.privateBytes=bytes->getFixedValue();return address;
    }
    return isa<GlobalVariable>(address.root) ? address : Address{};
  };
  auto overlaps=[&](Address write,uint64_t bytes)->bool {
    if (!bytes)return false;
    if (!write.root || bytes>uint64_t(std::numeric_limits<int64_t>::max()))return true;
    __int128 end=__int128(write.offset)+bytes;
    if (end>std::numeric_limits<int64_t>::max())return true;
    if (write.privateBytes) {
      // Every accepted local write stays inside the current call's static
      // stack object. Loaded, escaped or dynamically indexed addresses do
      // not obtain this proof merely from an underlying alloca.
      return !write.exact || write.offset<0 || uint64_t(write.offset)>*write.privateBytes ||
          bytes>*write.privateBytes-uint64_t(write.offset);
    }
    // Exclude only bounded actual stack or defined global storage. Comparing
    // two arbitrary bases would silently assume that an out-of-bounds write
    // stays in its base object, or import opaque allocation/noalias facts.
    std::optional<uint64_t> extent;
    if (auto *allocation=dyn_cast<AllocaInst>(write.root)) {
      if (allocation->getFunction()!=&owner || !allocation->isStaticAlloca())return true;
      auto size=allocation->getAllocationSize(layout);
      if (size && !size->isScalable())extent=size->getFixedValue();
    } else if (auto *global=dyn_cast<GlobalVariable>(write.root)) {
      if (!global->hasInitializer() || global->isInterposable() ||
          (!global->hasLocalLinkage() && !global->isDSOLocal()))return true;
      auto size=layout.getTypeAllocSize(global->getValueType());
      if (!size.isScalable())extent=size.getFixedValue();
    }
    if (extent && (!write.exact || write.offset<0 || uint64_t(write.offset)>*extent ||
        bytes>*extent-uint64_t(write.offset)))return true;
    if (write.root==target.root) {
      if (!write.exact)return true;
      __int128 targetEnd=__int128(target.offset)+fieldBytes;
      return __int128(write.offset)<targetEnd && __int128(target.offset)<end;
    }
    // Source return noalias is an ordinary address-separation contract.
    // It grants neither pointee type, non-nullness nor modeled lifetime.
    // Query only actual owner values, never a callee's formal noalias.
    auto returnedObject=[&](Value *root) {
      auto *call=dyn_cast<CallBase>(root);
      return call && call->getFunction()==&owner &&
          call->hasRetAttr(Attribute::NoAlias) && sourceNonzero(call);
    };
    if (!extent && !returnedObject(write.root))return true;
    if (auto *call=dyn_cast<CallBase>(target.root);
        call && !returnedObject(call))return true;
    return !aliases.isNoAlias(MemoryLocation(write.root,LocationSize::beforeOrAfterPointer()),
        MemoryLocation(target.root,LocationSize::beforeOrAfterPointer()));
  };
  std::function<bool(CallBase &,const Arguments &,bool)> inspect;
  inspect=[&](CallBase &call,const Arguments &parent,bool outer)->bool {
    if(call.hasOperandBundles())return true;
    if(call.isInlineAsm())
      return includeReads || !sourceAssemblyPreservesValues(call);
    Function *callee=call.getCalledFunction();
    if (!callee ||
        callee->isInterposable() || callee->isVarArg() ||
        call.getFunctionType()!=callee->getFunctionType() ||
        call.getCallingConv()!=callee->getCallingConv())return true;
    if (callee->getIntrinsicID()==Intrinsic::lifetime_start ||
        callee->getIntrinsicID()==Intrinsic::lifetime_end) {
      auto *length=dyn_cast<ConstantInt>(call.getArgOperand(0));
      Address object=outer ? actualAddress(call.getArgOperand(1)) : translate(call.getArgOperand(1),parent);
      // Starting/ending the queried storage's lifetime invalidates its
      // field value. A disjoint, fully bounded source local supplies no
      // such effect on the caller field.
      return !length || !length->getValue().isIntN(64) ||
          overlaps(object,length->getZExtValue());
    }
    // A declaration's memory attributes cannot prove a source field effect.
    // Only LLVM's immutable intrinsic definition supplies an external effect.
    // Available-externally bodies are not the definition that will execute.
    if(callee->isIntrinsic()) {
      auto effects=Intrinsic::getAttributes(call.getContext(),callee->getIntrinsicID()).getMemoryEffects();
      return includeReads ? !effects.doesNotAccessMemory() : !effects.onlyReadsMemory();
    }
    if(callee->isDeclaration() || callee->isDeclarationForLinker())return true;
    if (!active.insert(callee).second)return true; // No recursive effect assumption.
    auto finish=make_scope_exit([&]{active.erase(callee);});
    Arguments arguments;
    for (Value *actual:call.args())arguments.push_back(outer ? actualAddress(actual) : translate(actual,parent));
    for (Instruction &instruction:instructions(*callee)) {
      if (isa<DbgInfoIntrinsic>(instruction))continue;
      if (auto *nested=dyn_cast<CallBase>(&instruction)) {
        if (auto *memory=dyn_cast<MemIntrinsic>(nested)) {
          auto *length=dyn_cast<ConstantInt>(memory->getLength());
          if (!length || !length->getValue().isIntN(64) || memory->isVolatile() ||
              overlaps(translate(memory->getRawDest(),arguments),length->getZExtValue()))return true;
          if (includeReads)if (auto *transfer=dyn_cast<MemTransferInst>(memory);
              transfer && overlaps(translate(transfer->getRawSource(),arguments),length->getZExtValue()))return true;
        } else if (inspect(*nested,arguments,false))return true;
      } else if (auto *store=dyn_cast<StoreInst>(&instruction)) {
        auto size=layout.getTypeStoreSize(store->getValueOperand()->getType());
        if (store->isVolatile() || store->isAtomic() || size.isScalable() ||
            overlaps(translate(store->getPointerOperand(),arguments),size.getFixedValue()))return true;
      } else if (auto *load=dyn_cast<LoadInst>(&instruction)) {
        if (load->isVolatile() || load->isAtomic())return true;
        auto size=layout.getTypeStoreSize(load->getType());
        if (includeReads && (size.isScalable() ||
            overlaps(translate(load->getPointerOperand(),arguments),size.getFixedValue())))return true;
      } else if (instruction.mayWriteToMemory())return true;
    }
    return false;
  };
  return inspect(site,{},true);
}
inline bool sourceCallMayWriteField(llvm::CallBase &site,
    const llvm::MemoryLocation &field,llvm::AAResults &aliases,
    const llvm::DataLayout &layout,bool includeReads=false) {
  if (!field.Size.hasValue() || !field.Size.isPrecise())return true;
  using namespace llvm;
  Function &owner=*site.getFunction();
  auto target=sourceFieldAddress(const_cast<Value *>(field.Ptr),layout);
  if (auto *object=dyn_cast_or_null<CallBase>(target.root);
      target.exact && object && sourcePrivateObjectBeforeCall(*object,site,layout,
          [&](CallBase &helper,MemoryLocation cell) {
            return sourceCallMayWriteField(helper,cell,aliases,layout,true);
          }))return false;
  std::unique_ptr<DominatorTree> dominance;
  std::unique_ptr<MemorySSA> memory;
  std::unique_ptr<LoopInfo> loops;
  auto actual=[&](Value *pointer) {return sourceFieldAddress(pointer,layout);};
  struct Cell {SourceFieldAddress slot,value;};
  SmallVector<Cell,4> cells;
  auto resolve=[&](SourceFieldAddress slot)->SourceFieldAddress {
    if (!slot.root || !slot.exact || slot.privateBytes)return {};
    for (const Cell &cell:cells)
      if (cell.slot.root==slot.root && cell.slot.offset==slot.offset)return cell.value;
    SourceFieldAddress value;
    // Find an existing exact source slot; this inserts no pointer arithmetic.
    for (Instruction &instruction:instructions(owner)) {
      auto *store=dyn_cast<StoreInst>(&instruction);
      if (!store || !store->getValueOperand()->getType()->isPointerTy() ||
          store->isAtomic() || store->isVolatile())continue;
      auto address=actual(store->getPointerOperand());
      if (!address.exact || address.root!=slot.root || address.offset!=slot.offset)continue;
      if (!memory) {
        dominance=std::make_unique<DominatorTree>(owner);
        loops=std::make_unique<LoopInfo>(*dominance);
        memory=std::make_unique<MemorySSA>(owner,&aliases,dominance.get());
      }
      auto *access=memory->getMemoryAccess(&site);
      if (!access)break;
      auto location=MemoryLocation::get(store);
      auto *clobber=memory->getWalker()->getClobberingMemoryAccess(
          access->getDefiningAccess(),location);
      auto *definition=dyn_cast<MemoryDef>(clobber);
      auto *writer=definition ? dyn_cast_or_null<StoreInst>(definition->getMemoryInst()) : nullptr;
      if (!writer || writer->isAtomic() || writer->isVolatile() ||
          !writer->getValueOperand()->getType()->isPointerTy() ||
          !aliases.isMustAlias(MemoryLocation::get(writer),location))break;
      // MemorySSA can skip a source call through mutable read-only attributes.
      // Validate every intervening call from source before forwarding this
      // cell. The mapped query deliberately has no forwarded cell assumption.
      bool concealedWriter=false;
      for(Instruction &instruction:instructions(owner)) {
        auto *call=dyn_cast<CallBase>(&instruction);
        if(!call || call==&site || isa<DbgInfoIntrinsic>(call))continue;
        if(isPotentiallyReachable(writer,call,nullptr,dominance.get(),loops.get()) &&
            isPotentiallyReachable(call,&site,nullptr,dominance.get(),loops.get()) &&
            sourceCallMayWriteFieldMapped(*call,slot,layout.getPointerSize(0),
                owner,aliases,layout,actual)) {concealedWriter=true;break;}
      }
      if(concealedWriter)break;
      value=actual(writer->getValueOperand());
      if (!value.root || isa<ConstantPointerNull>(value.root) ||
          isa<UndefValue>(value.root) || isa<PoisonValue>(value.root)) {value={};break;}
      // A saved pointer from an earlier traversal is not a re-evaluated
      // instruction bearing the same SSA name. Keep loop-produced roots
      // unknown until their dynamic allocation epoch is modeled.
      if (auto *instruction=dyn_cast<Instruction>(value.root);
          instruction && (instruction->getFunction()!=&owner ||
                          loops->getLoopFor(instruction->getParent()))) {value={};break;}
      // Validate this candidate by induction: every source write in the
      // complete call must exclude its slot, with only this entry cell
      // forwarded. A direct overwrite or any unknown alias rejects it.
      bool modifies=sourceCallMayWriteFieldMapped(site,slot,layout.getPointerSize(0),
          owner,aliases,layout,actual,[&](SourceFieldAddress other)->SourceFieldAddress {
            return other.exact && other.root==slot.root && other.offset==slot.offset ? value : SourceFieldAddress{};
          });
      if (modifies)value={};
      break;
    }
    cells.push_back({slot,value});return value;
  };
  return sourceCallMayWriteFieldMapped(site,
      sourceFieldAddress(const_cast<llvm::Value *>(field.Ptr),layout),
      field.Size.getValue(),*site.getFunction(),aliases,layout,
      actual,resolve,includeReads);
}
} // namespace ebpfos
