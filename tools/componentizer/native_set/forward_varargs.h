// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <algorithm>
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/Cloning.h"
namespace ebpfos::native_set {
// Preparation has already replaced the variadic ABI with explicit GP storage.
// Inline the actual body, including its branches, va_list copies and effects.
// Surviving callees still need the ordinary importer and verifier contracts.
inline bool preparedVariadicBody(const llvm::Function &function) {
  using namespace llvm;
  if(!function.hasFnAttribute("ebpfos.varargs"))return false;
  auto abi=function.getFnAttribute("ebpfos.varargs").getValueAsString();
  constexpr llvm::StringLiteral base="sysv-x86_64-gp6-overflow8";
  bool prepared=abi==base || (abi.starts_with(base) && abi.drop_front(base.size()).starts_with(";"));
  return !function.isDeclaration() && !function.isInterposable() &&
      function.isDSOLocal() && !function.isVarArg() &&
      prepared &&
      !function.hasFnAttribute(Attribute::Naked);
}
inline llvm::json::Object forwardVariadicCalls(llvm::Module &module,const List &) {
  using namespace llvm;
  // Bottom-up order includes nested forwarders without an iteration limit or
  // repeated expansion. Recursive prepared bodies retain their real boundary.
  SmallVector<Function *,32> stack,order;
  SmallPtrSet<Function *,32> active,recursive;
  DenseMap<Function *,unsigned> index,low;
  unsigned next=0;
  auto visit=[&](auto &&self,Function *function)->void {
    if(index.contains(function))return;
    index[function]=low[function]=++next;active.insert(function);stack.push_back(function);
    bool selfCall=false;
    for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *target=call->getCalledFunction();target && preparedVariadicBody(*target)) {
        selfCall |= target==function;
        if(!index.contains(target)) {
          self(self,target);low[function]=std::min(low[function],low[target]);
        } else if(active.contains(target))low[function]=std::min(low[function],index[target]);
      }
    if(low[function]!=index[function])return;
    SmallVector<Function *,8> component;
    Function *member;
    do {member=stack.pop_back_val();active.erase(member);component.push_back(member);}while(member!=function);
    if(component.size()>1 || selfCall)recursive.insert(component.begin(),component.end());
    order.append(component.begin(),component.end());
  };
  for(auto &function:module)if(preparedVariadicBody(function))visit(visit,&function);
  unsigned changed=0;json::Array rows,calls;
  for(auto *function:order) {
    if(recursive.contains(function)) {
      rows.push_back(json::Object{{"wrapper",function->getName()},{"calls",0},
          {"reason","recursive prepared variadic body"}});continue;
    }
    SmallVector<CallInst *,16> pending;
    for(auto *user:function->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=function ||
          call->getCallingConv()!=function->getCallingConv() ||
          call->isMustTailCall() || call->hasOperandBundles() ||
          call->getFunctionType()!=function->getFunctionType())continue;
      pending.push_back(call);
    }
    rows.push_back(json::Object{{"wrapper",function->getName()},{"calls",pending.size()}});
    for(auto *call:pending) {
      auto caller=call->getFunction()->getName().str();InlineFunctionInfo information;
      auto result=InlineFunction(*call,information);
      calls.push_back(json::Object{{"function",caller},{"wrapper",function->getName()},
          {"inlined",result.isSuccess()},{"reason",result.isSuccess()?"":result.getFailureReason()}});
      changed+=result.isSuccess();
    }
  }
  return json::Object{{"forwarded_calls",changed},{"wrappers",std::move(rows)},
      {"calls",std::move(calls)}};
}
}
