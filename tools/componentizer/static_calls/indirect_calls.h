// SPDX-License-Identifier: GPL-2.0-only
// Included after Analysis and the BTF/LLVM ABI helpers in pass.cpp.
struct IndirectAnalysis {
  Analysis &a;
  std::unique_ptr<ebpfos::BTF> operationTypes;
  const ebpfos::BTF *operationImage=nullptr;
  std::map<CallInst *,std::optional<ebpfos::PerCpuStoreFootprint>> cpuStoreFootprints;
  using Field = std::pair<unsigned,unsigned>; // nominal BTF record/member
  struct Source {
    Value *value; Instruction *instruction; GlobalVariable *global; uint64_t offset;
    Field copied={0,0}; Value *copyAddress=nullptr,*destinationAddress=nullptr;
  };
  struct FieldInfo {
    unsigned prototype=0;
    std::vector<Source> sources;
    std::set<Function *> targets,writers;
    std::set<Field> dependencies;
    std::set<std::string> unknown;
    bool nullable=false;
  };
  struct Site {
    CallBase *call;
    std::set<Field> fields;
    Flow values;
    unsigned prototype=0;
    std::set<std::string> unknown;
    bool closed=false;
  };
  std::map<Field,FieldInfo> fields;
  // A source read may name one object. Calls still use the whole nominal
  // field; object summaries only describe values actually copied from it.
  using Residence=std::pair<Field,GlobalVariable *>;
  struct Effects {
    std::set<Function *> targets;
    std::set<std::string> unknown;
    std::set<Residence> dependencies;
    // Targets and uncertainty cross every copy edge. NULL crosses only
    // edges whose actual stored value lacks a dominating non-null proof.
    std::set<Residence> nullableDependencies;
    bool nullable=false;
  };
  std::map<Residence,Effects> effects;
  std::vector<Site> sites;
  std::map<MemTransferInst *,std::vector<std::pair<Field,Field>>> transfers;
  std::map<MemSetInst *,std::set<Field>> clears;
  json::Array unattributedWrites,scopedWrites,globalWrites,registrations;
  bool opaqueWrites=false,opaqueReads=false;
  // Some domain predicates (static-key storage) include cells whose BTF
  // pointee is void. A data-only shortcut cannot certify those domains.
  bool exactSpanDomains=false;
  unsigned unmaterializedBodies=0;
  std::map<Value *,bool> privateData;
  unsigned privateDataWrites=0,privateDataReads=0;
  unsigned nonCodeWrites=0,nonCodeReads=0,dataIntrinsicWrites=0;
  unsigned varargsDataWrites=0,varargsNoMemory=0;
  unsigned cpuDataWrites=0;
  std::map<Function *,std::array<unsigned,3>> dataEffectOwners;
  // Immediate operands and input ties belong to the call, not InlineAsm's
  // uniqued template. Never reuse another call's expansion or refusal.
  std::map<CallBase *,std::optional<ebpfos::AssemblyMemoryEffects>> assemblyEffects;
  std::map<std::pair<std::string,unsigned>,std::optional<ebpfos::AssemblyMemoryEffects>> assemblySources;
  std::map<std::string,std::optional<std::string>> assemblyCallSources;
  std::map<CallBase *,Function *> assemblyBodyCalls;
  unsigned assemblyNoMemory=0,assemblyReadOnly=0,assemblyWrites=0;
  std::map<Function *,std::array<unsigned,3>> assemblyEffectOwners;
  std::map<Function *,std::array<unsigned,2>> assemblyDataOwners;
  std::map<Function *,std::array<unsigned,3>> registerEffectOwners;
  std::set<Argument *> spanArguments;
  std::set<Value *> spanMerges;
  std::set<CallBase *> spanReturns;
  std::set<Value *> spanInstances;
  std::set<Value *> wrappedDataAddresses;
  std::vector<Instruction *> spanSourceUses;
  std::set<Field> erasedCodeFields;
  std::set<Value *> erasedCodeObjects;
  std::set<unsigned> erasedCodeRecords;
  struct RangeContext {
    AssumptionCache assumptions;
    DominatorTree dominators;
    LazyValueInfo values;
    std::set<BasicBlock *> cyclic;
    explicit RangeContext(Function &function):assumptions(function),
      dominators(function),
      values(&assumptions,&function.getParent()->getDataLayout()) {
      // Include irreducible cycles too. A condition evaluated in a cycle
      // can differ between the incoming PHI edge and its later use.
      for(auto it=scc_begin(&function);!it.isAtEnd();++it)
        if(it.hasCycle())cyclic.insert(it->begin(),it->end());
    }
  };
  // Source effects are discovered before lowering mutates IR. Keep each
  // instruction's path facts separate; a guard in another block is no bound.
  std::map<Function *,std::unique_ptr<RangeContext>> ranges;
  std::set<Value *> rangePath;
  std::vector<std::pair<Function *,CallBase *>> rangeCallers;
  unsigned rangeVisits=0;
  bool incompatibleIncoming(PHINode *phi,BasicBlock *incoming,Instruction *use,RangeContext &context) {
    if(context.cyclic.count(phi->getParent()))return false;
    for(auto *node=context.dominators.getNode(incoming);node;node=node->getIDom()) {
      auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
      if(!branch || !branch->isConditional() || branch->getSuccessor(0)==branch->getSuccessor(1))continue;
      auto *condition=branch->getCondition();
      if(auto *definition=dyn_cast<Instruction>(condition))
        if(context.cyclic.count(definition->getParent()) || !context.dominators.dominates(definition,phi))continue;
      for(unsigned edge=0;edge<2;++edge) {
        if(!context.dominators.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(edge)),incoming))continue;
        for(auto *later=context.dominators.getNode(use->getParent());later;later=later->getIDom()) {
          auto *test=dyn_cast<BranchInst>(later->getBlock()->getTerminator());
          if(test && test->isConditional() && test->getCondition()==condition &&
             test->getSuccessor(0)!=test->getSuccessor(1) &&
             context.dominators.dominates(BasicBlockEdge(test->getParent(),test->getSuccessor(1-edge)),use->getParent()))
            return true;
        }
      }
    }
    return false;
  }
  ConstantRange sourceRange(Value *value,Instruction *use,unsigned depth=0) {
    auto result=computeConstantRange(value,false);
    if(!use || depth>=24 || ++rangeVisits>512 || !rangePath.insert(value).second)return result;
    auto leave=make_scope_exit([&]{rangePath.erase(value);});
    auto &context=ranges[use->getFunction()];
    if(!context)context=std::make_unique<RangeContext>(*use->getFunction());
    result=result.intersectWith(context->values.getConstantRange(value,use,false));
    // LVI can abandon a large predecessor graph. A constant comparison on
    // a dominating CFG edge still supplies its exact modular integer range.
    for(auto *node=context->dominators.getNode(use->getParent());node;node=node->getIDom()) {
      auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
      auto *compare=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
      if(!compare || branch->getSuccessor(0)==branch->getSuccessor(1))continue;
      auto predicate=compare->getPredicate();Value *left=compare->getOperand(0),*right=compare->getOperand(1);
      if(right==value){std::swap(left,right);predicate=ICmpInst::getSwappedPredicate(predicate);}
      auto *constant=dyn_cast<ConstantInt>(right);
      if(left!=value || !constant)continue;
      for(unsigned edge=0;edge<2;++edge)
        if(context->dominators.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(edge)),use->getParent())) {
          auto fact=ConstantRange::makeExactICmpRegion(edge ? ICmpInst::getInversePredicate(predicate) : predicate,constant->getValue());
          result=result.intersectWith(fact);
        }
    }
    if(auto *argument=dyn_cast<Argument>(value);argument &&
       (a.closedInputs(argument->getParent()) || llvm::any_of(rangeCallers,[&](auto &frame) {
         return frame.first==argument->getParent();
       }))) {
      auto incoming=ConstantRange::getEmpty(value->getType()->getIntegerBitWidth());bool complete=true;
      SmallVector<CallBase *,8> callers;
      for(auto it=rangeCallers.rbegin();it!=rangeCallers.rend();++it)
        if(it->first==argument->getParent()){callers.push_back(it->second);break;}
      if(callers.empty())callers.append(a.effectCallers[argument->getParent()].begin(),
                                       a.effectCallers[argument->getParent()].end());
      for(auto *call:callers) {
        auto *actual=a.actualArgument(call,argument);
        if(!actual || actual->getType()!=value->getType()){complete=false;break;}
        incoming=incoming.unionWith(sourceRange(actual,call,depth+1));
      }
      if(complete)result=result.intersectWith(incoming);
    } else if(auto *cast=dyn_cast<CastInst>(value);cast && cast->getOperand(0)->getType()->isIntegerTy()) {
      auto opcode=cast->getOpcode();
      if(opcode==Instruction::SExt || opcode==Instruction::ZExt || opcode==Instruction::Trunc)
        result=result.intersectWith(sourceRange(cast->getOperand(0),use,depth+1).castOp(opcode,value->getType()->getIntegerBitWidth()));
    } else if(auto *phi=dyn_cast<PHINode>(value);phi && phi->getNumIncomingValues()==2) {
      // A unit increment returned to this header only while it differs
      // from, or stays below, a constant endpoint is bounded when every
      // initial value is below that endpoint. This is an integer invariant, not a wrapped
      // index clamp, and supplies no generated pointer or loop authority.
      for(unsigned index=0;index<2;++index) {
        auto *step=dyn_cast<BinaryOperator>(phi->getIncomingValue(index));
        if(!step || step->getOpcode()!=Instruction::Add)continue;
        auto *amount=dyn_cast<ConstantInt>(step->getOperand(step->getOperand(0)==phi ? 1 : 0));
        if(!amount || !amount->isOne() ||
           (step->getOperand(0)!=phi && step->getOperand(1)!=phi))continue;
        auto *back=phi->getIncomingBlock(index);
        auto *branch=dyn_cast<BranchInst>(back->getTerminator());
        auto *compare=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
        if(!compare || !context->dominators.dominates(phi->getParent(),step->getParent()) ||
           context->dominators.dominates(phi->getParent(),phi->getIncomingBlock(1-index)))continue;
        auto predicate=compare->getPredicate();Value *left=compare->getOperand(0),*right=compare->getOperand(1);
        auto counter=[&](Value *operand) {
          if(operand==step)return true;
          auto *bits=dyn_cast<BinaryOperator>(operand);
          if(!bits || bits->getOpcode()!=Instruction::And)return false;
          auto *mask=dyn_cast<ConstantInt>(bits->getOperand(bits->getOperand(0)==step ? 1 : 0));
          auto *endpoint=dyn_cast<ConstantInt>(operand==compare->getOperand(0) ?
            compare->getOperand(1) : compare->getOperand(0));
          // Within the proposed induction interval, these low bits are
          // exactly the counter. Unknown or wrapping initial values still
          // fail the interval proof below; a mask alone supplies no bound.
          return mask && endpoint && mask->getValue().isMask() &&
            endpoint->getValue().ule(mask->getValue()) &&
            (bits->getOperand(0)==step || bits->getOperand(1)==step);
        };
        if(counter(right)){std::swap(left,right);predicate=ICmpInst::getSwappedPredicate(predicate);}
        auto *end=dyn_cast<ConstantInt>(right);
        if(!counter(left) || !end || end->isZero() ||
           (predicate!=ICmpInst::ICMP_EQ && predicate!=ICmpInst::ICMP_NE &&
            predicate!=ICmpInst::ICMP_ULT && predicate!=ICmpInst::ICMP_UGE))continue;
        unsigned continuing=(predicate==ICmpInst::ICMP_EQ || predicate==ICmpInst::ICMP_UGE) ? 1 : 0;
        if(branch->getSuccessor(continuing)!=phi->getParent() ||
           branch->getSuccessor(1-continuing)==phi->getParent())continue;
        auto bound=ConstantRange(APInt(end->getBitWidth(),0),end->getValue());
        auto initial=sourceRange(phi->getIncomingValue(1-index),phi->getIncomingBlock(1-index)->getTerminator(),depth+1);
        if(!initial.isEmptySet() && bound.contains(initial))result=result.intersectWith(bound);
      }
    }
    if(auto *phi=dyn_cast<PHINode>(value)) {
      auto incoming=ConstantRange::getEmpty(value->getType()->getIntegerBitWidth());
      for(unsigned index=0;index<phi->getNumIncomingValues();++index) {
        if(incompatibleIncoming(phi,phi->getIncomingBlock(index),use,*context))continue;
        incoming=incoming.unionWith(sourceRange(phi->getIncomingValue(index),
          phi->getIncomingBlock(index)->getTerminator(),depth+1));
      }
      result=result.intersectWith(incoming);
    }
    if(auto *bits=dyn_cast<BinaryOperator>(value)) {
      auto opcode=bits->getOpcode();
      if(opcode==Instruction::Add || opcode==Instruction::Sub || opcode==Instruction::Mul ||
         opcode==Instruction::And || opcode==Instruction::Or || opcode==Instruction::Xor)
        result=result.intersectWith(sourceRange(bits->getOperand(0),use,depth+1).binaryOp(
          opcode,sourceRange(bits->getOperand(1),use,depth+1)));
      if(opcode==Instruction::LShr || opcode==Instruction::AShr || opcode==Instruction::Shl) {
        auto shift=sourceRange(bits->getOperand(1),use,depth+1);
        if(!shift.isEmptySet() && shift.getUnsignedMax().ult(APInt(shift.getBitWidth(),value->getType()->getIntegerBitWidth())))
          result=result.intersectWith(sourceRange(bits->getOperand(0),use,depth+1).binaryOp(opcode,shift));
      }
    }
    if(auto *call=dyn_cast<IntrinsicInst>(value);
       call && ConstantRange::isIntrinsicSupported(call->getIntrinsicID())) {
      SmallVector<ConstantRange,4> operands;
      for(auto &argument:call->args()) {
        if(!argument->getType()->isIntegerTy())return result;
        operands.push_back(sourceRange(argument,use,depth+1));
      }
      result=result.intersectWith(ConstantRange::intrinsic(call->getIntrinsicID(),operands));
    }
    if(auto *extract=dyn_cast<ExtractValueInst>(value);
       extract && extract->getNumIndices()==1) {
      auto *call=dyn_cast<IntrinsicInst>(extract->getAggregateOperand());
      if(call && call->getIntrinsicID()==Intrinsic::umul_with_overflow) {
        auto left=sourceRange(call->getArgOperand(0),use,depth+1);
        auto right=sourceRange(call->getArgOperand(1),use,depth+1);
        if(*extract->idx_begin()==0)result=result.intersectWith(left.multiply(right));
        else if(*extract->idx_begin()==1 && left.unsignedMulMayOverflow(right)==ConstantRange::OverflowResult::NeverOverflows)
          result=result.intersectWith(ConstantRange(APInt(1,0)));
      }
    }
    if(auto *select=dyn_cast<SelectInst>(value)) {
      auto condition=sourceRange(select->getCondition(),use,depth+1);
      auto selected=ConstantRange::getEmpty(value->getType()->getIntegerBitWidth());
      if(condition.contains(APInt(1,1)))selected=selected.unionWith(sourceRange(select->getTrueValue(),use,depth+1));
      if(condition.contains(APInt(1,0)))selected=selected.unionWith(sourceRange(select->getFalseValue(),use,depth+1));
      result=result.intersectWith(selected);
    }
    return result;
  }
  ConstantRange integerRange(Value *value,bool signedRange,Instruction *use) {
    rangeVisits=0;
    auto result=computeConstantRange(value,signedRange);
    if(!use)return result;
    if(auto *instruction=dyn_cast<Instruction>(value))
      if(instruction->getFunction()!=use->getFunction())return result;
    if(auto *argument=dyn_cast<Argument>(value))
      if(argument->getParent()!=use->getFunction())return result;
    auto &context=ranges[use->getFunction()];
    if(!context)context=std::make_unique<RangeContext>(*use->getFunction());
    return result.intersectWith(sourceRange(value,use),
      signedRange ? ConstantRange::Signed : ConstantRange::Unsigned);
  }
  template<class SourceCode> static bool codeValueFlow(Value *value,SourceCode sourceCode) {
    // A stored source function remains code transport after SSA selection or
    // integer encoding. This is a may-contain effect, not a closed target set:
    // retain every input, including a function beside an unknown input, and
    // never use a controlling condition to discard a source producer here.
    SmallVector<Value *,16> pending{value};SmallPtrSet<Value *,32> seen;
    while(!pending.empty()) {
      auto *input=pending.pop_back_val()->stripPointerCastsAndAliases();
      if(!seen.insert(input).second)continue;
      // Exhausting an analysis work limit must protect storage, not declare
      // the remaining source graph free of code values.
      if(seen.size()>512)return true;
      if(isa<Function>(input) || sourceCode(input))return true;
      if(auto *phi=dyn_cast<PHINode>(input)) {
        for(auto &incoming:phi->incoming_values())pending.push_back(incoming);
      } else if(auto *select=dyn_cast<SelectInst>(input)) {
        pending.push_back(select->getTrueValue());pending.push_back(select->getFalseValue());
      } else if(auto *freeze=dyn_cast<FreezeInst>(input)) {
        if(freeze->getType()->isPointerTy() &&
           !isGuaranteedNotToBeUndefOrPoison(freeze->getOperand(0)))return true;
        pending.push_back(freeze->getOperand(0));
      } else if(auto *op=dyn_cast<Operator>(input)) {
        if(Instruction::isCast(op->getOpcode()))pending.push_back(op->getOperand(0));
        else if(Instruction::isBinaryOp(op->getOpcode()))
          for(auto &operand:op->operands())pending.push_back(operand);
      }
    }
    return false;
  }
  static bool codeValue(Value *value) {
    return codeValueFlow(value,[](Value *){return false;});
  }
  bool sourceCodeValue(Value *value) {
    // Native callable formals, loads and returns protect erased storage even
    // when no literal function is visible. This grants neither targets nor
    // an address-field identity; every source input remains in the flow.
    return codeValueFlow(value,[&](Value *input) {
      if(!input->getType()->isPointerTy())return false;
      auto *type=a.btf.type(a.objectType(input));
      return type && btf_is_func_proto(type);
    });
  }
  explicit IndirectAnalysis(Analysis &analysis,const ebpfos::BTF *operations=nullptr):a(analysis),operationImage(operations) {
    // Descriptor IDs belong to the execution image; native source fields
    // still belong to a.btf. Never interpret one image's IDs in the other.
    if(!operationImage)if(auto *path=std::getenv("EBPFOS_TYPE_BTF")) {
      operationTypes=std::make_unique<ebpfos::BTF>(path);
      if(operationTypes->data)operationImage=operationTypes.get();
    }
    // Source slots can erase a callback to void* or integer bits. Neither
    // spelling proves a data-only effect when actual code values reside
    // there. This records storage effects, not a guessed prototype.
    Analysis::LoadEffect loads=[&](LoadInst *load,Flow &,const Analysis::CallContext *) {
      markErasedCode(load->getPointerOperand(),load);return false;
    };
    for(auto &g:a.m.globals()) {
      if(g.hasInitializer())erasedInitializer(&g,g.getInitializer(),g.getValueType(),0);
      else if(auto *value=ebpfos::cpuSelectionInitializer(g);value && a.cpuTemplateType(&g))
        erasedInitializer(&g,value,g.getValueType(),0);
    }
    for(auto &f:a.m)for(auto &i:instructions(f)) {
      if(auto *call=dyn_cast<CallBase>(&i))
        if(!call->isInlineAsm() && !function(call->getCalledOperand())) {
          a.effectFlow(call->getCalledOperand(),nullptr,&loads);
          // An integer load used as a callee is code storage even though
          // ordinary target flow still refuses its erased prototype. Look
          // through exact-width transport only; this grants no targets.
          SmallVector<Value *,16> leaves;
          a.mergeInputs(call->getCalledOperand(),nullptr,leaves);
          for(auto *leaf:leaves)if(auto *cast=dyn_cast<Operator>(leaf);
             cast && cast->getOpcode()==Instruction::IntToPtr &&
             cast->getOperand(0)->getType()->isIntegerTy(a.m.getDataLayout().getPointerSizeInBits(
               cast->getType()->getPointerAddressSpace())))
            a.effectFlow(cast->getOperand(0),nullptr,&loads);
        }
      if(auto *call=dyn_cast<CallBase>(&i))if(auto memory=loweredMemory(call))
        for(auto &argument:call->args())if(sourceCodeValue(argument))
          markErasedCode(memory->first,call);
      if(auto *call=dyn_cast<CallBase>(&i);call && call->isInlineAsm() &&
         llvm::any_of(call->args(),[&](auto &argument){return sourceCodeValue(argument);}))
        if(auto summary=resolvedAssembly(call))for(auto &span:summary->accesses)
          if(span.resolved && span.writes)
            // A code operand can reach any part of this wrapped record,
            // including an instruction displacement. Protect the complete
            // native domain rather than projecting the nominal operand.
            if(unsigned type=wrappedRecordType(span.address))erasedCodeRecords.insert(type);
      if(auto *call=dyn_cast<CallBase>(&i))if(auto memory=loweredCpuMemory(call))
        if(memory->second && sourceCodeValue(memory->second))markErasedCode(memory->first,call);
      Value *value=nullptr,*address=nullptr;
      if(auto *store=dyn_cast<StoreInst>(&i)){value=store->getValueOperand();address=store->getPointerOperand();}
      if(auto *store=dyn_cast<AtomicRMWInst>(&i)){value=store->getValOperand();address=store->getPointerOperand();}
      if(auto *store=dyn_cast<AtomicCmpXchgInst>(&i)){value=store->getNewValOperand();address=store->getPointerOperand();}
      if(value && sourceCodeValue(value))markErasedCode(address,&i);
    }
  }
  void erasedInitializer(GlobalVariable *object,Constant *value,Type *type,uint64_t offset) {
    if(codeValue(value)) {
      unsigned root=a.objectType(object);
      if(offset<=INT64_MAX && a.atOffset(root,offset)) {
        if(markErasedCode(a.leafField(root,offset)))return;
        // A native function-pointer slot is already protected. Do not
        // turn its enclosing object's ordinary data into code storage.
        if(!dataSpan(root,offset,1))return;
      }
      erasedCodeObjects.insert(object);
      return;
    }
    if(value->isNullValue())return;
    if(auto *record=dyn_cast<StructType>(type)) {
      auto *layout=a.m.getDataLayout().getStructLayout(record);
      for(unsigned i=0;i<record->getNumElements();++i)if(auto *element=value->getAggregateElement(i))
        erasedInitializer(object,element,record->getElementType(i),offset+layout->getElementOffset(i));
    } else if(auto *array=dyn_cast<ArrayType>(type)) {
      auto bytes=a.m.getDataLayout().getTypeAllocSize(array->getElementType());
      if(bytes.isScalable())return;
      for(unsigned i=0;i<array->getNumElements();++i)if(auto *element=value->getAggregateElement(i))
        erasedInitializer(object,element,array->getElementType(),offset+i*bytes.getFixedValue());
    }
  }
  unsigned wrappedRecordType(Value *address) {
    int64_t offset=0;auto &layout=a.m.getDataLayout();
    auto *base=GetPointerBaseWithConstantOffset(address,offset,layout);
    auto *gep=dyn_cast<GEPOperator>(base);
    if(!gep || gep->getPointerAddressSpace() || layout.isNonIntegralPointerType(gep->getType()) ||
       !isa<StructType>(gep->getSourceElementType()) || isa<ConstantInt>(gep->idx_begin()->get()) ||
       layout.getIndexTypeSizeInBits(gep->getType())!=64)return 0;
    auto extent=layout.getTypeAllocSize(gep->getSourceElementType());
    if(extent.isScalable() || !extent.getFixedValue() || extent.getFixedValue()>INT64_MAX)return 0;
    unsigned type=a.objectType(gep->getPointerOperand());auto *native=a.btf.type(type);
    if(!native || !btf_is_struct(native) || native->size!=extent.getFixedValue())return 0;
    if(!a.sourceTypes)a.sourceTypes=std::make_unique<ImageTypes>(a.btfPath.c_str(),layout);
    return matchesStorage(*a.sourceTypes,gep->getSourceElementType(),type) ? type : 0;
  }
  void markErasedCode(Value *address,Instruction *use=nullptr) {
    if(markErasedCode(a.addressField(address,0,use)))return;
    // Unknown modular field positions can carry code into any member of
    // their native record. Protect the whole domain, not a guessed slot.
    if(unsigned type=wrappedRecordType(address)) {erasedCodeRecords.insert(type);return;}
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    if(auto *indexed=dyn_cast<GEPOperator>(base);indexed &&
       isa<StructType>(indexed->getSourceElementType()) &&
       !isa<ConstantInt>(indexed->idx_begin()->get())) {
      // A source declaration can prove data effects without choosing a
      // nominal type. Code transport through that same indexed seed must
      // protect every retained record/container, including other members.
      for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
        auto found=views->find(indexed->getPointerOperand());if(found==views->end())continue;
        for(auto &view:found->second)if(spanViewApplies(view,use))
          erasedCodeRecords.insert(a.btf.strip(view.record));
      }
    }
    if(use) {
      Type *value=nullptr;
      if(auto *load=dyn_cast<LoadInst>(use))value=load->getType();
      if(auto *store=dyn_cast<StoreInst>(use))value=store->getValueOperand()->getType();
      if(auto *store=dyn_cast<AtomicRMWInst>(use))value=store->getValOperand()->getType();
      if(auto *store=dyn_cast<AtomicCmpXchgInst>(use))value=store->getNewValOperand()->getType();
      if(value && value->isSized()) {
        auto bytes=a.m.getDataLayout().getTypeStoreSize(value);
        std::set<Field> slots;
        GlobalVariable *areaSource=nullptr;
        auto area=bytes.isScalable() ? std::optional<bool>{} :
          cpuAreaSpan(address,bytes.getFixedValue(),0,use,[&](unsigned type,int64_t at,uint64_t width) {
            return at>=0 && transportSlots(type,at,width,slots);
          },&areaSource);
        if(area) {
          if(!*area || slots.empty())erasedCodeObjects.insert(areaSource ? static_cast<Value *>(areaSource) : base);
          else for(auto slot:slots)
            if(!codePrototype(btf_members(a.btf.type(slot.first))[slot.second].type))erasedCodeFields.insert(slot);
          return;
        }
        auto instance=bytes.isScalable() ? std::optional<bool>{} :
          recordInstanceSpan(base,bytes.getFixedValue(),offset,use,[&](unsigned type,int64_t at,uint64_t width) {
            return at>=0 && transportSlots(type,at,width,slots);
          });
        if(instance) {
          if(!*instance || slots.empty())erasedCodeObjects.insert(base);
          else for(auto slot:slots)
            if(!codePrototype(btf_members(a.btf.type(slot.first))[slot.second].type))erasedCodeFields.insert(slot);
          return;
        }
      }
    }
    // An exact transport slot can protect every native alternative without
    // choosing a call field. Otherwise protect the whole source address.
    auto views=a.effectSourceViews.find(base);
    auto *local=dyn_cast<AllocaInst>(base);
    auto stack=local ? a.localEffectStorage.find(local) : a.localEffectStorage.end();
    if((views!=a.effectSourceViews.end() && !views->second.empty()) ||
       (stack!=a.localEffectStorage.end() && !stack->second.empty())) {
      if(!markAlternativeCodeSlots(base,offset,use))erasedCodeObjects.insert(base);
      return;
    }
    if(auto cpu=a.currentCpuSource(base)) {
      if(__builtin_add_overflow(offset,cpu->offset,&offset))return;
      auto root=a.objectType(cpu->object);
      if(root && offset>=0 && !dataSpan(root,offset,1))return;
      erasedCodeObjects.insert(cpu->object);return;
    }
    if(auto *input=a.currentCpuInput(base)) {
      // A source code value carried through integer/void storage protects
      // both this selection and its original dynamic input. No nominal
      // scalar member may hide that transport on a later CPU selection.
      erasedCodeObjects.insert(input);erasedCodeObjects.insert(base);return;
    }
    unsigned root=a.objectType(base);
    if(root && offset>=0 && !dataSpan(root,offset,1))return;
    if(isa<GlobalVariable>(base) || isa<AllocaInst>(base))erasedCodeObjects.insert(base);
  }
  bool transportSlots(unsigned type,uint64_t offset,uint64_t bytes,
                      std::set<Field> &slots,unsigned depth=0) {
    if(depth>24)return false;
    type=a.btf.strip(type);auto *record=a.btf.type(type);
    auto size=record ? btf__resolve_size(a.btf.data,type) : -1;
    if(size<=0 || offset>=uint64_t(size) || !bytes || bytes>uint64_t(size)-offset)return false;
    if(btf_is_array(record)) {
      auto *array=btf_array(record);auto element=btf__resolve_size(a.btf.data,array->type);
      return element>0 && offset/element==(offset+bytes-1)/element &&
        transportSlots(array->type,offset%element,bytes,slots,depth+1);
    }
    if(!btf_is_struct(record) && !btf_is_union(record))return false;
    bool found=false;
    for(unsigned index=0;index<btf_vlen(record);++index) {
      auto member=btf_members(record)[index];auto bit=btf_member_bit_offset(record,index);
      auto width=btf__resolve_size(a.btf.data,member.type);
      if(btf_member_bitfield_size(record,index) || bit%8 || width<0)return false;
      uint64_t start=bit/8;
      if(start>uint64_t(size) || uint64_t(width)>uint64_t(size)-start)return false;
      if(!width || offset>=start+uint64_t(width) || offset+bytes<=start)continue;
      auto *leaf=a.btf.type(a.btf.strip(member.type));if(!leaf)return false;
      if(btf_is_struct(leaf) || btf_is_union(leaf) || btf_is_array(leaf)) {
        if(offset<start || !transportSlots(member.type,offset-start,bytes,slots,depth+1))return false;
      } else {
        if(offset!=start || bytes!=uint64_t(width) ||
           (!btf_is_ptr(leaf) && !btf_is_int(leaf) && !btf_is_enum(leaf) && !btf_is_enum64(leaf)))return false;
        slots.insert({type,index});
      }
      found=true;
    }
    return found;
  }
  bool markAlternativeCodeSlots(Value *base,int64_t offset,Instruction *use) {
    Type *value=nullptr;
    if(auto *load=dyn_cast_or_null<LoadInst>(use))value=load->getType();
    if(auto *store=dyn_cast_or_null<StoreInst>(use))value=store->getValueOperand()->getType();
    if(auto *store=dyn_cast_or_null<AtomicRMWInst>(use))value=store->getValOperand()->getType();
    if(auto *store=dyn_cast_or_null<AtomicCmpXchgInst>(use))value=store->getNewValOperand()->getType();
    if(!value || !value->isSized() || a.conflictingLocal(base))return false;
    auto bytes=a.m.getDataLayout().getTypeStoreSize(value);
    if(bytes.isScalable() || bytes.getFixedValue()!=8)return false;
    // A private formal's declaration cannot replace its actual inputs.
    if(auto *argument=dyn_cast<Argument>(base);argument && a.closedInputs(argument->getParent()))return false;
    std::set<Field> slots;bool present=false;
    auto visit=[&](auto &views) {
      for(auto &view:views)if(a.viewApplies(view,use)) {
        present=true;int64_t delta;
        if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
           !transportSlots(view.record,delta,bytes.getFixedValue(),slots))return false;
      }
      return true;
    };
    if(auto *local=dyn_cast<AllocaInst>(base)) {
      auto found=a.localEffectStorage.find(local);
      if(found!=a.localEffectStorage.end() && !found->second.empty()) {
        auto *count=dyn_cast<ConstantInt>(local->getArraySize());
        auto extent=a.m.getDataLayout().getTypeAllocSize(local->getAllocatedType());
        if(!local->isStaticAlloca() || local->getAddressSpace() || !count || !count->isOne() ||
           extent.isScalable() || offset<0)return false;
        for(auto record:found->second) {
          auto native=btf__resolve_size(a.btf.data,record);
          if(native<=0 || uint64_t(native)!=extent.getFixedValue() ||
             !transportSlots(record,offset,bytes.getFixedValue(),slots))return false;
        }
        present=true;
      }
    }
    if(!visit(a.effectSourceViews[base]) || !present || !visit(a.sourceViews[base]))return false;
    // Publish only after every overlapping native view identifies a complete
    // slot. Erased fields retain code bits; callback fields already carry
    // their native prototype. Neither supplies a call-field identity.
    for(auto field:slots)
      if(!codePrototype(btf_members(a.btf.type(field.first))[field.second].type))
        erasedCodeFields.insert(field);
    return !slots.empty();
  }
  bool markErasedCode(Analysis::Field field) {
    auto *record=a.btf.type(field.first);
    if(!record || (!btf_is_struct(record) && !btf_is_union(record)))return false;
    bool found=false;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      auto &member=btf_members(record)[i];
      if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8 ||
         int64_t(btf_member_bit_offset(record,i)/8)!=field.second)continue;
      auto *type=a.btf.type(a.btf.strip(member.type));
      if(type && (btf_is_ptr(type) || btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type))) {
        found=true;
        if(!codePrototype(member.type))erasedCodeFields.insert({field.first,i});
      }
    }
    return found;
  }
  static int registerEffect(CallBase *call) {
    auto *callee=function(call->getCalledOperand());
    if(!callee)return -1;
    switch(callee->getIntrinsicID()) {
      case Intrinsic::read_register:return 0;
      case Intrinsic::write_register:return 1;
      case Intrinsic::read_volatile_register:return 2;
      default:return -1;
    }
  }
  std::optional<uint64_t> memoryLengthBound(MemIntrinsic *copy) {
    // Cover every possible byte touched, including variable prefix lengths.
    // This is only an exclusion of code-storage effects: a possible partial
    // callback copy/clear still needs its ordinary producer proof.
    auto range=integerRange(copy->getLength(),false,copy);
    if(range.isEmptySet())return {};
    auto maximum=range.getUnsignedMax();
    if(maximum.getActiveBits()>64)return {};
    return maximum.getZExtValue();
  }
  struct AssemblySpan {
    Value *address=nullptr; uint64_t bytes=0; int64_t offset=0;
    bool reads=false,writes=false,resolved=false;
  };
  struct ResolvedAssembly {
    bool unknownReads=false,unknownWrites=false;
    std::vector<AssemblySpan> accesses;
  };
  Function *assemblyBodyCall(CallBase *call) {
    auto cached=assemblyBodyCalls.find(call);
    if(cached!=assemblyBodyCalls.end())return cached->second;
    auto refuse=[&]() -> Function * {assemblyBodyCalls.emplace(call,nullptr);return nullptr;};
    if(!isa<CallInst>(call) || !call->isInlineAsm() || call->hasOperandBundles() ||
       !call->getFunction()->hasFnAttribute(Attribute::NoRedZone) ||
       call->getFunction()->hasFnAttribute(Attribute::Naked) ||
       call->getFunction()->hasFnAttribute("ebpfos.asm.register-abi"))return refuse();
    asm_lifter::InlineBindings inputs;
    if(!inputs.bind(*call,*cast<InlineAsm>(call->getCalledOperand())))return refuse();
    // CALL's implicit return-address store belongs to the normal caller
    // stack. An explicit stack input must be the immediately preceding read
    // of that stack, never an arbitrary integer/address loaded into RSP.
    for(auto &input:inputs.operands) {
      if(input.reg!="R4" || input.text!="%rsp" || !input.address.empty() || input.label)return refuse();
      if(!input.value)continue;
      auto *read=dyn_cast<CallInst>(input.value);
      if(!read || read->getIntrinsicID()!=Intrinsic::read_register ||
         !read->getType()->isIntegerTy(64) || read!=call->getPrevNonDebugInstruction() ||
         read->hasOperandBundles() || read->arg_size()!=1)return refuse();
      auto *metadata=dyn_cast<MetadataAsValue>(read->getArgOperand(0));
      auto *node=metadata ? dyn_cast<MDNode>(metadata->getMetadata()) : nullptr;
      auto *name=node && node->getNumOperands()==1 ? dyn_cast<MDString>(node->getOperand(0)) : nullptr;
      auto reg=name ? asm_lifter::machineRegister(name->getString().upper()) : std::nullopt;
      if(!reg || reg->index!=4 || reg->bits!=64 || reg->shift)return refuse();
    }
    auto source=ebpfos::assemblyMemoryEffectsSource(*call);if(!source)return refuse();
    auto found=assemblyCallSources.find(*source);
    if(found==assemblyCallSources.end())found=assemblyCallSources.emplace(
      *source,ebpfos::assemblyBodyCallSymbol(*source)).first;
    auto *callee=found->second ? a.m.getFunction(*found->second) : nullptr;
    auto *prototype=callee ? a.btf.type(a.prototype(callee)) : nullptr;
    if(!callee || callee->isDeclaration() || callee->isVarArg() || callee->arg_size() ||
       callee->getCallingConv()!=CallingConv::C || !prototype || !btf_is_func_proto(prototype) ||
       btf_vlen(prototype) || !abiType(a.btf,callee->getReturnType(),prototype->type))return refuse();
    assemblyBodyCalls.emplace(call,callee);return callee;
  }
  std::optional<ResolvedAssembly> unusedOperandAssembly(CallBase *call) {
    auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
    if(!assembly || !isa<CallInst>(call) || call->hasOperandBundles() ||
       assembly->canThrow() || assembly->isAlignStack() || assembly->getDialect()!=InlineAsm::AD_ATT ||
       Triple(a.m.getTargetTriple()).getArch()!=Triple::x86_64)return {};
    // Expand with no operand bindings: every reference to an operand must
    // refuse, rather than selecting one register/memory alternative. Decode
    // the complete stream through MC; constraint spelling is not a machine
    // effect. Backend loads/stores for indirect operands are accounted below.
    std::string source;
    if(!asm_lifter::expand(assembly->getAsmString(),{},source,true))return {};
    auto key=std::make_pair(source,0U);auto found=assemblySources.find(key);
    if(found==assemblySources.end())found=assemblySources.emplace(
      key,ebpfos::assemblyMemoryEffectsFromSource(source)).first;
    if(!found->second)return {};
    auto &machine=*found->second;
    if(machine.reads || machine.writes || machine.unknownReads || machine.unknownWrites ||
       machine.requiresNoRedZone || !machine.accesses.empty())return {};
    ResolvedAssembly result{false,false,{}};unsigned argument=0;
    for(auto &constraint:assembly->ParseConstraints()) {
      if(constraint.isMultipleAlternative || constraint.Type==InlineAsm::isLabel)return {};
      if(!constraint.hasArg())continue;
      if(argument>=call->arg_size())return {};
      unsigned index=argument++;auto *value=call->getArgOperand(index);
      if(!constraint.isIndirect)continue;
      // An unused output can still be assigned through a backend register
      // and spilled to its source slot. Retain the complete element width
      // for every legal choice, including mixed register/memory constraints.
      for(StringRef code:constraint.Codes)
        if(code!="m" && code!="o" && code!="V" && code!="r" && code!="q" && code!="R" && code!="l")return {};
      auto *element=call->getParamElementType(index);
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
         !element || !element->isSized())return {};
      auto bytes=a.m.getDataLayout().getTypeStoreSize(element);
      if(bytes.isScalable() || !bytes.getFixedValue())return {};
      bool writes=constraint.Type==InlineAsm::isOutput;
      result.accesses.push_back({value,bytes.getFixedValue(),0,!writes,writes,true});
    }
    if(argument!=call->arg_size())return {};
    return result;
  }
  std::optional<ResolvedAssembly> resolvedAssembly(CallBase *call) {
    if(!call->isInlineAsm())return {};
    if(!ebpfos::assemblyMemoryEffectsEligible(*call))return unusedOperandAssembly(call);
    auto found=assemblyEffects.find(call);
    if(found==assemblyEffects.end()) {
      std::optional<ebpfos::AssemblyMemoryEffects> summary;
      unsigned exitLabels=0;
      if(auto source=ebpfos::assemblyMemoryEffectsSource(*call,&exitLabels)) {
        auto key=std::make_pair(*source,exitLabels);auto encoded=assemblySources.find(key);
        if(encoded==assemblySources.end())encoded=assemblySources.emplace(
          key,ebpfos::assemblyMemoryEffectsFromSource(*source,exitLabels)).first;
        summary=encoded->second;
      }
      found=assemblyEffects.emplace(call,summary).first;
    }
    if(!found->second)return {};
    auto &summary=*found->second;
    asm_lifter::InlineBindings bindings;
    if(!bindings.bind(*call,*cast<InlineAsm>(call->getCalledOperand())))return {};
    if(summary.requiresNoRedZone &&
       (!call->getFunction()->hasFnAttribute(Attribute::NoRedZone) ||
        call->getFunction()->hasFnAttribute(Attribute::Naked) ||
        llvm::any_of(bindings.operands,[](auto &operand){return operand.reg=="R4";})))return {};
    ResolvedAssembly result{summary.unknownReads,summary.unknownWrites,{}};
    for(auto &access:summary.accesses) {
      AssemblySpan span{nullptr,access.bytes,access.offset,access.reads,access.writes,false};
      bool ambiguous=false;
      for(auto &operand:bindings.operands)
        if(operand.reg=="R"+std::to_string(access.bank) && operand.value) {
          if(access.perCpu && operand.address.empty())continue;
          if(span.address && span.address!=operand.value){ambiguous=true;break;}
          span.address=operand.value;
        }
      span.resolved=!ambiguous && span.address && span.address->getType()->isPointerTy() &&
        !span.address->getType()->getPointerAddressSpace();
      if(span.resolved && access.perCpu)span.resolved=a.perCpuAddress(span.address);
      if(span.resolved && access.bitIndexBank) {
        Value *index=nullptr;bool ambiguousIndex=false;
        for(auto &operand:bindings.operands)
          if(operand.reg=="R"+std::to_string(*access.bitIndexBank) && operand.value) {
            if(index && index!=operand.value){ambiguousIndex=true;break;}
            index=operand.value;
          }
        unsigned bits=access.bytes*8;
        span.resolved=!ambiguousIndex && index && index->getType()->isIntegerTy() &&
          bits && bits<=64 && index->getType()->getIntegerBitWidth()>=bits;
        if(span.resolved) {
          auto range=integerRange(index,true,call);
          if(range.getBitWidth()>bits)range=range.truncate(bits);
          span.resolved=!range.isEmptySet();
          if(span.resolved) {
            // Native register indices are signed. Arithmetic division
            // rounds down, including -1 selecting the preceding word.
            auto wordOffset=[&](int64_t bit) {
              int64_t word=bit/bits;if(bit<0 && bit%bits)--word;
              return word*int64_t(access.bytes);
            };
            int64_t low=wordOffset(range.getSignedMin().getSExtValue());
            int64_t high=wordOffset(range.getSignedMax().getSExtValue());
            uint64_t spread=uint64_t(high-low);
            span.resolved=!__builtin_add_overflow(span.offset,low,&span.offset) &&
              spread<=UINT64_MAX-span.bytes;
            if(span.resolved)span.bytes+=spread;
          }
        }
      }
      result.accesses.push_back(span);
    }
    return result;
  }
  std::optional<uint64_t> varargsExtent(CallBase *call) {
    auto *intrinsic=dyn_cast<IntrinsicInst>(call);
    if(!intrinsic || call->hasOperandBundles())return {};
    auto id=intrinsic->getIntrinsicID();
    if(id!=Intrinsic::vastart && id!=Intrinsic::vacopy && id!=Intrinsic::vaend)return {};
    // The source x86-64 SysV LP64 ABI has two 32-bit offsets and two
    // data pointers. LLVM's generic getVaListSizeInBits returns only one
    // pointer on this target; X86's custom VASTART/VACOPY lowering uses
    // this complete record instead. Other source ABIs remain unresolved.
    Triple target(a.m.getTargetTriple());
    auto convention=call->getFunction()->getCallingConv();
    const auto &layout=a.m.getDataLayout();
    if(target.getArch()!=Triple::x86_64 || !target.isOSLinux() ||
       (convention!=CallingConv::C && convention!=CallingConv::X86_64_SysV) ||
       layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
       call->arg_size()!=(id==Intrinsic::vacopy ? 2U : 1U))return {};
    for(auto &argument:call->args())
      if(!argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace()!=0)return {};
    // VAEND expands to no operation in this source ABI. Retain the
    // intrinsic and its ordering attributes; no address is dereferenced.
    if(id==Intrinsic::vaend)return 0;
    auto &context=a.m.getContext();
    auto *record=StructType::get(Type::getInt32Ty(context),Type::getInt32Ty(context),
      PointerType::getUnqual(context),PointerType::getUnqual(context));
    return layout.getStructLayout(record)->getSizeInBytes();
  }
  std::optional<std::pair<Value *,ebpfos::KoperationMemoryAccess>> loweredMemory(CallBase *call) {
    // The instruction lifter retains its complete fixed scalar footprint.
    // Proof-call bytes are not x86 instructions and cannot recover it. A
    // missing footprint does not imply a memory-free operation.
    std::optional<std::pair<Value *,ebpfos::KoperationMemoryAccess>> result;
    for(auto &argument:call->args())if(argument->getType()->isPtrOrPtrVectorTy()) {
      auto memory=ebpfos::koperationMemoryAccess(*call,argument);
      if(!memory || result)return {};
      result=std::make_pair(argument.get(),*memory);
    }
    return result;
  }
  std::optional<ebpfos::PerCpuStoreFootprint> loweredCpuMemory(CallBase *call) {
    auto *instruction=dyn_cast<CallInst>(call);
    if(!instruction || !operationImage)return {};
    auto found=cpuStoreFootprints.find(instruction);
    if(found==cpuStoreFootprints.end()) {
      auto memory=ebpfos::percpuStoreFootprint(*instruction,*operationImage);
      if(memory)recoverCpuSource(*instruction,*memory);
      found=cpuStoreFootprints.emplace(instruction,memory).first;
    }
    return found->second;
  }
  void recoverCpuSource(CallInst &call,ebpfos::PerCpuStoreFootprint &memory) {
    auto *node=ebpfos::existingKoperationMetadata(call,"ebpfos.koperation.percpu-source");
    if(!node || node->getNumOperands()!=2)return;
    auto *value=dyn_cast_or_null<ValueAsMetadata>(node->getOperand(0));
    auto *source=value ? dyn_cast<GlobalVariable>(value->getValue()):nullptr;
    auto *local=mdconst::dyn_extract<ConstantInt>(node->getOperand(1));
    auto view=ebpfos::cpuAreaView(*operationImage);
    int64_t actual=0;
    auto *root=GetPointerBaseWithConstantOffset(memory.first,actual,a.m.getDataLayout());
    if(!source || source->getParent()!=&a.m || !local || !local->getType()->isIntegerTy(64) ||
       !view || actual<0 || root!=a.m.getGlobalVariable("__percpu_area",true) ||
       !a.cpuTemplateType(source))return;
    auto numbers=[&](StringRef name,unsigned count)->std::vector<uint64_t> {
      std::vector<uint64_t> result;auto *record=source->getMetadata(name);
      if(!record || record->getNumOperands()!=count)return result;
      for(auto &operand:record->operands()) {
        auto *number=mdconst::dyn_extract<ConstantInt>(operand);
        if(!number || !number->getType()->isIntegerTy(32))return {};
        result.push_back(number->getZExtValue());
      }
      return result;
    };
    auto symbol=numbers("ebpfos.percpu.symbol",2),area=numbers("ebpfos.percpu.area",4);
    auto vars=operationImage->find(BTF_KIND_VAR,source->getName());
    if(symbol.size()!=2 || area.size()!=4 || vars.size()!=1 || symbol[0]!=vars[0] ||
       symbol[1]!=operationImage->type(vars[0])->type ||
       area[0]!=view->variable || area[1]!=view->type || area[3]!=view->size)return;
    auto base=ebpfos::cpuAreaOffset(*operationImage,*view,source->getName(),symbol[1]);
    int64_t bytes=btf__resolve_size(operationImage->data,symbol[1]);
    uint64_t offset=local->getZExtValue();
    if(!base || area[2]!=*base || bytes<=0 || offset>uint64_t(bytes) ||
       memory.bytes>uint64_t(bytes)-offset ||
       uint64_t(bytes)!=a.m.getDataLayout().getTypeAllocSize(source->getValueType()).getFixedValue() ||
       uint64_t(actual)<*base || uint64_t(actual)-*base!=offset)return;
    // Only this analysis's effect address changes. Loading/write authority
    // continues to use the actual area operand and complete native footprint.
    memory.first=ConstantExpr::getGetElementPtr(Type::getInt8Ty(call.getContext()),source,
      ConstantInt::get(Type::getInt64Ty(call.getContext()),offset));
  }
  ebpfos::AssemblyMemoryEffects callEffects(CallBase *call) {
    // This helper selects a per-CPU instance; it does not load or store its
    // fields. Keep the invocation and ordinary LLVM effects unchanged.
    if(ebpfos::cpuSelectionSource(*call))return {false,false,{}};
    // Imported bodies retain their proven callback-storage effects even
    // after the native boundary becomes a declaration. Keep LLVM ordering.
    if(ebpfos::nativeAddressableMemoryFree(*call))return {false,false,{}};
    if(auto accesses=ebpfos::nativeScalarMemory(*call)) {
      bool reads=false,writes=false;
      for(auto &access:*accesses) {
        bool data=nonCodeSpan(call->getArgOperand(access.argument),access.bytes,access.offset,call);
        reads |= access.reads && !data;
        writes |= access.writes && !data;
      }
      return {reads,writes,{}};
    }
    if(ebpfos::nativeAddressableMemoryReadOnly(*call))return {true,false,{}};
    // The matched stock helper reads a scalar CPU number, not callback storage.
    // Keep LLVM's readonly effects and the invocation's source position.
    if(ebpfos::stockScalarHelperRead(*call))return {false,false,{}};
    // These intrinsics operate on named registers, not addressable callback
    // storage. LLVM's conservative memory attributes also keep their order
    // relative to other state changes. Retain those attributes and the call;
    // this effect summary grants no register/stack/continuation authority.
    if(registerEffect(call)>=0)return {false,false,{}};
    // The decoded source register operation has no addressable footprint.
    // Its opaque proof token and LLVM ordering clobber stay unchanged.
    if(ebpfos::sourceMemoryFreeKoperation(*call))return {false,false,{}};
    // Source read-only snapshots retain opaque reads and their ordering
    // clobber, but cannot introduce a callback value. Their proof bytes do
    // not encode an x86 memory-effect summary.
    if(ebpfos::readOnlyKoperation(*call))return {true,false,{}};
    if(auto memory=loweredCpuMemory(call)) {
      bool data=nonCodeSpan(memory->first,memory->bytes,0,call);
      // A NULL source value denotes arithmetic on the old word. Store
      // operands are values, not additional dereferenced addresses. Keep
      // possible code reads/writes and all ordinary ordering attributes.
      return {!memory->second && !data,!data,{}};
    }
    if(auto memory=loweredMemory(call)) {
      bool data=nonCodeSpan(memory->first,memory->second.bytes,0,call);
      // Preserve possible reads (including the old word of an atomic) and
      // writes to callback storage. This establishes no pointer authority.
      return {!data,memory->second.writes && !data,{}};
    }
    if(auto bytes=varargsExtent(call)) {
      if(!*bytes)return {false,false,{}};
      bool copy=cast<IntrinsicInst>(call)->getIntrinsicID()==Intrinsic::vacopy;
      return {copy && !nonCodeSpan(call->getArgOperand(1),*bytes,0,call),
              !nonCodeSpan(call->getArgOperand(0),*bytes,0,call),{}};
    }
    if(auto *copy=dyn_cast<MemIntrinsic>(call)) {
      if(auto length=memoryLengthBound(copy)) {
        uint64_t bytes=*length;
        if(!bytes)return {false,false,{}};
        auto *transfer=dyn_cast<MemTransferInst>(copy);
        return {transfer && !nonCodeSpan(transfer->getRawSource(),bytes,0,copy),
                !nonCodeSpan(copy->getRawDest(),bytes,0,copy),{}};
      }
    }
    if(call->isInlineAsm()) {
      // A protected CALL carries its real compiled callee and operands.
      // Its body remains in the source ledger; do not invent another writer
      // for the CALL/exception descriptor. Missing bodies stay opaque.
      if(auto *callee=ebpfos::protectedCallTarget(*call);callee && !callee->isDeclaration())
        return {true,false,{}};
      auto summary=resolvedAssembly(call);
      // The full-image scan already records every effect of a known body.
      // Do not add a second, unknown writer for the CALL instruction itself.
      // Keep reads opaque: this grants no callback representation authority.
      if(assemblyBodyCall(call))return {true,false,{}};
      if(summary) {
        ebpfos::AssemblyMemoryEffects relevant{summary->unknownReads,summary->unknownWrites,{}};
        for(auto &span:summary->accesses)
          if(!span.resolved || !nonCodeSpan(span.address,span.bytes,span.offset,call)) {
            relevant.reads|=span.reads;relevant.writes|=span.writes;
          }
        return relevant;
      }
      if(auto found=assemblyEffects.find(call);found!=assemblyEffects.end() && found->second)
        return {found->second->reads,found->second->writes,{}};
    }
    if(!call->isInlineAsm() && !call->hasOperandBundles()) {
      // Inaccessible memory is disjoint from source callback storage even
      // when the same call also accesses argument memory. For example,
      // llvm.prefetch has read-only argument effects and conservative
      // inaccessible writes to preserve ordering. Keep its actual source
      // reads; those writes cannot introduce a stored function value.
      auto memory=call->getMemoryEffects();
      auto arguments=memory.getModRef(IRMemLocation::ArgMem);
      auto other=memory.getModRef(IRMemLocation::Other);
      bool argumentWrites=isModSet(arguments),hasPointer=false,writablePointer=false;
      for(unsigned index=0;index<call->arg_size();++index) {
        auto *type=call->getArgOperand(index)->getType();
        if(type->isPointerTy()) {
          hasPointer=true;writablePointer |= !call->onlyReadsMemory(index);
        } else if(type->isPtrOrPtrVectorTy() || type->isAggregateType()) {
          // A composite carrier has no scalar pointer-parameter contract.
          writablePointer=true;
        }
      }
      // Parameter readonly constrains accesses through that parameter only;
      // another writable argument or an Other write can still modify it.
      if(hasPointer && !writablePointer)argumentWrites=false;
      return {isRefSet(arguments|other),argumentWrites || isModSet(other),{}};
    }
    return {call->mayReadFromMemory(),call->mayWriteToMemory(),{}};
  }
  static bool opaqueCall(CallBase *call) {
    // LLVM's inaccessible memory is disjoint from addressable source storage
    // (for example llvm.assume's compiler state), including callback fields.
    if(!call->isInlineAsm() && call->getMemoryEffects().onlyAccessesInaccessibleMem())return false;
    auto *callee=function(call->getCalledOperand());
    if(call->isInlineAsm())return true;
    if(!callee || !callee->isDeclaration())return false;
    if(callee->getIntrinsicID()==Intrinsic::lifetime_start ||
       callee->getIntrinsicID()==Intrinsic::lifetime_end)return false;
    return true;
  }
  unsigned codePrototype(unsigned type) {
    auto *pointer=a.btf.type(a.btf.strip(type));
    auto *p=pointer && btf_is_ptr(pointer) ? a.btf.type(a.btf.strip(pointer->type)) : nullptr;
    return p && btf_is_func_proto(p) ? a.btf.strip(pointer->type) : 0;
  }
  bool containsCodeStorage(unsigned type,unsigned depth=0) {
    if(depth>24)return true;
    for(unsigned alias:a.recordEffectAliases(type))
      if(containsCodeStorageImpl(alias,depth))return true;
    return false;
  }
  bool containsCodeStorageImpl(unsigned type,unsigned depth) {
    if(depth>24)return true;
    type=a.btf.strip(type);auto *t=a.btf.type(type);if(!t || erasedCodeRecords.count(type))return true;
    if(btf_is_ptr(t))return bool(codePrototype(type));
    if(btf_is_array(t))return containsCodeStorage(btf_array(t)->type,depth+1);
    if(btf_is_struct(t) || btf_is_union(t)) {
      for(unsigned i=0;i<btf_vlen(t);++i)
        if(erasedCodeFields.count({type,i}) || containsCodeStorage(btf_members(t)[i].type,depth+1))return true;
      return false;
    }
    return !btf_is_int(t) && !btf_is_enum(t) && !btf_is_enum64(t) && !btf_is_float(t);
  }
  bool dataSpan(unsigned type,uint64_t offset,uint64_t bytes,unsigned depth=0) {
    if(depth>24)return false;
    for(unsigned alias:a.recordEffectAliases(type))
      if(!dataSpanImpl(alias,offset,bytes,depth))return false;
    return true;
  }
  bool dataSpanImpl(unsigned type,uint64_t offset,uint64_t bytes,unsigned depth) {
    if(depth>24)return false;
    type=a.btf.strip(type);auto *t=a.btf.type(type);
    auto size=t ? btf__resolve_size(a.btf.data,type) : -1;
    if(size<=0 || offset>uint64_t(size) || bytes>uint64_t(size)-offset || erasedCodeRecords.count(type))return false;
    if(!bytes)return true;
    if(btf_is_ptr(t))return !codePrototype(type);
    if(btf_is_array(t)) {
      auto *array=btf_array(t);auto element=btf__resolve_size(a.btf.data,array->type);
      if(element<=0 || !array->nelems)return false;
      uint64_t first=offset/element,last=(offset+bytes-1)/element;
      if(first==last)return dataSpan(array->type,offset%element,bytes,depth+1);
      return dataSpan(array->type,offset%element,element-offset%element,depth+1) &&
        dataSpan(array->type,0,(offset+bytes-1)%element+1,depth+1) &&
        (last==first+1 || dataSpan(array->type,0,element,depth+1));
    }
    if(btf_is_struct(t) || btf_is_union(t)) {
      // Check all overlapping members, including every view of a union.
      // Padding has no source code value; unknown member extents do.
      for(unsigned i=0;i<btf_vlen(t);++i) {
        auto &member=btf_members(t)[i];uint64_t bit=btf_member_bit_offset(t,i);
        uint64_t width=btf_member_bitfield_size(t,i),start=bit/8,end;
        auto memberSize=btf__resolve_size(a.btf.data,member.type);
        if(width) {
          auto *leaf=a.btf.type(a.btf.strip(member.type));
          if(!leaf || (!btf_is_int(leaf) && !btf_is_enum(leaf) && !btf_is_enum64(leaf)))return false;
          end=(bit+width+7)/8;
        } else {
          if(bit%8 || memberSize<0)return false;
          end=start+uint64_t(memberSize);
        }
        if(end>uint64_t(size))return false;
        if(end==start || offset>=end || offset+bytes<=start)continue;
        if(erasedCodeFields.count({type,i}))return false;
        if(!width && !dataSpan(member.type,std::max(offset,start)-start,
            std::min(offset+bytes,end)-std::max(offset,start),depth+1))return false;
      }
      return true;
    }
    return btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t) || btf_is_float(t);
  }
  bool localRecordDataSpan(AllocaInst *local,uint64_t offset,uint64_t bytes,Instruction *use) {
    auto found=a.localEffectStorage.find(local);
    if(found==a.localEffectStorage.end() || found->second.empty() ||
       a.conflictingLocal(local) || erasedCodeObjects.count(local))return false;
    auto extent=a.m.getDataLayout().getTypeAllocSize(local->getAllocatedType());
    if(extent.isScalable() || offset>extent.getFixedValue() || bytes>extent.getFixedValue()-offset)return false;
    // Every matching nominal record is a possible source storage view. Do
    // not choose one by its layout or use this proof to discover a callee.
    for(auto record:found->second)if(!dataSpan(record,offset,bytes))return false;
    for(auto &view:a.sourceViews[local])if(spanViewApplies(view,use)) {
      int64_t delta;
      if(offset>INT64_MAX || __builtin_sub_overflow(int64_t(offset),view.offset,&delta) ||
         delta<0 || !dataSpan(view.record,delta,bytes))return false;
    }
    return true;
  }
  bool codeSpanFields(unsigned type,uint64_t offset,uint64_t bytes,std::set<Field> &out,unsigned depth=0,
                      bool schema=false) {
    if(depth>24)return false;
    for(unsigned alias:a.recordEffectAliases(type))
      if((!schema && erasedCodeRecords.count(alias)) ||
         !codeSpanFieldsImpl(alias,offset,bytes,out,depth,schema))return false;
    return true;
  }
  bool codeSpanFieldsImpl(unsigned type,uint64_t offset,uint64_t bytes,std::set<Field> &out,unsigned depth,bool schema) {
    if(depth>24)return false;
    type=a.btf.strip(type);auto *record=a.btf.type(type);
    auto size=record ? btf__resolve_size(a.btf.data,type) : -1;
    if(size<=0 || offset>uint64_t(size) || bytes>uint64_t(size)-offset)return false;
    if(!bytes)return true;
    if(btf_is_array(record)) {
      auto *array=btf_array(record);auto element=btf__resolve_size(a.btf.data,array->type);
      if(element<=0 || !array->nelems)return false;
      uint64_t first=offset/element,last=(offset+bytes-1)/element;
      if(first==last)return codeSpanFields(array->type,offset%element,bytes,out,depth+1,schema);
      // Array elements share a nominal field, so visit the first/last
      // fragments and one whole middle element rather than each instance.
      return codeSpanFields(array->type,offset%element,element-offset%element,out,depth+1,schema) &&
        codeSpanFields(array->type,0,(offset+bytes-1)%element+1,out,depth+1,schema) &&
        (last==first+1 || codeSpanFields(array->type,0,element,out,depth+1,schema));
    }
    if(btf_is_struct(record) || btf_is_union(record)) {
      for(unsigned index=0;index<btf_vlen(record);++index) {
        auto member=btf_members(record)[index];uint64_t bit=btf_member_bit_offset(record,index);
        uint64_t width=btf_member_bitfield_size(record,index),start=bit/8,end;
        auto extent=btf__resolve_size(a.btf.data,member.type);
        if(width) {
          auto *leaf=a.btf.type(a.btf.strip(member.type));
          if(!leaf || (!btf_is_int(leaf) && !btf_is_enum(leaf) && !btf_is_enum64(leaf)))return false;
          end=(bit+width+7)/8;
        } else {
          if(bit%8 || extent<0)return false;
          end=start+uint64_t(extent);
        }
        if(end>uint64_t(size))return false;
        if(end==start || offset>=end || offset+bytes<=start)continue;
        // A stored code value may have an ordinary pointer/integer source
        // type. Keep the unknown value on that storage field without granting
        // it a callable prototype; native callback overlays are visited too.
        if(erasedCodeFields.count({type,index}))out.insert({type,index});
        else if(codePrototype(member.type))out.insert({type,index});
        else if(!width && !codeSpanFields(member.type,std::max(offset,start)-start,
            std::min(offset+bytes,end)-std::max(offset,start),out,depth+1,schema))return false;
      }
      return true;
    }
    return (btf_is_ptr(record) && !codePrototype(type)) || btf_is_int(record) ||
      btf_is_enum(record) || btf_is_enum64(record) || btf_is_float(record);
  }
  bool spanViewApplies(const Analysis::SourceView &view,Instruction *use) {
    if(a.viewApplies(view,use))return true;
    if(!use)return false;
    // An incoming PHI value carries declarations established on that
    // source edge. Keep the final write's declarations as additional views.
    return llvm::any_of(spanSourceUses,[&](auto *incoming) {
      return incoming->getFunction()==use->getFunction() && a.viewApplies(view,incoming);
    });
  }
  bool mayHaveErasedStorageOrigin(Value *address) {
    if(erasedCodeObjects.empty())return false;
    SmallVector<Value *,16> pending{address};std::set<Value *> seen;
    while(!pending.empty()) {
      auto *value=pending.pop_back_val()->stripPointerCastsAndAliases();
      if(!seen.insert(value).second)continue;
      if(seen.size()>512 || erasedCodeObjects.count(value))return true;
      if(auto *gep=dyn_cast<GEPOperator>(value))pending.push_back(gep->getPointerOperand());
      else if(auto *phi=dyn_cast<PHINode>(value))
        for(auto &input:phi->incoming_values())pending.push_back(input);
      else if(auto *select=dyn_cast<SelectInst>(value)) {
        pending.push_back(select->getTrueValue());pending.push_back(select->getFalseValue());
      } else if(auto *freeze=dyn_cast<FreezeInst>(value))pending.push_back(freeze->getOperand(0));
      else if(auto *bits=dyn_cast<Operator>(value);
              bits && (Instruction::isCast(bits->getOpcode()) ||
                       Instruction::isBinaryOp(bits->getOpcode()))) {
        // Pointer bits can still select the original marked allocation.
        // Keep the refusal through arithmetic and width changes, even when
        // a native declaration is retained on the decoded address. This is
        // conservative storage taint, never pointer/type recovery.
        for(auto &operand:bits->operands())pending.push_back(operand);
      }
    }
    // A derived address's native pointee cannot erase a code-transport mark
    // on its source storage, including address bits carried through integers.
    // This is an effect refusal, not a change to pointer/callee identity.
    return false;
  }
  bool acyclicSpanInputs(Value *base,std::set<Value *> &active,std::set<Value *> &done,unsigned depth=0) {
    base=base->stripPointerCastsAndAliases();
    if(!a.mergeValue(base) || done.count(base))return true;
    if(depth>24 || done.size()+active.size()>512 || !active.insert(base).second)return false;
    bool valid=true;
    if(auto *phi=dyn_cast<PHINode>(base)) {
      for(auto &input:phi->incoming_values())if(valid)
        valid=acyclicSpanInputs(input,active,done,depth+1);
    } else if(auto *select=dyn_cast<SelectInst>(base)) {
      valid=acyclicSpanInputs(select->getTrueValue(),active,done,depth+1) &&
        acyclicSpanInputs(select->getFalseValue(),active,done,depth+1);
    } else if(auto *freeze=dyn_cast<FreezeInst>(base))
      valid=acyclicSpanInputs(freeze->getOperand(0),active,done,depth+1);
    active.erase(base);if(valid)done.insert(base);return valid;
  }
  bool spanNonNullGuard(Value *value,Instruction *use) {
    auto *definition=dyn_cast<Instruction>(value);
    if(!definition || !use || definition->getFunction()!=use->getFunction() ||
       !value->getType()->isPointerTy())return false;
    auto &context=ranges[use->getFunction()];
    if(!context)context=std::make_unique<RangeContext>(*use->getFunction());
    for(auto *node=context->dominators.getNode(use->getParent());node;node=node->getIDom()) {
      auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
      auto *compare=branch && branch->isConditional() ? dyn_cast<ICmpInst>(branch->getCondition()) : nullptr;
      if(!compare || branch->getSuccessor(0)==branch->getSuccessor(1) ||
         (compare->getPredicate()!=ICmpInst::ICMP_EQ && compare->getPredicate()!=ICmpInst::ICMP_NE))continue;
      Value *left=compare->getOperand(0),*right=compare->getOperand(1);
      if(right==value)std::swap(left,right);
      if(left!=value || !isa<ConstantPointerNull>(right))continue;
      unsigned edge=compare->getPredicate()==ICmpInst::ICMP_NE ? 0 : 1;
      if(context->dominators.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(edge)),use->getParent()))
        return true;
    }
    // LLVM also proves non-null values through source selections and
    // dominating compound conditions. This excludes only the literal NULL
    // alternative; every surviving storage view and extent stays checked.
    return isKnownNonZero(value,a.m.getDataLayout(),0,&context->assumptions,use,
        &context->dominators);
  }
  template<class Visit,class Merged,class CyclicViews> bool visitSpanInputs(Value *base,const std::set<Value *> &leaves,
      const std::set<Value *> &merges,Visit visit,Merged merged,CyclicViews cyclicViews,Instruction *use=nullptr) {
    std::set<Value *> active,done;
    if(acyclicSpanInputs(base,active,done)) {
      // The exact selected pointer was checked on this path. A literal NULL
      // input cannot select the accessed object here. Keep every other input,
      // intermediate storage view. Cycles use the complete-view proof below.
      bool nonnull=spanNonNullGuard(base,use);
      unsigned visits=0;
      std::function<bool(Value *,unsigned)> walk=[&](Value *input,unsigned depth) {
        if(depth>24 || ++visits>512)return false;
        input=input->stripPointerCastsAndAliases();
        if(!a.mergeValue(input))return nonnull && isa<ConstantPointerNull>(input) ? true : visit(input);
        bool valid=true;
        if(auto *phi=dyn_cast<PHINode>(input)) {
          if(spanSourceUses.size()>=24)return false;
          for(unsigned index=0;index<phi->getNumIncomingValues();++index) {
            spanSourceUses.push_back(phi->getIncomingBlock(index)->getTerminator());
            valid=walk(phi->getIncomingValue(index),depth+1);spanSourceUses.pop_back();
            if(!valid)break;
          }
        } else if(auto *select=dyn_cast<SelectInst>(input)) {
          valid=walk(select->getTrueValue(),depth+1) && walk(select->getFalseValue(),depth+1);
        } else if(auto *freeze=dyn_cast<FreezeInst>(input))valid=walk(freeze->getOperand(0),depth+1);
        // An intermediate merge's declaration is another storage view on
        // this path. Flattening its inputs would lose callback overlays
        // declared between that merge and the next PHI edge.
        return valid && merged(input);
      };
      return walk(base,0);
    }
    // The checked SSA value cannot select NULL even when its merge graph
    // is cyclic. Keep the existing finite leaves and every merge view;
    // changed addresses still require their own byte/extent proof. This
    // uses no incoming-edge or previous-iteration condition.
    bool nonnull=spanNonNullGuard(base,use);
    bool filtered=nonnull && llvm::any_of(leaves,[](auto *leaf){return isa<ConstantPointerNull>(leaf);});
    for(auto *leaf:leaves) {
      if(nonnull && isa<ConstantPointerNull>(leaf))continue;
      if(!visit(leaf) || (filtered && !cyclicViews(leaf)))return false;
    }
    // A declaration on a backedge need not dominate this iteration's use.
    // Check all retained views as additional restrictions before excluding
    // NULL; do not use a previous iteration's edge to exclude other inputs.
    for(auto *merge:merges)
      if(!merged(merge) || (filtered && !cyclicViews(merge)))return false;
    return true;
  }
  bool spanInputs(Value *base,std::set<Value *> &leaves,std::set<Value *> &merges) {
    std::set<Value *> pending{base},seen;
    while(!pending.empty()) {
      auto *input=*pending.begin();pending.erase(pending.begin());
      if(!input->getType()->isPointerTy() || input->getType()->getPointerAddressSpace())return false;
      input=input->stripPointerCastsAndAliases();
      if(input->getType()->getPointerAddressSpace() || a.conflictingLocal(input) ||
         mayHaveErasedStorageOrigin(input))return false;
      if(!seen.insert(input).second)continue;
      if(seen.size()>512)return false;
      if(auto *phi=dyn_cast<PHINode>(input)) {
        merges.insert(input);for(auto &value:phi->incoming_values())pending.insert(value);
      } else if(auto *select=dyn_cast<SelectInst>(input)) {
        merges.insert(input);pending.insert(select->getTrueValue());pending.insert(select->getFalseValue());
      } else if(auto *freeze=dyn_cast<FreezeInst>(input)) {
        // An arbitrary frozen pointer cannot inherit its operand's storage
        // domain, even when that operand names only data objects.
        if(!a.freezePreservesInputs(freeze,nullptr))return false;
        merges.insert(input);pending.insert(freeze->getOperand(0));
      } else leaves.insert(input);
    }
    return !leaves.empty();
  }
  using SpanVisitor=std::function<bool(unsigned,int64_t,uint64_t)>;
  bool allCyclicSpanViews(Value *base,uint64_t bytes,int64_t offset,const SpanVisitor &visit) {
    for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
      auto found=views->find(base);if(found==views->end())continue;
      for(auto &view:found->second) {
        int64_t delta;
        if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
           !visit(view.record,delta,bytes))return false;
      }
    }
    return true;
  }
  std::optional<bool> allocatedFlexibleSpan(Value *base,int64_t offset,uint64_t bytes,
                                            Instruction *use,const SpanVisitor &visit) {
    auto *allocation=dyn_cast<CallBase>(base);
    if(!allocation || !use || offset<0 || !bytes || allocation->getFunction()!=use->getFunction())return {};
    auto attribute=allocation->getFnAttr(Attribute::AllocSize);
    if(!attribute.isValid())return {};
    std::set<unsigned> records;
    bool shifted=false,flexible=false;
    // Every actual declaration constrains the allocated storage. A cast's
    // physical LLVM name cannot select a native tail or hide another view.
    for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
      auto found=views->find(base);if(found==views->end())continue;
      for(auto &view:found->second)if(spanViewApplies(view,use)) {
        shifted |= view.offset!=0;records.insert(a.btf.strip(view.record));
      }
    }
    if(unsigned root=a.objectType(base))records.insert(a.btf.strip(root));
    for(unsigned record:records) {
      auto *type=a.btf.type(record);
      if(!type || !btf_is_struct(type) || !btf_vlen(type))continue;
      auto *tail=a.btf.type(a.btf.strip(btf_members(type)[btf_vlen(type)-1].type));
      flexible |= tail && btf_is_array(tail) && !btf_array(tail)->nelems;
    }
    // Other allocated objects retain the existing ordinary span rules.
    if(!flexible)return {};
    uint64_t end;
    if(__builtin_add_overflow(uint64_t(offset),bytes,&end) || end>INT64_MAX)return false;
    if(llvm::all_of(records,[&](unsigned record) {
      auto extent=btf__resolve_size(a.btf.data,record);
      return extent>=0 && end<=uint64_t(extent);
    }))return {};
    if(shifted)return false;
    auto &context=ranges[use->getFunction()];
    if(!context)context=std::make_unique<RangeContext>(*use->getFunction());
    if(!context->dominators.dominates(allocation,use))return false;
    auto arguments=attribute.getAllocSizeArgs();
    auto range=[&](unsigned index)->std::optional<ConstantRange> {
      if(index>=allocation->arg_size())return {};
      auto *value=allocation->getArgOperand(index);
      if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return {};
      return integerRange(value,false,use).zextOrTrunc(64);
    };
    auto capacity=range(arguments.first);if(!capacity || capacity->isEmptySet())return false;
    if(arguments.second) {
      auto count=range(*arguments.second);
      if(!count || count->isEmptySet() ||
         capacity->unsignedMulMayOverflow(*count)!=ConstantRange::OverflowResult::NeverOverflows)return false;
      capacity=capacity->multiply(*count);
    }
    if(capacity->getUnsignedMin().ult(APInt(64,end)))return false;
    for(unsigned record:records) {
      auto *type=a.btf.type(record);
      if(!type || !btf_is_struct(type) || !btf_vlen(type))return false;
      unsigned member=btf_vlen(type)-1;
      auto tail=btf_members(type)[member];
      auto *array=a.btf.type(a.btf.strip(tail.type));
      auto element=array && btf_is_array(array) ? btf__resolve_size(a.btf.data,btf_array(array)->type) : -1;
      // Only a terminal zero-length array at the complete prefix's end has
      // this storage shape. BTF describes its stride, never its capacity.
      if(!array || !btf_is_array(array) || btf_array(array)->nelems || element<=0 ||
         btf_member_bitfield_size(type,member) || uint64_t(btf_member_bit_offset(type,member))!=uint64_t(type->size)*8 ||
         erasedCodeFields.count({record,member}))return false;
      uint64_t start=offset,prefix=type->size;
      if(start<prefix && !visit(record,start,std::min(end,prefix)-start))return false;
      if(end<=prefix)continue;
      start=std::max(start,prefix)-prefix;
      uint64_t length=end-prefix-start,first=start/element,last=(start+length-1)/element;
      unsigned item=btf_array(array)->type;
      if(first==last) {
        if(!visit(item,start%element,length))return false;
      } else if(!visit(item,start%element,element-start%element) ||
                !visit(item,0,(start+length-1)%element+1) ||
                (last>first+1 && !visit(item,0,element)))return false;
    }
    // Effect attribution only: no IR, pointer authority or callee identity
    // changes, and erased/overlapping callback fields remain visited.
    return true;
  }
  bool effectContainsRecord(Value *base,unsigned record,int64_t at,Instruction *use) {
    bool present=false;
    auto found=a.effectSourceViews.find(base);if(found==a.effectSourceViews.end())return false;
    for(auto &view:found->second)if(spanViewApplies(view,use)) {
      present=true;int64_t embedding;
      if(__builtin_sub_overflow(at,view.offset,&embedding) || embedding<0 ||
         (!(embedding==0 && (a.btf.strip(view.record)==a.btf.strip(record) ||
                             a.sameEffectRecord(view.record,record))) &&
          !a.embeddedRecord(view.record,record,embedding,{},true)))return false;
    }
    return present;
  }
  bool effectSpanDomains(Value *base,uint64_t bytes,int64_t offset,
                         Instruction *use,const SpanVisitor &visit,bool &present) {
    present=false;
    if(erasedCodeObjects.count(base))return false;
    auto found=a.effectSourceViews.find(base);
    if(found==a.effectSourceViews.end())return true;
    for(auto &view:found->second)if(spanViewApplies(view,use)) {
      present=true;int64_t delta;
      if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
         !visit(view.record,delta,bytes))return false;
    }
    // Alternative native declarations constrain the write together. Keep
    // every callback field, and retain additional ordinary storage views;
    // none of these effect domains selects a pointer type or a callee.
    if(present)for(auto &view:a.sourceViews[base])if(spanViewApplies(view,use)) {
      // The full containing records have already visited this exact native
      // subobject, including its code fields. Its smaller extent is not the
      // containing allocation's extent for accesses before/after the child.
      if(effectContainsRecord(base,view.record,view.offset,use))continue;
      int64_t delta;
      if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
         !visit(view.record,delta,bytes))return false;
    }
    return true;
  }
  bool callerPathImpossible(Function *callee,CallBase *call,Instruction *use) {
    // A selected known call can rule out its own acyclic CFG edge.
    // Unknown public inputs stay open; cyclic conditions retain every caller.
    if(!use || use->getFunction()!=callee ||
       rangeCallers.size()>=24)return false;
    auto &context=ranges[callee];
    if(!context)context=std::make_unique<RangeContext>(*callee);
    if(context->cyclic.count(use->getParent()))return false;
    rangeCallers.push_back({callee,call});
    auto leave=make_scope_exit([&]{rangeCallers.pop_back();});
    for(auto *node=context->dominators.getNode(use->getParent());node;node=node->getIDom()) {
      auto *branch=dyn_cast<BranchInst>(node->getBlock()->getTerminator());
      if(!branch || !branch->isConditional() || context->cyclic.count(branch->getParent()) ||
         branch->getSuccessor(0)==branch->getSuccessor(1))continue;
      auto *condition=branch->getCondition();
      if(auto *defined=dyn_cast<Instruction>(condition);defined && context->cyclic.count(defined->getParent()))continue;
      for(unsigned edge=0;edge<2;++edge) {
        if(!context->dominators.dominates(BasicBlockEdge(branch->getParent(),branch->getSuccessor(edge)),use->getParent()))continue;
        if(auto *compare=dyn_cast<ICmpInst>(condition)) {
          if(!compare->getOperand(0)->getType()->isIntegerTy())continue;
          auto left=integerRange(compare->getOperand(0),false,branch);
          auto right=integerRange(compare->getOperand(1),false,branch);
          auto required=edge ? ICmpInst::getInversePredicate(compare->getPredicate()) : compare->getPredicate();
          if(!left.isEmptySet() && !right.isEmptySet() &&
             left.icmp(ICmpInst::getInversePredicate(required),right))return true;
        } else {
          auto fact=integerRange(condition,false,branch);
          if(auto *exact=fact.getSingleElement();exact && exact->getBoolValue()==bool(edge))return true;
        }
      }
    }
    return false;
  }
  bool argumentSpanDomains(Argument *argument,uint64_t bytes,int64_t offset,
                           Instruction *use,const SpanVisitor &visit) {
    unsigned root=a.objectType(argument);auto *native=a.btf.type(a.btf.strip(root));
    // Known callers constrain memory effects even after a function is
    // exported for BPF linking. They do not close its public value inputs
    // or supply a missing native parameter contract.
    bool described=llvm::any_of(a.effectSourceViews[argument],[&](auto &view) {
      return !view.offset && spanViewApplies(view,use);
    });
    if(!a.closedInputs(argument->getParent()) &&
       !described && (!native || (!btf_is_struct(native) && !btf_is_union(native) && !btf_is_array(native))))return false;
    if(spanArguments.size()>=24 || !spanArguments.insert(argument).second)return false;
    bool valid=true;
    for(auto *call:a.effectCallers[argument->getParent()]) {
      if(callerPathImpossible(argument->getParent(),call,use) ||
         llvm::any_of(spanSourceUses,[&](auto *incoming) {
           return incoming->getFunction()==argument->getParent() &&
             callerPathImpossible(argument->getParent(),call,incoming);
         }))continue;
      auto *actual=a.actualArgument(call,argument);
      if(!actual || (exactSpanDomains ? !visitSpanDomains(actual,bytes,offset,call,visit) :
          (!nonCodeSpan(actual,bytes,offset,call) &&
           !visitSpanDomains(actual,bytes,offset,call,visit)))){valid=false;break;}
    }
    bool effectPresent;
    if(valid)valid=effectSpanDomains(argument,bytes,offset,use,visit,effectPresent);
    // A parameter's native declaration is another view of its
    // incoming storage, not a replacement for the actual objects' parents.
    if(valid && native && (btf_is_struct(native) || btf_is_union(native) || btf_is_array(native)))
      valid=offset>=0 && visit(root,offset,bytes);
    for(auto &view:a.sourceViews[argument])if(valid && spanViewApplies(view,use)) {
      int64_t delta;
      valid=!__builtin_sub_overflow(offset,view.offset,&delta) && delta>=0 &&
        visit(view.record,delta,bytes);
    }
    spanArguments.erase(argument);
    return valid;
  }
  bool argumentSpanFields(Argument *argument,uint64_t bytes,int64_t offset,
                          Instruction *use,std::set<Field> &affected) {
    std::set<Field> incoming;
    bool valid=argumentSpanDomains(argument,bytes,offset,use,[&](unsigned type,int64_t at,uint64_t width) {
      return at>=0 && codeSpanFields(type,at,width,incoming);
    });
    if(valid)affected.insert(incoming.begin(),incoming.end());
    return valid;
  }
  std::optional<bool> cpuAreaSpan(Value *address,uint64_t bytes,int64_t displacement,
                                  Instruction *use,const SpanVisitor &visit,GlobalVariable **sourceObject=nullptr) {
    // The immediate helper selects the complete execution-image area. Its
    // byte projection can still identify one original source variable. This
    // is an effect domain, never a pointer type or an allocation capability.
    auto metadata=[](GlobalVariable &symbol,StringRef wanted)->MDNode * {
      SmallVector<std::pair<unsigned,MDNode *>,4> attached;
      SmallVector<StringRef,32> names;
      symbol.getAllMetadata(attached);symbol.getContext().getMDKindNames(names);
      for(auto [kind,node]:attached)if(names[kind]==wanted)return node;
      return nullptr;
    };
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    auto *call=dyn_cast<CallBase>(base);
    auto *root=call ? ebpfos::cpuSelectionSource(*call) : nullptr;
    if(!root || !metadata(*root,"ebpfos.percpu.area.root"))return {};
    if(!operationImage || __builtin_add_overflow(offset,displacement,&offset) ||
       offset<0 || !bytes)return false;
    auto area=ebpfos::cpuAreaView(*operationImage);if(!area)return false;
    auto numbers=[&](GlobalVariable *symbol,StringRef name,unsigned count) {
      SmallVector<uint64_t,4> values;auto *node=metadata(*symbol,name);
      if(!node || node->getNumOperands()!=count)return values;
      for(auto &operand:node->operands()) {
        auto *value=mdconst::dyn_extract<ConstantInt>(operand);
        if(!value || !value->getType()->isIntegerTy(32))return SmallVector<uint64_t,4>{};
        values.push_back(value->getZExtValue());
      }
      return values;
    };
    auto identity=numbers(root,"ebpfos.percpu.symbol",2);
    auto extent=numbers(root,"ebpfos.percpu.area.root",1);
    if(identity.size()!=2 || extent.size()!=1 || identity[0]!=area->variable ||
       identity[1]!=area->type || extent[0]!=area->size || uint64_t(offset)>area->size ||
       bytes>area->size-uint64_t(offset))return false;
    GlobalVariable *source=nullptr;unsigned native=0;int64_t local=0;
    auto *record=operationImage->type(area->type);
    for(unsigned index=0;index<btf_vlen(record);++index) {
      auto &member=btf_members(record)[index];
      uint64_t bit=btf_member_bit_offset(record,index);
      auto size=btf__resolve_size(operationImage->data,member.type);
      if(btf_member_bitfield_size(record,index) || bit%8 || size<=0 ||
         bit/8>area->size || uint64_t(size)>area->size-bit/8)return false;
      if(uint64_t(offset)>=bit/8+uint64_t(size) || uint64_t(offset)+bytes<=bit/8)continue;
      auto name=btf__name_by_offset(operationImage->data,member.name_off);
      auto *object=a.m.getNamedGlobal(name);if(!object)return false;
      auto vars=operationImage->find(BTF_KIND_VAR,name);if(vars.size()!=1)return false;
      unsigned type=operationImage->type(vars[0])->type;
      auto start=ebpfos::cpuAreaOffset(*operationImage,*area,name,type);
      if(!start || *start!=bit/8 || uint64_t(offset)<*start)return false;
      // Retain every actual mapping. A missing or inconsistent source
      // binding cannot be skipped in favor of another overlapping view.
      auto symbol=numbers(object,"ebpfos.percpu.symbol",2);
      auto mapping=numbers(object,"ebpfos.percpu.area",4);
      unsigned sourceType=a.cpuTemplateType(object);
      if(source || !ebpfos::cpuSelectionSymbol(*object) || !sourceType ||
         symbol.size()!=2 || symbol[0]!=vars[0] || symbol[1]!=type ||
         mapping.size()!=4 || mapping[0]!=area->variable || mapping[1]!=area->type ||
         mapping[2]!=*start || mapping[3]!=area->size ||
         btf__resolve_size(a.btf.data,sourceType)!=size ||
         bytes>uint64_t(size)-(uint64_t(offset)-*start) ||
         erasedCodeObjects.count(object) || mayHaveErasedStorageOrigin(object))return false;
      source=object;native=sourceType;local=offset-*start;
    }
    if(!source)return false;
    if(sourceObject)*sourceObject=source;
    // An assembly input containing code can be stored through any decoded
    // output address. Its word type cannot turn that transport into data.
    if(auto *assembly=dyn_cast_or_null<CallBase>(use);assembly && assembly->isInlineAsm() &&
       llvm::any_of(assembly->args(),[&](auto &argument){return sourceCodeValue(argument);}))return false;
    // Both the selected address and its original source retain all native
    // declarations. An enclosing callback overlay or smaller span refuses.
    for(auto [value,at]:{std::pair<Value *,int64_t>{base,offset},
                         std::pair<Value *,int64_t>{source,local}}) {
      bool present;
      if(!effectSpanDomains(value,bytes,at,use,visit,present))return false;
      for(auto &view:a.sourceViews[value])if(spanViewApplies(view,use)) {
        if(present && effectContainsRecord(value,view.record,view.offset,use))continue;
        int64_t delta;
        if(__builtin_sub_overflow(at,view.offset,&delta) || delta<0 ||
           !visit(view.record,delta,bytes))return false;
      }
    }
    return visit(native,local,bytes);
  }
  std::optional<std::pair<Value *,int64_t>> returnedArgument(CallBase *call) {
    // Project an actual returned address, not the callee's nominal pointee.
    // Every return must be the same formal argument plus the same constant
    // byte offset. Other effects of the callee remain in the source ledger.
    auto *callee=function(call->getCalledOperand());
    if(!callee || callee->isDeclaration() || !callee->hasLocalLinkage() ||
       callee->isVarArg() || call->hasOperandBundles() ||
       call->getFunctionType()!=callee->getFunctionType() ||
       call->getCallingConv()!=callee->getCallingConv() ||
       !call->getType()->isPointerTy() || call->getType()->getPointerAddressSpace())return {};
    Argument *argument=nullptr;int64_t delta=0;bool returned=false;
    for(auto &block:*callee)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
      auto *value=ret->getReturnValue();if(!value)return {};
      int64_t offset=0;
      auto *base=GetPointerBaseWithConstantOffset(value,offset,a.m.getDataLayout());
      auto *formal=dyn_cast<Argument>(base);
      if(!formal || formal->getParent()!=callee || !formal->getType()->isPointerTy() ||
         formal->getType()->getPointerAddressSpace() ||
         (returned && (argument!=formal || delta!=offset)))return {};
      argument=formal;delta=offset;returned=true;
    }
    if(!returned)return {};
    unsigned index=argument->getArgNo();
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated})
      if(call->paramHasAttr(index,kind) || callee->hasParamAttribute(index,kind))return {};
    return std::pair<Value *,int64_t>{call->getArgOperand(index),delta};
  }
  bool visitSpanDomains(Value *address,uint64_t bytes,int64_t displacement,Instruction *use,const SpanVisitor &visit) {
    if(!address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace() ||
       a.conflictingLocal(address) || mayHaveErasedStorageOrigin(address))return false;
    if(!a.recordAddressSafe(address,[&](Value *index){return integerRange(index,true,use);},bytes,displacement))return false;
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    if(__builtin_add_overflow(offset,displacement,&offset))return false;
    if(auto area=cpuAreaSpan(address,bytes,displacement,use,visit))return *area;
    if(auto allocated=allocatedFlexibleSpan(base,offset,bytes,use,visit))return *allocated;
    if(a.mergeValue(base)) {
      if(spanMerges.size()>=24 || !spanMerges.insert(base).second)return false;
      std::set<Value *> leaves,merges;bool valid=spanInputs(base,leaves,merges);
      if(valid)valid=visitSpanInputs(base,leaves,merges,[&](auto *leaf) {
        return visitSpanDomains(leaf,bytes,offset,use,visit);
      },[&](auto *merge) {
        bool effectPresent;
        if(!effectSpanDomains(merge,bytes,offset,use,visit,effectPresent))return false;
        for(auto &view:a.sourceViews[merge])if(spanViewApplies(view,use)) {
          if(effectPresent && effectContainsRecord(merge,view.record,view.offset,use))continue;
          int64_t delta;
          if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
             !visit(view.record,delta,bytes))return false;
        }
        return true;
      },[&](auto *input){return allCyclicSpanViews(input,bytes,offset,visit);},use);
      spanMerges.erase(base);return valid;
    }
    bool effectPresent;
    if(!effectSpanDomains(base,bytes,offset,use,visit,effectPresent))return false;
    if(auto *call=dyn_cast<CallBase>(base))if(auto projected=returnedArgument(call)) {
      if(spanReturns.size()>=24 || !spanReturns.insert(call).second)return false;
      auto leave=make_scope_exit([&]{spanReturns.erase(call);});
      // Retain the return's native views as well as the actual allocation's
      // complete parents, code overlays and bounds. No pointer permission or
      // closure of a public input follows from this projection.
      unsigned root=a.objectType(base);auto *native=a.btf.type(a.btf.strip(root));
      if(native && (btf_is_struct(native) || btf_is_union(native) || btf_is_array(native)))
        if(offset<0 || !visit(root,offset,bytes))return false;
      for(auto &view:a.sourceViews[base])if(spanViewApplies(view,use)) {
        if(effectPresent && effectContainsRecord(base,view.record,view.offset,use))continue;
        int64_t delta;
        if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
           !visit(view.record,delta,bytes))return false;
      }
      for(auto &block:*function(call->getCalledOperand()))
        if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
          Value *value=ret->getReturnValue();int64_t at=offset;
          for(unsigned depth=0;;++depth) {
            if(depth>=24 || !value->getType()->isPointerTy() ||
               value->getType()->getPointerAddressSpace() || a.conflictingLocal(value) ||
               mayHaveErasedStorageOrigin(value))return false;
            bool present;
            if(!effectSpanDomains(value,bytes,at,ret,visit,present))return false;
            unsigned type=a.objectType(value);auto *native=a.btf.type(a.btf.strip(type));
            if(native && (btf_is_struct(native) || btf_is_union(native) || btf_is_array(native)))
              if(at<0 || !visit(type,at,bytes))return false;
            for(auto &view:a.sourceViews[value])if(spanViewApplies(view,ret)) {
              if(present && effectContainsRecord(value,view.record,view.offset,ret))continue;
              int64_t delta;
              if(__builtin_sub_overflow(at,view.offset,&delta) || delta<0 ||
                 !visit(view.record,delta,bytes))return false;
            }
            if(isa<Argument>(value))break;
            if(auto *gep=dyn_cast<GEPOperator>(value)) {
              APInt delta(a.m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
              if(delta.getBitWidth()!=64 || !gep->accumulateConstantOffset(a.m.getDataLayout(),delta) ||
                 __builtin_add_overflow(at,delta.getSExtValue(),&at))return false;
              value=gep->getPointerOperand();
            } else if(auto *cast=dyn_cast<Operator>(value);cast && cast->getOpcode()==Instruction::BitCast)
              value=cast->getOperand(0);
            else return false;
          }
        }
      int64_t shifted;
      return !__builtin_add_overflow(offset,projected->second,&shifted) &&
        visitSpanDomains(projected->first,bytes,shifted,use,visit);
    }
    if(auto *input=a.currentCpuInput(base)) {
      unsigned parent=a.objectType(input);
      for(auto &view:a.sourceViews[base])if(spanViewApplies(view,use)) {
        // A declaration of an actual embedded child describes that child,
        // not a smaller allocation for accesses to its known parent. The
        // original input's complete domains are still checked below.
        if(a.embeddedRecord(parent,view.record,view.offset))continue;
        int64_t delta;
        if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
           !visit(view.record,delta,bytes))return false;
      }
      return visitSpanDomains(input,bytes,offset,use,visit);
    }
    if(auto cpu=a.currentCpuSource(base)) {
      if(__builtin_add_overflow(offset,cpu->offset,&offset))return false;
      base=cpu->object;
      bool cpuEffectPresent;
      if(!effectSpanDomains(base,bytes,offset,use,visit,cpuEffectPresent))return false;
      effectPresent |= cpuEffectPresent;
    }
    if(auto *argument=dyn_cast<Argument>(base);argument && !a.effectCallers[argument->getParent()].empty())
      return argumentSpanDomains(argument,bytes,offset,use,visit);
    if(auto *local=dyn_cast<AllocaInst>(base)) {
      auto found=a.localEffectStorage.find(local);
      if(found!=a.localEffectStorage.end() && !found->second.empty()) {
        auto extent=a.m.getDataLayout().getTypeAllocSize(local->getAllocatedType());
        if(extent.isScalable() || offset<0 || uint64_t(offset)>extent.getFixedValue() ||
           bytes>extent.getFixedValue()-uint64_t(offset))return false;
        // These views describe storage only. Retain every candidate's code
        // fields without choosing a nominal call identity or prototype.
        for(auto record:found->second)if(!visit(record,offset,bytes))return false;
        for(auto &view:a.sourceViews[local])if(spanViewApplies(view,use)) {
          int64_t delta;
          if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
             !visit(view.record,delta,bytes))return false;
        }
        return true;
      }
    }
    unsigned root=a.objectType(base);auto *native=a.btf.type(a.btf.strip(root));
    if(!root) {
      // effectSpanDomains already visited every complete parent and every
      // additional ordinary view. A contained child is not the parent's
      // allocation extent; do not reject that same span against it again.
      if(effectPresent)return true;
      // The same complete, dominating native declaration used to classify
      // data spans can retain unknown code writes on an erased address.
      // All applicable views must fit one actual containing source record.
      // This supplies an effect identity, never a pointer type or a target.
      bool ordinaryPresent;
      auto view=enclosingSourceView(base,use,&ordinaryPresent);
      if(!ordinaryPresent) {
        if(auto instance=recordInstanceSpan(base,bytes,offset,use,visit))return *instance;
        return false;
      }
      int64_t delta;
      return view && !__builtin_sub_overflow(offset,view->second,&delta) &&
        delta>=0 && visit(view->first,delta,bytes);
    }
    if(!native || (!btf_is_struct(native) && !btf_is_union(native) && !btf_is_array(native)))return false;
    auto extent=btf__resolve_size(a.btf.data,root);
    bool interior=extent>=0 && offset>=0 && uint64_t(offset)<=uint64_t(extent) &&
      bytes<=uint64_t(extent)-uint64_t(offset);
    if(!interior) {
      if(effectPresent && effectContainsRecord(base,root,0,use))return true;
      // A container_of source declaration can describe callback storage
      // outside the pointer's native child, just as it describes data there.
      // Retain every applicable actual parent and refuse any parent overrun.
      std::optional<std::pair<unsigned,int64_t>> enclosing;
      for(auto &candidate:a.sourceViews[base]) {
        int64_t embedding,delta;
        if(!spanViewApplies(candidate,use) ||
           __builtin_sub_overflow(int64_t(0),candidate.offset,&embedding) ||
           !a.embeddedRecord(candidate.record,root,embedding))continue;
        if(__builtin_sub_overflow(offset,candidate.offset,&delta) || delta<0)return false;
        auto size=btf__resolve_size(a.btf.data,candidate.record);
        if(size<0 || uint64_t(delta)>uint64_t(size) || bytes>uint64_t(size)-uint64_t(delta))return false;
        std::pair<unsigned,int64_t> span{candidate.record,delta};
        if(enclosing && *enclosing!=span)return false;
        enclosing=span;
      }
      if(enclosing)return visit(enclosing->first,enclosing->second,bytes);
      if(auto instance=recordInstanceSpan(address,bytes,displacement,use,visit))return *instance;
      return false;
    }
    if(!visit(root,offset,bytes))return false;
    for(auto &view:a.sourceViews[base]) {
      int64_t embedding,delta;
      if(!spanViewApplies(view,use) || __builtin_sub_overflow(int64_t(0),view.offset,&embedding) ||
         !a.embeddedRecord(view.record,root,embedding))continue;
      if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
         !visit(view.record,delta,bytes))return false;
    }
    return true;
  }
  std::optional<bool> recordInstanceSpan(Value *base,uint64_t bytes,int64_t displacement,
                                         Instruction *use,const SpanVisitor &visit) {
    auto *gep=dyn_cast<GEPOperator>(base);
    if(!gep || gep->getPointerAddressSpace() || !isa<StructType>(gep->getSourceElementType()) ||
       gep->getNumIndices()<2)return {};
    auto &layout=a.m.getDataLayout();auto extent=layout.getTypeAllocSize(gep->getSourceElementType());
    if(extent.isScalable() || !extent.getFixedValue() || extent.getFixedValue()>INT64_MAX ||
       layout.getIndexTypeSizeInBits(gep->getType())!=64 || spanInstances.size()>=24 ||
       !spanInstances.insert(base).second)return {};
    auto leave=make_scope_exit([&]{spanInstances.erase(base);});
    SmallVector<int64_t,8> offsets;
    auto *first=dyn_cast<ConstantInt>(gep->idx_begin()->get());
    if(!first || !first->isZero()) {
      // A variable or positive constant first index selects a record instance; all remaining
      // indices must name constant members. Byte walks retain interval proof.
      for(auto it=std::next(gep->idx_begin());it!=gep->idx_end();++it)
        if(!isa<ConstantInt>(it->get()))return {};
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      if(!gep->collectOffset(layout,64,indices,constant))return {};
      if(first) {
        if(first->isNegative() || first->getValue().getActiveBits()>63 ||
           first->getZExtValue()>uint64_t(INT64_MAX)/extent.getFixedValue() || !indices.empty())return {};
        constant-=APInt(64,first->getZExtValue()*extent.getFixedValue());
      } else if(indices.size()!=1 || indices.front().first!=gep->idx_begin()->get() ||
                indices.front().second!=APInt(64,extent.getFixedValue()))return {};
      if(!a.recordAddressSafe(base,[&](Value *index){return integerRange(index,true,use);},bytes,displacement))return false;
      offsets.push_back(constant.getSExtValue());
    } else {
      // A native array member has the same field producers in each element.
      // Project its elements only after source facts bound the subscript.
      // Even an inbounds GEP can leave this member for an adjacent field of
      // the same allocated object. The array's extent alone is no index fact.
      if(!first->isZero())return {};
      Type *physical=gep->getSourceElementType();offsets.push_back(0);bool variable=false;
      for(auto it=std::next(gep->idx_begin());it!=gep->idx_end();++it) {
        auto *index=dyn_cast<ConstantInt>(it->get());
        if(auto *record=dyn_cast<StructType>(physical)) {
          if(!index || index->getValue().getActiveBits()>32 ||
             index->getZExtValue()>=record->getNumElements())return {};
          unsigned member=index->getZExtValue();
          auto adjustment=layout.getStructLayout(record)->getElementOffset(member);
          for(auto &offset:offsets)if(adjustment>INT64_MAX ||
              __builtin_add_overflow(offset,int64_t(adjustment),&offset))return {};
          physical=record->getElementType(member);
        } else if(auto *array=dyn_cast<ArrayType>(physical)) {
          auto stride=layout.getTypeAllocSize(array->getElementType());
          if(stride.isScalable() || !stride.getFixedValue() || stride.getFixedValue()>INT64_MAX ||
             !array->getNumElements())return {};
          uint64_t count=index ? 1 : array->getNumElements();
          if(count>512 || offsets.size()>512/count)return {};
          if(index && (index->isNegative() || index->getValue().getActiveBits()>63 ||
                       index->getZExtValue()>=array->getNumElements()))return {};
          if(!index) {
            auto *subscript=it->get();
            if(!subscript->getType()->isIntegerTy() ||
               subscript->getType()->getIntegerBitWidth()>64)return {};
            // GEP sign-extends a narrow index to the native pointer index
            // width. Unsigned facts on the original bits must not turn a
            // negative effective offset into a permitted array element.
            auto range=integerRange(subscript,true,use).sextOrTrunc(64);
            if(range.isEmptySet() || range.getSignedMin().isNegative() ||
               range.getUnsignedMax().uge(APInt(64,array->getNumElements())))return {};
          }
          SmallVector<int64_t,8> projected;
          for(auto offset:offsets)for(uint64_t element=0;element<count;++element) {
            int64_t adjustment,at;
            if(__builtin_mul_overflow(int64_t(index ? index->getZExtValue() : element),
                                      int64_t(stride.getFixedValue()),&adjustment) ||
               __builtin_add_overflow(offset,adjustment,&at))return {};
            projected.push_back(at);
          }
          offsets=std::move(projected);variable |= !index;physical=array->getElementType();
        } else return {};
      }
      if(!variable)return {};
      auto memberExtent=layout.getTypeAllocSize(physical);
      // A displaced or widened write must still fit the selected member.
      // It cannot use this projection to cross into an adjacent array field.
      if(memberExtent.isScalable() || displacement<0 || uint64_t(displacement)>memberExtent.getFixedValue() ||
         bytes>memberExtent.getFixedValue()-uint64_t(displacement))return {};
    }
    if(!a.sourceTypes)a.sourceTypes=std::make_unique<ImageTypes>(a.btfPath.c_str(),layout);
    std::set<unsigned> records;
    // Prove the seed's entire native storage domain before projecting a
    // field. Keep every actual input and overlapping declaration. A larger
    // containing object, changed stride or unknown input supplies no schema.
    // Every retained declaration also constrains the indexing schema. The
    // seed's nominal type cannot hide an unrelated overlay or shorter view.
    for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
      auto found=views->find(gep->getPointerOperand());if(found==views->end())continue;
      for(auto &view:found->second)if(spanViewApplies(view,use)) {
        if(view.offset || btf__resolve_size(a.btf.data,view.record)!=int64_t(extent.getFixedValue()) ||
           !matchesStorage(*a.sourceTypes,gep->getSourceElementType(),view.record))return {};
        std::set<Field> fields;
        // This establishes a record's indexing schema while code transport
        // is being marked. A pre-existing whole-record mark must not prevent
        // that operation from retaining each additional transport field.
        if(!codeSpanFields(view.record,0,extent.getFixedValue(),fields,0,true))return {};
        records.insert(a.btf.strip(view.record));
      }
    }
    bool complete=visitSpanDomains(gep->getPointerOperand(),extent.getFixedValue(),0,use,
      [&](unsigned type,int64_t at,uint64_t width) {
        if(at || width!=extent.getFixedValue() ||
           btf__resolve_size(a.btf.data,type)!=int64_t(width) ||
           !matchesStorage(*a.sourceTypes,gep->getSourceElementType(),type))return false;
        std::set<Field> fields;
        if(!codeSpanFields(type,0,width,fields,0,true))return false;
        records.insert(a.btf.strip(type));return true;
      });
    if(!complete || records.empty())return {};
    // This classifies T.f at every T instance; it changes neither IR nor
    // pointer types and grants no allocation/bounds authority to BPF code.
    for(auto offset:offsets) {
      if(__builtin_add_overflow(offset,displacement,&offset) || offset<0 ||
         uint64_t(offset)>extent.getFixedValue() || bytes>extent.getFixedValue()-uint64_t(offset))return false;
      for(unsigned record:records)if(!visit(record,offset,bytes))return false;
    }
    return true;
  }
  bool writeSpanFields(Value *address,uint64_t bytes,int64_t displacement,Instruction *use,std::set<Field> &affected) {
    return visitSpanDomains(address,bytes,displacement,use,[&](unsigned type,int64_t at,uint64_t width) {
      return at>=0 && codeSpanFields(type,at,width,affected);
    });
  }
  bool publishUnknownWrite(const std::set<Field> &affected,Instruction *use,json::Object &row) {
    if(affected.empty())return false;
    json::Array written;
    for(auto field:affected) {
      bool erased=erasedCodeFields.count(field);
      auto &effect=info(field);effect.unknown.insert("unresolved_field_write");
      effect.writers.insert(use->getFunction());
      auto native=json::Object{{"record",field.first},{"member",field.second},{"name",name(field)}};
      if(erased)native["erased_storage"]=true;
      written.push_back(std::move(native));
    }
    row["fields"]=std::move(written);
    scopedWrites.push_back(std::move(row));return true;
  }
  bool scopeUnknownWrite(Value *address,uint64_t bytes,Instruction *use,json::Object &row) {
    // Keep unknown producers on every overlapping native callback field.
    // This narrows effects only; it grants no pointer or write authority.
    std::set<Field> affected;
    if(!writeSpanFields(address,bytes,0,use,affected) || affected.empty())return false;
    row["bytes"]=bytes;
    return publishUnknownWrite(affected,use,row);
  }
  bool scopeAssemblyWrite(CallBase *call,json::Object &row) {
    auto summary=resolvedAssembly(call);
    if(!summary || summary->unknownWrites)return false;
    std::set<Field> affected;json::Array spans;
    // Prove all writes before publishing any field effect. A single unknown
    // address or overrun keeps the whole call globally unresolved. Read-only
    // accesses do not enlarge its write domain; their read effects remain.
    for(auto &span:summary->accesses)if(span.writes) {
      if(!span.resolved || !writeSpanFields(span.address,span.bytes,span.offset,call,affected))return false;
      spans.push_back(json::Object{{"address",a.operand(span.address)},
        {"byte_offset",span.offset},{"bytes",span.bytes}});
    }
    if(affected.empty())return false;
    row["spans"]=std::move(spans);
    return publishUnknownWrite(affected,call,row);
  }
  bool boundedDataSpan(Value *address,uint64_t bytes,int64_t displacement=0,Instruction *use=nullptr) {
    // Enclose every possible byte offset of the GEP chain. A bounded index
    // is not enough: the whole access interval must avoid all code slots and
    // fit the complete native object. This proves an effect, not allocation
    // authority or bounds for the generated program.
    const auto &layout=a.m.getDataLayout();int64_t low=0,high=0;
    Value *base=address;bool variable=false;
    for(unsigned depth=0;depth<=24;++depth) {
      base=base->stripPointerCasts();auto *gep=dyn_cast<GEPOperator>(base);
      if(!gep)break;
      if(depth==24 || gep->getPointerAddressSpace()!=0 ||
         layout.getIndexTypeSizeInBits(gep->getType())!=64)return false;
      MapVector<Value *,APInt> indices;APInt constant(64,0);
      if(!gep->collectOffset(layout,64,indices,constant) ||
         __builtin_add_overflow(low,constant.getSExtValue(),&low) ||
         __builtin_add_overflow(high,constant.getSExtValue(),&high))return false;
      for(auto &[index,scale]:indices) {
        if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return false;
        auto range=integerRange(index,true,use);if(range.isEmptySet())return false;
        int64_t first,last;
        if(__builtin_mul_overflow(range.getSignedMin().getSExtValue(),scale.getSExtValue(),&first) ||
           __builtin_mul_overflow(range.getSignedMax().getSExtValue(),scale.getSExtValue(),&last))return false;
        if(first>last)std::swap(first,last);
        if(__builtin_add_overflow(low,first,&low) || __builtin_add_overflow(high,last,&high))return false;
        variable=true;
      }
      base=gep->getPointerOperand();
    }
    if(__builtin_add_overflow(low,displacement,&low) ||
       __builtin_add_overflow(high,displacement,&high) ||
       !variable || low<0 || high<low || bytes>UINT64_MAX-uint64_t(high-low))return false;
    uint64_t span=uint64_t(high-low)+bytes;
    return nonCodeSpan(base,span,low,use ? use : dyn_cast<Instruction>(address));
  }
  std::optional<std::pair<unsigned,int64_t>> enclosingSourceView(Value *base,Instruction *use,bool *present=nullptr) {
    if(present)*present=false;
    auto found=a.sourceViews.find(base);if(found==a.sourceViews.end())return {};
    SmallVector<const Analysis::SourceView *,4> views;
    for(auto &view:found->second)if(spanViewApplies(view,use))views.push_back(&view);
    if(present)*present=!views.empty();
    std::optional<std::pair<unsigned,int64_t>> result;
    for(auto *outer:views) {
      bool complete=true;
      for(auto *inner:views) {
        if(outer->record==inner->record && outer->offset==inner->offset)continue;
        int64_t embedding;
        if(__builtin_sub_overflow(inner->offset,outer->offset,&embedding) ||
           !a.embeddedRecord(outer->record,inner->record,embedding)) {complete=false;break;}
      }
      if(!complete)continue;
      std::pair<unsigned,int64_t> candidate{outer->record,outer->offset};
      if(result && *result!=candidate)return {};
      result=candidate;
    }
    // Every applicable declaration must be an actual subobject of this
    // native view at its exact byte offset. Equal layouts or unrelated
    // casts do not select a containing object. This supplies no allocation,
    // pointer authority or bounds to generated code.
    return result;
  }
  bool wrappedRecordDataSpan(Value *address,uint64_t bytes,int64_t displacement,Instruction *use) {
    // A wrapped record index cannot name its original member. It can still
    // exclude code storage when every reachable byte belongs to data in the
    // complete native record. Do not project a field or change an address.
    int64_t offset=0;auto &layout=a.m.getDataLayout();
    auto *base=GetPointerBaseWithConstantOffset(address,offset,layout);
    auto *gep=dyn_cast<GEPOperator>(base);
    if(!gep || gep->getPointerAddressSpace() || layout.isNonIntegralPointerType(gep->getType()) ||
       !isa<StructType>(gep->getSourceElementType()) ||
       isa<ConstantInt>(gep->idx_begin()->get()) || layout.getIndexTypeSizeInBits(gep->getType())!=64 ||
       wrappedDataAddresses.size()>=24 || !wrappedDataAddresses.insert(base).second)return false;
    auto leave=make_scope_exit([&]{wrappedDataAddresses.erase(base);});
    auto extent=layout.getTypeAllocSize(gep->getSourceElementType());
    if(extent.isScalable() || !extent.getFixedValue() || extent.getFixedValue()>INT64_MAX ||
       isPowerOf2_64(extent.getFixedValue()))return false;
    MapVector<Value *,APInt> indices;APInt constant(64,0);
    if(!gep->collectOffset(layout,64,indices,constant) || indices.size()!=1 ||
       indices.front().first!=gep->idx_begin()->get() ||
       indices.front().second!=APInt(64,extent.getFixedValue()))return false;
    // gcd(stride,2^64) fixes the alignment of every possible wrapped
    // member. Refuse accesses that cross that alignment cell (and hence
    // possibly the end of a record); never infer an allocation bound.
    uint64_t cell=extent.getFixedValue() & -extent.getFixedValue();
    auto residue=(constant+APInt(64,offset)+APInt(64,displacement)).getZExtValue() & (cell-1);
    if(!bytes || bytes>cell-residue)return false;
    auto *seed=gep->getPointerOperand();unsigned type=a.objectType(seed);
    if(!type) {
      // Coincident source declarations can describe both a record and its
      // container without selecting a nominal pointer type. A dominating
      // record declaration can still establish the actual indexing stride.
      // This is an effect query only: retain every containing domain below.
      if(!a.sourceTypes)a.sourceTypes=std::make_unique<ImageTypes>(a.btfPath.c_str(),layout);
      for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
        auto found=views->find(seed);if(found==views->end())continue;
        for(auto &view:found->second)if(!view.offset && spanViewApplies(view,use)) {
          auto *record=a.btf.type(view.record);
          if(!record || !btf_is_struct(record) || record->size!=extent.getFixedValue() ||
             !matchesStorage(*a.sourceTypes,gep->getSourceElementType(),view.record))continue;
          if(type && type!=view.record) {
            std::set<std::pair<unsigned,unsigned>> checked;
            if(!a.sourceTypes->sameStorage(type,view.record,checked))return false;
          }
          type=view.record;
        }
      }
    }
    auto *native=a.btf.type(type);
    if(!native || !btf_is_struct(native) || native->size!=extent.getFixedValue() ||
       !dataSpan(type,0,extent.getFixedValue()))return false;
    if(!a.sourceTypes)a.sourceTypes=std::make_unique<ImageTypes>(a.btfPath.c_str(),layout);
    if(!matchesStorage(*a.sourceTypes,gep->getSourceElementType(),type))return false;
    // A cast/parent view on the derived pointer cannot select a different
    // domain. The complete seed span below retains all enclosing overlays,
    // source input alternatives and actual erased-code storage marks.
    for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
      auto found=views->find(base);if(found==views->end())continue;
      for(auto &view:found->second)if(spanViewApplies(view,use))
        if(view.record!=type || view.offset)return false;
    }
    return visitSpanDomains(seed,extent.getFixedValue(),0,use,
      [&](unsigned domain,int64_t at,uint64_t width) {
        auto size=btf__resolve_size(a.btf.data,domain);
        // A wrapped index can leave its initial child span. Every retained
        // enclosing domain must be entirely data, including other members.
        return size>0 && at>=0 && dataSpan(domain,at,width) && dataSpan(domain,0,size);
      });
  }
  struct SelectedSpanViews {
    unsigned child=0;
    std::vector<Analysis::SourceView> views;
  };
  bool nonBindingSpan(Value *address,uint64_t bytes,Instruction *use) {
    if(a.bindingRecords.empty())return false;
    bool previous=exactSpanDomains;exactSpanDomains=true;
    auto restore=make_scope_exit([&]{exactSpanDomains=previous;});
    return visitSpanDomains(address,bytes,0,use,[&](unsigned type,int64_t at,uint64_t width) {
      auto extent=btf__resolve_size(a.btf.data,type);
      if(extent<0 || at<0 || uint64_t(at)>uint64_t(extent) || width>uint64_t(extent)-uint64_t(at))return false;
      for(auto key:a.bindingRecords)for(unsigned alias:a.recordEffectAliases(key))
        if(a.producerKeyOverlap(type,at,width,{alias,0}))return false;
      return true;
    });
  }
  bool nonCodeSpan(Value *address,uint64_t bytes,int64_t displacement=0,Instruction *use=nullptr,
                   const SelectedSpanViews *selected=nullptr) {
    if(a.conflictingLocal(address) || mayHaveErasedStorageOrigin(address))return false;
    if(!a.recordAddressSafe(address,[&](Value *index){return integerRange(index,true,use);},bytes,displacement))
      return wrappedRecordDataSpan(address,bytes,displacement,use);
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    if(__builtin_add_overflow(offset,displacement,&offset))return false;
    if(erasedCodeObjects.count(base))return false;
    auto ordinaryViews=a.sourceViews[base];
    unsigned selectedChild=0;
    if(selected && !selected->views.empty()) {
      // The current merge selects this exact incoming address. An enclosing
      // source declaration on that selection is usable only for this span;
      // it is not a declaration of every other use of the incoming pointer.
      int64_t inputOffset=0;
      auto *inputBase=GetPointerBaseWithConstantOffset(address,inputOffset,a.m.getDataLayout());
      if(!inputOffset) {
        selectedChild=a.objectType(inputBase);bool erasedChild=!selectedChild;
        if(!selectedChild)for(auto &view:ordinaryViews)
          if(!view.offset && view.record==selected->child && spanViewApplies(view,use))
            selectedChild=selected->child;
        if(selectedChild==selected->child) {
          // An erased leaf keeps every additional source view. The selected
          // child extent is a subobject; no unrelated declaration may be
          // hidden behind this effect-only child anchor.
          if(erasedChild)for(auto &view:ordinaryViews)if(spanViewApplies(view,use)) {
            if(!view.offset && view.record==selectedChild)continue;
            int64_t at;
            if(__builtin_sub_overflow(offset,view.offset,&at) || at<0 ||
               !dataSpan(view.record,at,bytes))return false;
          }
          ordinaryViews.insert(ordinaryViews.end(),selected->views.begin(),selected->views.end());
        } else selectedChild=0;
      }
    }
    if(auto area=cpuAreaSpan(address,bytes,displacement,use,[&](unsigned type,int64_t at,uint64_t width) {
      return at>=0 && dataSpan(type,at,width);
    }))return *area;
    if(auto allocated=allocatedFlexibleSpan(base,offset,bytes,use,[&](unsigned type,int64_t at,uint64_t width) {
      return at>=0 && dataSpan(type,at,width);
    }))return *allocated;
    std::optional<bool> effectView;
    auto views=a.effectSourceViews.find(base);
    if(views!=a.effectSourceViews.end()) {
      for(auto &view:views->second)if(spanViewApplies(view,use ? use : dyn_cast<Instruction>(address))) {
        if(!effectView)effectView=true;
        int64_t delta;
        *effectView &= !__builtin_sub_overflow(offset,view.offset,&delta) &&
          delta>=0 && dataSpan(view.record,delta,bytes);
      }
      // Ordinary declarations remain additional views of this same storage;
      // an alternative cannot hide a callback overlay or a smaller extent.
      if(effectView)for(auto &view:ordinaryViews)
        if(spanViewApplies(view,use ? use : dyn_cast<Instruction>(address))) {
          if(effectContainsRecord(base,view.record,view.offset,use ? use : dyn_cast<Instruction>(address)))continue;
          int64_t delta;
          *effectView &= !__builtin_sub_overflow(offset,view.offset,&delta) &&
            delta>=0 && dataSpan(view.record,delta,bytes);
        }
      if(effectView && !*effectView)return false;
    }
    if(auto *input=a.currentCpuInput(base)) {
      unsigned parent=a.objectType(input);
      for(auto &view:ordinaryViews)if(spanViewApplies(view,use)) {
        if(a.embeddedRecord(parent,view.record,view.offset))continue;
        int64_t delta;
        if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
           !dataSpan(view.record,delta,bytes))return false;
      }
      return nonCodeSpan(input,bytes,offset,use);
    }
    if(auto cpu=a.currentCpuSource(base)) {
      if(erasedCodeObjects.count(cpu->object) || __builtin_add_overflow(offset,cpu->offset,&offset))return false;
      return offset>=0 && dataSpan(a.objectType(cpu->object),offset,bytes);
    }
    if(a.mergeValue(base)) {
      // Even a common native child type does not describe its enclosing
      // objects' callback overlays or extents. Check every incoming span
      // before consulting the merge's nominal type. A seedless SSA cycle
      // proves nothing; changed addresses still need their own bounds.
      if(spanMerges.size()>=24 || !spanMerges.insert(base).second)return false;
      // objectType independently checks every incoming native identity.
      // Retain that seed while visiting pointer-load backedges, as its own
      // type solver does; the byte/overlay proof below still checks all
      // incoming addresses and grants no bound to an advancing SSA cycle.
      unsigned seed=a.objectType(base);bool seeded=seed && !a.objectAssumptions.count(base);
      if(seeded)a.objectAssumptions[base]=seed;
      std::set<Value *> leaves,merges;bool data=spanInputs(base,leaves,merges);
      SelectedSpanViews incoming;incoming.child=seed;
      if(!incoming.child)for(auto &view:ordinaryViews)
        if(!view.offset && spanViewApplies(view,use)) {
          if(incoming.child && incoming.child!=view.record){incoming.child=0;break;}
          incoming.child=view.record;
        }
      if(incoming.child)for(auto *views:{&ordinaryViews,&a.effectSourceViews[base]})
        for(auto &view:*views)
          if(view.offset<0 && view.offset!=INT64_MIN && spanViewApplies(view,use) &&
             a.embeddedRecord(view.record,incoming.child,-view.offset))incoming.views.push_back(view);
      if(data)data=visitSpanInputs(base,leaves,merges,[&](auto *input) {
        return nonCodeSpan(input,bytes,offset,use,&incoming);
      },[&](auto *merge) {
        bool effectPresent;
        if(!effectSpanDomains(merge,bytes,offset,use,[&](unsigned type,int64_t at,uint64_t width) {
          return at>=0 && dataSpan(type,at,width);
        },effectPresent))return false;
        for(auto &view:a.sourceViews[merge])if(spanViewApplies(view,use)) {
          // The native child is a subobject, not the complete allocation.
          // A source container on this selection may cover bytes beyond it,
          // but every selected parent must cover the complete data span.
          if(incoming.child && view.record==incoming.child && !view.offset &&
             !incoming.views.empty() && llvm::all_of(incoming.views,[&](auto &parent) {
               int64_t at;
               return !__builtin_sub_overflow(offset,parent.offset,&at) && at>=0 &&
                 dataSpan(parent.record,at,bytes);
             }))continue;
          if(effectPresent && effectContainsRecord(merge,view.record,view.offset,use))continue;
          int64_t delta;
          if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
             !dataSpan(view.record,delta,bytes))return false;
        }
        return true;
      },[&](auto *input) {
        return allCyclicSpanViews(input,bytes,offset,[&](unsigned type,int64_t at,uint64_t width) {
          return at>=0 && dataSpan(type,at,width);
        });
      },use);
      if(seeded)a.objectAssumptions.erase(base);
      spanMerges.erase(base);return data;
    }
    if(auto *call=dyn_cast<CallBase>(base);call && returnedArgument(call)) {
      std::set<Field> affected;
      return visitSpanDomains(address,bytes,displacement,use,[&](unsigned type,int64_t at,uint64_t width) {
        return at>=0 && codeSpanFields(type,at,width,affected);
      }) && affected.empty();
    }
    if(auto *argument=dyn_cast<Argument>(base);argument && !a.effectCallers[argument->getParent()].empty()) {
      // Follow all retained source inputs before the nominal parameter type:
      // equal child types may have different enclosing callback overlays.
      std::set<Field> affected;
      return argumentSpanFields(argument,bytes,offset,use,affected) && affected.empty();
    }
    unsigned root=a.objectType(base);if(!root)root=selectedChild;
    auto record=[&](unsigned type) {
      for(unsigned depth=0;depth<=24;++depth) {
        auto *t=a.btf.type(a.btf.strip(type));if(!t)return false;
        if(btf_is_struct(t) || btf_is_union(t))return true;
        if(!btf_is_array(t))return false;
        type=btf_array(t)->type;
      }
      return false;
    };
    // A primitive/erased pointer alone cannot exclude callback storage.
    // Keep the complete enclosing record instead of its starting leaf.
    if(record(root)) {
      auto extent=btf__resolve_size(a.btf.data,root);
      if(extent>=0 && offset>=0 && uint64_t(offset)<=uint64_t(extent) &&
         bytes<=uint64_t(extent)-uint64_t(offset)) {
        if(!dataSpan(root,offset,bytes))return false;
        // An enclosing union may overlay this native data subobject with
        // a callback. All applicable parents must exclude code for the full
        // span, even when it fits entirely inside the original data view.
        for(auto &view:ordinaryViews) {
          int64_t embedding,delta;
          if(!spanViewApplies(view,use ? use : dyn_cast<Instruction>(address)) ||
             __builtin_sub_overflow(int64_t(0),view.offset,&embedding) ||
             !a.embeddedRecord(view.record,root,embedding))continue;
          if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
             !dataSpan(view.record,delta,bytes))return false;
        }
        return true;
      }
      // container_of keeps the interior pointer's native type. An access
      // outside that subobject can still name data in its enclosing record,
      // but only through a dominating native view with the exact embedding.
      // A refusal inside the original object (including code) never falls
      // through to another view.
      if(effectView && *effectView && effectContainsRecord(base,root,0,use ? use : dyn_cast<Instruction>(address)))return true;
      std::optional<std::pair<unsigned,int64_t>> enclosing;
      for(auto &candidate:ordinaryViews) {
        int64_t embedding,delta;
        if(!spanViewApplies(candidate,use ? use : dyn_cast<Instruction>(address)) ||
           __builtin_sub_overflow(int64_t(0),candidate.offset,&embedding) ||
           !a.embeddedRecord(candidate.record,root,embedding))continue;
        if(__builtin_sub_overflow(offset,candidate.offset,&delta) || delta<0)return false;
        auto size=btf__resolve_size(a.btf.data,candidate.record);
        // Do not discard an applicable smaller parent and choose a larger
        // one: that would hide this view's overrun as a data-only access.
        if(size<0 || uint64_t(delta)>uint64_t(size) || bytes>uint64_t(size)-uint64_t(delta))return false;
        std::pair<unsigned,int64_t> span{candidate.record,delta};
        if(enclosing && *enclosing!=span)return false;
        enclosing=span;
      }
      if(enclosing)return dataSpan(enclosing->first,enclosing->second,bytes);
      if(auto instance=recordInstanceSpan(address,bytes,displacement,use,
          [&](unsigned type,int64_t at,uint64_t width){return at>=0 && dataSpan(type,at,width);}))return *instance;
      return false;
    }
    // An actual definition, or its retained per-CPU source template, supplies
    // the complete native object even for scalar/array storage. Exposure is
    // not an initializer or memory capability in generated code; missing
    // source values and erased callback overlays still refuse this span.
    if(auto *global=dyn_cast<GlobalVariable>(base))
      if((global->hasDefinitiveInitializer() ||
          (ebpfos::cpuSelectionInitializer(*global) && a.cpuTemplateType(global))) &&
         !global->isExternallyInitialized() &&
         !global->getAddressSpace() && global->getValueType()->isSized()) {
        auto native=a.m.getDataLayout().getTypeAllocSize(global->getValueType());
        auto size=root ? btf__resolve_size(a.btf.data,root) : -1;
        if(!native.isScalable() && size>0 && uint64_t(size)==native.getFixedValue())
          return offset>=0 && dataSpan(root,offset,bytes);
      }
    if(auto *local=dyn_cast<AllocaInst>(base)) {
      auto found=a.localStorage.find(local);
      if(found!=a.localStorage.end() && found->second) {
        auto native=a.m.getDataLayout().getTypeAllocSize(local->getAllocatedType());
        auto size=btf__resolve_size(a.btf.data,root);
        if(!native.isScalable() && size>0 && uint64_t(size)==native.getFixedValue())
          return offset>=0 && dataSpan(root,offset,bytes);
      }
      if(a.localEffectStorage.count(local))
        return offset>=0 && localRecordDataSpan(local,offset,bytes,use ? use : dyn_cast<Instruction>(address));
      uint64_t extent=0;
      if(localDataStorage(local,extent))
        return offset>=0 && uint64_t(offset)<=extent && bytes<=extent-uint64_t(offset);
    }
    // All effect parents and non-contained ordinary views were checked
    // above. Their complete span is sufficient for an erased native origin;
    // a smaller contained child's extent must not replace it here.
    if(effectView)return *effectView;
    bool present=false;
    auto view=enclosingSourceView(base,use ? use : dyn_cast<Instruction>(address),&present);
    // A native view also takes precedence for memory effects. Falling back
    // after its code-slot/extent refusal could treat a callback as data under
    // an unrelated LLVM record with the same physical layout.
    if(view) {
      int64_t delta;
      return !__builtin_sub_overflow(offset,view->second,&delta) && delta>=0 &&
        dataSpan(view->first,delta,bytes);
    }
    if(present)return false;
    if(auto instance=recordInstanceSpan(base,bytes,offset,use ? use : dyn_cast<Instruction>(address),
        [&](unsigned type,int64_t at,uint64_t width){return at>=0 && dataSpan(type,at,width);}))return *instance;
    // A no-wrap index can also lack a nominal record identity because its
    // seed retains coincident native views. Keep the same complete-domain
    // proof used for modular indices; a failed explicit view never gets here.
    return boundedDataSpan(address,bytes,displacement,use) ||
      wrappedRecordDataSpan(address,bytes,displacement,use);
  }
  bool nonCodeAccess(Value *address,Type *valueType,Instruction *use=nullptr) {
    auto bytes=a.m.getDataLayout().getTypeStoreSize(valueType);
    return !bytes.isScalable() && nonCodeSpan(address,bytes.getFixedValue(),0,use);
  }
  bool boundedLocalWriter(CallBase *call,unsigned index,uint64_t extent,int64_t actualOffset) {
    // Derive this private argument's complete address uses from its body.
    // A nocapture attribute alone says nothing about written code values or
    // access bounds. Unknown callees and pointer/value escapes stay open.
    if(auto accesses=ebpfos::nativeScalarMemory(*call)) {
      if(actualOffset<0 || uint64_t(actualOffset)>extent)return false;
      uint64_t available=extent-uint64_t(actualOffset);
      for(auto &access:*accesses)if(access.argument==index) {
        if(access.offset<0 || uint64_t(access.offset)>available ||
           access.bytes>available-uint64_t(access.offset))return false;
      }
      return true;
    }
    auto *callee=function(call->getCalledOperand());
    if(!callee || !callee->hasLocalLinkage() || callee->isDeclaration() ||
       call->hasOperandBundles() || call->getFunctionType()!=callee->getFunctionType() ||
       call->getCallingConv()!=callee->getCallingConv() || index>=callee->arg_size() ||
       actualOffset<0 || uint64_t(actualOffset)>extent)return false;
    auto *argument=callee->getArg(index);
    if(!argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace() ||
       erasedCodeObjects.count(argument) || mayHaveErasedStorageOrigin(argument))return false;
    for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated})
      if(call->paramHasAttr(index,kind) || callee->hasParamAttribute(index,kind))return false;
    uint64_t available=extent-uint64_t(actualOffset);
    std::map<Value *,int64_t> offsets{{argument,0}};
    std::set<Value *> pending{argument},seen;
    std::set<LoadInst *> loads;SmallVector<StoreInst *,8> stores;
    while(!pending.empty()) {
      auto *pointer=*pending.begin();pending.erase(pending.begin());
      if(!seen.insert(pointer).second)continue;
      if(seen.size()>512)return false;
      for(auto *user:pointer->users()) {
        if(auto *gep=dyn_cast<GEPOperator>(user)) {
          APInt delta(64,0);int64_t offset;
          if(gep->getPointerOperand()!=pointer || gep->getPointerAddressSpace() ||
             a.m.getDataLayout().getIndexTypeSizeInBits(gep->getType())!=64 ||
             !gep->accumulateConstantOffset(a.m.getDataLayout(),delta) ||
             __builtin_add_overflow(offsets.at(pointer),delta.getSExtValue(),&offset))return false;
          auto [it,inserted]=offsets.emplace(gep,offset);
          if(!inserted && it->second!=offset)return false;
          pending.insert(gep);continue;
        }
        Instruction *access=nullptr;Type *type=nullptr;
        if(auto *load=dyn_cast<LoadInst>(user)) {
          if(load->getPointerOperand()!=pointer)return false;
          loads.insert(load);access=load;type=load->getType();
        } else if(auto *store=dyn_cast<StoreInst>(user)) {
          if(store->getPointerOperand()!=pointer || store->getValueOperand()==pointer)return false;
          stores.push_back(store);access=store;type=store->getValueOperand()->getType();
        } else if(auto *intrinsic=dyn_cast<IntrinsicInst>(user)) {
          if(isa<DbgInfoIntrinsic>(intrinsic) || intrinsic->getIntrinsicID()==Intrinsic::lifetime_start ||
             intrinsic->getIntrinsicID()==Intrinsic::lifetime_end)continue;
          return false;
        } else return false;
        // Only scalar packet computation is supported here. Copies, atomics,
        // calls, address arithmetic and pointer transport need their own
        // source effects, rather than this local-object exclusion.
        if(!type->isIntegerTy() || type->getIntegerBitWidth()>64)return false;
        auto width=a.m.getDataLayout().getTypeStoreSize(type);
        auto offset=offsets.at(pointer);
        if(width.isScalable() || offset<0 || uint64_t(offset)>available ||
           width.getFixedValue()>available-uint64_t(offset) || residence(pointer,access).first)return false;
        if(unsigned native=a.objectType(argument);native &&
           !dataSpan(native,offset,width.getFixedValue()))return false;
        for(auto *views:{&a.sourceViews,&a.effectSourceViews})for(auto &view:(*views)[argument]) {
          if(!spanViewApplies(view,access))continue;
          int64_t delta;
          if(__builtin_sub_overflow(offset,view.offset,&delta) || delta<0 ||
             !dataSpan(view.record,delta,width.getFixedValue()))return false;
        }
      }
    }
    // A scalar type alone does not exclude a function address transported as
    // bits. Writes must depend only on this object's scalar reads/constants.
    std::set<Value *> values;
    std::function<bool(Value *)> scalar=[&](Value *value) {
      if(!value->getType()->isIntegerTy() || value->getType()->getIntegerBitWidth()>64)return false;
      if(isa<ConstantInt>(value))return true;
      if(!values.insert(value).second)return true;
      if(values.size()>512)return false;
      if(auto *load=dyn_cast<LoadInst>(value))return loads.count(load)!=0;
      auto *instruction=dyn_cast<Instruction>(value);if(!instruction)return false;
      if(!isa<BinaryOperator>(instruction) && !isa<ICmpInst>(instruction) &&
         !isa<SelectInst>(instruction) && !isa<PHINode>(instruction) &&
         !isa<FreezeInst>(instruction) && !isa<CastInst>(instruction))return false;
      for(auto &operand:instruction->operands())if(!scalar(operand))return false;
      return true;
    };
    for(auto *store:stores)if(!scalar(store->getValueOperand()))return false;
    return true;
  }
  bool localDataStorage(AllocaInst *local,uint64_t &extent) {
    // A fixed, nonescaping stack object cannot alias another object's code
    // slots. Check every actual use, including native field views, before
    // excluding its accesses from the callback writer graph. This supplies
    // no allocation or pointer authority to generated code.
    auto *count=dyn_cast<ConstantInt>(local->getArraySize());
    auto bytes=a.m.getDataLayout().getTypeAllocSize(local->getAllocatedType());
    if(!local->isStaticAlloca() || local->getAddressSpace() || !count ||
       count->getValue().getActiveBits()>64 || bytes.isScalable() ||
       __builtin_mul_overflow(bytes.getFixedValue(),count->getZExtValue(),&extent) || !extent)return false;
    auto cached=privateData.find(local);if(cached!=privateData.end())return cached->second;
    unsigned native=a.objectType(local);
    bool known=!a.conflictingLocal(local) && !erasedCodeObjects.count(local) &&
      (!native || !containsCodeStorage(native));
    auto views=a.sourceViews.find(local);
    if(views!=a.sourceViews.end())for(auto &view:views->second)
      known &= !containsCodeStorage(view.record);
    for(auto &view:a.effectSourceViews[local])known &= !containsCodeStorage(view.record);
    // A merge may select this private address or an unrelated address. It
    // does not capture this object when every derived use is a bounded,
    // noncapturing observer. Retain the offset of the local alternatives
    // only; this gives no data classification to the foreign alternatives.
    using OffsetRange=std::pair<int64_t,int64_t>;
    std::map<Value *,OffsetRange> offsets{{local,{0,0}}};
    std::set<Value *> observers;
    auto span=[&](Value *address,uint64_t width,Instruction *use) {
      auto found=offsets.find(address);if(found==offsets.end())return false;
      auto [first,last]=found->second;
      return first>=0 && last>=first && uint64_t(last)<=extent && width<=extent-uint64_t(last) &&
        !residence(address,use).first;
    };
    std::set<Value *> pending{local},seen;
    auto retain=[&](Value *child,OffsetRange offset,bool observer) {
      auto [it,inserted]=offsets.emplace(child,offset);
      if(!inserted && it->second!=offset){known=false;return;}
      bool changed=observer && observers.insert(child).second;
      if(inserted || changed){seen.erase(child);pending.insert(child);}
    };
    while(known && !pending.empty()) {
      auto *pointer=*pending.begin();pending.erase(pending.begin());if(!seen.insert(pointer).second)continue;
      if(seen.size()>512){known=false;break;}
      for(auto *user:pointer->users()) {
        if(auto *gep=dyn_cast<GEPOperator>(user)) {
          MapVector<Value *,APInt> indices;APInt constant(64,0);
          auto [first,last]=offsets.at(pointer);
          bool valid=gep->getPointerOperand()==pointer && !gep->getPointerAddressSpace() &&
            a.m.getDataLayout().getIndexTypeSizeInBits(gep->getType())==64 &&
            gep->collectOffset(a.m.getDataLayout(),64,indices,constant) &&
            !__builtin_add_overflow(first,constant.getSExtValue(),&first) &&
            !__builtin_add_overflow(last,constant.getSExtValue(),&last);
          // The SSA index's source range must hold where this derived
          // address is formed. Check every later use against the complete
          // allocation; a bounded index alone cannot exclude an overrun.
          for(auto &[index,scale]:indices)if(valid) {
            if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64) {valid=false;break;}
            auto range=integerRange(index,true,dyn_cast<Instruction>(gep));
            int64_t low,high;
            if(range.isEmptySet() ||
               __builtin_mul_overflow(range.getSignedMin().getSExtValue(),scale.getSExtValue(),&low) ||
               __builtin_mul_overflow(range.getSignedMax().getSExtValue(),scale.getSExtValue(),&high)) {valid=false;break;}
            if(low>high)std::swap(low,high);
            valid=!__builtin_add_overflow(first,low,&first) && !__builtin_add_overflow(last,high,&last);
          }
          if(!valid)known=false;
          else retain(gep,{first,last},observers.count(pointer));
        } else if(a.mergeValue(user)) {
          bool data=!mayHaveErasedStorageOrigin(user);
          if(unsigned type=a.objectType(user))data &= !containsCodeStorage(type);
          for(auto &view:a.sourceViews[user])data &= !containsCodeStorage(view.record);
          for(auto &view:a.effectSourceViews[user])data &= !containsCodeStorage(view.record);
          if(!data)known=false;
          else retain(user,offsets.at(pointer),true);
        } else if(auto *load=dyn_cast<LoadInst>(user)) {
          auto width=a.m.getDataLayout().getTypeStoreSize(load->getType());
          known &= load->getPointerOperand()==pointer && !width.isScalable() &&
            span(pointer,width.getFixedValue(),load);
        } else if(auto *store=dyn_cast<StoreInst>(user)) {
          auto width=a.m.getDataLayout().getTypeStoreSize(store->getValueOperand()->getType());
          known &= !observers.count(pointer) &&
            store->getPointerOperand()==pointer && store->getValueOperand()!=pointer &&
            !codeValue(store->getValueOperand()) && !width.isScalable() &&
            span(pointer,width.getFixedValue(),store);
        } else if(auto *copy=dyn_cast<MemIntrinsic>(user)) {
          auto length=memoryLengthBound(copy);
          auto *transfer=dyn_cast<MemTransferInst>(copy);
          known &= length.has_value() &&
            (copy->getRawDest()==pointer || (transfer && transfer->getRawSource()==pointer)) &&
            (!observers.count(pointer) || (transfer && transfer->getRawSource()==pointer &&
                                           copy->getRawDest()!=pointer)) &&
            span(pointer,length.value_or(0),copy);
        } else if(auto *intrinsic=dyn_cast<IntrinsicInst>(user)) {
          known &= isa<DbgInfoIntrinsic>(intrinsic) ||
            intrinsic->getIntrinsicID()==Intrinsic::lifetime_start ||
            intrinsic->getIntrinsicID()==Intrinsic::lifetime_end;
        } else if(auto *call=dyn_cast<CallBase>(user)) {
          // An observer cannot add a writer or retain an alias of this
          // private object. Check every actual argument occurrence; another
          // alias argument, operand bundle or native callback view still
          // opens the object. The call's other memory effects remain intact.
          bool observed=false;
          if(call->isInlineAsm() || call->hasOperandBundles() ||
             call->getCalledOperand()==pointer)known=false;
          for(unsigned index=0;index<call->arg_size();++index)if(call->getArgOperand(index)==pointer) {
            observed=true;
            bool readonly=call->doesNotCapture(index) &&
              (call->onlyReadsMemory() || call->onlyReadsMemory(index));
            bool writer=!observers.count(pointer) &&
              boundedLocalWriter(call,index,extent,offsets.at(pointer).second);
            known &= (readonly || writer) && span(pointer,0,call);
            if(auto *callee=function(call->getCalledOperand());callee && index<callee->arg_size()) {
              auto *formal=callee->getArg(index);
              if(unsigned native=a.objectType(formal))known &= !containsCodeStorage(native);
              for(auto &view:a.sourceViews[formal])known &= !containsCodeStorage(view.record);
              for(auto &view:a.effectSourceViews[formal])known &= !containsCodeStorage(view.record);
            }
          }
          known &= observed;
        } else known=false;
      }
    }
    return privateData[local]=known;
  }
  bool privateDataAccess(Value *address,Type *valueType) {
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    if(auto *local=dyn_cast<AllocaInst>(base)) {
      auto width=a.m.getDataLayout().getTypeStoreSize(valueType);uint64_t extent=0;
      return !width.isScalable() && localDataStorage(local,extent) && offset>=0 &&
        uint64_t(offset)<=extent && width.getFixedValue()<=extent-uint64_t(offset);
    }
    auto *global=dyn_cast<GlobalVariable>(base);
    if(!global || offset<0 || !global->getValueType()->isSized())return false;
    auto bytes=a.m.getDataLayout().getTypeStoreSize(valueType);
    auto span=a.m.getDataLayout().getTypeAllocSize(global->getValueType());
    if(bytes.isScalable() || span.isScalable() || uint64_t(offset)>span.getFixedValue() ||
       bytes.getFixedValue()>span.getFixedValue()-uint64_t(offset))return false;
    auto found=privateData.find(global);if(found!=privateData.end())return found->second;
    GlobalStatus status;
    // Direct loads/stores of a private object expose no address by which a
    // callback reader or an opaque writer could alias it. A source code slot
    // inside that object still requires the ordinary callback store proof.
    bool known=global->hasLocalLinkage() && global->hasDefinitiveInitializer() &&
      !global->isExternallyInitialized() && !global->isThreadLocal() &&
      !erasedCodeObjects.count(global) && !containsCodeStorage(a.objectType(global)) &&
      !GlobalStatus::analyzeGlobal(global,status);
    std::set<Value *> pending{global},seen;
    while(known && !pending.empty()) {
      auto *pointer=*pending.begin();pending.erase(pending.begin());if(!seen.insert(pointer).second)continue;
      for(auto *user:pointer->users()) {
        if(auto *gep=dyn_cast<GEPOperator>(user)) {
          if(gep->getPointerOperand()==pointer)pending.insert(gep);else known=false;
        } else if(auto *load=dyn_cast<LoadInst>(user))known &= load->getPointerOperand()==pointer;
        else if(auto *store=dyn_cast<StoreInst>(user))
          known &= store->getPointerOperand()==pointer && store->getValueOperand()!=pointer;
        else if(auto *atomic=dyn_cast<AtomicRMWInst>(user))
          known &= atomic->getPointerOperand()==pointer && atomic->getValOperand()!=pointer;
        else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user))
          known &= atomic->getPointerOperand()==pointer && atomic->getNewValOperand()!=pointer;
        else known=false;
      }
    }
    return privateData[global]=known;
  }
  Field member(unsigned type,int64_t offset,unsigned depth=0) {
    if(depth>24 || offset<0)return {0,0};
    type=a.btf.strip(type);auto *t=a.btf.type(type);if(!t)return {0,0};
    if(btf_is_array(t)) {
      auto *array=btf_array(t);auto size=btf__resolve_size(a.btf.data,array->type);
      return size>0 && offset<size*array->nelems ? member(array->type,offset%size,depth+1) : Field{0,0};
    }
    if(!btf_is_struct(t))return {0,0};
    for(unsigned i=0;i<btf_vlen(t);++i) {
      auto &m=btf_members(t)[i];int64_t start=btf_member_bit_offset(t,i)/8;
      auto size=btf__resolve_size(a.btf.data,m.type);
      if(btf_member_bitfield_size(t,i) || btf_member_bit_offset(t,i)%8 ||
         size<=0 || offset<start || offset>=start+size)continue;
      if(offset==start && (codePrototype(m.type) ||
          (size==8 && erasedCodeFields.count({type,i}))))return {type,i};
      return member(m.type,offset-start,depth+1);
    }
    return {0,0};
  }
  Field residence(Value *address,Instruction *use=nullptr) {
    auto raw=a.addressField(address,0,use);return member(raw.first,raw.second);
  }
  // A source pointer merge need not have one nominal record identity. Keep
  // every actual record on a read; choosing one or equating their layouts
  // would lose producers. This is not an objectType or write-authority fact.
  bool readObjectTypes(Value *value,std::set<unsigned> &out,
                       std::set<Value *> &active,unsigned depth,Instruction *use=nullptr) {
    value=value->stripPointerCastsAndAliases();
    if(depth>24 || !active.insert(value).second)return false;
    auto leave=make_scope_exit([&]{active.erase(value);});
    if(unsigned type=a.objectType(value)) {out.insert(type);return true;}
    if(auto *freeze=dyn_cast<FreezeInst>(value);freeze &&
        !a.freezePreservesInputs(freeze,nullptr))return false;
    // A retained declaration can describe an erased pointer's read domain
    // without supplying a nominal SSA pointee. Keep every exact BTF graph's
    // producers; shifted or disagreeing views cannot select a call field.
    // Ordinary pointer types and write authority stay unchanged.
    std::set<unsigned> records;
    for(auto *views:{&a.sourceViews,&a.effectSourceViews}) {
      auto found=views->find(value);if(found==views->end())continue;
      for(auto &view:found->second)if(a.viewApplies(view,use)) {
        if(view.offset)return false;
        records.insert(view.record);
      }
    }
    if(!records.empty()) {
      for(unsigned record:records) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!a.btf.sameGraph(*records.begin(),record,seen))return false;
      }
      out.insert(records.begin(),records.end());return true;
    }
    if(auto *phi=dyn_cast<PHINode>(value)) {
      if(!phi->getNumIncomingValues())return false;
      // Each incoming value is used on its own predecessor edge. A source
      // declaration there need not dominate the eventual read after the PHI.
      for(unsigned index=0;index<phi->getNumIncomingValues();++index)
        if(!readObjectTypes(phi->getIncomingValue(index),out,active,depth+1,
            phi->getIncomingBlock(index)->getTerminator()))return false;
      return true;
    }
    if(auto *select=dyn_cast<SelectInst>(value))
      return readObjectTypes(select->getTrueValue(),out,active,depth+1,use) &&
        readObjectTypes(select->getFalseValue(),out,active,depth+1,use);
    if(auto *freeze=dyn_cast<FreezeInst>(value))
      return a.freezePreservesInputs(freeze,nullptr) &&
        readObjectTypes(freeze->getOperand(0),out,active,depth+1,use);
    if(auto *load=dyn_cast<LoadInst>(value)) {
      if(!load->getType()->isPointerTy() || load->getType()->getPointerAddressSpace() ||
         a.m.getDataLayout().getTypeStoreSize(load->getType())!=8)return false;
      std::set<Analysis::Field> fields;
      if(!readAddressFields(load->getPointerOperand(),fields,active,depth+1,load))return false;
      for(auto field:fields) {
        auto *pointer=a.btf.type(a.btf.strip(a.atOffset(field.first,field.second)));
        unsigned type=pointer && btf_is_ptr(pointer) ? a.btf.strip(pointer->type) : 0;
        if(!type)return false;
        out.insert(type);
      }
      return !fields.empty();
    }
    return false;
  }
  bool readAddressFields(Value *address,std::set<Analysis::Field> &out,
                         std::set<Value *> &active,unsigned depth,Instruction *use) {
    if(depth>24 || a.conflictingLocal(address) || !a.recordAddressSafe(address))return false;
    auto exact=a.addressField(address,depth,use);
    if(exact.first) {out.insert(exact);return true;}
    int64_t offset=0;
    auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
    std::set<unsigned> records;
    if(!readObjectTypes(base,records,active,depth+1,use) || records.empty())return false;
    for(unsigned record:records) {
      if(!a.atOffset(record,offset))return false;
      out.insert(a.leafField(record,offset));
    }
    return true;
  }
  std::set<Field> readResidences(Value *address,Instruction *use) {
    std::set<Analysis::Field> raw;std::set<Value *> active;std::set<Field> out;
    if(!readAddressFields(address,raw,active,0,use))return {};
    for(auto field:raw) {
      auto slot=member(field.first,field.second);
      if(!slot.first)return {};
      out.insert(slot);
    }
    return out;
  }
  FieldInfo &info(Field field) {
    auto &r=fields[field];
    if(!r.prototype)r.prototype=codePrototype(btf_members(a.btf.type(field.first))[field.second].type);
    // Erased code storage has producers even without a callable BTF type.
    // Retain their values; a call signature cannot supply this missing
    // storage contract, nor certify the field's permitted target set.
    if(!r.prototype)r.unknown.insert("missing_btf_prototype");
    return r;
  }
  using Slots=std::map<uint64_t,std::set<Field>>;
  bool copiedSlots(unsigned type,uint64_t base,uint64_t begin,uint64_t end,
                   Slots &slots,bool zero=false,unsigned depth=0) {
    if(depth>24)return false;
    type=a.btf.strip(type);auto *t=a.btf.type(type);
    auto size=t ? btf__resolve_size(a.btf.data,type) : -1;
    if(size<0 || uint64_t(size)>UINT64_MAX-base)return false;
    if(base>=end || base+uint64_t(size)<=begin)return true;
    if(btf_is_array(t)) {
      auto *array=btf_array(t);auto bytes=btf__resolve_size(a.btf.data,array->type);
      if(bytes<=0 || !array->nelems)return false;
      uint64_t first=begin>base ? (begin-base)/bytes : 0;
      uint64_t last=std::min<uint64_t>(array->nelems,(end-base-1)/bytes+1);
      // Keep the same finite analysis discipline as value-flow discovery.
      if(last-first>4096)return false;
      for(uint64_t i=first;i<last;++i)
        if(!copiedSlots(array->type,base+i*bytes,begin,end,slots,zero,depth+1))return false;
      return true;
    }
    if(btf_is_struct(t) || btf_is_union(t)) {
      // NULL has the same representation under each native prototype. A
      // nonzero copy still needs one unambiguous source slot per position.
      if(btf_is_union(t) && !zero && containsCodeStorage(type))return false;
      for(unsigned i=0;i<btf_vlen(t);++i) {
        auto &member=btf_members(t)[i];uint64_t bit=btf_member_bit_offset(t,i);
        if(btf_member_bitfield_size(t,i))continue;
        if(bit%8 || bit/8>uint64_t(size))return false;
        uint64_t at=base+bit/8;
        auto extent=btf__resolve_size(a.btf.data,member.type);
        if(extent<0 || uint64_t(extent)>uint64_t(size)-bit/8)return false;
        if(at>=end || at+uint64_t(extent)<=begin)continue;
        // Exact erased slots carry values and NULL through the same
        // producer graph. Their absent prototype remains an obligation.
        if(codePrototype(member.type) || erasedCodeFields.count({type,i})) {
          if(extent!=8 || at<begin || at+8>end)return false;
          slots[at].insert({type,i});
        } else if(!copiedSlots(member.type,at,begin,end,slots,zero,depth+1))return false;
      }
      return true;
    }
    // Overlapping union views and erased code slots need a separate model.
    return !containsCodeStorage(type);
  }
  bool spanSlots(Value *address,uint64_t bytes,Instruction *use,Slots &slots,bool zero=false) {
    // Normalize positions to this access, not the native child address.
    // A containing view can expose the same nominal field at another byte
    // position; a field-name comparison would miss that additional write.
    return visitSpanDomains(address,bytes,0,use,[&](unsigned root,int64_t offset,uint64_t width) {
      auto size=btf__resolve_size(a.btf.data,root);Slots native;
      if(offset<0 || size<=0 || uint64_t(offset)>uint64_t(size) ||
         width>uint64_t(size)-uint64_t(offset) ||
         !copiedSlots(root,0,offset,uint64_t(offset)+width,native,zero))return false;
      for(auto &[at,fields]:native)slots[at-uint64_t(offset)].insert(fields.begin(),fields.end());
      return true;
    });
  }
  bool transferEffects(MemTransferInst *copy) {
    auto *length=dyn_cast<ConstantInt>(copy->getLength());
    if(!length || length->getValue().getActiveBits()>64)return false;
    uint64_t bytes=length->getZExtValue();if(!bytes)return false;
    Slots writes,reads;
    if(!spanSlots(copy->getRawDest(),bytes,copy,writes) ||
       !spanSlots(copy->getRawSource(),bytes,copy,reads) || writes.empty() || writes.size()!=reads.size())return false;
    std::vector<std::pair<Field,Field>> pairs;
    for(auto &[at,fields]:writes) {
      auto found=reads.find(at);
      if(fields.size()!=1 || found==reads.end() || found->second.size()!=1)return false;
      auto field=*fields.begin(),input=*found->second.begin();
      std::set<std::pair<unsigned,unsigned>> seen;
      unsigned outputPrototype=codePrototype(btf_members(a.btf.type(field.first))[field.second].type);
      unsigned inputPrototype=codePrototype(btf_members(a.btf.type(input.first))[input.second].type);
      // With no function type, only the identical nominal transport slot
      // establishes a copy edge. Equal byte layouts are insufficient.
      if(!outputPrototype || !inputPrototype) {
        if(field!=input)return false;
      } else if(!sameType(a.btf,outputPrototype,inputPrototype,seen))return false;
      pairs.push_back({field,input});
    }
    for(auto [field,input]:pairs) {
      auto &output=info(field);info(input);
      output.sources.push_back({nullptr,copy,nullptr,0,input,copy->getRawSource(),copy->getRawDest()});
      output.writers.insert(copy->getFunction());
    }
    transfers.emplace(copy,std::move(pairs));return true;
  }
  bool clearEffects(MemSetInst *clear) {
    // A full zeroed function-pointer slot produces NULL, including inside
    // an aggregate initialization. Partial slots and unknown byte patterns
    // still have unknown callback effects. Validate the entire span before
    // adding any producer, as for native record transfers.
    auto *value=dyn_cast<ConstantInt>(clear->getValue());
    auto *length=dyn_cast<ConstantInt>(clear->getLength());
    if(!value || !value->isZero() || !length || length->getValue().getActiveBits()>64)return false;
    uint64_t bytes=length->getZExtValue();if(!bytes)return false;
    Slots slots;
    if(!spanSlots(clear->getRawDest(),bytes,clear,slots,true) || slots.empty())return false;
    std::set<Field> written;
    auto *null=ConstantPointerNull::get(PointerType::getUnqual(a.m.getContext()));
    for(auto &[at,fields]:slots)for(auto field:fields) {
      if(!written.insert(field).second)continue;
      auto &output=info(field);
      output.sources.push_back({null,clear,nullptr,0,{0,0},nullptr,clear->getRawDest()});
      output.writers.insert(clear->getFunction());
    }
    clears.emplace(clear,std::move(written));return true;
  }
  std::string name(Field field) {
    auto *t=a.btf.type(field.first);
    return "struct "+a.btf.name(field.first)+"."+
      btf__name_by_offset(a.btf.data,btf_members(t)[field.second].name_off);
  }
  void initializer(GlobalVariable &g,Constant *v,Type *type,uint64_t offset,unsigned root,unsigned depth=0) {
    if(depth>24 || !type->isSized())return;
    if(auto *s=dyn_cast<StructType>(type)) {
      auto *layout=a.m.getDataLayout().getStructLayout(s);
      for(unsigned i=0;i<s->getNumElements();++i)if(auto *value=v->getAggregateElement(i))
        initializer(g,value,s->getElementType(i),offset+layout->getElementOffset(i),root,depth+1);
    } else if(auto *array=dyn_cast<ArrayType>(type)) {
      auto bytes=a.m.getDataLayout().getTypeAllocSize(array->getElementType());
      if(bytes.isScalable())return;
      // A zero array contributes the same NULL value to each nominal field.
      uint64_t count=isa<ConstantAggregateZero>(v) ? std::min<uint64_t>(1,array->getNumElements()) : array->getNumElements();
      for(uint64_t i=0;i<count;++i)if(auto *value=v->getAggregateElement(i))
        initializer(g,value,array->getElementType(),offset+i*bytes.getFixedValue(),root,depth+1);
    } else {
      auto field=member(root,offset);
      if(field.first)info(field).sources.push_back({v,nullptr,&g,offset});
    }
  }
  void locate(Value *v,std::set<Field> &out,std::set<Value *> &active,unsigned depth=0) {
    if(depth>24 || !active.insert(v).second)return;
    v=v->stripPointerCastsAndAliases();
    if(auto *load=dyn_cast<LoadInst>(v)) {
      auto fields=readResidences(load->getPointerOperand(),load);
      out.insert(fields.begin(),fields.end());
    }
    else if(auto *select=dyn_cast<SelectInst>(v)) {
      locate(select->getTrueValue(),out,active,depth+1);locate(select->getFalseValue(),out,active,depth+1);
    } else if(auto *phi=dyn_cast<PHINode>(v))for(auto &input:phi->incoming_values())locate(input,out,active,depth+1);
    else if(auto *freeze=dyn_cast<FreezeInst>(v))locate(freeze->getOperand(0),out,active,depth+1);
  }
  bool compatible(unsigned proto,FunctionType *type,CallingConv::ID convention,Function *target) {
    std::set<std::pair<unsigned,unsigned>> seen;
    return target->getFunctionType()==type && target->getCallingConv()==convention &&
      sameType(a.btf,proto,a.prototype(target),seen);
  }
  GlobalVariable *sourceObject(Value *address,const Analysis::CallContext *context,unsigned depth=0) {
    if(depth>24)return nullptr;
    for(auto *frame=context;frame;frame=frame->parent)
      if(frame->sourceObject)
        if(auto exact=a.constantAddress(address,context);exact.first)return exact.first;
    address=address->stripPointerCastsAndAliases();
    if(auto *global=dyn_cast<GlobalVariable>(address))return global;
    if(auto cpu=a.currentCpuSource(address))return cpu->object;
    if(auto *arg=dyn_cast<Argument>(address)) {
      if(auto *actual=context ? a.actualArgument(context->call,arg) : nullptr)
        return sourceObject(actual,context->parent,depth+1);
    }
    if(auto *gep=dyn_cast<GEPOperator>(address)) {
      APInt offset(a.m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
      if(gep->accumulateConstantOffset(a.m.getDataLayout(),offset))
        return sourceObject(gep->getPointerOperand(),context,depth+1);
    }
    return nullptr;
  }
  bool immutableLoad(LoadInst *load,const Analysis::CallContext *frame=nullptr) {
    if(load->isAtomic() || load->isVolatile())return false;
    // Object partitions enumerate possible residences; they do not establish
    // an actual caller value. Only real argument contexts prove this load.
    for(auto *context=frame;context;context=context->parent)
      if(context->sourceObject)return false;
    auto address=a.constantAddress(load->getPointerOperand(),frame);
    if(!address.first || !a.constantStorage(address.first))return false;
    auto *initial=a.initialAt(address.first,address.second);
    return initial && initial->getType()==load->getType();
  }
  bool loadFlow(LoadInst *load,Flow &flow,const Analysis::CallContext *frame,
                std::set<Residence> *dependencies,bool scoped) {
    auto fields=readResidences(load->getPointerOperand(),load);if(fields.empty())return false;
    // A definite immutable source object has its own initializer, even in a
    // getter's actual-argument context. Keep the original storage prototypes;
    // different mutable objects/writers do not change this source value.
    if(immutableLoad(load,frame)) {
      // An exact constant leaf already has ordinary value-flow semantics.
      // Do not replace that value with the erased field's open summary.
      for(auto field:fields)if(!info(field).prototype)return false;
      auto address=a.constantAddress(load->getPointerOperand(),frame);
      auto values=a.effectFlow(a.initialAt(address.first,address.second),frame);
      for(auto field:fields)for(auto *target:values.targets) {
        std::set<std::pair<unsigned,unsigned>> checked;
        if(!sameType(a.btf,info(field).prototype,a.prototype(target),checked))
          values.unknown.insert("btf_prototype_mismatch");
      }
      flow.targets.insert(values.targets.begin(),values.targets.end());
      flow.unknown.insert(values.unknown.begin(),values.unknown.end());flow.null|=values.null;
      if(a.recordFlows)flow.origins.push_back(json::Object{{"kind","immutable_field_initializer"},
        {"object",address.first->getName()},{"byte_offset",address.second}});
      return true;
    }
    // A nominal erased field supplements ordinary source value flow.
    // Its incomplete producer index must not discard positive callbacks
    // already found through registrations or another transport path.
    if(llvm::any_of(fields,[&](Field field){return !info(field).prototype;})) {
      auto retained=a.effectFlow(load,frame);
      flow.targets.insert(retained.targets.begin(),retained.targets.end());
      flow.unknown.insert(retained.unknown.begin(),retained.unknown.end());
      flow.null|=retained.null;
    }
    Analysis::ObjectAddresses addresses;
    bool partitioned=false;
    for(auto *context=frame;context;context=context->parent)partitioned |= bool(context->sourceObject);
    if(scoped && partitioned)addresses=a.objectAddresses(load->getPointerOperand(),frame);
    if(!addresses.objects.empty())flow.unknown.insert(addresses.unknown.begin(),addresses.unknown.end());
    std::set<GlobalVariable *> objects;
    if(!addresses.unknown.count("unmodeled_object_write"))
      for(auto [object,offset]:addresses.objects)objects.insert(object);
    if(objects.empty())objects.insert(scoped ? sourceObject(load->getPointerOperand(),frame) : nullptr);
    if(a.m.getDataLayout().getTypeStoreSize(load->getType())!=8) {
      flow.unknown.insert("partial_callback_load");return true;
    }
    unsigned prototype=0;
    for(auto field:fields)for(auto *object:objects) {
      Residence input{field,object};
      auto source=a.site(load);source["kind"]="field_effect";
      source["record"]=field.first;source["member"]=field.second;source["name"]=name(field);
      if(object)source["source_object"]=object->getName();
      if(a.recordFlows)flow.origins.push_back(std::move(source));
      unsigned current=info(field).prototype;std::set<std::pair<unsigned,unsigned>> checked;
      if(prototype && !sameType(a.btf,prototype,current,checked))
        flow.unknown.insert("btf_prototype_mismatch");
      prototype=current;
      if(dependencies)dependencies->insert(input);
      else {
        auto found=effects.find(input);
        // A report-only context not used by a producer keeps the conservative
        // nominal summary. It cannot silently lose an initializer or writer.
        auto &r=found==effects.end() ? effects.at({field,nullptr}) : found->second;
        flow.targets.insert(r.targets.begin(),r.targets.end());
        flow.unknown.insert(r.unknown.begin(),r.unknown.end());flow.null|=r.nullable;
      }
    }
    return true;
  }
  Flow sourceFlow(Value *v,std::set<Residence> *dependencies=nullptr,
                  const Analysis::CallContext *context=nullptr,bool scoped=true) {
    Analysis::LoadEffect loads=[&](LoadInst *load,Flow &flow,const Analysis::CallContext *frame) {
      return loadFlow(load,flow,frame,dependencies,scoped);
    };
    return a.effectFlow(v,context,&loads);
  }
  bool sourceNonNull(const Source &source) {
    if(!source.instruction || !source.value || !source.value->getType()->isPointerTy())return false;
    auto &dominance=a.sourceDominators[source.instruction->getFunction()];
    if(!dominance)dominance=std::make_unique<DominatorTree>(*source.instruction->getFunction());
    return isKnownNonZero(source.value,a.m.getDataLayout(),0,nullptr,source.instruction,dominance.get());
  }
  Flow sourceEffects(Source &source) {
    if(!source.instruction)return sourceValues(source,nullptr,nullptr);
    Flow out;std::set<Function *> path;unsigned count=0;
    a.contexts(source.instruction->getFunction(),path,count,[&](const Analysis::CallContext *context) {
      auto values=sourceValues(source,nullptr,context);
      if(sourceNonNull(source))values.null=false;
      out.targets.insert(values.targets.begin(),values.targets.end());
      out.unknown.insert(values.unknown.begin(),values.unknown.end());out.null|=values.null;
      for(auto &origin:values.origins)out.origins.push_back(std::move(origin));
    });
    return out;
  }
  json::Array producerSites(const FieldInfo &field) {
    // Freeze source statements before lowering changes stores, initializer
    // leaves or callback calls. This is evidence, not another target proof.
    json::Array rows;
    for(auto &source:field.sources) {
      auto row=source.instruction ? a.site(source.instruction) :
        json::Object{{"global",source.global->getName()},{"byte_offset",source.offset}};
      row["kind"]=source.copied.first ? "memory_transfer" :
        isa_and_nonnull<MemSetInst>(source.instruction) ? "memory_clear" :
        source.instruction ? "store" : "initializer";
      if(!source.instruction && source.value && !source.global->hasInitializer())
        row["kind"]="retained_initializer";
      if(!source.instruction && !source.value && !source.copied.first) {
        row["kind"]="unavailable_initializer";row.erase("byte_offset");
      }
      if(source.copied.first)row["source_field"]=json::Object{
        {"record",source.copied.first},{"member",source.copied.second},{"field",name(source.copied)}};
      if(source.destinationAddress)row["destination_address"]=a.operand(source.destinationAddress);
      if(source.copyAddress)row["source_address"]=a.operand(source.copyAddress);
      if(source.value) {
        row["value"]=a.operand(source.value);
        if(auto *definition=dyn_cast<Instruction>(source.value)) {
          auto origin=a.site(definition);origin["opcode"]=definition->getOpcodeName();
          if(auto *call=dyn_cast<CallBase>(definition))origin["callee"]=a.operand(call->getCalledOperand());
          json::Array inputs;
          for(auto &input:definition->operands())inputs.push_back(a.operand(input));
          origin["operands"]=std::move(inputs);row["value_definition"]=std::move(origin);
        }
      }
      rows.push_back(std::move(row));
    }
    return rows;
  }
  Flow sourceValues(Source &source,std::set<Residence> *dependencies,
                    const Analysis::CallContext *context) {
    if(!source.value && !source.copied.first) {
      Flow out;out.unknown.insert("unmapped_object_initializer");return out;
    }
    if(!source.copied.first)return sourceFlow(source.value,dependencies,context);
    Flow out;Residence input{source.copied,sourceObject(source.copyAddress,context)};
    if(dependencies)dependencies->insert(input);
    else {
      auto found=effects.find(input);
      auto &values=found==effects.end() ? effects.at({input.first,nullptr}) : found->second;
      out.targets=values.targets;out.unknown=values.unknown;out.null=values.nullable;
    }
    if(a.recordFlows) {
      auto row=a.site(source.instruction);row["kind"]="memory_transfer";
      row["name"]=name(input.first);
      if(input.second)row["source_object"]=input.second->getName();
      out.origins.push_back(std::move(row));
    }
    return out;
  }
  void retainRecordProducers() {
    // Read the original sources once: copying an already expanded row would
    // duplicate effects and make the result depend on native ID order.
    auto original=fields;
    for(auto &[field,out]:fields) {
      for(unsigned record:a.producerRecords(field.first)) {
        if(record==field.first)continue;
        auto found=original.find({record,field.second});if(found==original.end())continue;
        auto &input=found->second;
        for(auto &source:input.sources) {
          bool present=llvm::any_of(out.sources,[&](const Source &existing) {
            return existing.value==source.value && existing.instruction==source.instruction &&
              existing.global==source.global && existing.offset==source.offset &&
              existing.copied==source.copied && existing.copyAddress==source.copyAddress &&
              existing.destinationAddress==source.destinationAddress;
          });
          if(!present)out.sources.push_back(source);
        }
        out.writers.insert(input.writers.begin(),input.writers.end());
        out.unknown.insert(input.unknown.begin(),input.unknown.end());
      }
    }
  }
  void solveFields() {
    retainRecordProducers();
    // Discover object-scoped nodes before propagation. Unknown destinations
    // contribute to every possibly affected object, never just one object.
    std::set<Residence> pending,done;
    for(auto &[field,r]:fields) {
      pending.insert({field,nullptr});
      // A private registration/update wrapper can read a concrete object
      // only in its caller context. Seed those objects before propagation;
      // a late nominal fallback would mix unrelated stored functions.
      for(auto &source:r.sources)if(!source.instruction && source.global)
        pending.insert({field,source.global});
    }
    // Call value flows and report rows can also read a concrete object.
    for(auto &f:a.m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
      for(auto field:readResidences(load->getPointerOperand(),load))
        pending.insert({field,sourceObject(load->getPointerOperand(),nullptr)});
    }
    while(!pending.empty()) {
      auto node=*pending.begin();pending.erase(pending.begin());if(!done.insert(node).second)continue;
      auto &out=effects[node];auto &r=info(node.first);out.unknown=r.unknown;
      if(node.second) {
        bool initialized=false;
        for(auto &source:r.sources)initialized |= !source.instruction && source.value && source.global==node.second;
        if(!initialized)out.unknown.insert("unmapped_object_initializer");
      }
      for(auto &source:r.sources) {
        auto seed=[&](const Analysis::CallContext *context) {
          GlobalVariable *destination=source.global;
          if(auto *store=dyn_cast_or_null<StoreInst>(source.instruction))
            destination=sourceObject(store->getPointerOperand(),context);
          if(source.destinationAddress)destination=sourceObject(source.destinationAddress,context);
          // Atomic destinations stay conservative when not an initializer.
          if(node.second && destination && node.second!=destination)return;
          std::set<Residence> dependencies;
          auto values=sourceValues(source,&dependencies,context);
          bool nonnull=sourceNonNull(source);
          out.dependencies.insert(dependencies.begin(),dependencies.end());
          if(!nonnull)out.nullableDependencies.insert(dependencies.begin(),dependencies.end());
          out.targets.insert(values.targets.begin(),values.targets.end());
          out.nullable|=values.null && !nonnull;out.unknown.insert(values.unknown.begin(),values.unknown.end());
        };
        if(source.instruction) {
          std::set<Function *> path;unsigned count=0;
          a.contexts(source.instruction->getFunction(),path,count,seed);
        } else seed(nullptr);
      }
      for(auto input:out.dependencies)if(!done.count(input))pending.insert(input);
    }
    std::map<Residence,std::set<Residence>> users;std::set<Residence> work;
    for(auto &[node,r]:effects){work.insert(node);for(auto input:r.dependencies)users[input].insert(node);}
    while(!work.empty()) {
      auto node=*work.begin();work.erase(work.begin());auto &input=effects.at(node);
      for(auto *target:input.targets) {
        std::set<std::pair<unsigned,unsigned>> seen;
        unsigned prototype=info(node.first).prototype;
        if(prototype && !sameType(a.btf,prototype,a.prototype(target),seen))
          input.unknown.insert("btf_prototype_mismatch");
      }
      for(auto user:users[node]) {
        auto &out=effects.at(user);auto beforeTargets=out.targets.size(),beforeUnknown=out.unknown.size();
        bool beforeNull=out.nullable;
        out.targets.insert(input.targets.begin(),input.targets.end());
        out.unknown.insert(input.unknown.begin(),input.unknown.end());
        out.nullable|=input.nullable && out.nullableDependencies.count(node);
        if(beforeTargets!=out.targets.size() || beforeUnknown!=out.unknown.size() || beforeNull!=out.nullable)work.insert(user);
      }
    }
    for(auto &[field,r]:fields) {
      auto &whole=effects.at({field,nullptr});
      r.targets=whole.targets;r.unknown=whole.unknown;r.nullable=whole.nullable;
      for(auto input:whole.dependencies)r.dependencies.insert(input.first);
      if(r.targets.empty())r.unknown.insert("no_function_targets");
      for(auto *target:r.targets) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(r.prototype && !sameType(a.btf,r.prototype,a.prototype(target),seen))
          r.unknown.insert("btf_prototype_mismatch");
      }
    }
  }
  void discover() {
    // A lazy definition is not a declaration, but its stores and calls have
    // not been read. Positive producers in the materialized subset cannot
    // close the image's source effect ledger. Keep diagnostics useful without
    // publishing a complete binding from that partial source scan.
    unmaterializedBodies=0;
    for(auto &f:a.m)if(f.isMaterializable())++unmaterializedBodies;
    // Ordinary private slots still have indexed IR uses. A decoded assembly
    // write to a fully proved data span cannot reach their callable storage.
    // Refine only after erased-code origins and complete native footprints
    // are available; unresolved streams and module assembly keep the gate.
    if(a.registeredObjects.assemblyWrites && !unmaterializedBodies &&
       a.m.getModuleInlineAsm().empty()) {
      bool dataOnly=true;
      for(auto &owner:a.m)for(auto &instruction:instructions(owner))
        if(auto *call=dyn_cast<CallBase>(&instruction);call && call->isInlineAsm()) {
          if(!resolvedAssembly(call) && !loweredMemory(call) && !loweredCpuMemory(call) &&
             !ebpfos::readOnlyKoperation(*call)) {dataOnly=false;continue;}
          auto memory=callEffects(call);
          if(memory.writes || memory.unknownWrites)dataOnly=false;
        }
      if(dataOnly) {
        a.registeredObjects.assemblyWrites=false;
        for(auto &[global,table]:a.callbackTables)if(table.indexedStorage) {
          table.closedStorage=true;
          table.values.unknown.erase("unclosed_callback_storage");
        }
        // Constructor producer queries may have cached this conservative
        // assembly obligation. Other source uncertainty stays in the tables.
        a.flows.clear();
      }
    }
    for(auto &g:a.m.globals())if(ebpfos::cpuSelectionSymbol(g)) {
      // The producer exposes this template as a symbol declaration. Its
      // original initializer remains a source effect, not runtime storage.
      // Without it, retain the conservative missing-initializer record.
      unsigned root=a.objectType(&g);auto bytes=root ? btf__resolve_size(a.btf.data,root) : -1;
      if(auto *value=ebpfos::cpuSelectionInitializer(g);value && a.cpuTemplateType(&g)) {
        initializer(g,value,g.getValueType(),0,root);continue;
      }
      std::set<Field> affected;
      if(bytes>0 && codeSpanFields(root,0,bytes,affected))
        for(auto field:affected)info(field).sources.push_back({nullptr,nullptr,&g,0});
    }
    for(auto &g:a.m.globals())if(g.hasInitializer() && !g.getName().starts_with("llvm.")) {
      auto root=a.objectType(&g);
      if(root)initializer(g,g.getInitializer(),g.getValueType(),0,root);
    }
    for(auto &f:a.m)for(auto &i:instructions(f)) {
      if(auto *load=dyn_cast<LoadInst>(&i))
        for(auto field:readResidences(load->getPointerOperand(),load))info(field);
      Value *value=nullptr,*address=nullptr;
      if(auto *store=dyn_cast<StoreInst>(&i)){value=store->getValueOperand();address=store->getPointerOperand();}
      if(auto *store=dyn_cast<AtomicRMWInst>(&i)){value=store->getValOperand();address=store->getPointerOperand();}
      if(auto *store=dyn_cast<AtomicCmpXchgInst>(&i)){value=store->getNewValOperand();address=store->getPointerOperand();}
      if(address) {
        auto field=residence(address,&i);
        if(field.first && !info(field).prototype) {
          auto &r=info(field);r.sources.push_back({value,&i,nullptr,0});r.writers.insert(&f);
          if(a.m.getDataLayout().getTypeStoreSize(value->getType())!=8)r.unknown.insert("partial_callback_store");
          // A residence retains positive values; it is not a complete
          // write-span proof. Keep the ordinary bounds/parent-view checks
          // before excluding this erased write from unrelated fields.
        }
        if(field.first && info(field).prototype){auto &r=info(field);r.sources.push_back({value,&i,nullptr,0});r.writers.insert(&f);
          if(a.m.getDataLayout().getTypeStoreSize(value->getType())!=8)r.unknown.insert("partial_callback_store");}
        else if(auto *global=a.callbackTable(address);global &&
                (a.callbackTables.at(global).closedStorage ||
                 a.m.getDataLayout().getTypeStoreSize(value->getType())==8)) {
          // Complete writes to an exact scalar global have that destination,
          // even when other writers of the global are unresolved. Its own
          // producer summary stays open; do not poison unrelated fields.
          if(!a.callbackTables.at(global).closedStorage) {
            auto row=a.site(&i);row["global"]=global->getName();row["bytes"]=8;
            row["prototype"]=a.callbackTables.at(global).prototype;
            row["value"]=a.operand(value);row["closed"]=false;
            globalWrites.push_back(std::move(row));
          }
        } else if(privateDataAccess(address,value->getType())) {
          ++privateDataWrites;
        } else {
          if(nonCodeAccess(address,value->getType(),&i)){++nonCodeWrites;++dataEffectOwners[&f][0];}
          else {
            int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(address,offset,a.m.getDataLayout());
            unsigned root=a.objectType(base);auto *t=a.btf.type(a.btf.strip(root));
            auto r=a.site(&i);r["address"]=a.operand(address);r["value"]=a.operand(value);
            r["btf_object"]=root;r["reason"]=t ? "unmapped_code_residence" : "erased_pointer_store";
            auto bytes=a.m.getDataLayout().getTypeStoreSize(value->getType());
            if(bytes.isScalable() || !scopeUnknownWrite(address,bytes.getFixedValue(),&i,r)) {
              unattributedWrites.push_back(std::move(r));opaqueWrites=true;
            }
          }
        }
      }
      if(auto *copy=dyn_cast<MemIntrinsic>(&i)) {
        if(!callEffects(copy).writes){++dataIntrinsicWrites;++dataEffectOwners[&f][2];}
        else if(auto *transfer=dyn_cast<MemTransferInst>(copy);transfer && transferEffects(transfer)) {
          // Full source callback slots are producers, not unknown byte writes.
        }
        else if(auto *clear=dyn_cast<MemSetInst>(copy);clear && clearEffects(clear)) {
          // A complete zeroed code slot is a NULL producer of that field.
        }
        else {
          auto r=a.site(copy);r["address"]=a.operand(copy->getRawDest());r["reason"]="memory_intrinsic";
          auto bytes=memoryLengthBound(copy);
          if(!bytes || !scopeUnknownWrite(copy->getRawDest(),*bytes,copy,r)) {
            unattributedWrites.push_back(std::move(r));opaqueWrites=true;
          }
        }
      }
      if(auto *c=dyn_cast<CallBase>(&i)) {
        if(int reg=registerEffect(c);reg>=0)++registerEffectOwners[&f][reg];
        // Unavailable code and assembly can write callback storage too. A
        // lifetime/debug intrinsic does not change the stored source value.
        bool opaque=opaqueCall(c) && !transfers.count(dyn_cast<MemTransferInst>(c)) &&
          !clears.count(dyn_cast<MemSetInst>(c));
        auto memory=callEffects(c);
        if(loweredCpuMemory(c) && !memory.writes)++cpuDataWrites;
        if(auto bytes=varargsExtent(c)) {
          if(!*bytes)++varargsNoMemory;
          else if(!memory.writes)++varargsDataWrites;
        }
        if(c->isInlineAsm() && !ebpfos::readOnlyKoperation(*c) && !loweredMemory(c) &&
           !loweredCpuMemory(c) && ebpfos::assemblyMemoryEffectsEligible(*c))
          // Source-effect contracts can answer callEffects without decoding
          // assembly. Those calls have no MC cache entry to count here.
          if(auto found=assemblyEffects.find(c);found!=assemblyEffects.end() && found->second) {
            auto &summary=found->second;
            if(summary->reads && !memory.reads)++assemblyDataOwners[&f][0];
            if(summary->writes && !memory.writes)++assemblyDataOwners[&f][1];
            if(summary->writes){++assemblyWrites;++assemblyEffectOwners[&f][2];}
            else if(summary->reads){++assemblyReadOnly;++assemblyEffectOwners[&f][1];}
            else {++assemblyNoMemory;++assemblyEffectOwners[&f][0];}
          }
        if(opaque && memory.reads)opaqueReads=true;
        if(opaque && memory.writes && !isa<MemIntrinsic>(c)) {
          auto r=a.site(c);r["reason"]="opaque_call_memory_effect";
          r["callee"]=a.operand(c->getCalledOperand());
          auto bytes=varargsExtent(c);
          bool scoped=bytes && *bytes && scopeUnknownWrite(c->getArgOperand(0),*bytes,c,r);
          if(!scoped)if(auto memory=loweredMemory(c))
            scoped=scopeUnknownWrite(memory->first,memory->second.bytes,c,r);
          if(!scoped)if(auto memory=loweredCpuMemory(c))
            scoped=scopeUnknownWrite(memory->first,memory->bytes,c,r);
          if(!scoped && !scopeAssemblyWrite(c,r)) {
            unattributedWrites.push_back(std::move(r));opaqueWrites=true;
          }
        }
        if(!c->isInlineAsm() && !function(c->getCalledOperand()) && !ebpfos::cpuSelectionSource(*c) &&
            !ebpfos::stockScalarHelperRead(*c)) {
          Site s{c,{},{},0,{},false};std::set<Value *> active;locate(c->getCalledOperand(),s.fields,active);
          for(auto field:s.fields)info(field);
          sites.push_back(std::move(s));
        }
        if(auto *callee=function(c->getCalledOperand()))if(auto *p=a.btf.type(a.prototype(callee)))
          if(btf_is_func_proto(p))for(unsigned index=0;index<c->arg_size() && index<callee->arg_size();++index) {
            int parameter=a.sourceParameter(callee->getArg(index));
            if(parameter>=0)if(unsigned proto=codePrototype(btf_params(p)[parameter].type)) {
              auto r=a.site(c);r["interface"]=callee->getName();r["argument"]=index;
              r["source_argument"]=parameter;r["prototype"]=a.protoJSON(proto);
              r["value"]=a.flowJSON(c->getArgOperand(index));
              r["targets"]=targets(proto,a.flow(c->getArgOperand(index)).targets);
              r["effect_ledger_closed"]=false;registrations.push_back(std::move(r));
            }
          }
      }
    }
    solveFields();
    // An unresolved callee can itself read or write any escaped/global
    // callback slot. Its observed store sites are not an exhaustive effect.
    for(auto &s:sites) {
      auto values=sourceFlow(s.call->getCalledOperand(),nullptr,nullptr,false);
      auto unknown=values.unknown;
      auto *load=dyn_cast<LoadInst>(s.call->getCalledOperand()->stripPointerCastsAndAliases());
      if(load && s.fields.size()==1 && !immutableLoad(load)) {
        auto &r=info(*s.fields.begin());
        if(r.prototype){values.targets=r.targets;unknown=r.unknown;}
        else {values.targets.insert(r.targets.begin(),r.targets.end());
          unknown.insert(r.unknown.begin(),r.unknown.end());}
      }
      bool opaque=!unknown.empty() || values.targets.empty();
      for(auto *target:values.targets)opaque |= target->isDeclaration();
      auto memory=callEffects(s.call);
      if(opaque && memory.reads)opaqueReads=true;
      if(opaque && memory.writes) {
        auto r=a.site(s.call);r["reason"]="opaque_indirect_memory_effect";
        r["callee"]=a.operand(s.call->getCalledOperand());
        unattributedWrites.push_back(std::move(r));opaqueWrites=true;
      }
    }
    if(opaqueWrites || unmaterializedBodies) {
      auto reason=opaqueWrites ? "unattributed_memory_writes" : "unmaterialized_source_effects";
      for(auto &[field,r]:fields)r.unknown.insert(reason);
      for(auto &[node,r]:effects)r.unknown.insert(reason);
    }
    for(auto &s:sites) {
      std::set<Value *> active;locate(s.call->getCalledOperand(),s.fields,active);
      s.values=sourceFlow(s.call->getCalledOperand(),nullptr,nullptr,false);
      // A single direct field load uses the nominal field's whole target
      // set. Mixed PHI/select/value flows retain their own unresolved paths.
      auto *load=dyn_cast<LoadInst>(s.call->getCalledOperand()->stripPointerCastsAndAliases());
      if(load && s.fields.size()==1 && !immutableLoad(load)) {
        auto &r=info(*s.fields.begin());s.prototype=r.prototype;s.unknown=r.unknown;
        if(r.prototype){s.values.targets=r.targets;s.values.null=r.nullable;}
        else {
          s.values.targets.insert(r.targets.begin(),r.targets.end());s.values.null|=r.nullable;
          s.unknown.insert(s.values.unknown.begin(),s.values.unknown.end());
        }
      } else {
        s.unknown=s.values.unknown;
        if(load && s.fields.size()==1 && immutableLoad(load))s.prototype=info(*s.fields.begin()).prototype;
        for(auto *target:s.values.targets) {
          unsigned p=a.prototype(target);
          if(!s.prototype)s.prototype=p;
          else {std::set<std::pair<unsigned,unsigned>> seen;
            if(!sameType(a.btf,s.prototype,p,seen))s.unknown.insert("btf_prototype_mismatch");}
        }
      }
      if(!s.prototype)s.unknown.insert("missing_btf_prototype");
      if(unmaterializedBodies)s.unknown.insert("unmaterialized_source_effects");
      if(s.values.targets.empty())s.unknown.insert("no_function_targets");
      for(auto *target:s.values.targets)if(!compatible(s.prototype,s.call->getFunctionType(),s.call->getCallingConv(),target))
        s.unknown.insert("call_prototype_mismatch");
      s.closed=s.unknown.empty();
    }
  }
  json::Array targets(unsigned proto,const std::set<Function *> &functions,CallBase *call=nullptr) {
    json::Array rows;
    for(auto *f:functions) {
      std::set<std::pair<unsigned,unsigned>> seen;
      rows.push_back(json::Object{{"function",f->getName()},{"btf_prototype",a.prototype(f)},
        {"btf_compatible",sameType(a.btf,proto,a.prototype(f),seen)},
        {"ir_compatible",call ? json::Value(f->getFunctionType()==call->getFunctionType() &&
          f->getCallingConv()==call->getCallingConv()) : json::Value(nullptr)},
        {"body_available",!f->isDeclaration() && !f->isMaterializable()}});
    }
    return rows;
  }
  json::Array assemblyBodyCallRows() {
    json::Array rows;
    for(auto &[call,callee]:assemblyBodyCalls)if(callee) {
      auto row=a.site(call);row["callee"]=callee->getName();
      row["prototype"]=a.protoJSON(a.prototype(callee));
      row["body_effects_recorded"]=true;rows.push_back(std::move(row));
    }
    return rows;
  }
  json::Object report() {
    json::Array fieldRows,callRows,objectRows;
    for(auto &[field,r]:fields) {
      json::Array sources,dependencies;std::set<std::string> writers;
      for(auto &s:r.sources) {
        auto row=s.instruction ? a.site(s.instruction) : json::Object{{"global",s.global->getName()},{"byte_offset",s.offset}};
        row["kind"]=s.copied.first ? "memory_transfer" :
          isa_and_nonnull<MemSetInst>(s.instruction) ? "memory_clear" : s.instruction ? "store" : "initializer";
        row["value"]=a.flowJSON(s.value ? s.value : s.copyAddress,sourceEffects(s));sources.push_back(std::move(row));
      }
      for(auto *writer:r.writers)writers.insert(writer->getName().str());
      for(auto input:r.dependencies)dependencies.push_back(json::Object{{"record",input.first},{"member",input.second},{"name",name(input)}});
      fieldRows.push_back(json::Object{{"record",field.first},{"member",field.second},{"name",name(field)},
        {"prototype",a.protoJSON(r.prototype)},{"targets",targets(r.prototype,r.targets)},
        {"closed",r.unknown.empty()},{"nullable",r.nullable},{"unknown",strings(r.unknown)},
        {"sources",std::move(sources)},{"writers",strings(writers)},{"dependencies",std::move(dependencies)}});
    }
    for(auto &[node,r]:effects)if(node.second) {
      json::Array dependencies;auto unknown=r.unknown;
      if(opaqueWrites)unknown.insert("unattributed_memory_writes");
      for(auto input:r.dependencies) {
        json::Object row{{"record",input.first.first},{"member",input.first.second},{"name",name(input.first)}};
        if(input.second)row["source_object"]=input.second->getName();dependencies.push_back(std::move(row));
      }
      objectRows.push_back(json::Object{{"record",node.first.first},{"member",node.first.second},
        {"name",name(node.first)},{"source_object",node.second->getName()},
        {"targets",targets(info(node.first).prototype,r.targets)},{"closed",unknown.empty()},
        {"nullable",r.nullable},{"unknown",strings(unknown)},{"dependencies",std::move(dependencies)}});
    }
    for(auto &s:sites) {
      auto row=a.site(s.call);json::Array origins;
      for(auto field:s.fields)origins.push_back(json::Object{{"record",field.first},{"member",field.second},{"name",name(field)}});
      row["fields"]=std::move(origins);row["value_flow"]=a.flowJSON(s.call->getCalledOperand(),s.values);
      row["prototype"]=a.protoJSON(s.prototype);row["ir_prototype"]=spelling(s.call->getFunctionType());
      row["targets"]=targets(s.prototype,s.values.targets,s.call);row["closed"]=s.closed;
      row["nullable"]=s.values.null;row["unknown"]=strings(s.unknown);callRows.push_back(std::move(row));
    }
    return json::Object{{"schema",1},{"llvm",LLVM_VERSION_STRING},
      {"source_bodies_unmaterialized",unmaterializedBodies},{"fields",std::move(fieldRows)},
      {"object_effects",std::move(objectRows)},
      {"calls",std::move(callRows)},{"callback_arguments",std::move(registrations)},
      {"assembly_body_calls",assemblyBodyCallRows()},
      {"scoped_unknown_writes",std::move(scopedWrites)},
      {"global_callback_writes",std::move(globalWrites)},
      {"unattributed_writes",std::move(unattributedWrites)}};
  }
};
struct IndirectDiscovery:PassInfoMixin<IndirectDiscovery> {
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    const char *btf=std::getenv("EBPFOS_STATIC_CALL_BTF"),*path=std::getenv("EBPFOS_INDIRECT_OUT");
    if(!btf || !path)report_fatal_error("indirect discovery needs source BTF and EBPFOS_INDIRECT_OUT");
    Analysis source(m,btf);IndirectAnalysis analysis(source);analysis.discover();
    std::error_code error;raw_fd_ostream out(path,error);if(error)report_fatal_error("cannot write indirect report");
    out<<formatv("{0:2}\n",json::Value(analysis.report()));return PreservedAnalyses::all();
  }
};
