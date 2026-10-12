// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_nonnull_arguments.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include <functional>
#include <optional>
#include <string>
#include <vector>

namespace ebpfos {
struct ImageGlobalCellOptions {
  // Only a complete linked image closes hidden, dso-local definitions.
  // Public/interposable symbols remain open even in this mode.
  bool completeImage=false;
  // Must account for literal symbol uses and raw/failed/unresolved machine
  // effects, including integer-reconstituted addresses. LLVM memory/noescape
  // attributes alone cannot establish this closure. Without a callback every
  // occurrence of module or inline assembly leaves every candidate open.
  std::function<bool(const llvm::GlobalVariable &)> assemblyOpen;
  // An actual memory-effect proof may dismiss an otherwise unresolved ordinary
  // IR writer. This never dismisses opaque assembly or integer-address stores.
  std::function<bool(const llvm::Instruction &,const llvm::GlobalVariable &)> mayModify;
};
struct ImageGlobalCellTarget {
  llvm::GlobalVariable *object=nullptr;
  uint64_t offset=0;
};
struct ImageGlobalPointerCell {
  llvm::GlobalVariable *cell=nullptr;
  std::vector<llvm::LoadInst *> loads;
  std::vector<llvm::StoreInst *> stores;
  std::vector<ImageGlobalCellTarget> targets;
  bool initializerNonnull=false,storesNonnull=false,closed=false,inferred=false;
  std::string reason;
};
struct ImageGlobalPointerCells {
  std::vector<ImageGlobalPointerCell> cells;
  llvm::DenseSet<const llvm::LoadInst *> nonnullLoads;
};
namespace image_global_cell_detail {
using namespace llvm;
struct Address {Value *object=nullptr;uint64_t offset=0;};
inline std::optional<Address> objectAddress(Value *value,const DataLayout &layout) {
  if (!value || !value->getType()->isPointerTy() ||
      value->getType()->getPointerAddressSpace() || layout.getIndexSizeInBits(0)!=64)return {};
  Value *base=nullptr;APInt offset(128,0);
  if (!image_nonnull_detail::constantAddress(value,layout,base,offset) ||
      offset.isNegative() || offset.getActiveBits()>64 ||
      (!isa<GlobalVariable>(base) && !isa<AllocaInst>(base)))return {};
  return Address{base,offset.getZExtValue()};
}
inline std::optional<uint64_t> objectBytes(Value *object,const DataLayout &layout) {
  if (auto *global=dyn_cast<GlobalVariable>(object)) {
    if (!global->hasInitializer() || global->isDeclarationForLinker() || global->isWeakForLinker() ||
        global->isInterposable() || global->getAddressSpace() ||
        !global->getValueType()->isSized())return {};
    auto size=layout.getTypeAllocSize(global->getValueType());
    if (!size.isScalable())return size.getFixedValue();
  } else if (auto *allocation=dyn_cast<AllocaInst>(object)) {
    auto size=allocation->getAllocationSize(layout);
    if (allocation->isStaticAlloca() && size && !size->isScalable())return size->getFixedValue();
  }
  return {};
}
inline bool integerAddress(Value *value,SmallPtrSetImpl<Value *> &seen) {
  if (!value || !seen.insert(value).second)return false;
  if (auto *operation=dyn_cast<Operator>(value);operation &&
      operation->getOpcode()==Instruction::IntToPtr)return true;
  if (auto *gep=dyn_cast<GEPOperator>(value))return integerAddress(gep->getPointerOperand(),seen);
  if (auto *cast=dyn_cast<BitCastOperator>(value))return integerAddress(cast->getOperand(0),seen);
  if (auto *select=dyn_cast<SelectInst>(value))
    return integerAddress(select->getTrueValue(),seen) || integerAddress(select->getFalseValue(),seen);
  if (auto *phi=dyn_cast<PHINode>(value))
    for (Value *incoming:phi->incoming_values())if(integerAddress(incoming,seen))return true;
  return false;
}
inline bool targets(Value *value,const DataLayout &layout,
    SmallPtrSetImpl<Value *> &active,std::vector<ImageGlobalCellTarget> &result) {
  if (!value || isa<UndefValue>(value) || isa<PoisonValue>(value) ||
      !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
      !active.insert(value).second)return false;
  bool established=false;
  if (auto address=objectAddress(value,layout)) {
    auto *global=dyn_cast<GlobalVariable>(address->object);
    auto bytes=global ? objectBytes(global,layout) : std::nullopt;
    if (bytes && address->offset<*bytes) {
      established=true;
      bool present=false;
      for (const auto &target:result)present|=target.object==global && target.offset==address->offset;
      if (!present)result.push_back({global,address->offset});
    }
  } else if (auto *select=dyn_cast<SelectInst>(value))
    established=targets(select->getTrueValue(),layout,active,result) &&
        targets(select->getFalseValue(),layout,active,result);
  else if (auto *phi=dyn_cast<PHINode>(value)) {
    established=phi->getNumIncomingValues()!=0;
    for (Value *incoming:phi->incoming_values())established&=targets(incoming,layout,active,result);
  }
  active.erase(value);return established;
}
inline bool mayWriteCell(Instruction &instruction,GlobalVariable &cell,
                        const ImageGlobalCellOptions &options) {
  // LLVM includes volatile/atomic read ordering in mayWriteToMemory. Actual
  // loads and fences do not store a new cell value; direct nonordinary cell
  // reads are still rejected by the separate use graph.
  if (isa<LoadInst>(instruction) || isa<FenceInst>(instruction))return false;
  // Assembly was separately closed by assemblyOpen; never use GlobalsAA or
  // memory(none) to waive an opaque machine effect here.
  if (auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm())return false;
  if (auto *call=dyn_cast<CallBase>(&instruction);call && !isa<MemIntrinsic>(call)) {
    if (isa<DbgInfoIntrinsic>(call))return false;
    auto *callee=call->getCalledFunction();
    // These intrinsic semantics contain no memory effect. Function/call-site
    // optimizer attributes cannot close an external or indirect ordinary call.
    if (callee && callee->isIntrinsic())switch (callee->getIntrinsicID()) {
      case Intrinsic::assume: case Intrinsic::ctpop: case Intrinsic::ctlz:
      case Intrinsic::cttz: case Intrinsic::bswap: case Intrinsic::bitreverse:
      case Intrinsic::abs: case Intrinsic::fshl: case Intrinsic::fshr:
      case Intrinsic::sadd_with_overflow: case Intrinsic::uadd_with_overflow:
      case Intrinsic::ssub_with_overflow: case Intrinsic::usub_with_overflow:
      case Intrinsic::smul_with_overflow: case Intrinsic::umul_with_overflow:
      case Intrinsic::smax: case Intrinsic::smin: case Intrinsic::umax: case Intrinsic::umin:
        return false;
      default:return true;
    }
    // Every defined ordinary callee's instructions are inspected once below.
    if (callee && !callee->isDeclaration() && !callee->isDeclarationForLinker() &&
        !callee->isInterposable() && call->getFunctionType()==callee->getFunctionType() &&
        call->getCallingConv()==callee->getCallingConv() && !call->hasOperandBundles())return false;
    return true;
  }
  if (!instruction.mayWriteToMemory())return false;
  const auto &layout=cell.getParent()->getDataLayout();
  Value *destination=nullptr;std::optional<uint64_t> bytes;
  if (auto *store=dyn_cast<StoreInst>(&instruction)) {
    destination=store->getPointerOperand();auto size=layout.getTypeStoreSize(store->getValueOperand()->getType());
    if (!size.isScalable())bytes=size.getFixedValue();
  } else if (auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
    destination=memory->getRawDest();
    if (auto *count=dyn_cast<ConstantInt>(memory->getLength());count && count->getValue().isIntN(64))bytes=count->getZExtValue();
  } else if (auto *operation=dyn_cast<AtomicRMWInst>(&instruction)) {
    destination=operation->getPointerOperand();auto size=layout.getTypeStoreSize(operation->getValOperand()->getType());
    if (!size.isScalable())bytes=size.getFixedValue();
  } else if (auto *operation=dyn_cast<AtomicCmpXchgInst>(&instruction)) {
    destination=operation->getPointerOperand();auto size=layout.getTypeStoreSize(operation->getNewValOperand()->getType());
    if (!size.isScalable())bytes=size.getFixedValue();
  }
  if (bytes && !*bytes)return false;
  if (destination) {
    SmallPtrSet<Value *,16> seen;
    if (integerAddress(destination,seen))return true;
    auto address=objectAddress(destination,layout);
    auto extent=address ? objectBytes(address->object,layout) : std::nullopt;
    if (address && extent && bytes && address->offset<=*extent && *bytes<=*extent-address->offset) {
      if (address->object!=&cell)return false;
      // Every direct full-width cell store was checked through the use graph.
      auto *store=dyn_cast<StoreInst>(&instruction);
      return !store || address->offset || *bytes!=8 || store->isAtomic() || store->isVolatile() ||
          !store->getValueOperand()->getType()->isPointerTy();
    }
  }
  return !options.mayModify || options.mayModify(instruction,cell);
}
} // namespace image_global_cell_detail

// Source address nullability only: no LLVM nonnull attribute, pointer value,
// pointee field, verifier trust, lifetime or publication/read fact is granted.
inline ImageGlobalPointerCells collectImageGlobalPointerCells(llvm::Module &module,
    const ImageGlobalCellOptions &options={}) {
  using namespace llvm;using namespace image_global_cell_detail;
  ImageGlobalPointerCells result;const auto &layout=module.getDataLayout();
  bool machineEffects=!module.getModuleInlineAsm().empty();
  SmallVector<Instruction *,64> writes;
  for (Function &function:module)for (Instruction &instruction:instructions(function)) {
    if (auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm()) {
      auto *assembly=cast<InlineAsm>(call->getCalledOperand());
      // An empty compiler barrier emits no machine instruction. Source loads
      // and ordering remain unchanged; an operand containing this cell's
      // address is still rejected by the ordinary use/escape walk below.
      machineEffects|=!StringRef(assembly->getAsmString()).trim().empty();
    }
    if (instruction.mayWriteToMemory() || isa<CallBase>(instruction))writes.push_back(&instruction);
  }
  for (GlobalVariable &global:module.globals()) {
    if (!global.getValueType()->isPointerTy() || global.getAddressSpace() ||
        global.getValueType()->getPointerAddressSpace())continue;
    result.cells.emplace_back();auto &fact=result.cells.back();fact.cell=&global;
    if (layout.getPointerSize(0)!=8 || layout.isNonIntegralAddressSpace(0) ||
        !global.hasInitializer() || global.isDeclarationForLinker() || global.isWeakForLinker() ||
        global.isExternallyInitialized() || global.isInterposable() ||
        (!global.hasLocalLinkage() && !(options.completeImage && global.isDSOLocal() &&
            global.getVisibility()==GlobalValue::HiddenVisibility))) {
      fact.reason="open_storage";continue;
    }
    SmallPtrSet<Value *,16> active;
    fact.initializerNonnull=targets(global.getInitializer(),layout,active,fact.targets);
    bool ordinary=true;SmallVector<Value *,16> pending{&global};SmallPtrSet<Value *,16> seen;
    while (!pending.empty()) {
      auto *address=pending.pop_back_val();if (!seen.insert(address).second)continue;
      for (User *user:address->users()) {
        if (auto *operation=dyn_cast<Operator>(user);operation &&
            (operation->getOpcode()==Instruction::BitCast || operation->getOpcode()==Instruction::GetElementPtr)) {
          auto location=objectAddress(operation,layout);
          if (!location || location->object!=&global || location->offset)ordinary=false;
          else pending.push_back(operation);
        } else if (auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==address) {
          if (load->isAtomic() || load->isVolatile() || load->getType()!=global.getValueType())ordinary=false;
          else fact.loads.push_back(load);
        } else if (auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==address) {
          if (store->isAtomic() || store->isVolatile() || store->getValueOperand()->getType()!=global.getValueType())ordinary=false;
          else fact.stores.push_back(store);
        } else ordinary=false; // Address escape, numeric observation or alias.
      }
    }
    fact.storesNonnull=true;
    for (StoreInst *store:fact.stores) {
      active.clear();fact.storesNonnull&=targets(store->getValueOperand(),layout,active,fact.targets);
    }
    fact.closed=ordinary;
    if (!ordinary) {fact.reason="escaped_or_nonordinary_access";continue;}
    if (!fact.initializerNonnull || !fact.storesNonnull) {fact.reason="unproved_stored_address";continue;}
    if (options.assemblyOpen ? options.assemblyOpen(global) : machineEffects) {
      fact.closed=false;fact.reason="open_machine_effect";continue;
    }
    for (Instruction *write:writes)if (mayWriteCell(*write,global,options)) {
      fact.closed=false;fact.reason="unresolved_writer";break;
    }
    if (!fact.closed)continue;
    fact.inferred=true;fact.reason="all_stored_object_addresses_nonzero";
    for (LoadInst *load:fact.loads)result.nonnullLoads.insert(load);
  }
  return result;
}
inline bool globalCellNonnullAt(const llvm::LoadInst &load,const ImageGlobalPointerCells &facts) {
  return facts.nonnullLoads.contains(&load);
}
} // namespace ebpfos
