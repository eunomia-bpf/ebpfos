// SPDX-License-Identifier: GPL-2.0-only
// Keep closed actual callback inputs separate from an open entry interface.
// source_call_boundaries.h is included before the enclosing pass namespace.
struct CallbackSpecialize {
  using Arguments=std::map<unsigned,Constant *>;
  using Finite=std::map<unsigned,std::set<Function *>>;
  using Arrays=std::map<GlobalVariable *,std::pair<unsigned,std::set<Function *>>>;
  using Key=std::tuple<Function *,Arguments,Finite>;
  std::map<Key,Function *> clones;
  json::Array records, sites;
  std::set<std::tuple<Function *,unsigned,Function *,std::string>> refusals;
  unsigned rewritten=0;
  unsigned recordRewritten=0,recordClones=0;
  unsigned finiteRewritten=0,finiteClones=0;
  unsigned localRecordInlined=0;
  unsigned privateCallbackInlined=0,absentCallbackInlined=0;
  unsigned literalCasesRemoved=0;
  unsigned literalHelpersInlined=0;
  std::set<std::pair<Function *,Function *>> inlinedHelpers;
  bool literalInputs(Value *value,std::set<Constant *> &values,std::set<Value *> &active,const DataLayout &layout) {
    if(isa<ConstantInt>(value) || isa<ConstantPointerNull>(value)) {
      values.insert(cast<Constant>(value));return true;
    }
    if(!active.insert(value).second)return false;
    auto finish=make_scope_exit([&]{active.erase(value);});
    if(auto *select=dyn_cast<SelectInst>(value))
      return literalInputs(select->getTrueValue(),values,active,layout) &&
             literalInputs(select->getFalseValue(),values,active,layout);
    if(auto *phi=dyn_cast<PHINode>(value)) {
      if(!phi->getNumIncomingValues())return false;
      for(auto &incoming:phi->incoming_values())if(!literalInputs(incoming,values,active,layout))return false;
      return true;
    }
    Value *input=nullptr;unsigned opcode=0;
    if(auto *cast=dyn_cast<CastInst>(value)){input=cast->getOperand(0);opcode=cast->getOpcode();}
    else if(auto *expression=dyn_cast<ConstantExpr>(value);expression && expression->isCast())
      {input=expression->getOperand(0);opcode=expression->getOpcode();}
    if(!input)return false;
    std::set<Constant *> inputs;
    if(!literalInputs(input,inputs,active,layout))return false;
    for(auto *constant:inputs) {
      auto *folded=ConstantFoldCastOperand(opcode,constant,value->getType(),
        layout);
      if(!folded || (!isa<ConstantInt>(folded) && !isa<ConstantPointerNull>(folded) &&
         !(isa<ConstantExpr>(folded) && cast<ConstantExpr>(folded)->isCast())))return false;
      values.insert(folded);
    }
    return true;
  }
  void foldLiteralSwitches(Function &function) {
    bool changed=false;
    for(auto &block:function)if(auto *branch=dyn_cast<SwitchInst>(block.getTerminator())) {
      std::set<Constant *> values;std::set<Value *> active;
      if(!literalInputs(branch->getCondition(),values,active,function.getParent()->getDataLayout()) || values.empty() ||
         llvm::any_of(values,[](auto *value){return !isa<ConstantInt>(value);}))continue;
      bool exhaustive=llvm::all_of(values,[&](auto *value) {
        return branch->findCaseValue(cast<ConstantInt>(value))!=branch->case_default();
      });
      if(exhaustive && !isa<UnreachableInst>(branch->getDefaultDest()->getTerminator())) {
        auto *previous=branch->getDefaultDest();
        auto *impossible=BasicBlock::Create(function.getContext(),"literal.default",&function);
        new UnreachableInst(function.getContext(),impossible);
        branch->setDefaultDest(impossible);previous->removePredecessor(&block);
        changed=true;
      }
      for(auto it=branch->case_begin();it!=branch->case_end();) {
        if(values.count(it->getCaseValue()))++it;
        else {
          it->getCaseSuccessor()->removePredecessor(&block);
          it=branch->removeCase(it);changed=true;++literalCasesRemoved;
        }
      }
    }
    if(changed)foldSpecializedControl(function);
  }
  bool localCallbackRecord(AllocaInst *local,Analysis &source) {
    if(!local || !local->isStaticAlloca() || local->getAddressSpace() ||
       !local->getAllocatedType()->isSized())return false;
    unsigned record=source.objectType(local);std::set<unsigned> visited;
    if(!record || !callbackRecord(source,record,visited))return false;
    // This selects ordinary inlining, not a storage or call contract. The
    // source slot and supplied callback must still have the same BTF type.
    bool stored=false;
    for(auto &instruction:instructions(local->getFunction()))if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      if(getUnderlyingObject(store->getPointerOperand())!=local)continue;
      auto *pointer=source.btf.type(source.btf.strip(source.addressType(store->getPointerOperand())));
      auto *prototype=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
      if(!prototype || !btf_is_func_proto(prototype))continue;
      auto *value=store->getValueOperand()->stripPointerCastsAndAliases();unsigned actual=0;
      if(auto *target=function(value))actual=source.prototype(target);
      else if(auto *argument=dyn_cast<Argument>(value)) {
        auto *owner=source.btf.type(source.prototype(argument->getParent()));
        int parameter=source.sourceParameter(argument);
        auto *type=owner && btf_is_func_proto(owner) && parameter>=0 ?
          source.btf.type(source.btf.strip(btf_params(owner)[parameter].type)) : nullptr;
        if(type && btf_is_ptr(type))actual=type->type;
      } else if(isa<ConstantPointerNull>(value))continue;
      std::set<std::pair<unsigned,unsigned>> checked;
      if(!actual || !sameType(source.btf,pointer->type,actual,checked))return false;
      // A compatible formal type does not close the supplied value set.
      // Keep open record consumers separate; a constant-input clone can
      // expose the same stores after actual callback substitution.
      auto values=source.effectFlow(store->getValueOperand(),nullptr);
      if(!values.unknown.empty() || (values.targets.empty() && !values.null))return false;
      for(auto *target:values.targets) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!sameType(source.btf,pointer->type,source.prototype(target),seen))return false;
      }
      stored=true;
    }
    return stored;
  }
  bool closedPrivateCallbacks(CallInst *call,Function *callee,Analysis &source) {
    bool found=false;
    for(auto &operation:instructions(callee))if(auto *invoke=dyn_cast<CallBase>(&operation)) {
      // Inlining an open helper merely moves its unresolved calls/effects
      // into an otherwise independently compilable caller. Keep that edge.
      if(invoke->isInlineAsm())return false;
      if(function(invoke->getCalledOperand()))continue;
      found=true;
      auto *argument=dyn_cast<Argument>(invoke->getCalledOperand()->stripPointerCastsAndAliases());
      auto *actual=argument && argument->getParent()==callee ? source.actualArgument(call,argument) : nullptr;
      if(!actual)return false;
      auto values=source.effectFlow(actual,nullptr);
      if(values.unknown.empty() && (!values.targets.empty() || values.null))continue;
      // Some real private helpers interpret literal pointer values as
      // selectors before making a call. Expose those instructions without
      // treating these literals as callable targets or inventing a BTF type.
      std::set<Constant *> literals;std::set<Value *> active;
      if(!literalInputs(actual,literals,active,source.m.getDataLayout()) || literals.empty())return false;
    }
    return found;
  }
  bool callsAbsentParameter(CallInst *call,Function *callee,Analysis &source) {
    auto *scope=callee->getSubprogram();auto *signature=scope ? scope->getType() : nullptr;
    if(!signature || signature->getTypeArray().size()!=callee->arg_size()+1)return false;
    std::set<Argument *> absent;
    for(auto &argument:callee->args()) {
      if(!isa<ConstantPointerNull>(call->getArgOperand(argument.getArgNo())))continue;
      bool copied=false;
      for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,Attribute::StructRet})
        copied |= call->getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(kind) ||
          callee->getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(kind);
      if(copied)continue;
      auto *type=dyn_cast_or_null<DIType>(signature->getTypeArray()[argument.getArgNo()+1]);
      while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
        auto tag=derived->getTag();
        if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
           tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        type=derived->getBaseType();
      }
      auto *pointer=dyn_cast_or_null<DIDerivedType>(type);
      if(pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
         isa_and_nonnull<DISubroutineType>(pointer->getBaseType()))absent.insert(&argument);
    }
    for(auto &operation:instructions(callee))if(auto *invoke=dyn_cast<CallBase>(&operation)) {
      SmallVector<Value *,16> inputs;
      if(!source.mergeInputs(invoke->getCalledOperand(),nullptr,inputs))continue;
      for(auto *input:inputs)if(auto *argument=dyn_cast<Argument>(input);absent.count(argument))return true;
    }
    return false;
  }
  bool inlineAbsentHelper(CallInst *call,Function *callee) {
    // Partial evaluation is ordinary inlining, not a replacement callable
    // contract. The temporary copy keeps the exact IR ABI and disappears.
    ValueToValueMapTy mapping;auto *copy=CloneFunction(callee,mapping);
    copy->setLinkage(GlobalValue::InternalLinkage);copy->setComdat(nullptr);
    auto erase=make_scope_exit([&]{copy->dropAllReferences();copy->eraseFromParent();});
    for(auto &argument:callee->args())
      if(auto *null=dyn_cast<ConstantPointerNull>(call->getArgOperand(argument.getArgNo())))
        cast<Argument>(mapping[&argument])->replaceAllUsesWith(null);
    if(!foldSpecializedControl(*copy,true))return false;
    // An absent input is not permission to import another unresolved call
    // or a machine-memory writer. Preserve every remaining instruction;
    // the normal compiler/verifier still checks it in the caller.
    for(auto &operation:instructions(copy))if(auto *invoke=dyn_cast<CallBase>(&operation)) {
      if(invoke->isInlineAsm()) {
        auto effects=ebpfos::assemblyMemoryEffects(*invoke);
        if(!effects || effects->writes)return false;
      } else if(!function(invoke->getCalledOperand()))return false;
    }
    call->setCalledFunction(copy);InlineFunctionInfo information;
    if(!InlineFunction(*call,information).isSuccess()) {call->setCalledFunction(callee);return false;}
    return true;
  }
  std::map<unsigned,std::set<Constant *>> literalHelperInputs(CallInst *call,Function *callee) {
    std::map<unsigned,std::set<Constant *>> inputs;
    unsigned combinations=1;
    for(auto &argument:callee->args()) {
      bool copied=false;
      for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,Attribute::StructRet})
        copied |= call->getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(kind) ||
          callee->getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(kind);
      if(copied || !argument.getType()->isPointerTy())continue;
      std::set<Constant *> values;std::set<Value *> active;
      if(!literalInputs(call->getArgOperand(argument.getArgNo()),values,active,callee->getParent()->getDataLayout()) ||
         values.empty())continue;
      // Optional NULL callbacks keep the existing source-signature proof.
      // This path is for finite non-NULL selector values and their guards.
      if(llvm::all_of(values,[](auto *value){return isa<ConstantPointerNull>(value);}))continue;
      // A proof-work ceiling merely declines this optional transformation.
      if(values.size()>64/combinations)return {};
      combinations*=values.size();inputs.emplace(argument.getArgNo(),std::move(values));
    }
    if(inputs.empty())return {};
    bool indirect=false;
    for(auto &operation:instructions(callee))if(auto *invoke=dyn_cast<CallBase>(&operation))
      indirect |= !invoke->isInlineAsm() && !function(invoke->getCalledOperand());
    return indirect ? inputs : decltype(inputs){};
  }
  bool inlineLiteralHelper(CallInst *call,Function *callee) {
    // Prove the remaining body for every literal selector combination before
    // ordinary inlining. These values are selectors, never callable IDs.
    auto inputs=literalHelperInputs(call,callee);if(inputs.empty())return false;
    std::map<unsigned,Constant *> selected;
    std::function<bool(decltype(inputs)::iterator)> prove=[&](auto next) {
      if(next!=inputs.end()) {
        auto following=std::next(next);
        for(auto *value:next->second) {
          selected[next->first]=value;
          if(!prove(following))return false;
        }
        return true;
      }
      ValueToValueMapTy mapping;auto *copy=CloneFunction(callee,mapping);
      copy->setLinkage(GlobalValue::InternalLinkage);copy->setComdat(nullptr);
      auto erase=make_scope_exit([&]{copy->dropAllReferences();copy->eraseFromParent();});
      for(auto &[index,value]:selected)
        cast<Argument>(mapping[callee->getArg(index)])->replaceAllUsesWith(value);
      if(!foldSpecializedControl(*copy,true))return false;
      for(auto &operation:instructions(copy))if(auto *invoke=dyn_cast<CallBase>(&operation);invoke && invoke->isInlineAsm()) {
        auto effects=ebpfos::assemblyMemoryEffects(*invoke);
        if(!effects || effects->writes)return false;
      }
      return true;
    };
    if(!prove(inputs.begin()))return false;
    InlineFunctionInfo information;
    if(!InlineFunction(*call,information).isSuccess())return false;
    return true;
  }
  void inlineLocalRecords(Module &module,const char *btf) {
    ebpfos::native_set::SourceCallBoundaries native;
    PassBuilder builder;LoopAnalysisManager loops;FunctionAnalysisManager functions;
    CGSCCAnalysisManager scc;ModuleAnalysisManager modules;
    builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(scc);
    builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
    builder.crossRegisterProxies(loops,functions,scc,modules);
    for(;;) {
      SmallVector<std::pair<CallInst *,bool>,16> calls;
      std::set<CallInst *> absent,literals;
      {
        Analysis source(module,btf,false);
        for(auto &caller:module)for(auto &instruction:instructions(caller)) {
          auto *call=dyn_cast<CallInst>(&instruction);
          auto *callee=call ? function(call->getCalledOperand()) : nullptr;
          if(!callee || callee==&caller || caller.hasFnAttribute(Attribute::OptimizeNone) ||
             // A lazy definition is not a declaration, but has no body to inline.
             callee->isDeclaration() || callee->empty() || native.contains(*callee) ||
             callee->isVarArg() || callee->hasFnAttribute(Attribute::OptimizeNone) ||
             callee->getMetadata("ebpfos.source.write.fields") ||
             call->isMustTailCall() || call->hasOperandBundles() ||
             call->getFunctionType()!=callee->getFunctionType() || call->getCallingConv()!=callee->getCallingConv() ||
             inlinedHelpers.count({&caller,callee}) || !isInlineViable(*callee).isSuccess())continue;
          bool record=false;
          // A callback record is not a reason to import machine effects
          // into this caller. Preserve the typed direct helper dependency;
          // its actual assembly remains a separate compilation obligation.
          bool assembly=llvm::any_of(instructions(callee),[](auto &operation) {
            auto *invoke=dyn_cast<CallBase>(&operation);
            return invoke && invoke->isInlineAsm();
          });
          if(callee->hasLocalLinkage() && !assembly)for(auto &argument:call->args())
            if(localCallbackRecord(dyn_cast<AllocaInst>(getUnderlyingObject(argument)),source)) {
              record=true;break;
            }
          if(!source.prototype(callee) && callsAbsentParameter(call,callee,source)) {
            calls.emplace_back(call,record);absent.insert(call);continue;
          }
          if(!literalHelperInputs(call,callee).empty()) {
            // A selector proof may need the actual local record as well.
            // Keep that independently supported inlining path if proof of
            // the literal operands alone refuses the remaining callback.
            calls.emplace_back(call,record);literals.insert(call);continue;
          }
          if(record) {calls.emplace_back(call,true);continue;}
          if(!callee->hasLocalLinkage() || assembly)continue;
          // A private IR helper may have no native FUNC/prototype after
          // native optimization. Inline its actual body rather than inventing
          // a callback contract for that missing signature.
          if(!source.prototype(callee) && closedPrivateCallbacks(call,callee,source))
            calls.emplace_back(call,false);
        }
      }
      if(calls.empty())break;
      std::set<Function *> changed,callbacks;
      for(auto [call,record]:calls) {
        auto *caller=call->getFunction(),*callee=function(call->getCalledOperand());
        inlinedHelpers.emplace(caller,callee);InlineFunctionInfo information;
        bool missing=absent.count(call);
        bool literal=literals.count(call);
        bool inlined=missing ? inlineAbsentHelper(call,callee) : literal ?
          inlineLiteralHelper(call,callee) : InlineFunction(*call,information).isSuccess();
        if(!inlined && record && (missing || literal)) {
          // A failed optional partial evaluation must not suppress ordinary
          // inlining with a proved, typed local callback record. No target,
          // field effect, machine-memory permission or loop cap is invented.
          inlined=InlineFunction(*call,information).isSuccess();
          missing=false;literal=false;
        }
        if(inlined) {
          changed.insert(caller);if(missing)++absentCallbackInlined;
          else if(literal){++literalHelpersInlined;callbacks.insert(caller);}
          else if(record)++localRecordInlined;
          else {++privateCallbackInlined;callbacks.insert(caller);}
        }
      }
      if(changed.empty())break;
      // Expose local stores/loads and constant source guards before callback
      // specialization. Other functions retain their original optimization
      // shape; no pointer permission, ID encoding or loop bound is supplied.
      FunctionPassManager cleanup;
      cleanup.addPass(EarlyCSEPass());cleanup.addPass(SROAPass(SROAOptions::ModifyCFG));
      cleanup.addPass(InstCombinePass());cleanup.addPass(SimplifyCFGPass());
      cleanup.addPass(SROAPass(SROAOptions::ModifyCFG));cleanup.addPass(EarlyCSEPass());
      cleanup.addPass(InstCombinePass());cleanup.addPass(SimplifyCFGPass());
      for(auto *function:changed) {
        if(callbacks.count(function))foldLiteralSwitches(*function);
        functions.invalidate(*function,PreservedAnalyses::none());cleanup.run(*function,functions);
        if(callbacks.count(function))foldLiteralSwitches(*function);
      }
    }
  }
  bool callbackRecord(Analysis &source,unsigned id,std::set<unsigned> &seen) {
    id=source.btf.strip(id);if(!seen.insert(id).second)return false;
    auto *type=source.btf.type(id);if(!type)return false;
    if(btf_is_ptr(type)) {
      auto *pointee=source.btf.type(source.btf.strip(type->type));
      return pointee && btf_is_func_proto(pointee);
    }
    if(btf_is_array(type))return callbackRecord(source,btf_array(type)->type,seen);
    if(btf_is_struct(type) || btf_is_union(type))
      for(unsigned index=0;index<btf_vlen(type);++index)
        if(callbackRecord(source,btf_members(type)[index].type,seen))return true;
    return false;
  }
  GlobalVariable *constantRecord(Argument &argument,Value *actual,Analysis &source) {
    auto *global=dyn_cast<GlobalVariable>(actual->stripPointerCastsAndAliases());
    if(!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
       global->isExternallyInitialized() || global->isThreadLocal() ||
       !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()!=0 ||
       global->getAddressSpace()!=0)return nullptr;
    auto attributes=argument.getParent()->getAttributes().getParamAttrs(argument.getArgNo());
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,Attribute::StructRet})
      if(attributes.hasAttribute(kind))return nullptr;
    auto *prototype=source.btf.type(source.prototype(argument.getParent()));
    int index=source.sourceParameter(&argument);
    if(!prototype || !btf_is_func_proto(prototype) || index<0)return nullptr;
    auto *pointer=source.btf.type(source.btf.strip(btf_params(prototype)[index].type));
    if(!pointer || !btf_is_ptr(pointer))return nullptr;
    unsigned record=source.btf.strip(pointer->type),storage=source.objectType(global);
    auto *layout=source.btf.type(record);
    if(layout && btf_is_ptr(layout)) {
      auto *callback=source.btf.type(source.btf.strip(layout->type));
      auto table=source.callbackTables.find(global);std::set<std::pair<unsigned,unsigned>> checked;
      auto *array=dyn_cast<ArrayType>(global->getValueType());
      return callback && btf_is_func_proto(callback) && array && array->getNumElements() &&
        array->getElementType()->isPointerTy() && array->getElementType()->getPointerAddressSpace()==0 &&
        table!=source.callbackTables.end() && table->second.readonly &&
        table->second.values.unknown.empty() && !table->second.values.targets.empty() &&
        !table->second.values.null && sameType(source.btf,layout->type,table->second.prototype,checked) ? global : nullptr;
    }
    if(!layout || (!btf_is_struct(layout) && !btf_is_union(layout) && !btf_is_array(layout)))return nullptr;
    std::set<unsigned> visited;std::set<std::pair<unsigned,unsigned>> checked;
    if(!storage || !callbackRecord(source,record,visited) ||
       !sameType(source.btf,record,storage,checked) || !global->getValueType()->isSized())return nullptr;
    auto bytes=source.m.getDataLayout().getTypeAllocSize(global->getValueType());
    auto native=btf__resolve_size(source.btf.data,storage);
    return !bytes.isScalable() && native>=0 && bytes.getFixedValue()==uint64_t(native) ? global : nullptr;
  }
  bool foldRecordCalls(Function &original,Function &clone,ValueToValueMapTy &mapping,ebpfos::BTF &btf,
                       const std::map<CallBase *,unsigned> &contracts,const std::map<Function *,unsigned> &prototypes,
                       const Arrays &arrays) {
    // Substitute the immutable object, not all functions of a matching type.
    // Ordinary constant folding keeps other object readers/observers intact.
    bool changed=true;
    while(changed) {
      changed=false;
      for(auto &block:clone)for(auto it=block.begin();it!=block.end();) {
        auto *instruction=&*it++;
        if(!isa<GetElementPtrInst>(instruction) && !isa<LoadInst>(instruction) &&
           !isa<CastInst>(instruction) && !isa<SelectInst>(instruction))continue;
        if(auto *load=dyn_cast<LoadInst>(instruction);load && (load->isAtomic() || load->isVolatile()))continue;
        if(auto *value=ConstantFoldInstruction(instruction,clone.getParent()->getDataLayout())) {
          instruction->replaceAllUsesWith(value);instruction->eraseFromParent();changed=true;
        }
      }
    }
    bool resolved=false;
    for(auto &instruction:instructions(original))if(auto *old=dyn_cast<CallBase>(&instruction)) {
      if(old->isInlineAsm() || function(old->getCalledOperand()))continue;
      auto *call=dyn_cast_or_null<CallBase>(mapping.lookup(old));
      auto *target=call ? function(call->getCalledOperand()) : nullptr;
      if(!target) {
        // A variable index retains its load and comparisons. Admit this
        // specialization only against the original native load contract;
        // IndirectLower then checks every reader before encoding the table
        // and building a dispatch over all of its initializer targets.
        auto *load=call ? dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCastsAndAliases()) : nullptr;
        if(!load || !load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace()!=0)continue;
        Value *address=load->getPointerOperand()->stripPointerCastsAndAliases();
        while(auto *gep=dyn_cast<GEPOperator>(address)) {
          Type *element=gep->getSourceElementType();
          while(auto *array=dyn_cast<ArrayType>(element))element=array->getElementType();
          if(!element->isPointerTy() || element->getPointerAddressSpace()!=0)break;
          address=gep->getPointerOperand()->stripPointerCastsAndAliases();
        }
        auto *global=dyn_cast<GlobalVariable>(address);
        auto array=arrays.find(global);auto contract=contracts.find(old);
        if(array==arrays.end() || contract==contracts.end())continue;
        std::set<std::pair<unsigned,unsigned>> checked;
        if(!sameType(btf,contract->second,array->second.first,checked))return false;
        for(auto *member:array->second.second) {
          auto native=prototypes.find(member);checked.clear();
          if(member->getFunctionType()!=call->getFunctionType() || member->getCallingConv()!=call->getCallingConv() ||
             native==prototypes.end() || !sameType(btf,contract->second,native->second,checked))return false;
        }
        resolved=true;continue;
      }
      if(target->getFunctionType()!=call->getFunctionType() || target->getCallingConv()!=call->getCallingConv())return false;
      auto *load=dyn_cast<LoadInst>(old->getCalledOperand()->stripPointerCastsAndAliases());
      if(!load) {
        // The original callback-argument case has its own source contract.
        // Other folded value flows still need a source prototype analysis.
        auto *argument=dyn_cast<Argument>(old->getCalledOperand());
        if(argument && function(mapping.lookup(argument))==target)continue;
        return false;
      }
      auto contract=contracts.find(old);
      auto native=prototypes.find(target);
      std::set<std::pair<unsigned,unsigned>> checked;
      if(contract==contracts.end() || !contract->second || native==prototypes.end() ||
         !sameType(btf,contract->second,native->second,checked))return false;
      resolved=true;
    }
    return resolved;
  }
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
  bool constantCallableUses(Value &value,Function *target,Analysis &source,
                            std::set<Value *> &seen,bool &called) {
    if(!seen.insert(&value).second)return true;
    for(auto *user:value.users()) {
      if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->getCalledOperand()==&value) {
          if(call->getFunctionType()!=target->getFunctionType() ||
             call->getCallingConv()!=target->getCallingConv())return false;
          called=true;
        } else {
          auto *callee=function(call->getCalledOperand());
          // A constant pointer passed to unavailable code is still the same
          // source value. It supplies no resolved callback invocation here.
          if(!callee || callee->isDeclaration())continue;
          if(callee->isVarArg() || call->getFunctionType()!=callee->getFunctionType() ||
             call->getCallingConv()!=callee->getCallingConv())return false;
          auto *prototype=source.btf.type(source.prototype(callee));
          for(unsigned index=0;index<call->arg_size();++index)if(call->getArgOperand(index)==&value) {
            auto *formal=callee->getArg(index);int parameter=source.sourceParameter(formal);
            auto *pointer=prototype && btf_is_func_proto(prototype) && parameter>=0 ?
              source.btf.type(source.btf.strip(btf_params(prototype)[parameter].type)) : nullptr;
            auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
            if(!callback || !btf_is_func_proto(callback))continue;
            std::set<std::pair<unsigned,unsigned>> checked;
            if(!sameType(source.btf,pointer->type,source.prototype(target),checked) ||
               !constantCallableUses(*formal,target,source,seen,called))return false;
          }
        }
      } else if(auto *store=dyn_cast<StoreInst>(user);store && store->getValueOperand()==&value) {
        auto *local=dyn_cast<AllocaInst>(getUnderlyingObject(store->getPointerOperand()));
        if(!local || !local->isStaticAlloca() || local->getAddressSpace())continue;
        unsigned record=source.objectType(local);std::set<unsigned> records;
        if(!record || !callbackRecord(source,record,records))continue;
        auto *pointer=source.btf.type(source.btf.strip(source.addressType(store->getPointerOperand())));
        auto *prototype=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
        if(!prototype || !btf_is_func_proto(prototype))continue;
        std::set<std::pair<unsigned,unsigned>> checked;
        if(!sameType(source.btf,pointer->type,source.prototype(target),checked))return false;
        // Constant substitution also supports typed local record transport.
        // It preserves the pointer and every observation; it grants neither
        // a closed field effect nor permission to call the stored value.
        called=true;
      } else if(isa<PHINode>(user) || isa<SelectInst>(user) || isa<FreezeInst>(user) ||
                isa<CastInst>(user) || isa<GetElementPtrInst>(user) || isa<BinaryOperator>(user)) {
        if(!constantCallableUses(*user,target,source,seen,called))return false;
      }
      // Stores, returns and observations keep the supplied code pointer.
      // This is ordinary constant substitution, not entry-ID encoding. The
      // field-effect analysis still checks stored targets and open writers.
    }
    return true;
  }
  bool constantCallableArgument(Argument &argument,Function *target,Analysis &source) {
    bool called=false;std::set<Value *> seen;
    return constantCallableUses(argument,target,source,seen,called) && called;
  }
  bool foldSpecializedControl(Function &function,bool requireDirect=false) {
    // Cloning substitutes operands, but does not propagate constants through
    // their guards. Remove only control paths made unreachable by ordinary
    // LLVM constant folding, before collecting callback dependencies.
    bool changed=true;
    while(changed) {
      changed=false;
      for(auto &block:function) {
        for(auto it=block.begin();it!=block.end();) {
          auto *instruction=&*it++;
          if(instruction->isTerminator() || instruction->mayReadOrWriteMemory() ||
             instruction->mayHaveSideEffects())continue;
          if(auto *value=ConstantFoldInstruction(instruction,function.getParent()->getDataLayout())) {
            instruction->replaceAllUsesWith(value);instruction->eraseFromParent();changed=true;
          }
        }
        changed |= ConstantFoldTerminator(&block);
      }
      if(requireDirect) {
        // removeUnreachableBlocks also folds a reachable NULL call to UB.
        // Require source guards to make each indirect call unreachable first.
        SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};std::set<BasicBlock *> reached;
        while(!pending.empty()) {
          auto *block=pending.pop_back_val();if(!reached.insert(block).second)continue;
          for(auto &operation:*block)if(auto *call=dyn_cast<CallBase>(&operation))
            if(!call->isInlineAsm() && !::function(call->getCalledOperand()))return false;
          for(auto *successor:successors(block))pending.push_back(successor);
        }
      }
      changed |= removeUnreachableBlocks(function);
    }
    return true;
  }
  void run(Module &module,const char *btf) {
    ebpfos::native_set::SourceCallBoundaries native;
    inlineLocalRecords(module,btf);
    ebpfos::BTF recordBtf(btf);
    bool changed=true;
    while(changed) {
      changed=false;
      // Plan before changing calls: Analysis's caller/value maps describe one
      // module state and must not retain pointers to erased instructions.
      struct Plan { CallInst *call; Function *source; Arguments arguments; Finite finite; std::vector<int> parameters;
                    std::map<CallBase *,unsigned> contracts; };
      std::vector<Plan> plans;
      std::map<Function *,unsigned> prototypes;
      Arrays arrays;
      {
        Analysis source(module,btf,false);
        for(auto &[global,table]:source.callbackTables)
          if(global->isConstant() && isa<ArrayType>(global->getValueType()) &&
             table.values.unknown.empty() && !table.values.null && !table.values.targets.empty())
            arrays.emplace(global,std::make_pair(table.prototype,table.values.targets));
        for(auto &caller:module)for(auto &instruction:instructions(caller)) {
          auto *call=dyn_cast<CallInst>(&instruction);
          auto *callee=call ? function(call->getCalledOperand()) : nullptr;
          if(!callee || callee->isDeclaration() || callee->empty() || native.contains(*callee) || callee->isIntrinsic() || callee->isVarArg() ||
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
          Arguments arguments,nullArguments;Finite finite;
          for(auto &argument:callee->args()) {
            bool copied=false;
            for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,Attribute::StructRet})
              copied |= call->getAttributes().getParamAttrs(argument.getArgNo()).hasAttribute(kind);
            if(auto *global=copied ? nullptr : constantRecord(argument,call->getArgOperand(argument.getArgNo()),source)) {
              arguments.emplace(argument.getArgNo(),global);continue;
            }
            auto *target=function(call->getArgOperand(argument.getArgNo()));
            int index=source.sourceParameter(&argument);
            if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace()!=0)continue;
            if(!target) {
              if(index<0)continue;
              auto *pointer=source.btf.type(source.btf.strip(btf_params(prototype)[index].type));
              auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
              if(!callback || !btf_is_func_proto(callback))continue;
              if(auto *null=dyn_cast<ConstantPointerNull>(call->getArgOperand(argument.getArgNo()))) {
                if(!copied)nullArguments.emplace(argument.getArgNo(),null);
                continue;
              }
              auto &values=source.flow(call->getArgOperand(argument.getArgNo()));
              if(!values.unknown.empty() || values.targets.empty())continue;
              if(!values.null && values.targets.size()==1) {
                // A closed singleton flow denotes that exact source pointer,
                // even when a return/descriptor load supplies its operand.
                // It uses ordinary constant substitution, not scalar IDs.
                target=*values.targets.begin();
              } else {
                bool supported=true;
                for(auto *member:values.targets) {
                  std::set<std::pair<unsigned,unsigned>> seen;
                  supported &= sameType(source.btf,pointer->type,source.prototype(member),seen) &&
                    callableArgument(argument,member,source);
                }
                if(!supported || (source.closedInputs(callee) && source.flow(&argument).unknown.empty()))continue;
                // Retain this argument: the caller still chooses its value.
                // A private copy has only these closed actual inputs and is
                // lowered to ordinary dispatch by IndirectLower.
                finite.emplace(argument.getArgNo(),values.targets);continue;
              }
            }
            if(index<0) {refusals.emplace(callee,argument.getArgNo(),target,"missing_source_parameter");continue;}
            auto *pointer=source.btf.type(source.btf.strip(btf_params(prototype)[index].type));
            auto *callback=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
            if(!callback || !btf_is_func_proto(callback))continue;
            std::set<std::pair<unsigned,unsigned>> seen;
            if(!sameType(source.btf,pointer->type,source.prototype(target),seen)) {
              refusals.emplace(callee,argument.getArgNo(),target,"callback_prototype_mismatch");continue;
            }
            if(!constantCallableArgument(argument,target,source)) {
              refusals.emplace(callee,argument.getArgNo(),target,"unsupported_callback_uses");continue;
            }
            // Share a closed private dispatch only when all source pointer
            // uses support its representation. Stores/address observations
            // still need exact constant substitution, even with closed inputs.
            if(source.closedInputs(callee) && source.flow(&argument).unknown.empty() &&
               callableArgument(argument,target,source))continue;
            arguments.emplace(argument.getArgNo(),target);
          }
          // Specialize an optional NULL callback together with a resolved
          // callback input, not as a separate registration-only variant.
          if(!finite.empty() || llvm::any_of(arguments,[](auto &argument){return isa<Function>(argument.second);}))
            arguments.insert(nullArguments.begin(),nullArguments.end());
          if(!arguments.empty() || !finite.empty()) {
            std::vector<int> parameters;
            for(auto &argument:callee->args())parameters.push_back(source.sourceParameter(&argument));
            std::map<CallBase *,unsigned> contracts;
            if(llvm::any_of(arguments,[](auto &argument){return isa<GlobalVariable>(argument.second);}))
              for(auto &i:instructions(callee))if(auto *cb=dyn_cast<CallBase>(&i))
                if(auto *load=dyn_cast<LoadInst>(cb->getCalledOperand()->stripPointerCastsAndAliases())) {
                  auto *pointer=source.btf.type(source.btf.strip(source.addressType(load->getPointerOperand())));
                  auto *prototype=pointer && btf_is_ptr(pointer) ? source.btf.type(source.btf.strip(pointer->type)) : nullptr;
                  if(prototype && btf_is_func_proto(prototype))contracts[cb]=pointer->type;
                }
            plans.push_back({call,callee,std::move(arguments),std::move(finite),std::move(parameters),std::move(contracts)});
          }
        }
        if(llvm::any_of(plans,[](auto &plan){return !plan.contracts.empty();}))
          for(auto &f:module)prototypes[&f]=source.prototype(&f);
      }
      for(auto &plan:plans) {
        Function *clone=nullptr;
        while((!plan.arguments.empty() || !plan.finite.empty()) && !clone) {
          Key key{plan.source,plan.arguments,plan.finite};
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
            bool record=false;for(auto &[index,value]:plan.arguments)record |= isa<GlobalVariable>(value);
            if(record) {
              if(!foldRecordCalls(*plan.source,*clone,mapping,recordBtf,plan.contracts,prototypes,arrays)) {
                clone->dropAllReferences();clone->eraseFromParent();clone=nullptr;
                // A record without a foldable method must not suppress an
                // independently supported constant callback specialization.
                for(auto it=plan.arguments.begin();it!=plan.arguments.end();)
                  if(isa<GlobalVariable>(it->second))it=plan.arguments.erase(it);else ++it;
                continue;
              }
            }
            component_link::normalizePrivateParameters(*clone);
            foldSpecializedControl(*clone);
            if(!clone->getSubprogram()->getType() ||
               clone->getSubprogram()->getType()->getTypeArray().size()!=clone->arg_size()+1) {
              for(auto &[index,value]:plan.arguments)if(auto *target=dyn_cast<Function>(value))
                refusals.emplace(plan.source,index,target,"incomplete_reduced_debug_signature");
              clone->dropAllReferences();clone->eraseFromParent();clone=nullptr;break;
            }
            ebpfos::normalizeDebugLinkage(*clone);
            // This is the original IR argument map, not the reduced BTF map.
            // Source store/registration summaries must keep the original
            // actual inputs after the last physical caller is redirected.
            SmallVector<Metadata *> inputs;unsigned retained=0;
            auto mdInt=[&](unsigned value)->Metadata * {
              return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),value));
            };
            for(auto &argument:plan.source->args()) {
              auto bound=plan.arguments.find(argument.getArgNo());
              inputs.push_back(bound==plan.arguments.end() ?
                MDNode::get(module.getContext(),{mdInt(0),mdInt(retained++)}) :
                MDNode::get(module.getContext(),{mdInt(1),ValueAsMetadata::get(bound->second)}));
            }
            clone->setMetadata("ebpfos.specialization.inputs",MDNode::get(module.getContext(),
              {ValueAsMetadata::get(plan.source),MDNode::get(module.getContext(),inputs)}));
            SmallVector<Metadata *> objects;
            for(auto &[index,value]:plan.arguments)if(auto *global=dyn_cast<GlobalVariable>(value))
              objects.push_back(ValueAsMetadata::get(global));
            if(!objects.empty())clone->setMetadata("ebpfos.specialization.objects",MDNode::get(module.getContext(),objects));
            for(auto &[index,value]:plan.arguments)bound.push_back(json::Object{{"argument",index},
              {"target",isa<ConstantPointerNull>(value) ? json::Value(nullptr) : json::Value(value->getName())},
              {"kind",isa<ConstantPointerNull>(value) ? "null" : isa<GlobalVariable>(value) ? "constant-record" : "function"}});
            json::Array dispatch;
            for(auto &[index,targets]:plan.finite) {
              std::set<std::string> names;for(auto *target:targets)names.insert(target->getName().str());
              dispatch.push_back(json::Object{{"argument",index},{"targets",strings(names)}});
            }
            records.push_back(json::Object{{"function",clone->getName()},{"source",plan.source->getName()},
              {"bound_arguments",std::move(bound)},{"dispatch_arguments",std::move(dispatch)}});
            clones.emplace(std::move(key),clone);
            recordClones+=record;
            finiteClones+=!plan.finite.empty();
          }
        }
        if(!clone)continue;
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
        recordRewritten+=llvm::any_of(plan.arguments,[](auto &argument){return isa<GlobalVariable>(argument.second);});
        finiteRewritten+=!plan.finite.empty();
      }
      // Revisit only after Analysis and the call plans are retired. Newly
      // substituted record stores can now expose their actual closed inputs.
      if(changed)inlineLocalRecords(module,btf);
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
