// SPDX-License-Identifier: GPL-2.0-only
// An open entry parameter does not make a constant actual callback unknown.
struct CallbackSpecialize {
  using Arguments=std::map<unsigned,Function *>;
  using Key=std::pair<Function *,Arguments>;
  std::map<Key,Function *> clones;
  json::Array records, sites;
  std::set<std::tuple<Function *,unsigned,Function *,std::string>> refusals;
  unsigned rewritten=0;
  bool callableUses(Argument &argument,Function *target,Analysis &source,
                    std::set<Argument *> &seen,bool &called) {
    if(!seen.insert(&argument).second)return true;
    for(auto *user:argument.users()) {
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->hasOperandBundles())return false;
        if(call->getCalledOperand()==&argument) {
          if(call->getFunctionType()!=target->getFunctionType() ||
             call->getCallingConv()!=target->getCallingConv())return false;
          called=true;
        } else {
          // Preserve a callback across ordinary source wrappers. Each formal
          // must have the same source BTF contract and only supported uses;
          // no address escape, unavailable forwarding body or prototype pool.
          auto *callee=function(call->getCalledOperand());
          if(!callee || callee->isDeclaration() || callee->isVarArg() ||
             call->getFunctionType()!=callee->getFunctionType() ||
             call->getCallingConv()!=callee->getCallingConv())return false;
          auto *prototype=source.btf.type(source.prototype(callee));
          if(!prototype || !btf_is_func_proto(prototype))return false;
          bool forwarded=false;
          for(unsigned index=0;index<call->arg_size();++index)if(call->getArgOperand(index)==&argument) {
            auto *formal=callee->getArg(index);int parameter=source.sourceParameter(formal);
            auto *pointer=parameter>=0 ? source.btf.type(source.btf.strip(btf_params(prototype)[parameter].type)) : nullptr;
            auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
            std::set<std::pair<unsigned,unsigned>> checked;
            if(!callback || !btf_is_func_proto(callback) ||
               !sameType(source.btf,pointer->type,source.prototype(target),checked) ||
               !callableUses(*formal,target,source,seen,called))return false;
            forwarded=true;
          }
          if(!forwarded)return false;
        }
      } else if(auto *compare=dyn_cast<ICmpInst>(user)) {
        auto *other=compare->getOperand(compare->getOperand(0)==&argument ? 1 : 0);
        if(!compare->isEquality() || (!function(other) && !isa<ConstantPointerNull>(other)))return false;
      } else return false;
    }
    return true;
  }
  bool callableArgument(Argument &argument,Function *target,Analysis &source) {
    bool called=false;std::set<Argument *> seen;
    return callableUses(argument,target,source,seen,called) && called;
  }
  void run(Module &module,const char *btf) {
    bool changed=true;
    while(changed) {
      changed=false;
      // Plan before changing calls: Analysis's caller/value maps describe one
      // module state and must not retain pointers to erased instructions.
      struct Plan { CallInst *call; Function *source; Arguments arguments; std::vector<int> parameters; };
      std::vector<Plan> plans;
      {
        Analysis source(module,btf,false);
        for(auto &caller:module)for(auto &instruction:instructions(caller)) {
          auto *call=dyn_cast<CallInst>(&instruction);
          auto *callee=call ? function(call->getCalledOperand()) : nullptr;
          if(!callee || callee->isDeclaration() || callee->isIntrinsic() || callee->isVarArg() ||
             callee->hasFnAttribute("ebpfos.generated") || call->isMustTailCall() || call->hasOperandBundles() ||
             call->getFunctionType()!=callee->getFunctionType() || call->getCallingConv()!=callee->getCallingConv() ||
             callee->hasFnAttribute(Attribute::AllocSize)) {
            if(callee && !callee->isDeclaration() && !callee->isIntrinsic() && !callee->hasFnAttribute("ebpfos.generated"))
              for(unsigned index=0;index<call->arg_size() && index<callee->arg_size();++index)
                if(auto *target=function(call->getArgOperand(index)))
                  refusals.emplace(callee,index,target,call->getCallingConv()!=callee->getCallingConv() ?
                    "call_convention_mismatch" : "unsupported_call_abi");
            continue;
          }
          bool musttail=false;
          for(auto &i:instructions(callee))if(auto *c=dyn_cast<CallInst>(&i))musttail |= c->isMustTailCall();
          if(musttail || !callee->getSubprogram()) {
            for(auto &argument:callee->args())if(auto *target=function(call->getArgOperand(argument.getArgNo())))
              refusals.emplace(callee,argument.getArgNo(),target,musttail ? "musttail_body" : "missing_function_debug");
            continue;
          }
          auto *prototype=source.btf.type(source.prototype(callee));
          if(!prototype || !btf_is_func_proto(prototype)) {
            for(auto &argument:callee->args())if(auto *target=function(call->getArgOperand(argument.getArgNo())))
              refusals.emplace(callee,argument.getArgNo(),target,"missing_source_prototype");
            continue;
          }
          Arguments arguments;
          for(auto &argument:callee->args()) {
            auto *target=function(call->getArgOperand(argument.getArgNo()));
            int index=source.sourceParameter(&argument);
            if(!target || !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()!=0)continue;
            if(index<0) {refusals.emplace(callee,argument.getArgNo(),target,"missing_source_parameter");continue;}
            auto *pointer=source.btf.type(source.btf.strip(btf_params(prototype)[index].type));
            auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
            if(!callback || !btf_is_func_proto(callback))continue;
            std::set<std::pair<unsigned,unsigned>> seen;
            if(!sameType(source.btf,pointer->type,source.prototype(target),seen)) {
              refusals.emplace(callee,argument.getArgNo(),target,"callback_prototype_mismatch");continue;
            }
            if(!callableArgument(argument,target,source)) {
              refusals.emplace(callee,argument.getArgNo(),target,"unsupported_callback_uses");continue;
            }
            // A private entry can still receive an open value from an outer
            // wrapper. Keep ordinary closed private dispatches shared, but
            // specialize this actual constant when its other inputs are open.
            if(source.closedInputs(callee) && source.flow(&argument).unknown.empty())continue;
            arguments.emplace(argument.getArgNo(),target);
          }
          if(!arguments.empty()) {
            std::vector<int> parameters;
            for(auto &argument:callee->args())parameters.push_back(source.sourceParameter(&argument));
            plans.push_back({call,callee,std::move(arguments),std::move(parameters)});
          }
        }
      }
      for(auto &plan:plans) {
        Key key{plan.source,plan.arguments};Function *clone=nullptr;
        auto previous=clones.find(key);
        if(previous!=clones.end())clone=previous->second;
        else {
          ValueToValueMapTy mapping;
          for(auto &[index,target]:plan.arguments)mapping[plan.source->getArg(index)]=target;
          clone=CloneFunction(plan.source,mapping);
          clone->setName("__ebpfos_callback_"+std::to_string(clones.size()));
          clone->setLinkage(GlobalValue::InternalLinkage);
          clone->setComdat(nullptr);
          clone->addFnAttr("ebpfos.generated","callback-specialization");
          clone->addFnAttr("ebpfos.specialization.source",plan.source->getName());
          clone->setMetadata(LLVMContext::MD_callback,nullptr);
          // Keep the source BTF parameter positions separately from the real,
          // reduced debug ABI. Neither is guessed from an optimized index.
          SmallVector<Metadata *> parameters;json::Array bound;
          for(auto &argument:plan.source->args())if(!plan.arguments.count(argument.getArgNo()))
            parameters.push_back(ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),
              plan.parameters[argument.getArgNo()])));
          clone->setMetadata("ebpfos.source.parameters",MDNode::get(module.getContext(),parameters));
          component_link::normalizePrivateParameters(*clone);
          if(!clone->getSubprogram()->getType() ||
             clone->getSubprogram()->getType()->getTypeArray().size()!=clone->arg_size()+1) {
            for(auto &[index,target]:plan.arguments)refusals.emplace(plan.source,index,target,"incomplete_reduced_debug_signature");
            clone->dropAllReferences();clone->eraseFromParent();continue;
          }
          ebpfos::normalizeDebugLinkage(*clone);
          for(auto &[index,target]:plan.arguments)bound.push_back(json::Object{{"argument",index},{"target",target->getName()}});
          records.push_back(json::Object{{"function",clone->getName()},{"source",plan.source->getName()},
            {"bound_arguments",std::move(bound)}});
          clones.emplace(std::move(key),clone);
        }
        SmallVector<Value *> actuals;SmallVector<AttributeSet> attributes;
        for(unsigned index=0;index<plan.call->arg_size();++index)if(!plan.arguments.count(index)) {
          actuals.push_back(plan.call->getArgOperand(index));
          attributes.push_back(plan.call->getAttributes().getParamAttrs(index));
        }
        IRBuilder<> builder(plan.call);auto *call=builder.CreateCall(clone,actuals);
        call->setCallingConv(plan.call->getCallingConv());call->setTailCallKind(plan.call->getTailCallKind());
        call->setAttributes(AttributeList::get(module.getContext(),plan.call->getAttributes().getFnAttrs(),
          plan.call->getAttributes().getRetAttrs(),attributes));
        call->setDebugLoc(plan.call->getDebugLoc());call->copyMetadata(*plan.call);
        sites.push_back(json::Object{{"caller",plan.call->getFunction()->getName()},
          {"source",plan.source->getName()},{"specialization",clone->getName()}});
        call->takeName(plan.call);plan.call->replaceAllUsesWith(call);plan.call->eraseFromParent();
        ++rewritten;changed=true;
      }
    }
  }
  json::Array refusalReport() {
    json::Array report;
    for(auto &[source,index,target,reason]:refusals) {
      std::set<std::string> uses;
      for(auto *user:source->getArg(index)->users())if(auto *instruction=dyn_cast<Instruction>(user))
        uses.insert(instruction->getOpcodeName());
      report.push_back(json::Object{{"source",source->getName()},{"argument",index},
        {"target",target->getName()},{"reason",reason},{"uses",strings(uses)}});
    }
    return report;
  }
};
