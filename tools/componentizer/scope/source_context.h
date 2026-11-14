// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../plan/asm_call_metadata.h"
#include <llvm/IR/InstIterator.h>
#include <linux/bpf.h>
#include <deque>
#include <map>
#include <set>

namespace ebpfos::scope {
// Existing per-CPU operations keep their typed instruction proofs. Their
// native CPU selection and preemption discipline come from Linux's source;
// metadata records this D reliance without altering instructions or checks.
struct SourceContext {
  std::map<llvm::Function *,std::set<std::string>> sources;
  std::map<llvm::Function *,unsigned> directOperations;
  SourceContext(llvm::Module &module,ImageTypes &types) {
    using namespace llvm;
    std::map<Function *,std::set<Function *>> callers;
    std::deque<Function *> pending;
    for(auto &function:module)if(!function.isDeclaration()) {
      for(auto &instruction:instructions(function)) {
        std::string operation;
        if(auto *call=dyn_cast<CallBase>(&instruction)) {
          auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
          if(callee && !callee->isDeclaration())callers[callee].insert(&function);
          auto *cast=dyn_cast<ConstantExpr>(call->getCalledOperand());
          auto *number=cast && cast->getOpcode()==Instruction::IntToPtr ?
              dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
          if(number && number->getValue().getActiveBits()<=32) {
            switch(number->getZExtValue()) {
            case BPF_FUNC_per_cpu_ptr:operation="bpf_per_cpu_ptr";break;
            case BPF_FUNC_this_cpu_ptr:operation="bpf_this_cpu_ptr";break;
            case BPF_FUNC_get_current_task_btf:operation="bpf_get_current_task_btf";break;
            }
            // These helpers invoke the supplied callback synchronously.
            // Its CPU/context assumptions also belong to this caller.
            auto helper=number->getZExtValue();
            if((helper==BPF_FUNC_loop || helper==BPF_FUNC_for_each_map_elem) && call->arg_size()>1)
              if(auto *callback=dyn_cast<Function>(call->getArgOperand(1)->stripPointerCastsAndAliases()))
                if(!callback->isDeclaration())callers[callback].insert(&function);
          }
        }
        if(!operation.empty()){sources[&function].insert(operation);++directOperations[&function];}
      }
      if(!sources[&function].empty())pending.push_back(&function);
    }
    while(!pending.empty()) {
      auto *callee=pending.front();pending.pop_front();
      for(auto *caller:callers[callee]) {
        auto size=sources[caller].size();
        sources[caller].insert(sources[callee].begin(),sources[callee].end());
        if(size!=sources[caller].size())pending.push_back(caller);
      }
    }
  }
};
}
