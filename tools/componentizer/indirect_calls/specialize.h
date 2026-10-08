// SPDX-License-Identifier: GPL-2.0-only
// An open entry parameter does not make a constant actual callback unknown.
struct CallbackSpecialize {
  using Arguments=std::map<unsigned,Function *>;
  using Key=std::pair<Function *,Arguments>;
  std::map<Key,Function *> clones;
  json::Array records, sites;
  unsigned rewritten=0;
  bool callableArgument(Argument &argument,Function *target) {
    bool called=false;
    for(auto *user:argument.users()) {
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->getCalledOperand()!=&argument || call->getFunctionType()!=target->getFunctionType() ||
           call->getCallingConv()!=target->getCallingConv() || call->hasOperandBundles())return false;
        called=true;
      } else if(auto *compare=dyn_cast<ICmpInst>(user)) {
        auto *other=compare->getOperand(compare->getOperand(0)==&argument ? 1 : 0);
        if(!compare->isEquality() || (!function(other) && !isa<ConstantPointerNull>(other)))return false;
      } else return false;
    }
    return called;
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
             callee->hasFnAttribute(Attribute::AllocSize))continue;
          // Private entries with no address use already have their direct
          // caller set. Specialization is for the otherwise open interface.
          if(source.closedInputs(callee))continue;
          bool musttail=false;
          for(auto &i:instructions(callee))if(auto *c=dyn_cast<CallInst>(&i))musttail |= c->isMustTailCall();
          if(musttail || !callee->getSubprogram())continue;
          auto *prototype=source.btf.type(source.prototype(callee));
          if(!prototype || !btf_is_func_proto(prototype))continue;
          Arguments arguments;
          for(auto &argument:callee->args()) {
            auto *target=function(call->getArgOperand(argument.getArgNo()));
            int index=source.sourceParameter(&argument);
            if(!target || index<0 || !argument.getType()->isPointerTy() ||
               argument.getType()->getPointerAddressSpace()!=0)continue;
            auto *pointer=source.btf.type(source.btf.strip(btf_params(prototype)[index].type));
            auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
            if(!callback || !btf_is_func_proto(callback))continue;
            std::set<std::pair<unsigned,unsigned>> seen;
            if(!sameType(source.btf,pointer->type,source.prototype(target),seen) ||
               !callableArgument(argument,target))continue;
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
};
