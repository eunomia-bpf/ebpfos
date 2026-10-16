// SPDX-License-Identifier: GPL-2.0-only
// All selected type-recovery sites, with restored source/ABI mutations.
// These are LLVM checks, not kernel admission or execution.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=4 && argc!=5 && argc!=6)return 2;
  bool requireWhole=argc==6 && StringRef(argv[5])=="require-whole";
  bool requireMerge=argc==6 && StringRef(argv[5])=="require-merge";
  bool requireIndex=argc==6 && StringRef(argv[5])=="require-index";
  bool requireLayout=argc==6 && StringRef(argv[5])=="require-layout";
  bool requireAffine=argc==6 && StringRef(argv[5])=="require-affine";
  bool requireFragment=argc==6 && StringRef(argv[5])=="require-fragment";
  bool requireSymbol=argc==6 && StringRef(argv[5])=="require-symbol";
  bool requireAlternatives=argc==6 && StringRef(argv[5])=="require-alternatives";
  bool requireStorage=argc==6 && StringRef(argv[5])=="require-storage";
  bool requireDecay=argc==6 && StringRef(argv[5])=="require-decay";
  bool requireUnion=argc==6 && StringRef(argv[5])=="require-union";
  if(argc==6 && !requireWhole && !requireMerge && !requireIndex && !requireLayout && !requireAffine && !requireFragment && !requireSymbol && !requireAlternatives && !requireStorage && !requireDecay && !requireUnion)return 2;
  LLVMContext c;SMDiagnostic error;auto module=getLazyIRFileModule(argv[1],error,c,true);
  if(!module)return 2;
  if(auto e=module->materializeMetadata()){errs()<<toString(std::move(e));return 2;}
  std::ifstream names(argv[3]);std::string name;SmallVector<Function *> group;
  while(std::getline(names,name)) {
    auto *f=module->getFunction(name);if(!f)return 2;
    if(auto e=f->materialize()){errs()<<toString(std::move(e));return 2;}group.push_back(f);
  }
  Analysis source(*module,argv[2],false);CheckedPrototypeValues values(source);
  // Optional function/ordinal manifest selects every newly recovered site in
  // a whole cause group, including functions with other, still refused calls.
  std::set<std::pair<std::string,unsigned>> selected;
  if(argc>=5) {
    std::ifstream manifest(argv[4]);std::string function;unsigned ordinal;
    if(!manifest)return 2;
    while(manifest>>function>>ordinal)if(!selected.insert({function,ordinal}).second)return 2;
    if(selected.empty())return 2;
  }
  SmallVector<CallInst *> sites;
  for(auto *f:group) {
    unsigned ordinal=0;
    for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
      if(!call->isInlineAsm() && !function(call->getCalledOperand()) &&
         !ebpfos::cpuSelectionSource(*call) && !ebpfos::stockScalarHelperRead(*call)) {
        bool chosen=argc>=5 ? selected.erase({f->getName().str(),ordinal}) : !source.sourceCallPrototype(call,0);
        ++ordinal;if(chosen)sites.push_back(call);
      }
  }
  if(!selected.empty())return 2;
  if(requireUnion) {
    unsigned controls=0;DIBuilder debug(*module);
    auto require=[&](bool condition){++controls;if(!condition)report_fatal_error("callback union control failed");};
    for(auto *call:sites) {
      require(!values.get(call));auto choices=values.unionAlternatives(call);require(choices.size()==2);
      require(!values.samePrototype(choices[0],choices[1]));
      auto *physical=call->getFunctionType();
      call->mutateFunctionType(FunctionType::get(Type::getInt64Ty(c),physical->params(),false));
      {CheckedPrototypeValues changed(source);require(changed.unionAlternatives(call).empty());}
      call->mutateFunctionType(physical);
      auto *target=call->getCalledOperand();call->setCalledOperand(PoisonValue::get(target->getType()));
      {CheckedPrototypeValues changed(source);require(changed.unionAlternatives(call).empty());}
      call->setCalledOperand(target);
      SmallVector<Value *,8> args;for(auto &arg:call->args())args.push_back(arg.get());
      SmallVector<Value *,1> inputs{ConstantInt::get(Type::getInt32Ty(c),7)};
      OperandBundleDef bundle("kcfi",inputs);
      auto *checked=CallInst::Create(physical,target,args,{bundle},"",call);
      {CheckedPrototypeValues changed(source);require(changed.unionAlternatives(checked).empty());}
      checked->eraseFromParent();
      auto declarations=values.debugPointers.unionSignatures(target,call);require(declarations.size()==2);
      auto *scope=call->getFunction()->getSubprogram();
      auto *variable=debug.createAutoVariable(scope,"independent_callback",scope->getFile(),1,*declarations.begin());
      auto *definition=debug.insertDbgValueIntrinsic(target,variable,debug.createExpression(),call->getDebugLoc(),call);
      {CheckedPrototypeValues changed(source);require(changed.unionAlternatives(call).empty());}
      definition->eraseFromParent();
      // Same-sized physical layouts and unknown union members do not supply
      // a declaration of two callable alternatives.
      SmallVector<Metadata *,2> members;
      for(auto *type:declarations)members.push_back(debug.createMemberType(scope,"member",scope->getFile(),1,
        64,64,0,DINode::FlagZero,type));
      auto *structure=debug.createStructType(scope,"separate_cells",scope->getFile(),1,128,64,
        DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
      std::set<DIType *> result;require(!values.debugPointers.callbackUnion(structure,0,result));
      auto *oversized=debug.createUnionType(scope,"oversized_union",scope->getFile(),1,128,64,
        DINode::FlagZero,debug.getOrCreateArray(members));
      require(!values.debugPointers.callbackUnion(oversized,0,result));
      members.push_back(debug.createMemberType(scope,"untyped",scope->getFile(),1,64,64,0,
        DINode::FlagZero,debug.createPointerType(nullptr,64)));
      auto *unknown=debug.createUnionType(scope,"unknown_union",scope->getFile(),1,64,64,
        DINode::FlagZero,debug.getOrCreateArray(members));
      require(!values.debugPointers.callbackUnion(unknown,0,result));
      {CheckedPrototypeValues restored(source);require(restored.unionAlternatives(call)==choices);}
      require(!verifyFunction(*call->getFunction(),&errs()));
    }
    debug.finalize();
    outs()<<json::Value(json::Object{{"union_sites",int64_t(sites.size())},{"controls",controls},
      {"admitted",0},{"kvm",false}})<<'\n';return 0;
  }
  unsigned controls=0,recovered=0,erased=0,independent=0,conflicts=0,sameABIConflicts=0,killedControls=0,lateControls=0,shiftedControls=0,wholeConstraints=0,unknownEdges=0,mergeGroups=0;json::Array rows;
  unsigned strideRefusals=0,indexGroups=0,globalRefusals=0,globalFragments=0;
  unsigned layoutRefusals=0,layoutGroups=0,sameStrideConflicts=0;
  unsigned affineGroups=0,displacementRefusals=0,unseededCycles=0;
  unsigned fragmentGroups=0,invalidFragments=0,fragmentConflicts=0;
  unsigned symbolGroups=0,symbolRefusals=0,lazyPreserved=0;
  unsigned alternativeGroups=0,independentABIConflicts=0,alternativeConflicts=0;
  unsigned storageGroups=0,storageRefusals=0,arraySubobjectGroups=0,multidimensionalGroups=0;
  unsigned decayGroups=0,decayRefusals=0;
  CallInst *checking=nullptr;StringRef stage="initial";
  auto require=[&](bool condition) {
    ++controls;
    if(!condition) {errs()<<"source-type control "<<controls<<" failed after "<<recovered<<" recovered sites: "<<checking->getFunction()->getName()<<" "<<stage<<"\n";
      report_fatal_error("checked source-type control failed");}
  };
  for(auto *call:sites) {
    checking=call;stage="source facts";
    auto *f=call->getFunction();SmallVector<unsigned> before;
    for(auto &arg:f->args())before.push_back(source.objectType(&arg));
    unsigned proto=values.get(call);require(proto);++recovered;
    for(auto &arg:f->args())require(before[arg.getArgNo()]==source.objectType(&arg));
    require(!source.sourceCallPrototype(call,0));
    auto row=source.site(call);row["prototype"]=proto;rows.push_back(std::move(row));
    if(requireDecay) {
      stage="complete decayed array";
      auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCastsAndAliases());
      auto *gep=load ? dyn_cast<GetElementPtrInst>(load->getPointerOperand()) : nullptr;
      auto *global=gep ? dyn_cast<GlobalVariable>(gep->getPointerOperand()->stripPointerCastsAndAliases()) : nullptr;
      require(global && gep->getSourceElementType()->isStructTy() && !gep->hasAllConstantIndices());
      ++decayGroups;
      auto *physical=gep->getSourceElementType();auto *leading=gep->getOperand(1);
      for(int64_t index:{int64_t(-1),INT64_MAX}) {
        gep->setOperand(1,ConstantInt::getSigned(leading->getType(),index));
        CheckedPrototypeValues outside(source);require(!outside.get(call));++decayRefusals;
      }
      gep->setOperand(1,leading);
      auto bytes=module->getDataLayout().getTypeAllocSize(physical).getFixedValue();
      SmallVector<Type *,8> wrongFields(cast<StructType>(physical)->getNumElements(),
                                      ArrayType::get(Type::getInt8Ty(c),bytes+8));
      gep->setSourceElementType(StructType::get(c,wrongFields));
      {CheckedPrototypeValues wrongStride(source);require(!wrongStride.get(call));++decayRefusals;}
      gep->setSourceElementType(physical);
      auto *descriptions=global->getMetadata(LLVMContext::MD_dbg);require(descriptions);
      global->setMetadata(LLVMContext::MD_dbg,nullptr);
      {CheckedPrototypeValues undeclared(source);require(!undeclared.get(call));++decayRefusals;}
      global->setMetadata(LLVMContext::MD_dbg,descriptions);
      // Exercise the shared complete-dimension validator with two equal-size
      // row layouts, missing/negative extents, nonzero lower bounds and overflow.
      CheckedDebugPointers projection(source);DIBuilder builder(*module);
      auto *word=builder.createBasicType("array_control_word",64,dwarf::DW_ATE_unsigned);
      auto dimension=[&](Metadata *first,Metadata *second,uint64_t bits,
                         bool expected,uint64_t expectedCount=0,uint64_t expectedInner=0) {
        SmallVector<Metadata *,2> ranges{first};if(second)ranges.push_back(second);
        auto *array=builder.createArrayType(bits,64,word,builder.getOrCreateArray(ranges));
        uint64_t count=0,inner=0;bool valid=projection.arrayDimension(array,0,count,inner);
        require(valid==expected);if(valid)require(count==expectedCount && inner==expectedInner);
      };
      dimension(builder.getOrCreateSubrange(0,3),builder.getOrCreateSubrange(0,5),960,true,3,320);
      dimension(builder.getOrCreateSubrange(0,5),builder.getOrCreateSubrange(0,3),960,true,5,192);
      dimension(builder.getOrCreateSubrange(1,3),nullptr,192,false);
      dimension(builder.getOrCreateSubrange(0,-1),nullptr,192,false);
      dimension(builder.getOrCreateSubrange(0,int64_t(0)),nullptr,0,false);
      dimension(builder.getOrCreateSubrange(0,INT64_MAX),nullptr,64,false);
      dimension(builder.getOrCreateSubrange(0,3),nullptr,256,false);
      // An invalid decayed array must not fall through the record-first-field
      // rule merely because its first element starts at byte zero.
      // Reuse the actual callback-bearing record as the array element, so
      // projection would succeed if it skipped the invalid lower bound.
      SmallVector<DIGlobalVariableExpression *,2> globalDescriptions;global->getDebugInfo(globalDescriptions);
      require(globalDescriptions.size()==1);
      auto *declared=dyn_cast<DICompositeType>(CheckedDebugPointers::unqualified(globalDescriptions[0]->getVariable()->getType()));
      require(declared && declared->getTag()==dwarf::DW_TAG_array_type);
      auto *invalid=builder.createArrayType(bytes*3*8,64,declared->getBaseType(),
        builder.getOrCreateArray({builder.getOrCreateSubrange(1,3)}));
      gep->setOperand(1,ConstantInt::get(leading->getType(),0));
      require(projection.indexed(cast<GEPOperator>(gep),projection.addressOf(invalid)).empty());++decayRefusals;
      gep->setOperand(1,leading);
      builder.finalize();
      require(values.get(call)==proto);
    }
    if(requireStorage) {
      stage="complete declared storage";
      SmallVector<DbgDeclareInst *,2> declarations;
      for(auto &i:instructions(f))if(auto *debug=dyn_cast<DbgDeclareInst>(&i))
        if(debug->getNumVariableLocationOps()==1 && !debug->getExpression()->getNumElements()) {
          auto *argument=dyn_cast_or_null<Argument>(debug->getAddress());
          if((argument && argument->hasByValAttr()) || isa_and_nonnull<AllocaInst>(debug->getAddress()))
            declarations.push_back(debug);
        }
      if(!declarations.empty()) {
        ++storageGroups;
        for(auto *debug:declarations) {
          auto *expression=debug->getExpression();auto *next=debug->getNextNode();
          debug->setExpression(DIExpression::get(c,{dwarf::DW_OP_LLVM_fragment,0,32}));
          {CheckedPrototypeValues partial(source);require(!partial.get(call));++storageRefusals;}
          debug->setExpression(expression);debug->moveAfter(call);
          {CheckedPrototypeValues late(source);require(!late.get(call));++storageRefusals;}
          debug->moveBefore(next);
          auto *address=debug->getAddress();
          if(auto *argument=dyn_cast<Argument>(address)) {
            auto attributes=f->getAttributes();auto *physical=argument->getParamByValType();
            f->removeParamAttr(argument->getArgNo(),Attribute::ByVal);
            {CheckedPrototypeValues unbacked(source);require(!unbacked.get(call));++storageRefusals;}
            f->setAttributes(attributes);
            f->addParamAttr(argument->getArgNo(),Attribute::getWithByValType(c,
              ArrayType::get(Type::getInt8Ty(c),module->getDataLayout().getTypeAllocSize(physical).getFixedValue()+1)));
            {CheckedPrototypeValues wrongSize(source);require(!wrongSize.get(call));++storageRefusals;}
            f->setAttributes(attributes);
          } else {
            auto *allocation=cast<AllocaInst>(address);auto *physical=allocation->getAllocatedType();
            allocation->setAllocatedType(ArrayType::get(Type::getInt8Ty(c),
              module->getDataLayout().getTypeAllocSize(physical).getFixedValue()+1));
            {CheckedPrototypeValues wrongSize(source);require(!wrongSize.get(call));++storageRefusals;}
            allocation->setAllocatedType(physical);
          }
          auto *location=debug->getRawLocation();debug->setRawLocation(ValueAsMetadata::get(PoisonValue::get(address->getType())));
          {CheckedPrototypeValues killed(source);require(!killed.get(call));++storageRefusals;}
          debug->setRawLocation(location);
        }
      } else {
        stage="complete array subobject";
        auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCastsAndAliases());
        auto *gep=load ? dyn_cast<GetElementPtrInst>(load->getPointerOperand()) : nullptr;
        require(gep && gep->getNumIndices()>=2 && !gep->hasAllConstantIndices());
        auto *physical=dyn_cast<ArrayType>(gep->getSourceElementType());require(physical);
        if(auto *row=dyn_cast<ArrayType>(physical->getElementType())) {
          ++multidimensionalGroups;
          // Same total storage, different row dimensions must not match.
          auto *changed=ArrayType::get(ArrayType::get(row->getElementType(),
            physical->getNumElements()*row->getNumElements()),1);
          gep->setSourceElementType(changed);
          {CheckedPrototypeValues dimensions(source);require(!dimensions.get(call));++storageRefusals;}
          gep->setSourceElementType(physical);
        } else {
          ++arraySubobjectGroups;
          auto *leading=gep->getOperand(1);require(isa<ConstantInt>(leading) && cast<ConstantInt>(leading)->isZero());
          gep->setOperand(1,ConstantInt::get(leading->getType(),1));
          {CheckedPrototypeValues displaced(source);require(!displaced.get(call));++storageRefusals;}
          gep->setOperand(1,leading);
        }
        auto *index=gep->getOperand(gep->getNumOperands()-1);
        gep->setOperand(gep->getNumOperands()-1,ConstantInt::getSigned(cast<IntegerType>(index->getType()),-1));
        {CheckedPrototypeValues outside(source);require(!outside.get(call));++storageRefusals;}
        gep->setOperand(gep->getNumOperands()-1,index);
      }
      require(values.get(call)==proto);
    }
    if(requireAlternatives) {
      stage="call ABI constrains field alternatives";unsigned incompatible=0;
      for(auto *type:values.debugPointers.get(call->getCalledOperand(),call,0,false,true))
        for(unsigned id:values.description(type))if(!values.callABI(call,id))incompatible=id;
      require(incompatible);++alternativeGroups;
      DIBuilder debug(*module,true);auto *file=debug.createFile("checked_alternatives.c","test");
      ebpfos::DebugTypes descriptions(values.types(),debug,file,true);
      auto *signature=descriptions.get(incompatible);require(signature && descriptions.supported);
      auto *variable=debug.createAutoVariable(f->getSubprogram(),"independent_callback",file,1,
        debug.createPointerType(signature,64));
      auto *declaration=debug.insertDbgValueIntrinsic(call->getCalledOperand(),variable,debug.createExpression(),
        DILocation::get(c,1,0,f->getSubprogram()),call);
      CheckedPrototypeValues contradictory(source);require(!contradictory.get(call));++independentABIConflicts;
      declaration->eraseFromParent();debug.finalize();
    }
    if(requireWhole) {
      stage="missing whole-value constraint";
      int64_t targetAt=0;auto *base=GetPointerBaseWithConstantOffset(call->getCalledOperand(),targetAt,module->getDataLayout());
      SmallVector<std::pair<DbgValueInst *,Metadata *>> locations;
      auto found=values.debugPointers.declarations.find(base);
      if(found!=values.debugPointers.declarations.end())for(auto &entry:found->second) {
        auto *debug=entry.debug;Value *root=nullptr;int64_t at=0;
        auto *pointer=values.debugPointers.pointer(debug->getVariable()->getType());
        Analysis::SourceView view{base,entry.offset,0,{debug}};
        if(pointer && isa_and_nonnull<DISubroutineType>(CheckedDebugPointers::unqualified(pointer->getBaseType())) &&
           values.debugPointers.location(debug,root,at) && root==base && at==targetAt && source.viewApplies(view,call))
          locations.push_back({debug,debug->getRawLocation()});
      }
      require(!locations.empty());
      for(auto &[debug,location]:locations)debug->setRawLocation(MDNode::get(c,{}));
      CheckedPrototypeValues unconstrained(source);require(!unconstrained.get(call));++wholeConstraints;
      for(auto &[debug,location]:locations)debug->setRawLocation(location);
    }
    if(requireSymbol) {
      stage="exact lazy source symbol";
      SmallPtrSet<Value *,16> seen;SmallVector<Function *,2> symbols;
      std::function<void(Value *)> walk=[&](Value *value) {
        value=value->stripPointerCastsAndAliases();if(!seen.insert(value).second)return;
        if(auto *target=dyn_cast<Function>(value)){symbols.push_back(target);return;}
        if(auto *phi=dyn_cast<PHINode>(value))for(auto &input:phi->incoming_values())walk(input);
        if(auto *select=dyn_cast<SelectInst>(value)){walk(select->getTrueValue());walk(select->getFalseValue());}
      };
      walk(call->getCalledOperand());require(!symbols.empty());
      for(auto *target:symbols) {
        require(target->isMaterializable());require(!target->getSubprogram());++lazyPreserved;
        auto originalName=target->getName().str();
        target->setName("no_source_function_type");source.prototypes.erase(target);
        {CheckedPrototypeValues absent(source);require(!absent.get(call));++symbolRefusals;}
        target->setName(originalName);source.prototypes.erase(target);
        auto convention=target->getCallingConv();target->setCallingConv(CallingConv::Fast);
        {CheckedPrototypeValues wrongABI(source);require(!wrongABI.get(call));++symbolRefusals;}
        target->setCallingConv(convention);
        auto attributes=target->getAttributes();
        for(auto &argument:target->args())if(argument.getType()->isPointerTy()) {
          target->addParamAttr(argument.getArgNo(),Attribute::getWithByValType(c,Type::getInt8Ty(c)));
          {CheckedPrototypeValues wrongABI(source);require(!wrongABI.get(call));++symbolRefusals;}
          target->setAttributes(attributes);break;
        }
        // A second FUNC with the same symbol/physical ABI cannot silently
        // select one of two incompatible complete source contracts.
        auto ids=source.btf.find(BTF_KIND_FUNC,originalName);require(!ids.empty());
        auto *entry=source.btf.type(ids.front());unsigned saved=entry->type;
        unsigned different=0;
        for(unsigned id=1;id<btf__type_cnt(source.btf.data);++id) {
          auto *type=source.btf.type(id);
          if(!type || !btf_is_func_proto(type) || btf_vlen(type)!=target->arg_size())continue;
          std::set<std::pair<unsigned,unsigned>> compared;
          if(source.btf.sameGraph(saved,id,compared) || !ebpfos::CheckedDispatch::nativeABI(*target,values.types(),id))continue;
          different=id;break;
        }
        if(!different) {
          // Some source ABIs have no existing incompatible peer. Change only
          // one pointee qualifier: the register ABI remains exactly the same.
          auto *prototype=source.btf.type(saved);unsigned result=prototype->type;
          SmallVector<struct btf_param,8> parameters(btf_params(prototype),btf_params(prototype)+btf_vlen(prototype));
          SmallVector<std::string,8> names;
          for(auto parameter:parameters)names.push_back(btf__name_by_offset(source.btf.data,parameter.name_off));
          bool changed=false;
          for(auto &parameter:parameters) {
            auto *pointer=source.btf.type(source.btf.strip(parameter.type));
            if(!pointer || !btf_is_ptr(pointer))continue;
            unsigned pointee=pointer->type;
            int qualifier=btf__add_const(source.btf.data,pointee);require(qualifier>0);
            int qualified=btf__add_ptr(source.btf.data,qualifier);require(qualified>0);
            parameter.type=qualified;changed=true;break;
          }
          require(changed);
          int alternate=btf__add_func_proto(source.btf.data,result);require(alternate>0);
          for(unsigned i=0;i<parameters.size();++i)
            require(!btf__add_func_param(source.btf.data,names[i].c_str(),parameters[i].type));
          different=alternate;
          auto *alternateType=source.btf.type(different);
          for(auto &argument:target->args())require(abiType(source.btf,argument.getType(),btf_params(alternateType)[argument.getArgNo()].type));
          std::set<std::pair<unsigned,unsigned>> compared;require(!source.btf.sameGraph(saved,different,compared));
        }
        require(different);
        int added=btf__add_func(source.btf.data,originalName.c_str(),BTF_FUNC_GLOBAL,different);require(added>0);
        // BTF lookups have an index; include the newly appended record just
        // as a source image with ambiguous duplicate FUNCs would.
        source.btf.index[{BTF_KIND_FUNC,originalName}].push_back(added);
        source.prototypes.erase(target);
        {CheckedPrototypeValues ambiguous(source);require(!ambiguous.get(call));++symbolRefusals;}
        source.btf.index[{BTF_KIND_FUNC,originalName}].pop_back();source.prototypes.erase(target);
        require(values.get(call)==proto);require(target->isMaterializable());require(!target->getSubprogram());
      }
      ++symbolGroups;
    }
    if(requireMerge || requireAffine || requireSymbol) {
      stage="unknown merge input";
      SmallPtrSet<Value *,32> seen;SmallVector<Instruction *,4> merges;
      std::function<void(Value *)> walk=[&](Value *value) {
        value=value->stripPointerCastsAndAliases();if(!seen.insert(value).second)return;
        if(auto *phi=dyn_cast<PHINode>(value)) {
          merges.push_back(phi);for(auto &input:phi->incoming_values())walk(input);return;
        }
        if(auto *select=dyn_cast<SelectInst>(value)) {
          merges.push_back(select);walk(select->getTrueValue());walk(select->getFalseValue());return;
        }
        if(auto *load=dyn_cast<LoadInst>(value))walk(load->getPointerOperand());
        if(auto *gep=dyn_cast<GEPOperator>(value))walk(gep->getPointerOperand());
      };
      walk(call->getCalledOperand());require(!merges.empty());unsigned refusals=0;
      for(auto *merge:merges) {
        unsigned begin=isa<SelectInst>(merge) ? 1 : 0;
        for(unsigned i=begin;i<merge->getNumOperands();++i) {
          auto *original=merge->getOperand(i);if(!original->getType()->isPointerTy())continue;
          Instruction *edge=merge;
          if(auto *phi=dyn_cast<PHINode>(merge))edge=phi->getIncomingBlock(i)->getTerminator();
          auto *unknown=new FreezeInst(PoisonValue::get(original->getType()),"unknown.callback.input",edge);
          merge->setOperand(i,unknown);
          if(!values.get(call)){++unknownEdges;++refusals;}
          merge->setOperand(i,original);unknown->eraseFromParent();
        }
      }
      // Some redundant merges have independent declarations. At least one
      // merge must be needed by this newly recovered type-proof path.
      require(refusals);++mergeGroups;
      if(requireAffine) {
        stage="mismatched incoming container displacement";unsigned shifted=0,cycles=0;
        for(auto *merge:merges)if(auto *phi=dyn_cast<PHINode>(merge)) {
          for(unsigned i=0;i<phi->getNumIncomingValues();++i) {
            auto *input=phi->getIncomingValue(i);auto *edge=phi->getIncomingBlock(i)->getTerminator();
            int64_t inputAt=0;auto *base=GetPointerBaseWithConstantOffset(input,inputAt,module->getDataLayout());
            SmallVector<std::pair<DbgValueInst *,DIExpression *>,4> locations;
            auto found=values.debugPointers.declarations.find(base);
            if(found!=values.debugPointers.declarations.end())for(auto &entry:found->second) {
              Value *root=nullptr;int64_t at=0,relative=0;
              Analysis::SourceView view{base,entry.offset,0,{entry.debug}};
              if(values.debugPointers.location(entry.debug,root,at) && root==base &&
                 !__builtin_sub_overflow(at,inputAt,&relative) && relative &&
                 source.viewApplies(view,edge)) {
                int64_t adjustment=0;
                if(!entry.debug->getExpression()->extractIfOffset(adjustment)) {
                  SmallVector<uint64_t,8> ops(entry.debug->getExpression()->getElements());
                  if(!ops.empty() && ops.back()==dwarf::DW_OP_stack_value)ops.pop_back();
                  if(!DIExpression::get(c,ops)->extractIfOffset(adjustment))continue;
                }
                if(adjustment==INT64_MAX)continue;
                locations.push_back({entry.debug,entry.debug->getExpression()});
                SmallVector<uint64_t,8> ops;DIExpression::appendOffset(ops,adjustment+1);
                ops.push_back(dwarf::DW_OP_stack_value);entry.debug->setExpression(DIExpression::get(c,ops));
              }
            }
            if(!locations.empty()) {
              CheckedPrototypeValues changed(source);auto now=changed.get(call);
              require(!now || now==proto);if(!now){++shifted;++displacementRefusals;}
            }
            for(auto &[debug,expression]:locations)debug->setExpression(expression);
            // With an entry edge replaced by the PHI itself, a loop equation
            // cannot manufacture the missing independent container view.
            if(!isa<PHINode>(input)) {
              phi->setIncomingValue(i,phi);CheckedPrototypeValues cyclic(source);
              auto now=cyclic.get(call);require(!now || now==proto);
              if(!now){++cycles;++unseededCycles;}phi->setIncomingValue(i,input);
            }
          }
        }
        require(shifted);require(cycles);++affineGroups;
      }
    }
    {
      SmallPtrSet<Value *,32> seen;SmallVector<GetElementPtrInst *,4> indexed;
      SmallVector<GetElementPtrInst *,4> layouts;
      SmallVector<GlobalVariable *,2> globals;
      std::function<void(Value *)> walk=[&](Value *value) {
        value=value->stripPointerCastsAndAliases();if(!seen.insert(value).second)return;
        if(auto *global=dyn_cast<GlobalVariable>(value)){globals.push_back(global);return;}
        if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
          if(!gep->hasAllConstantIndices())indexed.push_back(gep);
          if(gep->hasAllConstantIndices() && gep->getSourceElementType()->isStructTy())layouts.push_back(gep);
          walk(gep->getPointerOperand());return;
        }
        if(auto *load=dyn_cast<LoadInst>(value)){walk(load->getPointerOperand());return;}
        if(auto *phi=dyn_cast<PHINode>(value)){for(auto &input:phi->incoming_values())walk(input);return;}
        if(auto *select=dyn_cast<SelectInst>(value)){walk(select->getTrueValue());walk(select->getFalseValue());}
      };
      walk(call->getCalledOperand());unsigned refusals=0;
      stage="changed indexed stride";
      for(auto *gep:indexed) {
        auto *original=gep->getSourceElementType();Type *different=nullptr;
        if(auto *record=dyn_cast<StructType>(original);record && !record->isOpaque()) {
          SmallVector<Type *,8> elements(record->elements());elements.push_back(Type::getInt64Ty(c));
          different=StructType::get(c,elements,record->isPacked());
        } else if(auto *array=dyn_cast<ArrayType>(original))
          different=ArrayType::get(array->getElementType(),array->getNumElements()+1);
        if(!different)continue;
        gep->setSourceElementType(different);
        CheckedPrototypeValues changed(source);auto now=changed.get(call);
        require(!now || now==proto);
        if(!now){++strideRefusals;++refusals;}
        gep->setSourceElementType(original);
      }
      if(requireIndex){require(!indexed.empty());require(refusals);++indexGroups;}
      if(requireLayout) {
        stage="lost aggregate layout witness";unsigned refused=0;
        for(auto *gep:layouts) {
          auto *original=cast<StructType>(gep->getSourceElementType());
          SmallVector<Type *,8> elements(original->elements());elements.push_back(Type::getInt64Ty(c));
          gep->setSourceElementType(StructType::get(c,elements,original->isPacked()));
          CheckedPrototypeValues changed(source);auto now=changed.get(call);
          require(!now || now==proto);if(!now){++layoutRefusals;++refused;}
          gep->setSourceElementType(original);
        }
        require(refused);++layoutGroups;
      }
      for(auto *global:globals) {
        SmallVector<DIGlobalVariableExpression *,2> descriptions;global->getDebugInfo(descriptions);
        if(descriptions.empty())continue;
        stage="missing global description";global->eraseMetadata(LLVMContext::MD_dbg);
        CheckedPrototypeValues absent(source);auto noDescription=absent.get(call);
        require(!noDescription || noDescription==proto);globalRefusals+=!noDescription;
        stage="fragment global description";
        for(auto *description:descriptions)global->addDebugInfo(DIGlobalVariableExpression::get(c,
          description->getVariable(),DIExpression::get(c,{dwarf::DW_OP_LLVM_fragment,0,32})));
        CheckedPrototypeValues fragment(source);require(fragment.get(call)==noDescription);globalFragments+=!noDescription;
        global->eraseMetadata(LLVMContext::MD_dbg);
        for(auto *description:descriptions)global->addDebugInfo(description);
        if(requireFragment) {
          require(!noDescription);++fragmentGroups;
          for(auto *description:descriptions) {
            auto fragment=description->getExpression()->getFragmentInfo();require(bool(fragment));
            uint64_t at=fragment->OffsetInBits,width=fragment->SizeInBits;
            auto *plain=CheckedDebugPointers::unqualified(description->getVariable()->getType());require(plain);
            for(auto operations:std::vector<std::vector<uint64_t>>{
                {dwarf::DW_OP_LLVM_fragment,at,width-1},
                {dwarf::DW_OP_LLVM_fragment,at,width+1},
                {dwarf::DW_OP_LLVM_fragment,at+1,width},
                {dwarf::DW_OP_LLVM_fragment,plain->getSizeInBits(),width},
                {dwarf::DW_OP_plus_uconst,0,dwarf::DW_OP_LLVM_fragment,at,width},
                {}}) {
              stage="invalid global fragment";global->eraseMetadata(LLVMContext::MD_dbg);
              global->addDebugInfo(DIGlobalVariableExpression::get(c,description->getVariable(),DIExpression::get(c,operations)));
              CheckedPrototypeValues changed(source);require(!changed.get(call));++invalidFragments;
            }
          }
          global->eraseMetadata(LLVMContext::MD_dbg);
          for(auto *description:descriptions)global->addDebugInfo(description);
          CheckedPrototypeValues restored(source);require(restored.get(call)==proto);
        }
      }
    }
    stage="poison target";
    Value *target=call->getCalledOperand();
    call->setCalledOperand(PoisonValue::get(target->getType()));require(!values.get(call));call->setCalledOperand(target);
    stage="physical ABI";
    auto *physical=call->getFunctionType();
    auto *different=physical->getReturnType()->isIntegerTy(64) ? Type::getInt32Ty(c) : Type::getInt64Ty(c);
    call->mutateFunctionType(FunctionType::get(different,physical->params(),false));
    require(!values.get(call));call->mutateFunctionType(physical);
    // A second fully described function type with the same physical register
    // ABI must not win by order over the original nominal signature.
    stage="conflicting signature";
    unsigned other=0;
    for(unsigned pointer:values.types().pointers) {
      unsigned candidate=source.btf.strip(source.btf.type(pointer)->type);auto *p=source.btf.type(candidate);
      if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=call->arg_size() || !abiType(source.btf,call->getType(),p->type))continue;
      bool fits=true;for(unsigned i=0;i<call->arg_size();++i)
        fits &= btf_params(p)[i].type && abiType(source.btf,call->getArgOperand(i)->getType(),btf_params(p)[i].type);
      std::set<std::pair<unsigned,unsigned>> seen;
      if(fits && !source.btf.sameGraph(proto,candidate,seen)){other=candidate;break;}
    }
    bool sameABI=bool(other);
    if(!other)for(unsigned pointer:values.types().pointers) {
      unsigned candidate=source.btf.strip(source.btf.type(pointer)->type);auto *p=source.btf.type(candidate);
      if(p && btf_is_func_proto(p) && !btf_vlen(p) && !p->type) {other=candidate;break;}
    }
    require(other);
    {
      DIBuilder debug(*module,true);auto *file=debug.createFile("checked_value_control.c","test");
      ebpfos::DebugTypes descriptions(values.types(),debug,file,true);
      auto *signature=descriptions.get(other);require(signature && descriptions.supported);
      auto *variable=debug.createAutoVariable(f->getSubprogram(),"conflicting_callback",file,1,
        debug.createPointerType(signature,64));
      auto *injected=debug.insertDbgValueIntrinsic(target,variable,debug.createExpression(),
        DILocation::get(c,1,0,f->getSubprogram()),call);
      CheckedPrototypeValues conflicting(source);require(!conflicting.get(call));++conflicts;
      sameABIConflicts+=sameABI;
      injected->eraseFromParent();
      if(requireAlternatives) {
        stage="same-ABI conflicting field alternative";
        auto *load=dyn_cast<LoadInst>(target->stripPointerCastsAndAliases());require(load && sameABI);
        auto *member=debug.createMemberType(f->getSubprogram(),"other_callback",file,1,64,64,0,
          DINode::FlagZero,debug.createPointerType(signature,64));
        auto *record=debug.createUnionType(f->getSubprogram(),"conflicting_alternative",file,1,64,64,
          DINode::FlagZero,debug.getOrCreateArray({member}));
        auto *variable=debug.createAutoVariable(f->getSubprogram(),"other_cell",file,1,debug.createPointerType(record,64));
        auto *declaration=debug.insertDbgValueIntrinsic(load->getPointerOperand(),variable,debug.createExpression(),
          DILocation::get(c,1,0,f->getSubprogram()),load);
        CheckedPrototypeValues contradictory(source);require(!contradictory.get(call));++alternativeConflicts;
        declaration->eraseFromParent();
      }
      if(requireFragment) {
        stage="same-ABI conflicting global fragment";
        auto *load=dyn_cast<LoadInst>(target->stripPointerCastsAndAliases());
        auto *global=load ? dyn_cast<GlobalVariable>(load->getPointerOperand()->stripPointerCastsAndAliases()) : nullptr;
        require(global && sameABI);SmallVector<DIGlobalVariableExpression *,2> originals;global->getDebugInfo(originals);
        require(!originals.empty());auto *original=originals.front()->getVariable();
        auto *extra=debug.createGlobalVariableExpression(original->getScope(),"conflicting_fragment","",original->getFile(),
          original->getLine(),debug.createPointerType(signature,64),true,true,
          debug.createExpression({dwarf::DW_OP_LLVM_fragment,0,64}));
        global->addDebugInfo(extra);CheckedPrototypeValues inconsistent(source);require(!inconsistent.get(call));++fragmentConflicts;
        global->eraseMetadata(LLVMContext::MD_dbg);for(auto *description:originals)global->addDebugInfo(description);
      }
      if(requireLayout) {
        stage="same-stride conflicting source field";
        auto *load=dyn_cast<LoadInst>(target->stripPointerCastsAndAliases());
        auto *gep=load ? dyn_cast<GEPOperator>(load->getPointerOperand()->stripPointerCastsAndAliases()) : nullptr;
        require(gep && gep->hasAllConstantIndices() && gep->getSourceElementType()->isSized());
        APInt at(module->getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
        require(gep->accumulateConstantOffset(module->getDataLayout(),at) && !at.isNegative() && at.getActiveBits()<61);
        auto span=module->getDataLayout().getTypeAllocSizeInBits(gep->getSourceElementType());
        require(!span.isScalable() && span.getFixedValue()>=at.getZExtValue()*8+64);
        auto *member=debug.createMemberType(f->getSubprogram(),"other_callback",file,1,64,64,at.getZExtValue()*8,
          DINode::FlagZero,debug.createPointerType(signature,64));
        auto *record=debug.createStructType(f->getSubprogram(),"same_stride_source_view",file,1,
          span.getFixedValue(),0,DINode::FlagZero,nullptr,debug.getOrCreateArray({member}));
        auto *variable=debug.createAutoVariable(f->getSubprogram(),"other_table",file,1,debug.createPointerType(record,64));
        auto *description=debug.insertDbgValueIntrinsic(gep->getPointerOperand(),variable,debug.createExpression(),
          DILocation::get(c,1,0,f->getSubprogram()),load);
        CheckedPrototypeValues sameStride(source);require(!sameStride.get(call));++sameStrideConflicts;
        description->eraseFromParent();
      }
      debug.finalize();
    }
    // A fragment supplies no whole-pointer fact, including affine container
    // views. Independent native source facts may still prove the signature;
    // require the same result when all these declarations are killed.
    stage="fragment declarations";
    SmallVector<std::pair<DbgValueInst *,DIExpression *>> expressions;
    for(auto &i:instructions(f))if(auto *dbg=dyn_cast<DbgValueInst>(&i))
      if(dbg->getNumVariableLocationOps()==1 && !dbg->isKillLocation() &&
         dbg->getValue() && dbg->getValue()->getType()->isPointerTy()) {
        expressions.push_back({dbg,dbg->getExpression()});
        dbg->setExpression(DIExpression::get(c,{dwarf::DW_OP_LLVM_fragment,0,32}));
      }
    CheckedPrototypeValues fragments(source);
    unsigned fragmentProto=fragments.get(call);require(!fragmentProto || fragmentProto==proto);
    if(!fragmentProto)++erased;else ++independent;
    SmallVector<std::pair<DbgValueInst *,Metadata *>> locations;
    for(auto &[dbg,expression]:expressions) {
      locations.push_back({dbg,dbg->getRawLocation()});dbg->setRawLocation(MDNode::get(c,{}));
    }
    CheckedPrototypeValues noDeclarations(source);require(noDeclarations.get(call)==fragmentProto);
    for(auto &[dbg,location]:locations)dbg->setRawLocation(location);
    for(auto &[dbg,expression]:expressions)dbg->setExpression(expression);
    // A large pure offset is a syntactically valid location expression, but
    // cannot project the original callback cell. Arithmetic overflow and
    // cells outside the declared record must supply no extra signature.
    stage="shifted declarations";
    for(auto &[dbg,expression]:expressions)
      dbg->setExpression(DIExpression::get(c,{dwarf::DW_OP_plus_uconst,uint64_t(INT64_MAX)}));
    CheckedPrototypeValues shifted(source);require(shifted.get(call)==fragmentProto);++shiftedControls;
    for(auto &[dbg,expression]:expressions)dbg->setExpression(expression);
    // Declarations after the use cannot justify that earlier load/call.
    // Moving all pointer declarations tests dominance independently of the
    // fragment/empty-expression screen, while native source facts survive.
    stage="late declarations";
    SmallVector<std::pair<DbgValueInst *,Instruction *>> positions;
    for(auto &[dbg,expression]:expressions)positions.push_back({dbg,dbg->getNextNode()});
    for(auto &[dbg,next]:positions)dbg->moveAfter(call);
    CheckedPrototypeValues late(source);unsigned lateProto=late.get(call);
    // Moving a formal description leaves its source parameter-index binding
    // intact; fragmenting it does not. Compare against the native source
    // anchors with checked-value declarations disabled in the same IR.
    late.declarations.clear();late.debugPointers.declarations.clear();
    unsigned nativeProto=late.get(call);
    if(lateProto!=nativeProto)errs()<<"late="<<lateProto<<" native="<<nativeProto<<" fragment="<<fragmentProto<<"\n";
    require(lateProto==nativeProto);require(!lateProto || lateProto==proto);++lateControls;
    for(auto item:llvm::reverse(positions))item.first->moveBefore(item.second);
    // A removed debug value is a valid empty metadata location. It has a
    // reported operand count of one and a null getValue(), not a pointer.
    stage="killed declaration";
    for(auto &[dbg,expression]:expressions) {
      auto *saved=dbg->getRawLocation();auto *value=dbg->getValue();
      dbg->setRawLocation(MDNode::get(c,{}));
      require(dbg->getNumVariableLocationOps()==1 && !dbg->getValue());
      CheckedPrototypeValues killed(source);
      auto found=killed.declarations.find(value);
      require(found==killed.declarations.end() || !llvm::is_contained(found->second,dbg));
      dbg->setRawLocation(saved);++killedControls;
    }
    stage="restored";
    require(values.get(call)==proto);require(!verifyFunction(*f,&errs()));
  }
  if(requireFragment) {
    require(fragmentGroups==sites.size());
    require(!verifyModule(*module,&errs()));
  }
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"functions",int64_t(group.size())},
    {"recovered",recovered},{"controls",controls},{"conflicting_signatures_refused",conflicts},
    {"same_register_abi_conflicts_refused",sameABIConflicts},
    {"empty_debug_locations_ignored",killedControls},
    {"late_declaration_groups_ignored",lateControls},
    {"shifted_declaration_groups_ignored",shiftedControls},
    {"whole_value_constraint_required",wholeConstraints},
    {"aggregate_stride_refusals",layoutRefusals},{"layout_proof_groups",layoutGroups},
    {"same_stride_source_conflicts_refused",sameStrideConflicts},
    {"indexed_stride_refusals",strideRefusals},{"index_proof_groups",indexGroups},
    {"missing_global_descriptions_refused",globalRefusals},{"fragment_global_descriptions_refused",globalFragments},
    {"unknown_merge_inputs_refused",unknownEdges},{"merge_proof_groups",mergeGroups},
    {"affine_proof_groups",affineGroups},{"incoming_displacement_refusals",displacementRefusals},
    {"unseeded_cycle_refusals",unseededCycles},
    {"lazy_symbol_groups",symbolGroups},{"lazy_symbol_bodies_unmaterialized",lazyPreserved},
    {"invalid_source_symbols_refused",symbolRefusals},
    {"call_abi_alternative_groups",alternativeGroups},
    {"independent_incompatible_abi_declarations_refused",independentABIConflicts},
    {"same_abi_field_alternatives_refused",alternativeConflicts},
    {"global_fragment_groups",fragmentGroups},{"invalid_global_fragments_refused",invalidFragments},
    {"conflicting_global_fragments_refused",fragmentConflicts},
    {"array_decay_groups",decayGroups},{"array_decay_refusals",decayRefusals},
    {"declared_storage_groups",storageGroups},{"array_subobject_groups",arraySubobjectGroups},
    {"multidimensional_groups",multidimensionalGroups},{"storage_refusals",storageRefusals},
    {"erased_without_whole_declarations_refused",erased},
    {"independent_source_prototypes_preserved",independent},{"sites",std::move(rows)},
    {"kvm",false},{"admitted",0}}));
}
