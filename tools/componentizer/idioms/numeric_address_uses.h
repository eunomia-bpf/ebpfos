// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IntrinsicInst.h"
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
      // A caller may prove an additional numeric observation (for example a
      // store into its own declared scalar bytes). No default escape is added.
      if(terminal(*user,*value,use))continue;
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
}
