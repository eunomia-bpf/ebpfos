// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/Cloning.h"
namespace ebpfos::native_set {
// Native-varargs preparation preserves the original forwarding body, including
// va_start's private copy and its NULL branch. Inline that exact body rather
// than importing its changed physical prototype as the original variadic C ABI.
// The ordinary importer still checks the surviving consumer against image BTF.
inline llvm::Function *variadicConsumer(llvm::Function &function) {
  using namespace llvm;
  if(function.isDeclaration() || function.isInterposable() || !function.isDSOLocal() ||
      function.getCallingConv()!=CallingConv::C || function.isVarArg() ||
      !function.hasFnAttribute("ebpfos.varargs") ||
      function.getFnAttribute("ebpfos.varargs").getValueAsString()!="sysv-x86_64-gp6-overflow8" ||
      function.hasFnAttribute(Attribute::Naked))return nullptr;
  Function *consumer=nullptr;
  for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
    auto *target=call->getCalledFunction();
    if(!isa<CallInst>(call) || !target || call->isMustTailCall() || call->hasOperandBundles())return nullptr;
    if(target->isIntrinsic()) {
      auto *intrinsic=cast<IntrinsicInst>(call);
      if(isa<DbgInfoIntrinsic>(intrinsic) || intrinsic->isLifetimeStartOrEnd() ||
          isa<MemIntrinsic>(intrinsic))continue;
      return nullptr;
    }
    if(consumer || target==&function || target->isVarArg() || target->arg_size()>5 ||
        target->hasFnAttribute("ebpfos.varargs") || call->getCallingConv()!=CallingConv::C)
      return nullptr;
    consumer=target;
  }
  return consumer;
}
inline llvm::json::Object forwardVariadicCalls(llvm::Module &module,const List &list) {
  using namespace llvm;
  struct Pending {CallInst *call;std::string wrapper,consumer;};
  SmallVector<Pending,32> pending;json::Array rows;
  for(auto &function:module)if(auto *consumer=variadicConsumer(function)) {
    auto mapping=list.sources.find(consumer->getName().str());
    if(mapping==list.sources.end() || !list.entries.count(mapping->second))continue;
    unsigned calls=0;
    for(auto *user:function.users()) {
      auto *call=dyn_cast<CallInst>(user);
      if(!call || call->getCalledFunction()!=&function || call->getCallingConv()!=CallingConv::C ||
          call->isMustTailCall() || call->hasOperandBundles() ||
          call->getFunctionType()!=function.getFunctionType())continue;
      pending.push_back({call,function.getName().str(),consumer->getName().str()});++calls;
    }
    rows.push_back(json::Object{{"wrapper",function.getName()},{"consumer",consumer->getName()},
        {"calls",calls}});
  }
  unsigned changed=0;json::Array calls;
  for(auto &item:pending) {
    auto caller=item.call->getFunction()->getName().str();InlineFunctionInfo information;
    auto result=InlineFunction(*item.call,information);
    calls.push_back(json::Object{{"function",caller},{"wrapper",item.wrapper},{"consumer",item.consumer},
        {"inlined",result.isSuccess()},{"reason",result.isSuccess()?"":result.getFailureReason()}});
    changed+=result.isSuccess();
  }
  return json::Object{{"forwarded_calls",changed},{"wrappers",std::move(rows)},
      {"calls",std::move(calls)}};
}
}
