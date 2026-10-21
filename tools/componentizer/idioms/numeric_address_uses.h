// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_scalar_arguments.h"
#include "scalar_source_storage.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/IntrinsicsBPF.h"

namespace ebpfos {
inline bool numericAddressOperation(llvm::Instruction &instruction) {
  using namespace llvm;
  if (!instruction.getType()->isIntegerTy())return false;
  if (isa<BinaryOperator>(instruction) || isa<ICmpInst>(instruction) ||
      isa<PHINode>(instruction) || isa<SelectInst>(instruction) ||
      isa<FreezeInst>(instruction) ||
      ((isa<TruncInst>(instruction) || isa<ZExtInst>(instruction) ||
        isa<SExtInst>(instruction) || isa<BitCastInst>(instruction)) &&
       instruction.getOperand(0)->getType()->isIntegerTy()))return true;
  auto *intrinsic=dyn_cast<IntrinsicInst>(&instruction);
  if (!intrinsic || intrinsic->hasOperandBundles())return false;
  switch (intrinsic->getIntrinsicID()) {
  case Intrinsic::bswap:case Intrinsic::bitreverse:case Intrinsic::ctpop:
  case Intrinsic::ctlz:case Intrinsic::cttz:case Intrinsic::fshl:
  case Intrinsic::fshr:case Intrinsic::smax:case Intrinsic::smin:
  case Intrinsic::umax:case Intrinsic::umin:case Intrinsic::expect:
  // BPF optimization preserves integer comparisons with this intrinsic.
  // Its predicate result carries no address authority, like an ICmpInst.
  case Intrinsic::bpf_compare:return true;
  default:return false;
  }
}
// A GEP index contributes only a displacement when its base is supplied
// independently. The resulting pointer keeps that base's existing obligations.
// A null/inttoptr base instead reconstructs an address from the numeric bits.
inline bool numericAddressIndex(llvm::User &user, llvm::Value &, llvm::Use &use) {
  using namespace llvm;
  auto *gep = dyn_cast<GetElementPtrInst>(&user);
  if (!gep || &use == &gep->getOperandUse(0)) return false;
  auto *base = getUnderlyingObject(gep->getPointerOperand());
  return isa<Argument>(base) || isa<GlobalVariable>(base) ||
      isa<AllocaInst>(base) || isa<LoadInst>(base) || isa<CallInst>(base);
}
// An integer address observation may be written into a declared mutable
// scalar output slot or scalar bytes in a mixed record. Prove the actual
// source width and constant byte offset;
// the destination gains bits, never a pointer capability or owned reference.
// Keep the original store, volatility and caller's writable-object obligation.
inline bool scalarAddressObservationStore(llvm::User &user,llvm::Value &value,
                                          llvm::Use &use) {
  using namespace llvm;
  auto *store=dyn_cast<StoreInst>(&user);
  if(!store || store->isAtomic() || &use!=&store->getOperandUse(0) ||
      store->getValueOperand()!=&value || !value.getType()->isIntegerTy() ||
      value.getType()->getIntegerBitWidth()>64 ||
      store->getPointerOperand()->getType()->getPointerAddressSpace())return false;
  const auto &layout=store->getModule()->getDataLayout();int64_t offset=0;
  auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
      store->getPointerOperand(),offset,layout));
  if(!argument || offset<0)return false;
  auto bytes=layout.getTypeStoreSize(value.getType());
  if(bytes.isScalable())return false;
  auto *source=scalarArgumentSource(*argument,false,true,true);
  uint64_t extent=writableScalarExtent(*argument,source);
  if(extent && uint64_t(offset)<extent && bytes.getFixedValue()<=extent-uint64_t(offset))return true;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(mutableStorageType(source));
  return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
      pointer->getSizeInBits()==64 && !pointer->getDWARFAddressSpace() &&
      pointer->getAnnotations().empty() &&
      scalarSourceSpan(pointer->getBaseType(),uint64_t(offset),bytes.getFixedValue());
}
// A registered native scalar parameter consumes the original address bits at
// the checked native boundary. It supplies no BPF pointer capability. Ordinary
// extern declarations still need a closed numeric graph, and scalar results
// must pass the same use walk below before they can escape this observation.
// Keep this header helper local to its producer. LLVM loads several pass DSOs
// in one process; a different snapshot's exported inline must not replace it.
static inline bool nativeScalarAddressObservation(llvm::CallInst &call) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  if(!callee || !callee->isDeclaration() || callee->isVarArg() ||
      callee->getSection()!=".ksyms" ||
      call.getCallingConv()!=callee->getCallingConv())return false;
  SmallVector<StringRef,16> kinds;call.getContext().getMDKindNames(kinds);
  for(unsigned kind=0;kind<kinds.size();++kind)if(kinds[kind]=="ebpfos.native.entry") {
    auto *entry=callee->getMetadata(kind);
    auto *site=call.getMetadata(kind);
    if(!entry || !site)return false;
    if(site==entry)return true;
    // NativeSet retains the source spelling at each call, while the imported
    // declaration can name its generated packet/alias directly. Compare the
    // checked target and its FUNC/FUNC_PROTO IDs, not that source spelling.
    // This only recognizes the existing numeric use; it grants no pointer
    // capability and the actual import is still checked against image BTF.
    if(entry->getNumOperands()!=4 || site->getNumOperands()!=4)return false;
    for(auto *binding:{entry,site}) {
      auto *source=dyn_cast<MDString>(binding->getOperand(0));
      auto *target=dyn_cast<MDString>(binding->getOperand(1));
      if(!source || source->getString().empty() || !target || target->getString().empty())return false;
      for(unsigned i:{2U,3U}) {
        auto *metadata=dyn_cast<ConstantAsMetadata>(binding->getOperand(i));
        auto *id=metadata?dyn_cast<ConstantInt>(metadata->getValue()):nullptr;
        if(!id || !id->getType()->isIntegerTy(32) || id->isZero())return false;
      }
    }
    for(unsigned i=1;i<4;++i)
      if(entry->getOperand(i)!=site->getOperand(i))return false;
    return true;
  }
  return false;
}
// A loaded pointer may be a boxed integer, as in irq_domain.host_data.
// Follow every use of the explicit integer conversion. The representation
// can be read as integer bits when those bits never acquire pointer authority
// or escape to a use whose meaning this analysis cannot establish.
template<class Terminal>
inline bool numericAddressUses(llvm::Value &root,Terminal terminal) {
  using namespace llvm;
  if (!root.getType()->isIntegerTy())return false;
  SmallVector<Value *,16> pending{&root};SmallPtrSet<Value *,32> seen;
  while (!pending.empty()) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for (Use &use:value->uses()) {
      User *user=use.getUser();
      if (isa<DbgVariableIntrinsic>(user))continue;
      // Each accepted output consumes only bits. A caller may prove further
      // numeric observations. An index supplies only a displacement to an
      // independently supplied base; ordinary checking still owns that base,
      // the resulting access and its bounds. Rebuilt/null bases remain excluded.
      if(terminal(*user,*value,use) || scalarAddressObservationStore(*user,*value,use) ||
          numericAddressIndex(*user,*value,use))continue;
      // A discriminator controls an address choice without carrying its bits
      // into that address. Inspect value operands separately, even when the
      // same SSA value is both the condition and a selected Boolean value.
      if(auto *choice=dyn_cast<SelectInst>(user);choice &&
          &use==&choice->getOperandUse(0))continue;
      if (auto *ret=dyn_cast<ReturnInst>(user)) {
        if (ret->getReturnValue()!=value || !ret->getFunction()->getReturnType()->isIntegerTy())return false;
        continue;
      }
      if (auto *branch=dyn_cast<BranchInst>(user)) {
        if (!branch->isConditional() || branch->getCondition()!=value)return false;
        continue;
      }
      if (auto *choice=dyn_cast<SwitchInst>(user)) {
        if (choice->getCondition()!=value)return false;
        continue;
      }
      if (auto *call=dyn_cast<CallInst>(user);call && !isa<IntrinsicInst>(call)) {
        auto *callee=call->getCalledFunction();
        if (!callee || !call->isArgOperand(&use) || call->hasOperandBundles() ||
            call->isMustTailCall() || callee->isInterposable() ||
            call->getFunctionType()!=callee->getFunctionType())return false;
        unsigned index=call->getArgOperandNo(&use);
        if (index>=callee->arg_size() || !callee->getArg(index)->getType()->isIntegerTy() ||
            callee->getArg(index)->getType()->getIntegerBitWidth()>64 ||
            (!call->getType()->isVoidTy() && !call->getType()->isIntegerTy()))return false;
        if (callee->isDeclaration()) {
          auto profile=callee->getAttributes().getParamAttr(index,"ebpfos.numeric.graph");
          if ((!profile.isStringAttribute() || profile.getValueAsString()!="numeric") &&
              !nativeScalarAddressObservation(*call))return false;
        } else pending.push_back(callee->getArg(index));
        // A scalar-return wrapper can reconstruct an address at its caller.
        // Close result uses too; integer formals never authorize a pointer use.
        if (!call->getType()->isVoidTy())pending.push_back(call);
        continue;
      }
      auto *instruction=dyn_cast<Instruction>(user);
      if (!instruction || !numericAddressOperation(*instruction))return false;
      pending.push_back(instruction);
    }
  }
  return true;
}
inline bool numericAddressUses(llvm::Value &root) {
  return numericAddressUses(root,[](llvm::User &,llvm::Value &,llvm::Use &) {return false;});
}
// Retain closed integer-use graphs before extraction removes callee bodies.
// A pointer-difference length passed to memcmp remains a numeric observation;
// this profile supplies no bounds or memory capability. Available definitions
// recheck their real uses, including reconstructed addresses at their callers.
inline unsigned markNumericGraphContracts(llvm::Module &module) {
  using namespace llvm;
  unsigned changed=0;
  for (Function &function:module) {
    if (function.isDeclaration() || function.isInterposable())continue;
    for (Argument &argument:function.args()) {
      auto profile=function.getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.numeric.graph");
      bool numeric=argument.getType()->isIntegerTy() &&
          argument.getType()->getIntegerBitWidth()<=64 && numericAddressUses(argument);
      if (!numeric) {
        if (profile.isStringAttribute()) {
          function.removeParamAttr(argument.getArgNo(),"ebpfos.numeric.graph");++changed;
        }
        continue;
      }
      if (profile.isStringAttribute() && profile.getValueAsString()=="numeric")continue;
      argument.addAttr(Attribute::get(module.getContext(),"ebpfos.numeric.graph","numeric"));++changed;
    }
  }
  return changed;
}

}
