// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/GlobalAlias.h"
#include "source_assembly_value_effects.h"

namespace ebpfos {
// A writer graph uses source bodies and intrinsic semantics, never ordinary
// call-site or declaration memory attributes. An opaque call may still hide
// a writer, even when optimization has described it as memory(none/read).
inline bool sourceCallNeedsWriterProof(llvm::CallBase &call) {
  using namespace llvm;
  if (isa<DbgInfoIntrinsic>(call))return false;
  if (call.hasOperandBundles())return true;
  if (call.isInlineAsm())return !sourceAssemblyPreservesValues(call);
  // Inspect each binding before following it. Stripping aliases at once
  // erases a weak alias's replacement point: its local body cannot account
  // for the writes of the definition selected by the linker.
  Value *target=call.getCalledOperand()->stripPointerCasts();
  SmallPtrSet<Value *,8> seen;
  while(auto *alias=dyn_cast<GlobalAlias>(target)) {
    if(alias->isInterposable() || alias->isDeclarationForLinker() ||
        !seen.insert(alias).second)return true;
    target=alias->getAliasee()->stripPointerCasts();
  }
  auto *callee=dyn_cast<Function>(target);
  if (!callee || call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=callee->getCallingConv())return true;
  if (callee->isIntrinsic()) {
    auto id=callee->getIntrinsicID();
    // These transitions write no value but leave object phases outstanding.
    if (id==Intrinsic::lifetime_start || id==Intrinsic::lifetime_end)return true;
    // Query LLVM's immutable intrinsic definition, not the mutable attributes
    // attached to this declaration or call. Unknown/write intrinsics stay open.
    return !Intrinsic::getAttributes(call.getContext(),id).getMemoryEffects().onlyReadsMemory();
  }
  // A defined, exactly bound callee is inspected separately, including its
  // own opaque calls. Available-externally/interposable bodies cannot close it.
  return callee->isDeclaration() || callee->isDeclarationForLinker() ||
      callee->isInterposable();
}
} // namespace ebpfos
