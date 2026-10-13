// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"

namespace ebpfos {
// A retained operation table can observe a callable's identity without ever
// invoking it. Close the table's uses before permitting the ordinary unused
// argument ABI: a load, publication, unknown call or indirect invocation keeps
// the original interface. This changes neither the table nor its address.
inline bool identityOnlyFunctionTables(llvm::Function &function) {
  using namespace llvm;
  if (function.isDeclaration() || function.isInterposable() ||
      function.getSection()==".ksyms")return false;
  bool table=false;
  SmallVector<User *,16> pending;
  SmallPtrSet<User *,32> seen;
  for (Use &use:function.uses()) {
    auto *call=dyn_cast<CallInst>(use.getUser());
    if (call && call->isCallee(&use) &&
        call->getCalledFunction()==&function &&
        call->getFunctionType()==function.getFunctionType() &&
        call->getCallingConv()==function.getCallingConv() &&
        !call->isMustTailCall() && !call->hasOperandBundles())continue;
    pending.push_back(use.getUser());
  }
  while (!pending.empty()) {
    User *user=pending.pop_back_val();
    if (!seen.insert(user).second)continue;
    if (auto *global=dyn_cast<GlobalVariable>(user)) {
      if (!global->hasLocalLinkage() || !global->isConstant() || global->isThreadLocal() ||
          global->isExternallyInitialized() || !global->hasInitializer())return false;
      table=true;
      // The initializer contains the callable, but the runtime only observes
      // the table's identity. Inspect every actual table-address consumer.
      SmallVector<Value *,16> values{global};
      SmallPtrSet<Value *,32> addresses;
      while (!values.empty()) {
        Value *value=values.pop_back_val();
        if (!addresses.insert(value).second)continue;
        for (User *consumer:value->users()) {
          if (isa<DbgInfoIntrinsic>(consumer))continue;
          if (auto *compare=dyn_cast<ICmpInst>(consumer);
              compare && compare->isEquality())continue;
          if (auto *expression=dyn_cast<ConstantExpr>(consumer);
              expression && (expression->getOpcode()==Instruction::BitCast ||
                             expression->getOpcode()==Instruction::GetElementPtr)) {
            values.push_back(expression);continue;
          }
          return false;
        }
      }
      continue;
    }
    // Aggregate constants preserve an initializer leaf's code identity.
    // Integer encodings, aliases and metadata-only observations are separate
    // interfaces and are not evidence of an identity-only table.
    if (!isa<ConstantAggregate>(user))return false;
    pending.append(user->user_begin(),user->user_end());
  }
  // Unknown CALLX must retain its complete original callable interface, even
  // if no local table consumer exposes that invocation path.
  for (Function &body:*function.getParent())
    for (Instruction &instruction:instructions(body))
      if (auto *call=dyn_cast<CallBase>(&instruction);
          call && !call->isInlineAsm() && !call->getCalledFunction() &&
          call->getFunctionType()==function.getFunctionType())return false;
  return table;
}
} // namespace ebpfos
