// SPDX-License-Identifier: GPL-2.0-only
// Source-type controls using the existing indirect-call test image.
#include "pass.cpp"
#include "../plan/koperation_emitter.h"
#include "../idioms/percpu_effects.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  Analysis source(*module,argv[2],false);
  auto *add=module->getNamedGlobal("add_operations"),*other=module->getNamedGlobal("xor_operations");
  auto *unrelated=module->getNamedGlobal("unrelated");
  if(!add || !other || !unrelated)return 2;
  unsigned expected=source.objectType(add);
  {
    auto *caller=module->getFunction("ops_caller");
    if(!caller || caller->arg_size()!=2)return 2;
    auto *argument=caller->getArg(0);
    struct Description {DbgValueInst *instruction;Value *value;DIExpression *expression;};
    std::vector<Description> descriptions;
    for(auto &instruction:instructions(caller))if(auto *value=dyn_cast<DbgValueInst>(&instruction))
      if(value->getVariable()->getScope()->getSubprogram()==caller->getSubprogram() &&
         value->getVariable()->getArg()==1 && value->getNumVariableLocationOps()==1)
        descriptions.push_back({value,value->getValue(),value->getExpression()});
    if(descriptions.empty())return 2;
    unsigned checks=0;
    auto require=[&](bool condition,StringRef label) {
      ++checks;if(!condition)report_fatal_error(Twine("source argument identity: ")+label);
    };
    auto describe=[&](Value *value,DIExpression *expression) {
      for(auto &description:descriptions) {
        description.instruction->replaceVariableLocationOp(0U,value);
        description.instruction->setExpression(expression);
      }
    };
    auto *whole=DIExpression::get(context,{});
    auto restore=[&] {
      for(auto &description:descriptions) {
        description.instruction->replaceVariableLocationOp(0U,description.value);
        description.instruction->setExpression(description.expression);
      }
    };
    require(source.sourceParameter(argument)==0 && source.objectType(argument)==expected,"whole formal");
    describe(PoisonValue::get(argument->getType()),whole);
    require(source.sourceParameter(argument)==-1 && !source.objectType(argument),"erased formal");
    describe(UndefValue::get(argument->getType()),whole);
    require(source.sourceParameter(argument)==-1,"unavailable formal");
    describe(argument,DIExpression::get(context,{dwarf::DW_OP_LLVM_fragment,0,32}));
    require(source.sourceParameter(argument)==-1,"partial formal");
    describe(argument,DIExpression::get(context,{dwarf::DW_OP_plus_uconst,8}));
    require(source.sourceParameter(argument)==-1,"projected formal");
    restore();
    require(source.sourceParameter(argument)==0 && source.objectType(argument)==expected,"restored formal");
    describe(PoisonValue::get(argument->getType()),whole);
    auto *oldMap=caller->getMetadata("ebpfos.source.parameters");
    caller->setMetadata("ebpfos.source.parameters",MDNode::get(context,{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),0)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),1))}));
    Analysis mapped(*module,argv[2],false);
    require(mapped.sourceParameter(argument)==0,"explicit compiler map");
    caller->setMetadata("ebpfos.source.parameters",oldMap);
    DIBuilder debug(*module);auto *scope=caller->getSubprogram();
    auto *local=debug.createAutoVariable(scope,"actual_pointer",scope->getFile(),0,
      descriptions.front().instruction->getVariable()->getType());
    auto *declaration=debug.insertDbgValueIntrinsic(argument,local,whole,
      DILocation::get(context,0,0,scope),&*caller->getEntryBlock().getFirstInsertionPt());
    debug.finalize();
    Analysis recovered(*module,argv[2],false);LoadInst *method=nullptr;
    for(auto &instruction:instructions(caller))if(auto *call=dyn_cast<CallBase>(&instruction))
      if(auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCastsAndAliases()))method=load;
    require(method && recovered.sourceParameter(argument)==-1 && !recovered.objectType(argument) &&
      recovered.addressField(method->getPointerOperand(),0,method).first==expected,
      "retained local describes the existing SSA value");
    declaration->eraseFromParent();restore();
    outs()<<"Same-arity pointer argument identities: "<<checks
          <<" controls pass; erased/partial/projected formals refuse, local views and explicit maps survive\n";
  }
  {
    auto partial=getLazyIRFileModule(argv[1],diagnostic,context,true);
    if(!partial)return 2;
    if(auto error=partial->materializeMetadata()){consumeError(std::move(error));return 2;}
    auto *caller=partial->getFunction("ops_caller");
    auto *target=partial->getFunction("target_add");
    if(!caller || !target || !target->isMaterializable() || target->isDeclaration() || !target->empty())return 1;
    if(auto error=caller->materialize()){consumeError(std::move(error));return 2;}
    Analysis lazySource(*partial,argv[2],false);IndirectAnalysis incomplete(lazySource);
    incomplete.discover();
    if(!incomplete.unmaterializedBodies || incomplete.sites.empty())return 1;
    for(auto &site:incomplete.sites)
      if(site.closed || !site.unknown.count("unmaterialized_source_effects"))return 1;
    for(auto &[field,values]:incomplete.fields)
      if(values.unknown.empty())return 1;
    if(auto error=partial->materializeAll()){consumeError(std::move(error));return 2;}
    Analysis completeSource(*partial,argv[2],false);IndirectAnalysis complete(completeSource);
    complete.discover();
    if(complete.unmaterializedBodies || verifyModule(*partial,&errs()))return 1;
    bool completeCaller=false;
    for(auto &site:complete.sites)
      if(site.unknown.count("unmaterialized_source_effects"))return 1;
      else if(site.call->getFunction()==caller && site.closed)completeCaller=true;
    if(!completeCaller)return 1;
    outs()<<"Lazy source definitions retain missing producer effects until their bodies are materialized: pass\n";
  }
  // A pointer union can retain its nominal pointee without selecting an
  // active member. Every alternative must be the complete same pointer;
  // representation/layout agreement alone is insufficient.
  {
    unsigned checks=0;
    auto require=[&](bool value,StringRef label) {
      ++checks;if(!value)report_fatal_error(Twine("uniform pointer union: ")+label);
    };
    int pointer=btf__add_ptr(source.btf.data,expected);
    int qualified=btf__add_const(source.btf.data,expected);
    int qualifiedPointer=btf__add_ptr(source.btf.data,qualified);
    int integer=btf__add_int(source.btf.data,"union_pointer_integer",8,0);
    int otherRecord=btf__add_struct(source.btf.data,"union_pointer_other",16);
    int otherPointer=btf__add_ptr(source.btf.data,otherRecord);
    int voidPointer=btf__add_ptr(source.btf.data,0);
    require(pointer>0 && qualified>0 && qualifiedPointer>0 && integer>0 &&
      otherRecord>0 && otherPointer>0 && voidPointer>0,"control types");
    auto overlay=[&](const char *name,unsigned second,unsigned size=8,unsigned bit=0,unsigned width=0) {
      int id=btf__add_union(source.btf.data,name,size);
      if(id<0 || btf__add_field(source.btf.data,"left",pointer,0,0)<0 ||
         btf__add_field(source.btf.data,"right",second,bit,width)<0)return 0U;
      return unsigned(id);
    };
    int shiftedRecord=btf__add_struct(source.btf.data,"shifted_union_pointer_record",16);
    if(shiftedRecord<0 || btf__add_field(source.btf.data,"prefix",integer,0,0)<0 ||
       btf__add_field(source.btf.data,"pointer",pointer,64,0)<0)return 2;
    unsigned good=overlay("same_pointer_union",pointer);
    unsigned qualifiers=overlay("qualified_pointer_union",qualifiedPointer);
    unsigned scalar=overlay("scalar_pointer_union",integer);
    unsigned conflict=overlay("conflicting_pointer_union",otherPointer);
    unsigned erased=overlay("void_pointer_union",voidPointer);
    unsigned wide=overlay("wide_pointer_union",pointer,16);
    unsigned shifted=overlay("shifted_pointer_union",shiftedRecord,16);
    unsigned partial=overlay("partial_pointer_union",integer,8,0,32);
    int empty=btf__add_union(source.btf.data,"empty_pointer_union",8);
    require(good && qualifiers && scalar && conflict && erased && wide && shifted && partial && empty>0,"control unions");
    auto *control=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {add->getType()},false),GlobalValue::InternalLinkage,"uniform_pointer_union_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",control));auto *base=control->getArg(0);
    auto *load=builder.CreateLoad(add->getType(),base);
    auto *integerLoad=builder.CreateLoad(builder.getInt64Ty(),base);builder.CreateRetVoid();
    auto from=[&](unsigned record) {source.objectAssumptions[base]=record;return source.objectType(load);};
    require(from(good)==expected,"same nominal pointee");
    require(from(qualifiers)==expected,"qualified same pointee");
    require(!from(scalar),"scalar alternative");
    require(!from(conflict),"conflicting nominal pointee");
    require(!from(erased),"void alternative");
    require(!from(wide),"larger union extent");
    require(!from(shifted),"shifted member");
    require(!from(partial),"partial pointer member");
    require(!from(empty),"empty union");
    require(from(pointer)==expected,"ordinary pointer load preserved");
    source.objectAssumptions[base]=good;
    require(!source.objectType(integerLoad),"integer load does not acquire a union pointee");
    source.objectAssumptions.erase(base);
    require(!verifyFunction(*control,&errs()),"unchanged valid source IR");
    outs()<<"Uniform pointer unions: "<<checks<<" controls pass; scalar, void, conflicting, shifted and partial alternatives refuse\n";
  }
  // Duplicate native IDs can describe the same complete recursive source
  // record. Every field/annotation remains part of a callback's contract.
  {
    int word=btf__add_int(source.btf.data,"contract_word",8,0);
    int code=btf__add_ptr(source.btf.data,source.prototype(module->getFunction("target_add")));
    auto record=[&](const char *name,unsigned offset,unsigned member=0) {
      unsigned id=btf__type_cnt(source.btf.data)+1;
      int next=btf__add_ptr(source.btf.data,id);
      int result=btf__add_struct(source.btf.data,name,24);
      if(next<0 || result!=int(id) || btf__add_field(source.btf.data,"next",next,0,0)<0 ||
         btf__add_field(source.btf.data,"run",member ? member : unsigned(code),offset,0)<0 ||
         btf__add_field(source.btf.data,"value",word,128,0)<0)return 0U;
      return unsigned(result);
    };
    unsigned first=record("contract_record",64),second=record("contract_record",64);
    unsigned changed=record("contract_record",72),renamed=record("other_contract_record",64);
    unsigned anonymous=record("",64),otherAnonymous=record("",64);
    int qualified=btf__add_const(source.btf.data,code);
    unsigned qualifier=record("contract_record",64,qualified);
    auto signature=[&](unsigned id) {
      int pointer=btf__add_ptr(source.btf.data,id);
      int result=btf__add_func_proto(source.btf.data,pointer);
      if(pointer<0 || result<0 || btf__add_func_param(source.btf.data,"left",pointer)<0 ||
         btf__add_func_param(source.btf.data,"right",pointer)<0)return 0U;
      return unsigned(result);
    };
    unsigned left=signature(first),right=signature(second);
    auto equal=[&](unsigned a,unsigned b) {
      std::set<std::pair<unsigned,unsigned>> seen;return sameType(source.btf,a,b,seen);
    };
    if(!first || !second || !changed || !renamed || !qualifier || !left || !right ||
       !equal(left,right) || !equal(right,left) || equal(left,signature(changed)) ||
       equal(left,signature(renamed)) || equal(left,signature(qualifier)) ||
       equal(signature(anonymous),signature(otherAnonymous)))return 1;
    // A mismatch reached after the recursive backedge must still refuse.
    int tag=btf__add_decl_tag(source.btf.data,"contract_annotation",second,2);
    if(tag<0)return 2;
    source.btf.storageDeclTags[second].insert({false,2,"contract_annotation"});
    if(equal(left,right))return 1;
    source.btf.storageDeclTags[first].insert({false,2,"contract_annotation"});
    if(!equal(left,right))return 1;
    outs()<<"Complete duplicate callback record graphs match across IDs and repeated arguments; changed fields, names, anonymous roots, qualifiers and declaration tags refuse: pass\n";
  }
  if(!expected || expected!=source.objectType(other) || expected==source.objectType(unrelated))return 1;
  {
    Module descriptors("descriptor_write_controls",context);
    descriptors.setDataLayout(module->getDataLayout());
    descriptors.setTargetTriple("x86_64-pc-linux-gnu");
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),false),
      GlobalValue::InternalLinkage,"descriptor_writer",descriptors);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    auto *word=builder.getInt64Ty();auto *pointer=builder.getPtrTy();
    auto *dataType=StructType::get(context,{builder.getInt16Ty(),word},true);
    auto *codeType=StructType::get(context,{builder.getInt16Ty(),pointer},true);
    auto object=[&](Type *type,StringRef name) {
      return new GlobalVariable(descriptors,type,false,GlobalValue::InternalLinkage,
        Constant::getNullValue(type),name);
    };
    auto *data=object(dataType,"descriptor_data");
    auto *shortData=object(word,"short_descriptor_data");
    auto *code=object(codeType,"descriptor_callback_overlay");
    auto call=[&](Value *address,Type *element) {
      auto *signature=FunctionType::get(builder.getVoidTy(),{pointer},false);
      auto *result=builder.CreateCall(InlineAsm::get(signature,"sgdt $0","=*m,~{memory}",true),{address});
      result->addParamAttr(0,Attribute::get(context,Attribute::ElementType,element));return result;
    };
    auto *dataWrite=call(data,dataType),*shortWrite=call(shortData,word),*codeWrite=call(code,codeType);
    auto *crossing=call(builder.CreateGEP(builder.getInt8Ty(),data,builder.getInt64(1)),dataType);
    builder.CreateRetVoid();
    Analysis descriptorSource(descriptors,argv[2],false);
    int nativeWord=btf__add_int(descriptorSource.btf.data,"descriptor_word",8,0);
    int nativeLimit=btf__add_int(descriptorSource.btf.data,"descriptor_limit",2,0);
    int nativeData=btf__add_struct(descriptorSource.btf.data,"descriptor_data",10);
    if(nativeWord<0 || nativeLimit<0 || nativeData<0 ||
       btf__add_field(descriptorSource.btf.data,"limit",nativeLimit,0,0)<0 ||
       btf__add_field(descriptorSource.btf.data,"base",nativeWord,16,0)<0)return 2;
    unsigned callback=btf_members(descriptorSource.btf.type(expected))[0].type;
    int nativeCode=btf__add_struct(descriptorSource.btf.data,"descriptor_callback_overlay",10);
    if(nativeCode<0 || btf__add_field(descriptorSource.btf.data,"limit",nativeLimit,0,0)<0 ||
       btf__add_field(descriptorSource.btf.data,"callback",callback,16,0)<0)return 2;
    descriptorSource.sourceStorage[data]={unsigned(nativeData),0};
    descriptorSource.sourceStorage[shortData]={unsigned(nativeWord),0};
    descriptorSource.sourceStorage[code]={unsigned(nativeCode),0};
    IndirectAnalysis effects(descriptorSource);
    for(auto *write:{dataWrite,shortWrite,codeWrite,crossing}) {
      auto attributes=write->getAttributes();auto memory=write->getMemoryEffects();
      auto result=effects.callEffects(write);
      if(result.writes!=(write!=dataWrite) || attributes!=write->getAttributes() ||
         memory!=write->getMemoryEffects())return 1;
    }
    json::Object row;
    if(!effects.scopeAssemblyWrite(codeWrite,row) ||
       !effects.fields.at({unsigned(nativeCode),1}).unknown.count("unresolved_field_write") ||
       effects.scopeAssemblyWrite(shortWrite,row) || effects.scopeAssemblyWrite(crossing,row) ||
       verifyModule(descriptors,&errs()))return 1;
    outs()<<"Descriptor stores retain all 10 bytes: data span excludes callback effects; short, crossing and callback-overlay spans keep writes; source attributes retained: pass\n";
  }
  {
    Module tails("allocated_native_tail_controls",context);
    tails.setDataLayout(module->getDataLayout());
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {Type::getInt1Ty(context),Type::getInt64Ty(context)},false),
      GlobalValue::ExternalLinkage,"allocated_tail_writer",tails);
    auto block=[&](StringRef name){return BasicBlock::Create(context,name,owner);};
    auto *entry=block("entry"),*small=block("small"),*large=block("large"),*join=block("join");
    auto *inside=block("inside"),*exit=block("exit");
    IRBuilder<> builder(entry);
    builder.CreateCondBr(owner->getArg(0),small,large);
    builder.SetInsertPoint(small);builder.CreateBr(join);
    builder.SetInsertPoint(large);builder.CreateBr(join);
    builder.SetInsertPoint(join);
    auto *count=builder.CreatePHI(builder.getInt64Ty(),2);
    count->addIncoming(builder.getInt64(2),small);count->addIncoming(owner->getArg(1),large);
    auto *multiply=Intrinsic::getDeclaration(&tails,Intrinsic::umul_with_overflow,{builder.getInt64Ty()});
    auto *saturate=Intrinsic::getDeclaration(&tails,Intrinsic::uadd_sat,{builder.getInt64Ty()});
    auto *product=builder.CreateCall(multiply,{count,builder.getInt64(24)});
    auto *amount=builder.CreateSelect(builder.CreateExtractValue(product,1),builder.getInt64(-1),
      builder.CreateCall(saturate,{builder.CreateExtractValue(product,0),builder.getInt64(16)}));
    auto *allocate=Function::Create(FunctionType::get(builder.getPtrTy(),{builder.getInt64Ty(),builder.getInt64Ty()},false),
      GlobalValue::ExternalLinkage,"allocate_source_object",tails);
    allocate->addFnAttr(Attribute::getWithAllocSizeArgs(context,0,std::nullopt));
    auto *object=builder.CreateCall(allocate,{amount,builder.getInt64(1)});
    auto *before=builder.CreateStore(builder.getInt64(0),builder.CreateGEP(builder.getInt8Ty(),object,builder.getInt64(48)));
    builder.CreateCondBr(owner->getArg(0),inside,exit);
    builder.SetInsertPoint(inside);
    auto *data=builder.CreateGEP(builder.getInt8Ty(),object,builder.getInt64(48));
    auto *code=builder.CreateGEP(builder.getInt8Ty(),object,builder.getInt64(40));
    auto *write=builder.CreateStore(builder.getInt64(0),data);
    auto *codeWrite=builder.CreateStore(ConstantPointerNull::get(builder.getPtrTy()),code);
    auto *fixed=builder.CreateCall(allocate,{builder.getInt64(64),builder.getInt64(1)});
    auto *fixedUse=builder.CreateStore(builder.getInt64(0),builder.CreateGEP(builder.getInt8Ty(),fixed,builder.getInt64(48)));
    auto *wrapped=builder.CreateMul(owner->getArg(1),builder.getInt64(24));
    builder.CreateBr(exit);builder.SetInsertPoint(exit);builder.CreateRetVoid();
    Analysis tailSource(tails,argv[2],false);
    int word=btf__add_int(tailSource.btf.data,"tail_word",8,0);
    unsigned callback=btf_members(tailSource.btf.type(expected))[0].type;
    int item=btf__add_struct(tailSource.btf.data,"tail_element",24);
    if(word<0 || item<0 || btf__add_field(tailSource.btf.data,"callback",callback,0,0)<0 ||
       btf__add_field(tailSource.btf.data,"data",word,64,0)<0 ||
       btf__add_field(tailSource.btf.data,"other",word,128,0)<0)return 2;
    auto parent=[&](unsigned element,StringRef name,uint64_t bitOffset=128) {
      int array=btf__add_array(tailSource.btf.data,word,element,0);
      int record=btf__add_struct(tailSource.btf.data,name.str().c_str(),16);
      if(array<0 || record<0 || btf__add_field(tailSource.btf.data,"head",word,0,0)<0 ||
         btf__add_field(tailSource.btf.data,"other",word,64,0)<0 ||
         btf__add_field(tailSource.btf.data,"items",array,bitOffset,0)<0)return -1;
      return record;
    };
    int record=parent(item,"tail_parent");if(record<0)return 2;
    tailSource.sourceViews[object].push_back({object,0,unsigned(record),{object}});
    tailSource.sourceViews[fixed].push_back({fixed,0,unsigned(record),{fixed}});
    IndirectAnalysis effects(tailSource);std::set<IndirectAnalysis::Field> fields;
    auto expectedSize=ConstantRange(APInt(64,64));
    auto refuse=[&](Value *base,int64_t at,uint64_t bytes,Instruction *use) {
      fields.clear();return !effects.nonCodeSpan(base,bytes,at,use) &&
        !effects.writeSpanFields(base,bytes,at,use,fields);
    };
    if(effects.integerRange(amount,false,write)!=expectedSize ||
       effects.integerRange(amount,false,before)==expectedSize ||
       !effects.nonCodeSpan(data,8,0,write) || effects.nonCodeSpan(code,8,0,codeWrite) ||
       !effects.writeSpanFields(code,8,0,codeWrite,fields) ||
       fields!=std::set<IndirectAnalysis::Field>{{unsigned(item),0}} ||
       !refuse(object,48,8,before) || !refuse(object,57,8,write) ||
       !refuse(object,-1,8,write) || !refuse(object,INT64_MAX,8,write) ||
       effects.integerRange(wrapped,false,write)==ConstantRange(APInt(64,48)))return 1;
    json::Object row;
    if(!effects.scopeUnknownWrite(code,8,codeWrite,row) ||
       !effects.fields.at({unsigned(item),0}).unknown.count("unresolved_field_write"))return 1;
    // Both allocsize operands contribute; a wrapping product supplies no
    // capacity, and an unrelated data view cannot conceal code storage.
    allocate->removeFnAttr(Attribute::AllocSize);
    allocate->addFnAttr(Attribute::getWithAllocSizeArgs(context,0,1));
    fixed->setArgOperand(0,builder.getInt64(8));fixed->setArgOperand(1,builder.getInt64(8));
    if(!effects.nonCodeSpan(fixed,8,48,fixedUse))return 1;
    fixed->setArgOperand(1,builder.getInt64(4));
    if(!refuse(fixed,48,8,fixedUse))return 1;
    fixed->setArgOperand(0,builder.getInt64(-1));fixed->setArgOperand(1,builder.getInt64(2));
    if(!refuse(fixed,48,8,fixedUse))return 1;
    allocate->removeFnAttr(Attribute::AllocSize);
    if(!refuse(fixed,48,8,fixedUse))return 1;
    allocate->addFnAttr(Attribute::getWithAllocSizeArgs(context,0,std::nullopt));
    fixed->setArgOperand(0,builder.getInt64(64));
    int overlayItem=btf__add_struct(tailSource.btf.data,"tail_overlay_item",24);
    if(overlayItem<0 || btf__add_field(tailSource.btf.data,"word",word,0,0)<0 ||
       btf__add_field(tailSource.btf.data,"callback",callback,64,0)<0 ||
       btf__add_field(tailSource.btf.data,"other",word,128,0)<0)return 2;
    int overlap=btf__add_union(tailSource.btf.data,"tail_overlay",24);
    if(overlap<0 || btf__add_field(tailSource.btf.data,"data",item,0,0)<0 ||
       btf__add_field(tailSource.btf.data,"overlay",overlayItem,0,0)<0)return 2;
    int overlayParent=parent(overlap,"tail_overlay_parent");if(overlayParent<0)return 2;
    tailSource.effectSourceViews[fixed].push_back({fixed,0,unsigned(overlayParent),{fixed}});
    fields.clear();
    if(effects.nonCodeSpan(fixed,8,48,fixedUse) || !effects.writeSpanFields(fixed,8,48,fixedUse,fields) ||
       !fields.count({unsigned(overlayItem),1}))return 1;
    tailSource.effectSourceViews[fixed].clear();
    effects.erasedCodeFields.insert({unsigned(item),1});
    if(effects.nonCodeSpan(fixed,8,48,fixedUse))return 1;
    effects.erasedCodeFields.erase({unsigned(item),1});
    int malformed=parent(item,"tail_bad_prefix",64);if(malformed<0)return 2;
    tailSource.effectSourceViews[fixed].push_back({fixed,0,unsigned(malformed),{fixed}});
    if(!refuse(fixed,48,8,fixedUse))return 1;
    tailSource.effectSourceViews[fixed].clear();
    // A changing condition from a cycle cannot prune earlier PHI inputs.
    auto *cycling=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
      GlobalValue::ExternalLinkage,"cyclic_condition_control",tails);
    auto *seed=BasicBlock::Create(context,"seed",cycling),*header=BasicBlock::Create(context,"header",cycling);
    auto *left=BasicBlock::Create(context,"left",cycling),*right=BasicBlock::Create(context,"right",cycling);
    auto *merge=BasicBlock::Create(context,"merge",cycling),*finish=BasicBlock::Create(context,"finish",cycling);
    builder.SetInsertPoint(seed);builder.CreateBr(header);builder.SetInsertPoint(header);
    auto *step=builder.CreatePHI(builder.getInt64Ty(),2);step->addIncoming(builder.getInt64(0),seed);
    auto *changing=builder.CreateICmpEQ(step,builder.getInt64(0));builder.CreateCondBr(changing,left,right);
    builder.SetInsertPoint(left);builder.CreateBr(merge);builder.SetInsertPoint(right);builder.CreateBr(merge);
    builder.SetInsertPoint(merge);auto *remember=builder.CreatePHI(builder.getInt64Ty(),2);
    remember->addIncoming(builder.getInt64(2),left);remember->addIncoming(cycling->getArg(0),right);
    auto *next=builder.CreateAdd(step,builder.getInt64(1));step->addIncoming(next,merge);
    builder.CreateCondBr(builder.CreateICmpULT(next,builder.getInt64(3)),header,finish);
    auto *accepted=BasicBlock::Create(context,"accepted",cycling),*done=BasicBlock::Create(context,"done",cycling);
    builder.SetInsertPoint(finish);builder.CreateCondBr(changing,accepted,done);
    builder.SetInsertPoint(accepted);auto *cyclicUse=builder.CreateRetVoid();
    builder.SetInsertPoint(done);builder.CreateRetVoid();
    if(effects.integerRange(remember,false,cyclicUse)==ConstantRange(APInt(64,2)) || verifyModule(tails,&errs()))return 1;
    outs()<<"Acyclic PHI path facts and checked allocation sizes bound native flexible tails; callback/erased overlays, overruns, missing contracts, malformed tails and cyclic predicates stay protected: pass\n";
  }
  {
    auto *physical=add->getValueType();
    auto bytes=module->getDataLayout().getTypeAllocSize(physical).getFixedValue();
    int word=btf__add_int(source.btf.data,"zero_projection_word",8,0);
    int container=btf__add_union(source.btf.data,"zero_projection_union",bytes+8);
    if(word<0 || container<0 || btf__add_field(source.btf.data,"ops",expected,0,0)<0 ||
       btf__add_field(source.btf.data,"other",word,0,0)<0)return 2;
    int parent=btf__add_struct(source.btf.data,"zero_projection_parent",bytes+8);
    if(parent<0 || btf__add_field(source.btf.data,"nested",container,0,0)<0)return 2;
    auto refresh=[&] {
      uint32_t size=0;auto *raw=btf__raw_data(source.btf.data,&size);
      auto path=std::string(argv[2])+".zero-projection.btf";std::error_code error;
      raw_fd_ostream output(path,error);if(error || !raw)return false;
      output.write(static_cast<const char *>(raw),size);output.close();
      source.sourceTypes=std::make_unique<ImageTypes>(path.c_str(),module->getDataLayout());
      return true;
    };
    if(!refresh())return 2;
    if(source.zeroStorageRecord(physical,parent)!=expected){errs()<<"missing unique zero projection\n";return 1;}
    int shifted=btf__add_struct(source.btf.data,"zero_projection_shifted",bytes+8);
    if(shifted<0 || btf__add_field(source.btf.data,"prefix",word,0,0)<0 ||
       btf__add_field(source.btf.data,"ops",expected,64,0)<0)return 2;
    if(!refresh())return 2;
    if(source.zeroStorageRecord(physical,shifted)){errs()<<"accepted shifted projection\n";return 1;}
    int duplicate=btf__add_struct(source.btf.data,"zero_projection_other_ops",bytes);
    auto *layout=source.btf.type(expected);
    for(unsigned i=0;i<btf_vlen(layout);++i) {
      auto member=btf_members(layout)[i];
      auto name=StringRef(btf__name_by_offset(source.btf.data,member.name_off)).str();
      if(btf__add_field(source.btf.data,name.c_str(),member.type,member.offset,0)<0)return 2;
      layout=source.btf.type(expected); // libbpf can relocate the type storage.
    }
    int ambiguous=btf__add_union(source.btf.data,"zero_projection_ambiguous",bytes+8);
    if(duplicate<0 || ambiguous<0 || btf__add_field(source.btf.data,"first",expected,0,0)<0 ||
       btf__add_field(source.btf.data,"second",duplicate,0,0)<0)return 2;
    if(!refresh())return 2;
    if(source.zeroStorageRecord(physical,ambiguous)){errs()<<"selected ambiguous projection\n";return 1;}
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),{},false),
      GlobalValue::InternalLinkage,"zero_projection_control",module.get());
    auto *block=BasicBlock::Create(context,"entry",owner);IRBuilder<> builder(block);
    auto *base=builder.CreateAlloca(ArrayType::get(physical,4));
    source.objectAssumptions[base]=parent;
    auto *stride=builder.CreateGEP(physical,base,{builder.getInt64(1),builder.getInt32(0)});
    if(source.addressField(stride).first){errs()<<"accepted changed projection stride\n";return 1;}
    source.objectAssumptions.erase(base);builder.CreateRetVoid();owner->eraseFromParent();
    outs()<<"Anonymous zero-offset records retain actual native fields; shifted, ambiguous and changed-stride projections remain unresolved: pass\n";
  }
  // Array elements are actual embedded records. A flexible tail describes
  // its first element's container relationship, never its runtime capacity.
  {
    int word=btf__add_int(source.btf.data,"array_embedding_word",8,0);
    int fixed=btf__add_array(source.btf.data,word,expected,3);
    int flexible=btf__add_array(source.btf.data,word,expected,0);
    int fixedParent=btf__add_struct(source.btf.data,"fixed_embedding_parent",40);
    if(word<0 || fixed<0 || flexible<0 || fixedParent<0 ||
       btf__add_field(source.btf.data,"prefix",word,0,0)<0 ||
       btf__add_field(source.btf.data,"padding",word,64,0)<0 ||
       btf__add_field(source.btf.data,"elements",fixed,128,0)<0)return 2;
    int flexibleParent=btf__add_struct(source.btf.data,"flexible_embedding_parent",16);
    if(flexibleParent<0 || btf__add_field(source.btf.data,"prefix",word,0,0)<0 ||
       btf__add_field(source.btf.data,"padding",word,64,0)<0 ||
       btf__add_field(source.btf.data,"elements",flexible,128,0)<0)return 2;
    int interior=btf__add_struct(source.btf.data,"interior_zero_array",24);
    if(interior<0 || btf__add_field(source.btf.data,"prefix",word,0,0)<0 ||
       btf__add_field(source.btf.data,"elements",flexible,64,0)<0 ||
       btf__add_field(source.btf.data,"suffix",word,128,0)<0)return 2;
    int unionParent=btf__add_union(source.btf.data,"zero_array_union",8);
    if(unionParent<0 || btf__add_field(source.btf.data,"elements",flexible,0,0)<0 ||
       btf__add_field(source.btf.data,"other",word,0,0)<0)return 2;
    if(!source.embeddedRecord(fixedParent,expected,16) ||
       !source.embeddedRecord(fixedParent,expected,32) ||
       !source.embeddedRecord(flexibleParent,expected,16) ||
       source.embeddedRecord(fixedParent,expected,15) ||
       source.embeddedRecord(fixedParent,expected,17) ||
       source.embeddedRecord(fixedParent,expected,40) ||
       source.embeddedRecord(fixedParent,expected,-1) ||
       source.embeddedRecord(flexibleParent,expected,24) ||
       source.embeddedRecord(flexibleParent,source.objectType(unrelated),16) ||
       source.embeddedRecord(interior,expected,8) ||
       source.embeddedRecord(unionParent,expected,0) ||
       source.atOffset(flexibleParent,16)) {
      errs()<<"native array embedding supplied an unrelated element or flexible capacity\n";return 1;
    }
    errs()<<"Native fixed-array elements and first flexible-tail element identify containers; bounds and nominal identity remain separate: pass\n";
  }
  auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),
    {Type::getInt1Ty(context),Type::getInt1Ty(context)},false),
    GlobalValue::InternalLinkage,"object_type_controls",*module);
  auto *entry=BasicBlock::Create(context,"entry",function);
  auto *loop=BasicBlock::Create(context,"loop",function);
  auto *exit=BasicBlock::Create(context,"exit",function);
  IRBuilder<> builder(entry);auto *condition=function->getArg(0);
  function->getArg(0)->addAttr(Attribute::NoUndef);
  auto *same=builder.CreateSelect(condition,add,other);
  auto *different=builder.CreateSelect(condition,add,unrelated);
  auto *erased=builder.CreateSelect(condition,add,UndefValue::get(add->getType()));
  auto *nullable=builder.CreateSelect(condition,add,ConstantPointerNull::get(cast<PointerType>(add->getType())));
  auto *frozen=builder.CreateFreeze(same);
  builder.CreateBr(loop);builder.SetInsertPoint(loop);
  auto *seeded=builder.CreatePHI(add->getType(),2);
  seeded->addIncoming(add,entry);seeded->addIncoming(seeded,loop);
  auto *seedless=builder.CreatePHI(add->getType(),2);
  seedless->addIncoming(UndefValue::get(add->getType()),entry);seedless->addIncoming(seedless,loop);
  auto *links=module->getNamedGlobal("link_seed"),*changing=module->getNamedGlobal("changing_seed");
  if(!links || !changing)return 2;
  auto *loaded=builder.CreatePHI(links->getType(),2);
  auto *mismatched=builder.CreatePHI(changing->getType(),2);
  auto *strided=builder.CreatePHI(add->getType(),2);
  auto *badStride=builder.CreatePHI(add->getType(),2);
  auto *nextRecord=builder.CreateGEP(add->getValueType(),strided,builder.getInt64(1));
  strided->addIncoming(add,entry);strided->addIncoming(nextRecord,loop);
  auto *wrongStrideRecord=StructType::get(builder.getInt64Ty(),builder.getInt64Ty());
  auto *wrongNext=builder.CreateGEP(wrongStrideRecord,badStride,builder.getInt64(1));
  badStride->addIncoming(add,entry);badStride->addIncoming(wrongNext,loop);
  auto *byteStride=builder.CreateGEP(builder.getInt8Ty(),add,builder.getInt64(8));
  auto *next=builder.CreateLoad(links->getType(),builder.CreateStructGEP(links->getValueType(),loaded,0));
  loaded->addIncoming(links,entry);loaded->addIncoming(next,loop);
  auto *changed=builder.CreateLoad(changing->getType(),builder.CreateStructGEP(changing->getValueType(),mismatched,0));
  mismatched->addIncoming(changing,entry);mismatched->addIncoming(changed,loop);
  auto *firstCallback=module->getFunction("target_add"),*secondCallback=module->getFunction("target_xor");
  if(!firstCallback || !secondCallback)return 2;

  // Freezing possibly poison address bits can produce values outside the
  // selected function addresses. Retain those producers, but leave the
  // callable value set open. Freezing the condition first is still finite.
  {
    auto *test=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getInt1Ty(),builder.getInt1Ty()},false),GlobalValue::ExternalLinkage,
      "frozen_callback_values",*module);
    test->getArg(1)->addAttr(Attribute::NoUndef);
    IRBuilder<> build(BasicBlock::Create(context,"entry",test));
    auto *left=build.CreatePtrToInt(firstCallback,build.getInt64Ty());
    auto *right=build.CreatePtrToInt(secondCallback,build.getInt64Ty());
    auto *unsafe=build.CreateFreeze(build.CreateSelect(test->getArg(0),left,right));
    auto *nested=build.CreateSelect(test->getArg(1),unsafe,left);
    auto *safe=build.CreateFreeze(build.CreateSelect(build.CreateFreeze(test->getArg(0)),left,right));
    auto *defined=build.CreateFreeze(build.CreateSelect(test->getArg(1),left,right));
    auto *unsafePointer=build.CreateFreeze(build.CreateSelect(test->getArg(0),firstCallback,secondCallback));
    auto *nestedPointer=build.CreateSelect(test->getArg(1),unsafePointer,firstCallback);
    auto *safePointer=build.CreateFreeze(build.CreateSelect(build.CreateFreeze(test->getArg(0)),firstCallback,secondCallback));
    auto *definedPointer=build.CreateFreeze(build.CreateSelect(test->getArg(1),firstCallback,secondCallback));
    auto *unsafeObject=build.CreateFreeze(build.CreateSelect(test->getArg(0),unrelated,add));
    auto *safeObject=build.CreateFreeze(build.CreateSelect(test->getArg(1),unrelated,add));
    auto *unsafeRecord=build.CreateFreeze(build.CreateSelect(test->getArg(0),add,other));
    auto *safeRecord=build.CreateFreeze(build.CreateSelect(test->getArg(1),add,other));
    auto *unknownLoad=build.CreateLoad(build.getPtrTy(),unsafeRecord);
    auto *knownLoad=build.CreateLoad(build.getPtrTy(),safeRecord);
    auto *counter=module->getNamedGlobal("private_counter");if(!counter)return 2;
    auto *frozenData=build.CreateFreeze(build.CreateSelect(test->getArg(0),counter,counter));
    // Keep the select in IR: IRBuilder folds identical arms before freeze.
    auto *dataSelect=SelectInst::Create(test->getArg(0),counter,counter,"",cast<Instruction>(frozenData));
    cast<FreezeInst>(frozenData)->setOperand(0,dataSelect);
    build.CreateRetVoid();
    for(auto *value:{unsafePointer,nestedPointer}) {
      auto flow=source.effectFlow(value,nullptr);
      if(!flow.unknown.count("unbounded_frozen_pointer") ||
         flow.targets!=std::set<Function *>{firstCallback,secondCallback}) {
        errs()<<"frozen poison pointer supplied a closed callable value set\n";return 1;
      }
    }
    for(auto *value:{safePointer,definedPointer}) {
      auto flow=source.effectFlow(value,nullptr);
      if(!flow.unknown.empty() || flow.targets!=std::set<Function *>{firstCallback,secondCallback})return 1;
    }
    auto objects=source.objectAddresses(unsafeObject);
    if(!objects.unknown.count("unbounded_frozen_object") || objects.objects.size()!=2 ||
       !source.objectAddresses(safeObject).unknown.empty())return 1;
    // Key producers stay visible even while the frozen destination is open.
    source.bindings[unrelated].key=unrelated;source.bindings[add].key=add;
    Analysis::KeySet keys;std::set<Value *> keyPath;
    source.keyFlow(unsafeObject,keys,keyPath);
    if(!keys.unknown.count("unbounded_frozen_key") || keys.keys!=std::set<GlobalVariable *>{unrelated,add})return 1;
    source.bindings.erase(unrelated);source.bindings.erase(add);
    IndirectAnalysis frozenEffects(source);
    if(source.objectType(unsafeRecord) || source.objectType(safeRecord)!=expected ||
       !frozenEffects.readResidences(unsafeRecord,unknownLoad).empty() ||
       frozenEffects.readResidences(safeRecord,knownLoad).empty()) {
      errs()<<"frozen arbitrary pointer inherited a native field identity\n";return 1;
    }
    if(source.objectType(frozenData) || !frozenEffects.nonCodeSpan(counter,4,0,cast<Instruction>(frozenData)) ||
       frozenEffects.nonCodeSpan(frozenData,4,0,cast<Instruction>(frozenData)) ||
       !frozenEffects.sourceCodeValue(frozenData)) {
      errs()<<"frozen arbitrary pointer inherited a data storage proof\n";return 1;
    }
    for(auto *value:{unsafe,nested}) {
      auto flow=source.effectFlow(value,nullptr);
      if(!flow.unknown.count("unbounded_frozen_integer") ||
         flow.targets!=std::set<Function *>{firstCallback,secondCallback}) {
        errs()<<"frozen poison address bits supplied a closed callable value set\n";return 1;
      }
    }
    for(auto *value:{safe,defined}) {
      auto flow=source.effectFlow(value,nullptr);
      if(!flow.unknown.empty() || flow.targets!=std::set<Function *>{firstCallback,secondCallback}) {
        errs()<<"defined frozen callable values lost their finite target set\n";return 1;
      }
    }
    auto *caller=Function::Create(FunctionType::get(build.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"frozen_callback_actual",*module);
    IRBuilder<> actuals(BasicBlock::Create(context,"entry",caller));
    auto *call=actuals.CreateCall(test,{actuals.getFalse(),actuals.getTrue()});
    actuals.CreateRetVoid();
    source.indexSourceInputs(call,test);
    Analysis::CallContext frame{call,nullptr};
    auto contextual=source.effectFlow(unsafe,&frame);
    if(!contextual.unknown.empty() || contextual.targets!=std::set<Function *>{secondCallback}) {
      errs()<<"defined source actual lost its frozen callable value\n";return 1;
    }
    auto pointerContext=source.effectFlow(unsafePointer,&frame);
    if(!pointerContext.unknown.empty() || pointerContext.targets!=std::set<Function *>{secondCallback})return 1;
    outs()<<"Frozen poison pointers and address bits retain open callable/key/object sets and storage obligations; defined selectors and actuals retain finite targets: pass\n";
  }

  // A variable record stride must not hide whole-object code transport.
  // The unaligned transport has no complete native field, so its source
  // object is marked; all derived addresses must retain that refusal.
  {
    Module erasedModule("indexed_erased_storage",context);
    erasedModule.setDataLayout(module->getDataLayout());erasedModule.setTargetTriple(module->getTargetTriple());
    Analysis erasedSource(erasedModule,argv[2],false);
    int word=btf__add_int(erasedSource.btf.data,"indexed_erasure_word",8,0);
    int record=btf__add_struct(erasedSource.btf.data,"indexed_erasure_record",16);
    if(word<0 || record<0 || btf__add_field(erasedSource.btf.data,"a",word,0,0)<0 ||
       btf__add_field(erasedSource.btf.data,"b",word,64,0)<0)return 2;
    uint32_t nativeSize=0;auto *native=btf__raw_data(erasedSource.btf.data,&nativeSize);
    std::error_code error;auto path=std::string(argv[2])+".indexed-erasure.btf";
    raw_fd_ostream nativeOutput(path,error);if(error || !native)return 2;
    nativeOutput.write(static_cast<const char *>(native),nativeSize);nativeOutput.close();
    erasedSource.sourceTypes=std::make_unique<ImageTypes>(path.c_str(),erasedModule.getDataLayout());
    auto *physical=StructType::get(builder.getInt64Ty(),builder.getInt64Ty());
    auto storage=[&](const char *name) {
      auto *global=new GlobalVariable(erasedModule,physical,false,GlobalValue::InternalLinkage,
        ConstantAggregateZero::get(physical),name);
      erasedSource.sourceStorage[global]={unsigned(record),0};return global;
    };
    auto *marked=storage("erased_storage"),*clean=storage("data_storage");
    auto *test=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getInt64Ty(),builder.getInt1Ty()},false),GlobalValue::ExternalLinkage,"erasure_effects",erasedModule);
    test->getArg(1)->addAttr(Attribute::NoUndef);
    auto *target=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"transported_code",erasedModule);
    auto *start=BasicBlock::Create(context,"entry",test),*body=BasicBlock::Create(context,"loop",test);
    auto *done=BasicBlock::Create(context,"exit",test);IRBuilder<> build(start);
    auto *transport=build.CreateStore(build.CreatePtrToInt(target,build.getInt64Ty()),
      build.CreateConstGEP1_64(build.getInt8Ty(),marked,1));transport->setAlignment(Align(1));
    auto *choice=build.CreateSelect(test->getArg(1),marked,clean);
    auto *selectedCode=build.CreateSelect(test->getArg(1),target,
      ConstantPointerNull::get(cast<PointerType>(target->getType())));
    auto *selectedBits=build.CreateSelect(test->getArg(1),
      build.CreatePtrToInt(target,build.getInt64Ty()),test->getArg(0));
    auto *frozenCode=build.CreateFreeze(selectedCode);
    auto *narrowCode=build.CreateZExt(build.CreateTrunc(selectedBits,build.getInt32Ty()),build.getInt64Ty());
    auto *taggedCode=build.CreateOr(selectedBits,build.getInt64(1));
    auto *frozenChoice=build.CreateFreeze(choice);build.CreateBr(body);build.SetInsertPoint(body);
    auto *merged=build.CreatePHI(marked->getType(),2);
    merged->addIncoming(marked,start);merged->addIncoming(clean,body);
    auto *mergedCode=build.CreatePHI(target->getType(),2);
    mergedCode->addIncoming(target,start);mergedCode->addIncoming(mergedCode,body);
    auto *dataCycle=build.CreatePHI(build.getInt64Ty(),2);
    dataCycle->addIncoming(test->getArg(0),start);dataCycle->addIncoming(dataCycle,body);
    build.CreateCondBr(test->getArg(1),body,done);build.SetInsertPoint(done);
    SmallVector<GlobalVariable *,8> codeSlots;
    SmallVector<Value *,8> transported{selectedCode,selectedBits,frozenCode,narrowCode,taggedCode,mergedCode};
    for(auto *value:transported) {
      auto *slot=new GlobalVariable(erasedModule,value->getType(),false,GlobalValue::InternalLinkage,
        Constant::getNullValue(value->getType()),"merged_code_slot");
      erasedSource.sourceStorage[slot]={unsigned(word),0};
      build.CreateStore(value,slot);codeSlots.push_back(slot);
    }
    auto *dataSlot=new GlobalVariable(erasedModule,build.getInt64Ty(),false,GlobalValue::InternalLinkage,
      build.getInt64(0),"merged_data_slot");
    erasedSource.sourceStorage[dataSlot]={unsigned(word),0};build.CreateStore(dataCycle,dataSlot);
    auto indexed=[&](Value *seed) {
      return build.CreateStructGEP(physical,build.CreateGEP(physical,seed,test->getArg(0)),1);
    };
    auto *direct=indexed(marked),*selected=indexed(choice),*frozenAddress=indexed(frozenChoice);
    auto *phiAddress=indexed(merged),*ordinary=indexed(clean);
    auto integerAddress=[&](Value *seed) {
      auto *bits=build.CreatePtrToInt(seed,build.getInt64Ty());
      auto *adjusted=build.CreateAdd(bits,test->getArg(0));
      return build.CreateIntToPtr(build.CreateSub(adjusted,test->getArg(0)),marked->getType());
    };
    auto *decoded=integerAddress(marked),*cleanDecoded=integerAddress(clean);
    auto *choiceDecoded=integerAddress(choice),*phiDecoded=integerAddress(merged);
    auto *narrowDecoded=build.CreateIntToPtr(build.CreateZExt(
      build.CreateTrunc(build.CreatePtrToInt(marked,build.getInt64Ty()),build.getInt32Ty()),build.getInt64Ty()),marked->getType());
    // The declaration must precede the checked use. LLVM's value-dominance
    // API does not consider a definition available inside that definition.
    auto *declaration=build.CreateLoad(build.getInt64Ty(),clean);
    auto *write=build.CreateStore(build.getInt64(0),ordinary);build.CreateRetVoid();
    for(auto *address:{decoded,cleanDecoded,choiceDecoded,phiDecoded,narrowDecoded})
      erasedSource.sourceViews[address]={{address,0,unsigned(record),{declaration}}};
    IndirectAnalysis erasedEffects(erasedSource);
    if(!erasedEffects.erasedCodeObjects.count(marked) ||
       erasedEffects.erasedCodeObjects.count(clean))return 1;
    for(auto *slot:codeSlots)if(!erasedEffects.erasedCodeObjects.count(slot) ||
        erasedEffects.nonCodeSpan(slot,8,0,write)) {
      errs()<<"stored SSA code transport was classified as ordinary data\n";return 1;
    }
    for(auto *value:{choice,static_cast<Value *>(dataCycle),static_cast<Value *>(test->getArg(0))})
      if(IndirectAnalysis::codeValue(value))return 1;
    if(erasedEffects.erasedCodeObjects.count(dataSlot) || !erasedEffects.nonCodeSpan(dataSlot,8,0,write))return 1;
    for(auto *address:{direct,selected,frozenAddress,phiAddress}) {
      std::set<IndirectAnalysis::Field> fields;json::Object row;
      if(erasedSource.objectType(cast<GetElementPtrInst>(address)->getPointerOperand())!=unsigned(record) ||
         erasedEffects.nonCodeSpan(address,8,0,write) ||
         erasedEffects.writeSpanFields(address,8,0,write,fields) ||
         erasedEffects.scopeUnknownWrite(address,8,write,row)) {
        errs()<<"indexed address lost whole-object code transport\n";return 1;
      }
    }
    for(auto *address:{decoded,choiceDecoded,phiDecoded,narrowDecoded}) {
      std::set<IndirectAnalysis::Field> fields;json::Object row;
      if(erasedSource.objectType(address) ||
         erasedEffects.nonCodeSpan(address,8,0,write) ||
         erasedEffects.writeSpanFields(address,8,0,write,fields) ||
         erasedEffects.scopeUnknownWrite(address,8,write,row)) {
        errs()<<"integer-derived address lost whole-object code transport\n";return 1;
      }
    }
    std::set<IndirectAnalysis::Field> cleanFields;
    if(erasedSource.objectType(cleanDecoded) ||
       !erasedEffects.nonCodeSpan(cleanDecoded,8,0,write) ||
       !erasedEffects.writeSpanFields(cleanDecoded,8,0,write,cleanFields) ||
       !cleanFields.empty())return 1;
    if(!erasedEffects.nonCodeSpan(ordinary,8,0,write) || verifyModule(erasedModule,&errs()))return 1;
    outs()<<"Indexed addresses retain code transport through GEP/select/freeze/PHI; unmarked native storage stays data; pointer types unchanged: pass\n";
    outs()<<"Integer-derived addresses retain code transport through arithmetic, merges and width changes; clean spans stay data without pointer recovery: pass\n";
    outs()<<"Stored SSA functions survive pointer/integer selects, freeze, width changes, tags and seeded cycles; data-only cycles and address selections stay data: pass\n";
  }
  IRBuilder<> mergePhis(loop->getFirstNonPHI());
  auto *callbacks=mergePhis.CreatePHI(firstCallback->getType(),2);
  callbacks->addIncoming(firstCallback,entry);
  callbacks->addIncoming(builder.CreateSelect(condition,callbacks,secondCallback),loop);
  auto *unknownCallback=mergePhis.CreatePHI(firstCallback->getType(),2);
  unknownCallback->addIncoming(UndefValue::get(firstCallback->getType()),entry);
  unknownCallback->addIncoming(unknownCallback,loop);
  auto *memoryCallback=mergePhis.CreatePHI(firstCallback->getType(),2);
  auto *callbackSlot=new GlobalVariable(*module,firstCallback->getType(),false,
    GlobalValue::InternalLinkage,firstCallback,"merge_callback_storage");
  memoryCallback->addIncoming(firstCallback,entry);
  memoryCallback->addIncoming(builder.CreateLoad(firstCallback->getType(),callbackSlot),loop);
  auto *firstKey=new GlobalVariable(*module,builder.getInt64Ty(),false,
    GlobalValue::InternalLinkage,builder.getInt64(0),"merge_first_key");
  auto *secondKey=new GlobalVariable(*module,builder.getInt64Ty(),false,
    GlobalValue::InternalLinkage,builder.getInt64(0),"merge_second_key");
  auto *keys=mergePhis.CreatePHI(firstKey->getType(),2);
  keys->addIncoming(firstKey,entry);
  keys->addIncoming(builder.CreateSelect(condition,keys,secondKey),loop);
  builder.CreateCondBr(condition,loop,exit);builder.SetInsertPoint(exit);builder.CreateRetVoid();
  {
    int pointer=btf__add_ptr(source.btf.data,source.prototype(firstCallback));
    if(pointer<0)return 2;
    auto slot=[&](StringRef name,GlobalValue::LinkageTypes linkage=GlobalValue::ExternalLinkage) {
      if(btf__add_var(source.btf.data,name.str().c_str(),BTF_VAR_GLOBAL_ALLOCATED,pointer)<0)return static_cast<GlobalVariable *>(nullptr);
      auto *global=new GlobalVariable(*module,firstCallback->getType(),false,linkage,
        ConstantPointerNull::get(cast<PointerType>(firstCallback->getType())),name);
      global->setDSOLocal(true);return global;
    };
    auto *full=slot("scalar_callback_full"),*partial=slot("scalar_callback_partial");
    auto *atomic=slot("scalar_callback_atomic"),*weak=slot("scalar_callback_weak",GlobalValue::WeakAnyLinkage);
    if(!full || !partial || !atomic || !weak)return 2;
    auto *writer=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
      GlobalValue::ExternalLinkage,"scalar_callback_writer",*module);
    IRBuilder<> stores(BasicBlock::Create(context,"entry",writer));
    auto *written=stores.CreateStore(secondCallback,full);
    auto *loaded=stores.CreateLoad(firstCallback->getType(),full);
    auto *shortWrite=stores.CreateStore(stores.getInt32(0),partial);
    auto *exchange=stores.CreateAtomicRMW(AtomicRMWInst::Xchg,atomic,firstCallback,MaybeAlign(8),AtomicOrdering::Monotonic);
    stores.CreateLoad(firstCallback->getType(),atomic);
    auto *outside=stores.CreateGEP(stores.getInt8Ty(),full,stores.getInt64(8));
    auto *overrun=stores.CreateStore(firstCallback,outside);stores.CreateRetVoid();
    std::string path=std::string(argv[2])+".scalar-callback-controls.btf";unsigned size=0;
    auto *raw=btf__raw_data(source.btf.data,&size);std::error_code error;
    raw_fd_ostream output(path,error);if(error || !raw)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    Analysis slots(*module,path.c_str(),false);
    for(auto *global:{full,partial,atomic}) {
      if(!slots.callbackTables.count(global) || slots.callbackTables.at(global).closedStorage ||
         slots.callbackTables.at(global).readonly ||
         !slots.callbackTables.at(global).values.unknown.count("unclosed_callback_storage")) {
        errs()<<"exact escaped scalar callback producers were lost or closed\n";return 1;
      }
    }
    if(slots.callbackTable(outside) || slots.callbackTables.count(weak) ||
       !slots.callbackTables.at(full).values.targets.count(secondCallback) ||
       !llvm::is_contained(slots.callbackTables.at(full).writers,written) ||
       !llvm::is_contained(slots.callbackTables.at(partial).writers,shortWrite) ||
       !llvm::is_contained(slots.callbackTables.at(atomic).writers,exchange) ||
       !slots.callbackTables.at(atomic).values.targets.count(firstCallback) ||
       !slots.callbackTables.at(atomic).values.unknown.count("atomic_callback_storage"))return 1;
    IndirectAnalysis effects(slots);effects.discover();
    auto unknownSite=[&](Instruction *write) {
      return llvm::any_of(effects.unattributedWrites,[&](const json::Value &row) {
        auto *object=row.getAsObject();
        return object && object->getString("function")==writer->getName() &&
          object->getInteger("instruction")==slots.positions[write];
      });
    };
    if(effects.globalWrites.size()!=2 || unknownSite(written) || unknownSite(exchange) ||
       !unknownSite(shortWrite) || !unknownSite(overrun))return 1;
    Flow values;
    if(!slots.callbackTableFlow(loaded,values) || !values.targets.count(secondCallback) ||
       !values.unknown.count("unclosed_callback_storage") || verifyModule(*module,&errs()))return 1;
    ValueToValueMapTy mapping;
    auto lowered=CloneModule(*module,mapping,[](const GlobalValue *value) {
      return value->getName().starts_with("scalar_callback_") ||
        value->getName()=="target_add" || value->getName()=="target_xor";
    });
    auto *previous=std::getenv("EBPFOS_STATIC_CALL_BTF");
    std::optional<std::string> saved=previous ? std::optional<std::string>(previous) : std::nullopt;
    setenv("EBPFOS_STATIC_CALL_BTF",path.c_str(),1);
    auto restore=make_scope_exit([&] {
      if(saved)setenv("EBPFOS_STATIC_CALL_BTF",saved->c_str(),1);else unsetenv("EBPFOS_STATIC_CALL_BTF");
    });
    ModuleAnalysisManager analyses;IndirectLower lowering;lowering.run(*lowered,analyses);
    auto *bindings=lowered->getNamedMetadata("ebpfos.global.bindings");
    std::set<std::string> published;
    if(!bindings)return 1;
    for(auto *binding:bindings->operands()) {
      auto *object=cast<GlobalVariable>(cast<ValueAsMetadata>(binding->getOperand(1))->getValue());
      if(!object->getName().starts_with("scalar_callback_"))continue;
      if(ebpfos::bindingComplete(*cast<MDNode>(binding->getOperand(0))))return 1;
      auto *writers=cast<MDNode>(binding->getOperand(3));
      if(writers->getNumOperands()!=1 ||
         cast<ValueAsMetadata>(writers->getOperand(0))->getValue()->getName()!=writer->getName())return 1;
      published.insert(object->getName().str());
    }
    if(published!=std::set<std::string>{full->getName().str(),atomic->getName().str()} ||
       verifyModule(*lowered,&errs()))return 1;
    outs()<<"Exact escaped scalar callbacks retain typed stores and atomic writers; partial writes, overruns, weak definitions and unresolved producers stay open: pass\n";
    writer->eraseFromParent();for(auto *global:{full,partial,atomic,weak})global->eraseFromParent();
  }
  {
    Module cpu("lowered_cpu_effect_controls",context);
    cpu.setDataLayout(module->getDataLayout());cpu.setTargetTriple(module->getTargetTriple());
    int word=btf__add_int(source.btf.data,"cpu_effect_word",8,0);
    int code=btf__add_ptr(source.btf.data,source.prototype(firstCallback));
    int record=btf__add_struct(source.btf.data,"cpu_effect_record",16);
    if(word<0 || code<0 || record<0 || btf__add_field(source.btf.data,"data",word,0,0)<0 ||
       btf__add_field(source.btf.data,"callback",code,64,0)<0)return 2;
    int pointer=btf__add_ptr(source.btf.data,record);
    auto descriptor=[&](const char *name) {
      int proto=btf__add_func_proto(source.btf.data,word);
      if(proto<0 || btf__add_func_param(source.btf.data,"object",pointer)<0 ||
         btf__add_func_param(source.btf.data,"value",word)<0)return -1;
      return btf__add_func(source.btf.data,name,BTF_FUNC_GLOBAL,proto);
    };
    int arithmetic=descriptor("bpf_ebpfos_kop_percpu_add64");
    int store=descriptor("bpf_ebpfos_kop_percpu_regstore64");
    auto *physical=StructType::get(builder.getInt64Ty(),builder.getPtrTy());
    auto object=[&](const char *name) {
      if(btf__add_var(source.btf.data,name,BTF_VAR_STATIC,record)<0)return static_cast<GlobalVariable *>(nullptr);
      auto *g=new GlobalVariable(cpu,physical,false,GlobalValue::InternalLinkage,
        ConstantAggregateZero::get(physical),name);g->setSection(".data..percpu");
      g->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{}));return g;
    };
    auto *plain=object("cpu_effect_data");
    if(btf__add_var(source.btf.data,"cpu_effect_erased",BTF_VAR_STATIC,word)<0)return 2;
    auto *erased=new GlobalVariable(cpu,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
      builder.getInt64(0),"cpu_effect_erased");erased->setSection(".data..percpu");
    erased->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{}));
    if(arithmetic<0 || store<0 || !plain || !erased)return 2;
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::InternalLinkage,"cpu_effect_writer",cpu);
    IRBuilder<> emit(BasicBlock::Create(context,"entry",owner));
    auto operation=[&](unsigned id,GlobalVariable *g,unsigned bits,unsigned offset,Value *value,bool rmw) {
      auto *result=koperation_data::emitKoperation(emit,id,offset,{g,value},64,true,0,false,true);
      auto *call=cast<CallInst>(cast<ExtractValueInst>(result)->getAggregateOperand());
      call->setMetadata(rmw ? "ebpfos.koperation.percpu-rmw" : "ebpfos.koperation.percpu-regstore",
        MDNode::get(context,{ConstantAsMetadata::get(emit.getInt32(bits)),ConstantAsMetadata::get(emit.getInt32(offset))}));
      return call;
    };
    auto *data=operation(arithmetic,plain,64,0,emit.getInt64(1),true);
    auto *callback=operation(arithmetic,plain,64,8,emit.getInt64(1),true);
    auto *overrun=operation(arithmetic,plain,64,12,emit.getInt64(1),true);
    auto *width=operation(arithmetic,plain,32,0,emit.getInt64(1),true);
    auto *missing=operation(arithmetic,plain,64,0,emit.getInt64(1),true);
    missing->setMetadata("ebpfos.koperation.percpu-rmw",nullptr);
    auto *target=Function::Create(firstCallback->getFunctionType(),GlobalValue::ExternalLinkage,"cpu_effect_target",cpu);
    auto *transport=operation(store,erased,64,0,target,false);emit.CreateRetVoid();
    std::string path=std::string(argv[2])+".cpu-write-controls.btf";unsigned size=0;
    auto *raw=btf__raw_data(source.btf.data,&size);std::error_code error;
    raw_fd_ostream output(path,error);if(error || !raw)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    Analysis native(cpu,path.c_str(),false);IndirectAnalysis effects(native,&native.btf);
    if(effects.callEffects(data).reads || effects.callEffects(data).writes ||
       !effects.callEffects(callback).reads || !effects.callEffects(callback).writes ||
       !effects.callEffects(overrun).writes || !effects.callEffects(width).writes ||
       !effects.callEffects(missing).writes || !effects.callEffects(transport).writes)return 1;
    ebpfos::BTF other(argv[2]);IndirectAnalysis wrongImage(native,&other);
    if(!wrongImage.callEffects(data).writes)return 1;
    effects.discover();
    auto field=IndirectAnalysis::Field{unsigned(record),1};
    if(effects.cpuDataWrites!=1 || !effects.fields.count(field) ||
       effects.fields.at(field).unknown.empty() || !effects.fields.at(field).writers.count(owner) ||
       verifyModule(cpu,&errs()))return 1;
    outs()<<"Lowered CPU writes use the execution descriptor and native source span; callback arithmetic, erased code, overruns, wrong widths/images and missing footprints stay unresolved: pass\n";
    // The execution image has one section root, while source BTF retains
    // the original variables. Exercise the actual area-operation producers.
    auto *execution=btf__new_empty();
    if(!execution || btf__add_btf(execution,source.btf.data)<0)return 2;
    // Earlier source controls have standalone per-CPU sections. This
    // distinct descriptor image exposes only the one area section.
    for(unsigned id=1;id<btf__type_cnt(execution);++id) {
      auto *type=btf__type_by_id(execution,id);
      if(!btf_is_datasec(type) || StringRef(btf__name_by_offset(execution,type->name_off))!=".data..percpu")continue;
      int name=btf__add_str(execution,".controls.original-percpu");if(name<0)return 2;
      const_cast<btf_type *>(btf__type_by_id(execution,id))->name_off=name;
    }
    unsigned plainVar=native.variable(plain),erasedVar=native.variable(erased);
    int areaRecord=btf__add_struct(execution,"__percpu_layout",32);
    if(areaRecord<0 || btf__add_field(execution,"padding",word,0,0)<0 ||
       btf__add_field(execution,plain->getName().str().c_str(),record,64,0)<0 ||
       btf__add_field(execution,erased->getName().str().c_str(),word,192,0)<0)return 2;
    int areaVar=btf__add_var(execution,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,areaRecord);
    if(areaVar<0 || btf__add_datasec(execution,".data..percpu",32)<0 ||
       btf__add_datasec_var_info(execution,areaVar,0,32)<0)return 2;
    auto areaDescriptor=[&](const char *name,bool immediate) {
      int proto=btf__add_func_proto(execution,word);
      if(proto<0 || btf__add_func_param(execution,"object",pointer)<0 ||
         (!immediate && btf__add_func_param(execution,"value",word)<0))return -1;
      return btf__add_func(execution,name,BTF_FUNC_GLOBAL,proto);
    };
    int areaArithmetic=areaDescriptor("bpf_ebpfos_kop_percpu_area_add64",false);
    int areaRegister=areaDescriptor("bpf_ebpfos_kop_percpu_area_regstore64",false);
    int areaImmediate=areaDescriptor("bpf_ebpfos_kop_percpu_area_store64",true);
    auto writeBtf=[&](struct btf *data,const std::string &file) {
      unsigned bytes=0;auto *buffer=btf__raw_data(data,&bytes);
      std::error_code failure;raw_fd_ostream stream(file,failure);
      if(failure || !buffer)return false;
      stream.write(static_cast<const char *>(buffer),bytes);stream.close();return true;
    };
    std::string areaPath=path+".area";
    if(areaArithmetic<0 || areaRegister<0 || areaImmediate<0 || !writeBtf(execution,areaPath))return 2;
    btf__free(execution);
    if(btf__add_datasec(source.btf.data,".data..percpu",24)<0 ||
       btf__add_datasec_var_info(source.btf.data,plainVar,0,16)<0 ||
       btf__add_datasec_var_info(source.btf.data,erasedVar,16,8)<0 ||
       !writeBtf(source.btf.data,path))return 2;
    auto number=[&](uint64_t n){return ConstantAsMetadata::get(builder.getInt32(n));};
    auto bindSource=[&](GlobalVariable *g,unsigned variable,unsigned type,unsigned offset) {
      g->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(variable),number(type)}));
      g->setMetadata("ebpfos.percpu.area",MDNode::get(context,
        {number(areaVar),number(areaRecord),number(offset),number(32)}));
    };
    bindSource(plain,plainVar,record,8);bindSource(erased,erasedVar,word,24);
    auto *areaRoot=new GlobalVariable(cpu,StructType::get(context),false,
      GlobalValue::ExternalLinkage,nullptr,"__percpu_area");areaRoot->setSection(".ksyms");
    areaRoot->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(areaVar),number(areaRecord)}));
    areaRoot->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,number(32)));
    auto *table=cpu.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
    for(auto [name,id]:{std::pair{"percpu_area_add64",areaArithmetic},
                       std::pair{"percpu_area_regstore64",areaRegister},
                       std::pair{"percpu_area_store64",areaImmediate}})
      table->addOperand(MDNode::get(context,{MDString::get(context,name),number(id)}));
    emit.SetInsertPoint(owner->getEntryBlock().getTerminator());
    auto *point=emit.CreateCall(Intrinsic::getDeclaration(&cpu,Intrinsic::donothing));
    auto *last=point->getPrevNode();
    if(!x86_effects::cpuNativeArithmetic(*point,plain,64,emit.getInt64(1),"add",0)) {
      errs()<<"area data arithmetic producer failed\n";return 1;
    }
    auto *areaData=cast<CallInst>(last->getNextNode());
    last=point->getPrevNode();
    auto *address=emit.CreateGEP(emit.getInt8Ty(),plain,emit.getInt64(8));
    if(!x86_effects::cpuNativeArithmetic(*point,address,64,emit.getInt64(1),"add",0)) {
      errs()<<"area callback arithmetic producer failed\n";return 1;
    }
    auto *areaCallback=cast<CallInst>(last->getNextNode());
    emit.SetInsertPoint(point);
    if(!x86_effects::cpuNativeImmediateStore(emit,plain,64,emit.getInt64(7))) {
      errs()<<"area immediate producer failed\n";return 1;
    }
    auto *areaStore=cast<CallInst>(cast<ExtractValueInst>(point->getPrevNode())->getAggregateOperand());
    if(!x86_effects::cpuNativeRegisterStore(emit,erased,64,target)) {
      errs()<<"area register producer failed\n";return 1;
    }
    auto *areaCode=cast<CallInst>(cast<ExtractValueInst>(point->getPrevNode())->getAggregateOperand());
    point->eraseFromParent();
    Analysis areaSource(cpu,path.c_str(),false);ebpfos::BTF areaImage(areaPath.c_str());
    IndirectAnalysis areaEffects(areaSource,&areaImage);
    auto actual=ebpfos::percpuStoreFootprint(*areaData,areaImage);
    int64_t actualOffset=0,sourceOffset=0;
    auto recovered=areaEffects.loweredCpuMemory(areaData);
    if(!actual || !recovered ||
       GetPointerBaseWithConstantOffset(actual->first,actualOffset,cpu.getDataLayout())!=areaRoot || actualOffset!=8 ||
       GetPointerBaseWithConstantOffset(recovered->first,sourceOffset,cpu.getDataLayout())!=plain || sourceOffset ||
       areaEffects.callEffects(areaData).writes || areaEffects.callEffects(areaStore).writes ||
       !areaEffects.callEffects(areaCallback).writes || !areaEffects.callEffects(areaCode).writes) {
      errs()<<"area source positive boundary failed: footprint="<<bool(actual)<<" recovered="<<bool(recovered)
        <<" actual="<<actualOffset<<" source="<<sourceOffset
        <<" data="<<areaEffects.callEffects(areaData).writes<<" immediate="<<areaEffects.callEffects(areaStore).writes
        <<" callback="<<areaEffects.callEffects(areaCallback).writes<<" erased="<<areaEffects.callEffects(areaCode).writes<<'\n';
      if(recovered)errs()<<"recovered_address="<<*recovered->first<<'\n';return 1;
    }
    auto *original=areaData->getMetadata("ebpfos.koperation.percpu-source");
    auto rejected=[&]() {IndirectAnalysis probe(areaSource,&areaImage);return probe.callEffects(areaData).writes;};
    areaData->setMetadata("ebpfos.koperation.percpu-source",nullptr);
    if(!rejected()) {errs()<<"missing area source accepted\n";return 1;}
    for(uint64_t wrong:{1ULL,8ULL,16ULL,~0ULL}) {
      areaData->setMetadata("ebpfos.koperation.percpu-source",MDNode::get(context,
        {ValueAsMetadata::get(plain),ConstantAsMetadata::get(emit.getInt64(wrong))}));
      if(!rejected()) {errs()<<"wrong area source offset accepted: "<<wrong<<'\n';return 1;}
    }
    areaData->setMetadata("ebpfos.koperation.percpu-source",original);
    bindSource(plain,plainVar,record,0);if(!rejected()) {errs()<<"wrong area mapping accepted\n";return 1;}
    bindSource(plain,plainVar,record,8);
    // The same area mapping survives this_cpu_ptr selection and ordinary
    // atomics. It narrows storage effects, without retyping the helper result.
    emit.SetInsertPoint(owner->getEntryBlock().getTerminator());
    auto *selector=ConstantExpr::getIntToPtr(emit.getInt64(154),emit.getPtrTy());
    auto *selected=emit.CreateCall(FunctionType::get(emit.getPtrTy(),{emit.getPtrTy()},false),selector,{areaRoot});
    auto *selectedData=emit.CreateGEP(emit.getInt8Ty(),selected,emit.getInt64(8));
    auto *selectedCode=emit.CreateGEP(emit.getInt8Ty(),selected,emit.getInt64(16));
    auto *selectedEnd=emit.CreateGEP(emit.getInt8Ty(),selected,emit.getInt64(20));
    auto *selectedWrite=emit.CreateAtomicRMW(AtomicRMWInst::Add,selectedData,emit.getInt64(1),
      MaybeAlign(8),AtomicOrdering::SequentiallyConsistent);
    IndirectAnalysis selection(areaSource,&areaImage);std::set<IndirectAnalysis::Field> selectedFields;
    if(!selection.nonCodeSpan(selectedData,8,0,selectedWrite) ||
       selection.nonCodeSpan(selectedCode,8,0,selectedWrite) ||
       selection.nonCodeSpan(selectedEnd,8,0,selectedWrite) ||
       selection.nonCodeSpan(selectedData,8,-1,selectedWrite) ||
       !selection.writeSpanFields(selectedCode,8,0,selectedWrite,selectedFields) ||
       selectedFields!=std::set<IndirectAnalysis::Field>{{unsigned(record),1}} ||
       areaSource.objectType(selected) || areaSource.objectType(selectedData)){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    auto selectionRefused=[&] {
      IndirectAnalysis probe(areaSource,&areaImage);
      return !probe.nonCodeSpan(selectedData,8,0,selectedWrite);
    };
    auto *rootIdentity=areaRoot->getMetadata("ebpfos.percpu.symbol");
    areaRoot->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(areaVar),number(record)}));
    if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    areaRoot->setMetadata("ebpfos.percpu.symbol",rootIdentity);
    auto *rootExtent=areaRoot->getMetadata("ebpfos.percpu.area.root");
    areaRoot->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,number(24)));
    if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    areaRoot->setMetadata("ebpfos.percpu.area.root",rootExtent);
    bindSource(plain,plainVar,record,0);if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    bindSource(plain,plainVar,record,8);
    auto *binding=plain->getMetadata("ebpfos.percpu.symbol");
    plain->setMetadata("ebpfos.percpu.symbol",nullptr);if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    plain->setMetadata("ebpfos.percpu.symbol",binding);
    IndirectAnalysis wrongSelection(areaSource,&areaSource.btf);
    if(wrongSelection.nonCodeSpan(selectedData,8,0,selectedWrite)){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    selection.erasedCodeObjects.insert(plain);
    if(selection.nonCodeSpan(selectedData,8,0,selectedWrite)){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    selection.erasedCodeObjects.erase(plain);
    areaSource.effectSourceViews[selected]={{selected,0,unsigned(record),{selected}}};
    if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    areaSource.effectSourceViews.erase(selected);
    selected->setCalledOperand(ConstantExpr::getIntToPtr(emit.getInt64(153),emit.getPtrTy()));
    if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}selected->setCalledOperand(selector);
    auto *overlapping=const_cast<btf_member *>(btf_members(areaImage.type(areaRecord)));
    unsigned originalOffset=overlapping[2].offset;overlapping[2].offset=64;
    if(!selectionRefused()){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}overlapping[2].offset=originalOffset;
    auto *encoded=emit.CreateStore(ConstantExpr::getPtrToInt(target,emit.getInt64Ty()),selectedData);
    IndirectAnalysis encodedSelection(areaSource,&areaImage);
    if(encodedSelection.nonCodeSpan(selectedData,8,0,encoded) ||
       !encodedSelection.erasedCodeFields.count({unsigned(record),0})){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    encoded->eraseFromParent();
    auto *codeAssembly=emit.CreateCall(InlineAsm::get(FunctionType::get(emit.getVoidTy(),
      {emit.getPtrTy(),emit.getPtrTy()},false),"movq $1, $0","=*m,r,~{memory}",true),{selectedData,target});
    codeAssembly->addParamAttr(0,Attribute::get(context,Attribute::ElementType,emit.getInt64Ty()));
    IndirectAnalysis assemblySelection(areaSource,&areaImage);
    if(!assemblySelection.callEffects(codeAssembly).writes){errs()<<"Selected area control failed at line "<<__LINE__<<"\n";return 1;}
    codeAssembly->eraseFromParent();
    outs()<<"Selected per-CPU area spans recover original source effects; callbacks, crossing spans, wrong images/mappings, erased code and native overlays refuse; result pointers stay untyped: pass\n";
    plain->setMetadata("ebpfos.percpu.symbol",nullptr);
    if(!rejected()) {errs()<<"missing source binding accepted\n";return 1;}
    if(verifyModule(cpu,&errs()))return 1;
    outs()<<"Area effects retain original source spans through all three producers; destination authority stays on the root, callback/erased values and absent, shifted, overrun or incomplete source mappings stay unresolved: pass\n";
  }
  // Native varargs descriptors have a source ABI extent, not a blanket
  // unknown callback effect. Overruns and actual code overlays stay open.
  Module vaModule("native_varargs_effects",context);
  vaModule.setDataLayout(module->getDataLayout());
  vaModule.setTargetTriple("x86_64-unknown-linux-gnu");
  auto *vaFunction=Function::Create(FunctionType::get(builder.getVoidTy(),true),
    GlobalValue::InternalLinkage,"varargs_effects",vaModule);
  IRBuilder<> vaBuilder(BasicBlock::Create(context,"entry",vaFunction));
  auto *vaType=ArrayType::get(builder.getInt8Ty(),24);
  auto *vaData=new GlobalVariable(vaModule,vaType,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(vaType),"varargs_data");
  auto *vaCodeType=StructType::get(builder.getInt64Ty(),builder.getInt64Ty(),firstCallback->getType());
  auto *vaCode=new GlobalVariable(vaModule,vaCodeType,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(vaCodeType),"varargs_code_overlay");
  auto vaCall=[&](Intrinsic::ID id,ArrayRef<Value *> values) {
    return vaBuilder.CreateCall(Intrinsic::getDeclaration(&vaModule,id),values);
  };
  auto *vaStart=vaCall(Intrinsic::vastart,{vaData});
  auto *vaCopy=vaCall(Intrinsic::vacopy,{vaData,vaData});
  auto *vaEnd=vaCall(Intrinsic::vaend,{vaData});
  auto *vaOverrun=vaCall(Intrinsic::vastart,{
    vaBuilder.CreateConstGEP1_64(builder.getInt8Ty(),vaData,1)});
  auto *vaCodeWrite=vaCall(Intrinsic::vastart,{vaCode});
  auto *vaCodeRead=vaCall(Intrinsic::vacopy,{vaData,vaCode});
  auto *vaUnknown=vaCall(Intrinsic::vastart,{UndefValue::get(vaData->getType())});
  vaBuilder.CreateRetVoid();
  Analysis vaSource(vaModule,argv[2],false);
  int vaByte=btf__add_int(vaSource.btf.data,"va_byte",1,0);
  int vaBytes=btf__add_array(vaSource.btf.data,vaByte,vaByte,24);
  int vaCodePointer=btf__add_ptr(vaSource.btf.data,vaSource.prototype(firstCallback));
  int vaCodeRecord=btf__add_struct(vaSource.btf.data,"va_code_overlay",24);
  if(vaByte<0 || vaBytes<0 || vaCodeRecord<0 || vaCodePointer<0 ||
     btf__add_field(vaSource.btf.data,"run",vaCodePointer,128,0)<0)return 2;
  vaSource.sourceStorage[vaData]={unsigned(vaBytes),0};
  vaSource.sourceStorage[vaCode]={unsigned(vaCodeRecord),0};
  IndirectAnalysis vaEffects(vaSource);
  auto startAttributes=vaStart->getAttributes();
  for(auto *dataCall:{vaStart,vaCopy,vaEnd}) {
    auto memory=vaEffects.callEffects(dataCall);
    if(memory.reads || memory.writes)return 1;
  }
  if(vaStart->getAttributes()!=startAttributes ||
     !vaEffects.callEffects(vaOverrun).writes || !vaEffects.callEffects(vaCodeWrite).writes ||
     !vaEffects.callEffects(vaCodeRead).reads || vaEffects.callEffects(vaCodeRead).writes ||
     !vaEffects.callEffects(vaUnknown).writes)return 1;
  json::Object vaScoped=vaSource.site(vaCodeWrite);
  if(!vaEffects.scopeUnknownWrite(vaCode,24,vaCodeWrite,vaScoped) ||
     !vaEffects.fields.at({unsigned(vaCodeRecord),0}).unknown.count("unresolved_field_write"))return 1;
  vaFunction->setCallingConv(CallingConv::Win64);
  if(!vaEffects.callEffects(vaStart).writes)return 1;
  vaFunction->setCallingConv(CallingConv::C);
  for(auto triple:{"bpfel-unknown-linux","x86_64-pc-windows-msvc","i386-unknown-linux-gnu"}) {
    vaModule.setTargetTriple(triple);
    if(!vaEffects.callEffects(vaStart).writes)return 1;
  }
  vaModule.setTargetTriple("x86_64-unknown-linux-gnu");
  // A write-prefetch hint does not store a callback. LLVM nevertheless
  // retains inaccessible writes for ordering. Ordinary addressable writes
  // and operand-bundle effects must not disappear with that exclusion.
  vaBuilder.SetInsertPoint(vaFunction->getEntryBlock().getTerminator());
  auto *prefetch=Intrinsic::getDeclaration(&vaModule,Intrinsic::prefetch,{vaData->getType()});
  for(unsigned intent:{0U,1U}) {
    auto *hint=vaBuilder.CreateCall(prefetch,{vaCode,vaBuilder.getInt32(intent),
      vaBuilder.getInt32(3),vaBuilder.getInt32(1)});
    auto attributes=hint->getAttributes();auto declared=hint->getMemoryEffects();
    auto memory=vaEffects.callEffects(hint);
    if(!hint->mayWriteToMemory() || !memory.reads || memory.writes ||
       hint->getAttributes()!=attributes || hint->getMemoryEffects()!=declared)return 1;
  }
  auto *bundledHint=vaBuilder.CreateCall(prefetch,{vaCode,vaBuilder.getInt32(1),
    vaBuilder.getInt32(3),vaBuilder.getInt32(1)},
    {OperandBundleDef("deopt",SmallVector<Value *,1>{vaCode})});
  if(!vaEffects.callEffects(bundledHint).writes)return 1;
  auto *ordinary=Function::Create(FunctionType::get(vaBuilder.getVoidTy(),{vaCode->getType()},false),
    GlobalValue::ExternalLinkage,"ordinary_cache_hint",vaModule);
  auto *ordinaryCall=vaBuilder.CreateCall(ordinary,{vaCode});
  if(!vaEffects.callEffects(ordinaryCall).writes)return 1;
  ordinary->setMemoryEffects(MemoryEffects::inaccessibleMemOnly(ModRefInfo::Mod) |
    MemoryEffects::argMemOnly(ModRefInfo::Ref));
  if(!vaEffects.callEffects(ordinaryCall).reads || vaEffects.callEffects(ordinaryCall).writes)return 1;
  ordinary->setMemoryEffects(MemoryEffects::inaccessibleMemOnly(ModRefInfo::Ref) |
    MemoryEffects::argMemOnly(ModRefInfo::Mod));
  if(!vaEffects.callEffects(ordinaryCall).writes)return 1;
  ordinary->setMemoryEffects(MemoryEffects::inaccessibleMemOnly(ModRefInfo::Mod) |
    MemoryEffects::argMemOnly(ModRefInfo::Ref) | MemoryEffects(IRMemLocation::Other,ModRefInfo::Mod));
  if(!vaEffects.callEffects(ordinaryCall).writes)return 1;
  ordinary->setMemoryEffects(MemoryEffects::inaccessibleOrArgMemOnly());
  ordinary->addParamAttr(0,Attribute::ReadOnly);
  if(vaEffects.callEffects(ordinaryCall).writes)return 1;
  ordinary->setMemoryEffects(MemoryEffects::unknown());
  if(!vaEffects.callEffects(ordinaryCall).writes)return 1;
  auto *aliased=Function::Create(FunctionType::get(vaBuilder.getVoidTy(),
    {vaCode->getType(),vaCode->getType()},false),GlobalValue::ExternalLinkage,"argument_writer",vaModule);
  aliased->setMemoryEffects(MemoryEffects::inaccessibleOrArgMemOnly());
  aliased->addParamAttr(0,Attribute::ReadOnly);
  auto *aliasedCall=vaBuilder.CreateCall(aliased,{vaCode,vaCode});
  if(!vaEffects.callEffects(aliasedCall).writes)return 1;
  if(verifyModule(vaModule,&errs()))return 1;
  outs()<<"Mixed inaccessible writes retain source reads; both prefetch intents are non-writers; ordinary, argument, global and bundled writes remain: pass\n";
  outs()<<"Native SysV varargs descriptor extents retain callback overlays, reads and overruns; unsupported source ABIs remain open; intrinsics/attributes preserved: pass\n";
  if(verifyModule(*module,&errs()))return 1;
  auto values=source.effectFlow(callbacks,nullptr);
  if(!values.unknown.empty() || values.targets!=std::set<Function *>{firstCallback,secondCallback} || values.null ||
     source.effectFlow(unknownCallback,nullptr).unknown.empty() ||
     !source.effectFlow(memoryCallback,nullptr).unknown.count("mutable_memory"))return 1;
  Binding firstBinding;firstBinding.key=firstKey;source.bindings.emplace(firstKey,std::move(firstBinding));
  Binding secondBinding;secondBinding.key=secondKey;source.bindings.emplace(secondKey,std::move(secondBinding));
  Analysis::KeySet keyValues;std::set<Value *> keyPath;source.keyFlow(keys,keyValues,keyPath);
  if(!keyValues.unknown.empty() || keyValues.keys!=std::set<GlobalVariable *>{firstKey,secondKey})return 1;
  Analysis::KeySet unknownKeys;keyPath.clear();source.keyFlow(unknownCallback,unknownKeys,keyPath);
  if(unknownKeys.unknown.empty())return 1;
  errs()<<"object_types expected="<<expected<<" same="<<source.objectType(same)
        <<" frozen="<<source.objectType(frozen)<<" seeded="<<source.objectType(seeded)
        <<" seedless="<<source.objectType(seedless)<<" different="<<source.objectType(different)
        <<" erased="<<source.objectType(erased)<<" nullable="<<source.objectType(nullable)
        <<" links="<<source.objectType(links)<<" loaded="<<source.objectType(loaded)
        <<" mismatched="<<source.objectType(mismatched)<<'\n';
  if(source.objectType(same)!=expected || source.objectType(frozen)!=expected ||
     source.objectType(seeded)!=expected || source.objectType(seedless) ||
     source.objectType(different) || source.objectType(erased) || source.objectType(nullable))return 1;
  if(source.objectType(strided)!=expected || source.objectType(nextRecord)!=expected ||
     source.objectType(badStride) || source.objectType(byteStride))return 1;
  if(!source.objectType(links) || source.objectType(loaded)!=source.objectType(links) ||
     source.objectType(mismatched))return 1;
  // A source field retains producers indexed by every complete duplicate
  // native record graph, without changing object/prototype identities.
  {
    int codePointer=btf__add_ptr(source.btf.data,source.prototype(firstCallback));
    int aliasWord=btf__add_int(source.btf.data,"producer_word",8,BTF_INT_SIGNED);
    int wrongPrototype=btf__add_func_proto(source.btf.data,aliasWord);
    if(codePointer<0 || aliasWord<0 || wrongPrototype<0 ||
       btf__add_func_param(source.btf.data,"a",aliasWord)<0 ||
       btf__add_func_param(source.btf.data,"b",aliasWord)<0)return 2;
    int wrongPointer=btf__add_ptr(source.btf.data,wrongPrototype);
    int qualifiedPointer=btf__add_const(source.btf.data,codePointer);
    auto record=[&](StringRef name,unsigned pointer,unsigned bytes=8,unsigned bit=0) {
      int id=btf__add_struct(source.btf.data,name.str().c_str(),bytes);
      if(id<0 || btf__add_field(source.btf.data,"run",pointer,bit,0)<0)return 0U;
      return unsigned(id);
    };
    unsigned first=record("producer_record",codePointer),second=record("producer_record",codePointer);
    unsigned wrong=record("producer_record",wrongPointer),qualified=record("producer_record",qualifiedPointer);
    unsigned shifted=record("producer_record",codePointer,16,64),otherName=record("other_producer_record",codePointer);
    if(!first || !second || !wrong || !qualified || !shifted || !otherName)return 2;
    std::string aliasPath=std::string(argv[2])+".producer-controls.btf";unsigned size=0;
    auto *raw=btf__raw_data(source.btf.data,&size);if(!raw)return 2;
    std::error_code error;raw_fd_ostream output(aliasPath,error);if(error)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    auto *recordType=StructType::get(firstCallback->getType());
    SmallVector<std::pair<GlobalVariable *,unsigned>,6> globals;
    for(unsigned id:{first,second,wrong,qualified,shifted,otherName}) {
      auto *type=id==shifted ? StructType::get(builder.getInt64Ty(),firstCallback->getType()) : recordType;
      SmallVector<Constant *,2> values;if(id==shifted)values.push_back(builder.getInt64(0));
      values.push_back(id==first ? firstCallback : secondCallback);
      auto *global=new GlobalVariable(*module,type,false,GlobalValue::InternalLinkage,
        ConstantStruct::get(type,values),"producer_object_"+std::to_string(id));globals.push_back({global,id});
    }
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),false),GlobalValue::InternalLinkage,
      "producer_writer_controls",*module);IRBuilder<> store(BasicBlock::Create(context,"entry",owner));
    auto *firstStore=store.CreateStore(firstCallback,globals[0].first);
    auto *secondStore=store.CreateStore(secondCallback,globals[1].first);
    store.CreateStore(store.getInt32(0),globals[1].first);store.CreateRetVoid();
    Analysis producers(*module,aliasPath.c_str(),false);
    for(auto [global,id]:globals){producers.sourceStorage[global]={id,0};producers.indexObject(global,id,0);}
    producers.fieldStores[{first,0}].push_back({firstStore,globals[0].first});
    producers.fieldStores[{second,0}].push_back({secondStore,globals[1].first});
    auto inputs=producers.initializerObjects(globals[0].first,{first,0});
    errs()<<"duplicate_record_producers initializers="<<inputs.size()<<" stores="<<producers.producerStores({first,0}).size()<<"\n";
    if(inputs!=std::set<std::pair<GlobalVariable *,int64_t>>{{globals[0].first,0},{globals[1].first,0}} ||
       producers.producerStores({first,0}).size()!=2 ||
       producers.objectType(globals[0].first)!=first || producers.objectType(globals[1].first)!=second ||
       producers.addressField(globals[1].first).first!=second)return 1;
    IndirectAnalysis effects(producers);effects.discover();
    for(unsigned id:{first,second}) {
      auto &field=effects.fields.at({id,0});
      if(field.targets!=std::set<Function *>{firstCallback,secondCallback} ||
         !field.unknown.count("partial_callback_store") || !field.writers.count(owner))return 1;
    }
    if(verifyModule(*module,&errs()))return 1;
    outs()<<"Complete duplicate native records retain all initializer/store/partial-write producers; prototype, qualifier, offset and name differences stay separate: pass\n";
  }
  // Exact machine loads retain the source slot's pointee, not an output
  // register guess. Narrow loads, changed values and wrong segments do not.
  auto *pointerSlot=module->getNamedGlobal("linked_pointer");
  auto *linkedObject=module->getNamedGlobal("linked_object");
  if(!pointerSlot || !linkedObject)return 2;
  IRBuilder<> machineReads(exit->getTerminator());
  auto *readSignature=FunctionType::get(add->getType(),{add->getType()},false);
  auto machineRead=[&](StringRef text,Value *address,StringRef constraints="=r,*m,~{memory}") {
    auto *call=machineReads.CreateCall(InlineAsm::get(readSignature,text,constraints,true),{address});
    call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,pointerSlot->getValueType()));
    return call;
  };
  auto *read=machineRead("movq $1, $0",pointerSlot);
  auto *otherRead=machineRead("movq $1, $0",module->getNamedGlobal("other_linked_pointer"));
  if(source.objectType(read)!=source.objectType(linkedObject) ||
     source.objectType(otherRead)!=source.objectType(module->getNamedGlobal("other_linked_object")) ||
     source.objectType(machineRead("movq $1, $0; addq $$8, $0",pointerSlot)) ||
     source.objectType(machineRead("movl $1, ${0:k}",pointerSlot)) ||
     source.objectType(machineRead("movq $1, %rax",pointerSlot,"=r,*m,~{rax},~{memory}")) ||
     source.objectType(machineRead("movq %fs:$1, $0",pointerSlot)) ||
     source.objectType(machineRead("movq %gs:$1, $0",pointerSlot)) ||
     source.objectType(machineRead("movq 8$1, $0",pointerSlot)) ||
     source.objectType(machineRead("movq $1, $0",ConstantPointerNull::get(cast<PointerType>(add->getType())))))return 1;
  auto *cpuSlot=new GlobalVariable(*module,pointerSlot->getValueType(),false,
    GlobalValue::InternalLinkage,pointerSlot->getInitializer(),"machine_read_cpu_slot");
  cpuSlot->setSection(".data..percpu");
  source.sourceStorage[cpuSlot]={source.objectType(pointerSlot),0};
  if(source.objectType(machineRead("movq %gs:$1, $0",cpuSlot))!=source.objectType(linkedObject))return 1;
  auto *numericSignature=FunctionType::get(builder.getInt64Ty(),{add->getType()},false);
  auto symbolicRead=[&](StringRef text,Value *address) {
    return machineReads.CreateCall(InlineAsm::get(numericSignature,text,"=r,i",true),{address});
  };
  auto *numericRead=symbolicRead("movq %gs:${1:a}, $0",cpuSlot);
  auto *transport=machineReads.CreateIntToPtr(numericRead,add->getType());
  if(source.objectType(transport)!=source.objectType(linkedObject) ||
     source.objectType(machineReads.CreateIntToPtr(machineReads.CreateAdd(numericRead,builder.getInt64(8)),add->getType())) ||
     source.objectType(machineReads.CreateIntToPtr(symbolicRead("movq %gs:${1:a}, $0",pointerSlot),add->getType())) ||
     source.objectType(machineReads.CreateIntToPtr(symbolicRead("movq %fs:${1:a}, $0",cpuSlot),add->getType())) ||
     source.objectType(machineReads.CreateIntToPtr(symbolicRead("movq %gs:${1:a}+8, $0",cpuSlot),add->getType())) ||
     source.objectType(machineReads.CreateIntToPtr(symbolicRead("movq %gs:${1:a}, $0; addq $$8, $0",cpuSlot),add->getType())))return 1;
  // arch_raw_cpu_ptr selects an instance of the actual per-CPU template.
  // Its exact GS offset load is not an arbitrary integer pointer producer.
  auto *cpuOffset=new GlobalVariable(*module,builder.getInt64Ty(),false,
    GlobalValue::InternalLinkage,builder.getInt64(0),"this_cpu_off");
  cpuOffset->setSection(".data..percpu");
  auto *cpuTemplate=new GlobalVariable(*module,linkedObject->getValueType(),false,
    GlobalValue::InternalLinkage,linkedObject->getInitializer(),"current_cpu_native_template");
  cpuTemplate->setSection(".data..percpu..shared_aligned");
  source.sourceStorage[cpuTemplate]={source.objectType(linkedObject),0};
  auto cpuOffsetRead=[&](StringRef text,Value *address,StringRef constraints="=r,*m,~{dirflag},~{fpsr},~{flags}") {
    auto *call=machineReads.CreateCall(InlineAsm::get(numericSignature,text,constraints,true),{address});
    call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt64Ty()));
    return call;
  };
  auto rebase=[&](Value *address,Value *offset,bool reversed=false) {
    auto *bits=machineReads.CreatePtrToInt(address,builder.getInt64Ty());
    return machineReads.CreateIntToPtr(reversed ? machineReads.CreateAdd(offset,bits) :
      machineReads.CreateAdd(bits,offset),address->getType());
  };
  auto *currentOffset=cpuOffsetRead("movq %gs:$1, $0",cpuOffset);
  auto *currentCpu=rebase(cpuTemplate,currentOffset);
  auto *currentCpuReverse=rebase(cpuTemplate,currentOffset,true);
  auto *currentCode=rebase(machineReads.CreateConstGEP1_64(builder.getInt8Ty(),cpuTemplate,8),currentOffset);
  auto *laterCode=machineReads.CreateConstGEP1_64(builder.getInt8Ty(),currentCpu,8);
  auto *outsideCpu=rebase(machineReads.CreateConstGEP1_64(builder.getInt8Ty(),cpuTemplate,17),currentOffset);
  auto *unknownCpu=rebase(cpuTemplate,machineReads.CreateZExt(condition,builder.getInt64Ty()));
  auto *wrongSegment=rebase(cpuTemplate,cpuOffsetRead("movq %fs:$1, $0",cpuOffset));
  auto *changedOffset=rebase(cpuTemplate,cpuOffsetRead("movq %gs:$1, $0; addq $$8, $0",cpuOffset));
  auto *displacedOffset=rebase(cpuTemplate,cpuOffsetRead("movq %gs:8$1, $0",cpuOffset));
  auto *wrongOperand=rebase(cpuTemplate,cpuOffsetRead("movq %gs:$1, $0",cpuSlot));
  auto *ordinaryObject=rebase(linkedObject,currentOffset);
  auto *barrierOffset=rebase(cpuTemplate,cpuOffsetRead("movq %gs:$1, $0",cpuOffset,"=r,*m,~{memory}"));
  auto *cpuErased=new GlobalVariable(*module,builder.getInt64Ty(),false,
    GlobalValue::InternalLinkage,builder.getInt64(0),"current_cpu_erased_integer_template");
  cpuErased->setSection(".data..percpu");
  source.sourceStorage[cpuErased]={source.btf.type(source.prototype(firstCallback))->type,0};
  auto *cpuErasedAddress=rebase(cpuErased,currentOffset);
  auto *cpuErasedBits=machineReads.CreateLoad(builder.getInt64Ty(),cpuErasedAddress);
  auto *cpuErasedTarget=machineReads.CreateIntToPtr(cpuErasedBits,firstCallback->getType());
  machineReads.CreateCall(firstCallback->getFunctionType(),cpuErasedTarget,{builder.getInt64(0)});
  IndirectAnalysis cpuEffects(source);
  auto field=source.addressField(currentCode);
  if(source.objectType(currentCpu)!=source.objectType(linkedObject) ||
     source.objectType(currentCpuReverse)!=source.objectType(linkedObject) ||
     !field.first || source.addressField(laterCode)!=field ||
     !cpuEffects.residence(currentCode).first || cpuEffects.nonCodeSpan(currentCode,8) ||
     !cpuEffects.erasedCodeObjects.count(cpuErased) || cpuEffects.nonCodeSpan(cpuErasedAddress,8) ||
     !cpuEffects.nonCodeSpan(currentCpu,8) || cpuEffects.nonCodeSpan(currentCpu,9) ||
     cpuEffects.nonCodeSpan(currentCpu,1,-1) || cpuEffects.nonCodeSpan(currentCpu,17) ||
     source.addressField(outsideCpu).first || source.addressField(unknownCpu).first ||
     source.addressField(wrongSegment).first || source.addressField(changedOffset).first ||
     source.addressField(displacedOffset).first || source.addressField(wrongOperand).first ||
     source.addressField(ordinaryObject).first || source.addressField(barrierOffset).first) {
    errs()<<"current CPU native source controls failed\n";return 1;
  }
  {
    // Storage exposure must preserve the existing exact CPU selector, its
    // callback overlay and erased initializer. No arbitrary remote offset,
    // unbound symbol or nominal layout can stand in for the source template.
    std::vector<GlobalVariable *> exposed;
    auto numbers=MDNode::get(context,{ConstantAsMetadata::get(builder.getInt32(7)),
      ConstantAsMetadata::get(builder.getInt32(11))});
    for(unsigned form=0;form<11;++form) {
      auto *physical=(form==4 || form==10) ? static_cast<Type *>(builder.getInt64Ty()) : linkedObject->getValueType();
      auto *object=new GlobalVariable(*module,physical,false,GlobalValue::ExternalLinkage,
        Constant::getNullValue(physical),"exposed_cpu_source_"+Twine(form));
      object->setSection(".data..percpu");
      if(form==10)object->setInitializer(ConstantExpr::getPtrToInt(firstCallback,builder.getInt64Ty()));
      ebpfos::retainCpuInitializer(*object);
      object->setInitializer(nullptr);object->setSection(".ksyms");
      object->setMetadata("ebpfos.percpu.symbol",numbers);
      if(form==1)object->setMetadata("ebpfos.percpu.symbol",nullptr);
      if(form==2)object->setMetadata("ebpfos.percpu.initializer",nullptr);
      if(form==5)object->setConstant(true);
      if(form==6)object->setExternallyInitialized(true);
      if(form==7)object->setSection(".data");
      if(form==8)object->setThreadLocalMode(GlobalVariable::GeneralDynamicTLSModel);
      if(form==9)object->setMetadata("ebpfos.percpu.initializer",
        MDNode::get(context,ConstantAsMetadata::get(builder.getInt64(0))));
      int var=btf__add_var(source.btf.data,object->getName().str().c_str(),
        BTF_VAR_GLOBAL_ALLOCATED,form==10 ? source.btf.type(source.prototype(firstCallback))->type :
          source.objectType(linkedObject));
      if(var<0 || btf__add_datasec(source.btf.data,form==3 ? ".data" : ".data..percpu",16)<0 ||
         btf__add_datasec_var_info(source.btf.data,var,0,16)<0)return 2;
      exposed.push_back(object);
    }
    auto path=std::string(argv[2])+".exposed-cpu.btf";uint32_t size=0;
    auto *raw=btf__raw_data(source.btf.data,&size);std::error_code failure;
    raw_fd_ostream output(path,failure);if(failure || !raw)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    Analysis exposedSource(*module,path.c_str(),false);IndirectAnalysis effects(exposedSource);
    unsigned checks=0;
    auto require=[&](bool ok){++checks;if(!ok)report_fatal_error("exposed current CPU source");};
    for(unsigned form=0;form<exposed.size();++form) {
      auto *address=rebase(exposed[form],currentOffset);
      auto found=exposedSource.currentCpuSource(address);
      require(bool(found)==(form==0 || form==10));
      if(form==10) {
        require(effects.erasedCodeObjects.count(exposed[form]) && !effects.nonCodeSpan(address,8));
        continue;
      }
      if(form)continue;
      require(found->object==exposed[form] && !found->offset);
      require(exposedSource.objectType(address)==source.objectType(linkedObject));
      require(effects.nonCodeSpan(address,8));
      require(!effects.nonCodeSpan(address,9));
      require(!effects.nonCodeSpan(address,17));
      require(!effects.nonCodeSpan(address,1,-1));
      auto *code=machineReads.CreateConstGEP1_64(builder.getInt8Ty(),address,8);
      require(exposedSource.addressField(code).first!=0);
      require(effects.residence(code).first!=0 && !effects.nonCodeSpan(code,8));
      require(!exposedSource.currentCpuSource(rebase(exposed[form],machineReads.CreateZExt(condition,builder.getInt64Ty()))));
      require(!exposedSource.currentCpuSource(rebase(exposed[form],
        cpuOffsetRead("movq %fs:$1, $0",cpuOffset))));
    }
    outs()<<"Exposed current-CPU template source/metadata/layout/extent/overlay controls: "<<checks<<" pass\n";
  }
  auto *reader=module->getFunction("linked_reader");auto *otherView=module->getNamedGlobal("other_linked_pointer");
  if(!reader || !otherView)return 2;
  LoadInst *method=nullptr;
  for(auto &instruction:instructions(reader))if(auto *call=dyn_cast<CallBase>(&instruction))
    if(!call->isInlineAsm() && !::function(call->getCalledOperand()))
      method=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());
  if(!method || !source.addressField(method->getPointerOperand(),0,method).first){errs()<<"missing original container view\n";return 1;}
  SmallVector<DIGlobalVariableExpression *,2> descriptions;otherView->getDebugInfo(descriptions);
  if(descriptions.size()!=1)return 2;
  auto *scope=reader->getSubprogram();DIBuilder debug(*module);
  auto *variable=debug.createAutoVariable(scope,"conflicting_container",scope->getFile(),0,
    descriptions[0]->getVariable()->getType());
  int64_t offset=0;auto *root=GetPointerBaseWithConstantOffset(method->getPointerOperand(),offset,module->getDataLayout());
  debug.insertDbgValueIntrinsic(root,variable,debug.createExpression({dwarf::DW_OP_constu,16,
    dwarf::DW_OP_minus,dwarf::DW_OP_stack_value}),DILocation::get(context,0,0,scope),method);
  debug.finalize();
  Analysis conflicting(*module,argv[2],false);
  if(conflicting.addressField(method->getPointerOperand(),0,method).first){errs()<<"conflicting container view accepted\n";return 1;}
  // A retained cast of an erased pointer describes the source callback field.
  // Inconsistent views of that same SSA address still supply no field.
  auto *erasedReader=module->getFunction("erased_ops_caller");if(!erasedReader)return 2;
  LoadInst *erasedMethod=nullptr;
  for(auto &instruction:instructions(erasedReader))if(auto *call=dyn_cast<CallBase>(&instruction))
    if(!call->isInlineAsm() && !::function(call->getCalledOperand()))
      erasedMethod=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());
  if(!erasedMethod || source.objectType(erasedReader->getArg(0)) ||
     source.addressField(erasedMethod->getPointerOperand(),0,erasedMethod).first!=expected){errs()<<"missing erased record view\n";return 1;}
  // LTO can give a source callback access another record's LLVM spelling.
  // Its retained native view must win over that layout-only fallback.
  IRBuilder<> mergedView(erasedMethod);
  auto *mergedAddress=mergedView.CreateStructGEP(unrelated->getValueType(),erasedReader->getArg(0),0);
  if(source.addressField(mergedAddress).first!=expected)return 1;
  // A cast declaration on another branch cannot change this field access.
  auto *otherBranch=BasicBlock::Create(context,"other_source_view",erasedReader);
  IRBuilder<> otherBuilder(otherBranch);otherBuilder.CreateRet(otherBuilder.getInt64(0));
  DIBuilder branchDebug(*module);
  auto *branchVariable=branchDebug.createAutoVariable(erasedReader->getSubprogram(),"branch_record",
    erasedReader->getSubprogram()->getFile(),0,descriptions[0]->getVariable()->getType());
  branchDebug.insertDbgValueIntrinsic(erasedReader->getArg(0),branchVariable,branchDebug.createExpression(),
    DILocation::get(context,0,0,erasedReader->getSubprogram()),otherBranch->getTerminator());
  branchDebug.finalize();
  Analysis isolatedBranch(*module,argv[2],false);
  if(isolatedBranch.addressField(mergedAddress).first!=expected)return 1;
  // BTF can retain equal storage graphs under different nominal IDs. A cast
  // with no native object anchor must not select only one producer set.
  auto *record=source.btf.type(expected);unsigned bytes=record->size;
  std::vector<btf_member> members(btf_members(record),btf_members(record)+btf_vlen(record));
  auto duplicate=btf__add_struct(source.btf.data,source.btf.name(expected).c_str(),bytes);
  if(duplicate<0)return 2;
  for(auto member:members)
    if(btf__add_field(source.btf.data,btf__name_by_offset(source.btf.data,member.name_off),
         member.type,member.offset,0)<0)return 2;
  auto qualified=btf__add_const(source.btf.data,duplicate);
  if(qualified<0 || btf__add_ptr(source.btf.data,qualified)<0)return 2;
  uint32_t rawSize=0;auto *raw=btf__raw_data(source.btf.data,&rawSize);if(!raw)return 2;
  auto duplicatePath=std::string(argv[2])+".duplicate.btf";std::error_code error;
  raw_fd_ostream duplicateOutput(duplicatePath,error);if(error)return 2;
  duplicateOutput.write(static_cast<const char *>(raw),rawSize);duplicateOutput.close();
  Analysis ambiguous(*module,duplicatePath.c_str(),false);
  if(ambiguous.addressField(erasedMethod->getPointerOperand(),0,erasedMethod).first ||
     ambiguous.objectType(module->getFunction("ops_caller")->getArg(0))!=expected)return 1;
  auto *erasedScope=erasedReader->getSubprogram();DIBuilder erasedDebug(*module);
  auto *conflictingVariable=erasedDebug.createAutoVariable(erasedScope,"conflicting_record",erasedScope->getFile(),0,
    descriptions[0]->getVariable()->getType());
  erasedDebug.insertDbgValueIntrinsic(erasedReader->getArg(0),conflictingVariable,erasedDebug.createExpression(),
    DILocation::get(context,0,0,erasedScope),cast<Instruction>(mergedAddress));
  erasedDebug.finalize();
  Analysis conflictingCast(*module,argv[2],false);
  if(conflictingCast.addressField(erasedMethod->getPointerOperand(),0,erasedMethod).first){errs()<<"conflicting erased record view accepted\n";return 1;}
  if(conflictingCast.addressField(mergedAddress).first)return 1;
  // Equal LLVM storage is insufficient to merge nominal source records.
  if(add->getValueType()!=unrelated->getValueType()) {
    const auto &layout=module->getDataLayout();
    if(layout.getTypeAllocSize(add->getValueType())!=layout.getTypeAllocSize(unrelated->getValueType()))return 1;
  }
  // A definition can survive in linked IR after native optimization removes
  // its FUNC record. Its source graph must still match an existing prototype.
  auto *target=module->getFunction("target_add");if(!target || !target->getSubprogram())return 2;
  auto create=[&](StringRef name,FunctionType *type) {
    auto *definition=Function::Create(type,GlobalValue::InternalLinkage,name,*module);
    auto *old=target->getSubprogram();
    auto *description=DISubprogram::getDistinct(context,old->getScope(),name,name,old->getFile(),old->getLine(),
      old->getType(),old->getScopeLine(),old->getContainingType(),old->getVirtualIndex(),old->getThisAdjustment(),
      old->getFlags(),old->getSPFlags() | DISubprogram::SPFlagLocalToUnit,old->getUnit(),
      old->getTemplateParams(),old->getDeclaration(),nullptr,old->getThrownTypes(),old->getAnnotations(),
      old->getTargetFuncName());
    definition->setSubprogram(description);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",definition));
    builder.CreateRet(Constant::getNullValue(type->getReturnType()));
    return definition;
  };
  auto *defined=create("definition_without_native_func",target->getFunctionType());
  auto *drift=create("definition_with_changed_abi",FunctionType::get(target->getReturnType(),
    {PointerType::get(context,0)},false));
  Analysis recovered(*module,argv[2],false);
  std::set<std::pair<unsigned,unsigned>> checked;
  if(!recovered.prototype(defined) || !sameType(recovered.btf,recovered.prototype(defined),
       recovered.prototype(target),checked) || recovered.prototype(drift))return 1;
  ValueToValueMapTy arguments;arguments[defined->getArg(0)]=ConstantInt::get(Type::getInt64Ty(context),0);
  auto *variant=CloneFunction(defined,arguments);
  variant->setName("reduced_definition_without_native_func");
  variant->addFnAttr("ebpfos.specialization.source",defined->getName());
  ::component_link::normalizePrivateParameters(*variant);
  if(variant->arg_size() || recovered.prototype(variant)!=recovered.prototype(defined))return 1;
  // Native imports retain a checked interface after their source body is
  // removed. Recover its complete contract in the source BTF ID space.
  {
    DIBuilder debug(*module);
    auto imported=[&](StringRef name,FunctionType *type) {
      auto *declaration=Function::Create(type,GlobalValue::ExternalLinkage,name,*module);
      declaration->setSection(".ksyms");
      auto *old=target->getSubprogram();
      declaration->setSubprogram(debug.createFunction(old->getFile(),name,name,old->getFile(),0,
        old->getType(),0,DINode::FlagPrototyped,DISubprogram::SPFlagOptimized));
      auto number=[&](unsigned n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),n));};
      declaration->setMetadata("ebpfos.native.entry",MDTuple::get(context,{
        MDString::get(context,name),MDString::get(context,name),number(1),number(1)}));
      return declaration;
    };
    auto *native=imported("native_without_source_func",target->getFunctionType());
    auto *plain=imported("ordinary_without_source_func",target->getFunctionType());
    plain->setMetadata("ebpfos.native.entry",nullptr);
    auto *wrongABI=imported("native_with_changed_abi",drift->getFunctionType());
    auto *wrongName=imported("native_with_changed_name",target->getFunctionType());
    auto *entry=wrongName->getMetadata("ebpfos.native.entry");
    wrongName->setMetadata("ebpfos.native.entry",MDTuple::get(context,{
      entry->getOperand(0),MDString::get(context,"another_native"),entry->getOperand(2),entry->getOperand(3)}));
    auto *wrongSection=imported("native_with_changed_section",target->getFunctionType());
    wrongSection->setSection(".text");
    auto *wrongCC=imported("native_with_changed_convention",target->getFunctionType());
    wrongCC->setCallingConv(CallingConv::Fast);
    debug.finalize();
    Analysis importedSource(*module,argv[2],false);
    std::set<std::pair<unsigned,unsigned>> same;
    if(!importedSource.prototype(native) || !sameType(importedSource.btf,importedSource.prototype(native),
         importedSource.prototype(target),same) || importedSource.prototype(plain) ||
       importedSource.prototype(wrongABI) || importedSource.prototype(wrongName) ||
       importedSource.prototype(wrongSection) || importedSource.prototype(wrongCC))return 1;
    outs()<<"Native declaration source prototypes: exact contract and five interface refusals: pass\n";
    // An immutable ops slot containing that import has a closed, typed
    // target set. The declaration's opaque effects remain ordinary effects;
    // recovering its prototype supplies neither a body nor admission.
    auto *original=add->getInitializer();
    SmallVector<Constant *,4> values;
    for(auto &operand:original->operands())values.push_back(cast<Constant>(operand.get()));
    if(values.empty() || values[0]!=target)return 2;
    values[0]=native;
    add->setInitializer(ConstantStruct::get(cast<StructType>(add->getValueType()),values));
    auto *caller=Function::Create(target->getFunctionType(),GlobalValue::InternalLinkage,
      "native_slot_caller",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",caller));
    auto *slot=builder.CreateStructGEP(add->getValueType(),add,0);
    auto *method=builder.CreateLoad(builder.getPtrTy(),slot);
    auto *call=builder.CreateCall(native->getFunctionType(),method,{caller->getArg(0)});
    builder.CreateRet(call);
    {
      Analysis slots(*module,argv[2],false);IndirectAnalysis effects(slots);
      effects.discover();bool found=false;
      for(auto &site:effects.sites)if(site.call==call) {
        if(!site.closed || site.values.targets!=std::set<Function *>{native})return 1;
        found=true;
      }
      if(!found)return 1;
    }
    caller->eraseFromParent();add->setInitializer(original);
    outs()<<"Immutable native ops slot: complete target set; opaque effects and declaration retained: pass\n";
  }
  // Complete source spans distinguish data arrays and nested records from
  // overlapping callback storage, regardless of the first field touched.
  auto &types=recovered.btf;
  int word=btf__add_int(types.data,"span_word",8,BTF_INT_SIGNED);
  int array=btf__add_array(types.data,word,word,4);
  int data=btf__add_struct(types.data,"span_data",40);
  if(word<0 || array<0 || data<0 || btf__add_field(types.data,"words",array,0,0)<0 ||
     btf__add_field(types.data,"tail",word,256,0)<0)return 2;
  int container=btf__add_struct(types.data,"span_container",56);
  unsigned code=members[0].type;
  if(container<0 || btf__add_field(types.data,"data",data,0,0)<0 ||
     btf__add_field(types.data,"run",code,320,0)<0 ||
     btf__add_field(types.data,"tail",word,384,0)<0)return 2;
  int records=btf__add_array(types.data,word,container,3);
  int overlap=btf__add_union(types.data,"span_overlap",8);
  if(records<0 || overlap<0 || btf__add_field(types.data,"bits",word,0,0)<0 ||
     btf__add_field(types.data,"run",code,0,0)<0)return 2;
  IndirectAnalysis spans(recovered);
  // A native void* slot used as a callee is code storage even though BTF
  // erases its prototype. Leave its call unresolved; never summarize a read
  // or partial write to that slot as data-only.
  int erasedPointer=btf__add_ptr(types.data,0);
  int erasedRecord=btf__add_struct(types.data,"erased_code_storage",16);
  if(erasedPointer<0 || erasedRecord<0 ||
     btf__add_field(types.data,"value",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"data",word,64,0)<0)return 2;
  auto *erasedLayout=StructType::get(add->getType(),builder.getInt64Ty());
  auto *erasedCode=new GlobalVariable(*module,erasedLayout,false,GlobalValue::ExternalLinkage,
    ConstantAggregateZero::get(erasedLayout),"erased_code_storage");
  recovered.sourceStorage[erasedCode]={unsigned(erasedRecord),0};
  builder.SetInsertPoint(exit->getTerminator());
  auto *erasedCall=builder.CreateLoad(add->getType(),erasedCode);
  builder.CreateCall(target->getFunctionType(),erasedCall,{builder.getInt64(0)});
  IndirectAnalysis erasedEffects(recovered);
  if(!erasedEffects.erasedCodeFields.count({unsigned(erasedRecord),0}) ||
     erasedEffects.dataSpan(erasedRecord,0,1) || erasedEffects.nonCodeSpan(erasedCode,8) ||
     !erasedEffects.dataSpan(erasedRecord,8,8))return 1;
  // A function-valued store also identifies an erased slot before any call
  // is discovered. No native prototype is invented for it.
  auto *storedCode=new GlobalVariable(*module,erasedLayout,false,GlobalValue::ExternalLinkage,
    ConstantAggregateZero::get(erasedLayout),"stored_erased_code");
  int storedRecord=btf__add_struct(types.data,"stored_erased_code_storage",16);
  if(storedRecord<0 || btf__add_field(types.data,"value",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"data",word,64,0)<0)return 2;
  recovered.sourceStorage[storedCode]={unsigned(storedRecord),0};
  builder.CreateStore(target,storedCode);
  int initializedRecord=btf__add_struct(types.data,"initialized_erased_code_storage",16);
  if(initializedRecord<0 || btf__add_field(types.data,"value",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"data",word,64,0)<0)return 2;
  auto *initializedCode=new GlobalVariable(*module,erasedLayout,false,GlobalValue::InternalLinkage,
    ConstantStruct::get(erasedLayout,{target,builder.getInt64(0)}),"initialized_erased_code");
  recovered.sourceStorage[initializedCode]={unsigned(initializedRecord),0};
  std::map<GlobalVariable *,unsigned> storageUsers;
  for(auto &global:module->globals())storageUsers[&global]=global.getNumUses();
  IndirectAnalysis storedEffects(recovered);
  for(auto [global,users]:storageUsers)if(global->getNumUses()!=users)return 1;
  if(storedEffects.nonCodeSpan(storedCode,8) || storedEffects.codePrototype(erasedPointer) ||
     storedEffects.nonCodeSpan(initializedCode,1) || !storedEffects.containsCodeStorage(initializedRecord) ||
     storedEffects.privateDataAccess(initializedCode,builder.getInt64Ty()))return 1;
  // Integer spelling also erases code storage. An actual function-address
  // producer or call through its bits protects the slot without fabricating
  // a BTF function prototype. Adjacent ordinary integer data stays data.
  int integerRecord=btf__add_struct(types.data,"integer_code_storage",16);
  if(integerRecord<0 || btf__add_field(types.data,"value",word,0,0)<0 ||
     btf__add_field(types.data,"data",word,64,0)<0)return 2;
  auto *integerLayout=StructType::get(builder.getInt64Ty(),builder.getInt64Ty());
  auto *codeBits=ConstantExpr::getPtrToInt(target,builder.getInt64Ty());
  auto *initializedBits=new GlobalVariable(*module,integerLayout,false,GlobalValue::InternalLinkage,
    ConstantStruct::get(integerLayout,{codeBits,builder.getInt64(0)}),"initialized_integer_code");
  recovered.sourceStorage[initializedBits]={unsigned(integerRecord),0};
  auto *storedBits=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(0),"stored_integer_code");
  recovered.sourceStorage[storedBits]={unsigned(word),0};
  builder.CreateStore(codeBits,storedBits);
  auto *atomicBits=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(0),"atomic_integer_code");
  recovered.sourceStorage[atomicBits]={unsigned(word),0};
  builder.CreateAtomicCmpXchg(atomicBits,builder.getInt64(0),codeBits,MaybeAlign(8),
    AtomicOrdering::SequentiallyConsistent,AtomicOrdering::SequentiallyConsistent);
  auto *calledBits=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(0),"called_integer_code");
  recovered.sourceStorage[calledBits]={unsigned(word),0};
  auto *loadedBits=builder.CreateLoad(builder.getInt64Ty(),calledBits);
  builder.CreateCall(target->getFunctionType(),builder.CreateIntToPtr(loadedBits,target->getType()),
    {builder.getInt64(0)});
  auto *plainBits=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(3),"plain_integer_data");
  recovered.sourceStorage[plainBits]={unsigned(word),0};
  IndirectAnalysis integerEffects(recovered);
  if(!integerEffects.erasedCodeFields.count({unsigned(integerRecord),0}) ||
     integerEffects.dataSpan(integerRecord,0,1) || !integerEffects.dataSpan(integerRecord,8,8) ||
     integerEffects.codePrototype(word) || integerEffects.nonCodeSpan(initializedBits,1))return 1;
  for(auto *object:{storedBits,atomicBits,calledBits})
    if(integerEffects.nonCodeSpan(object,1) ||
       integerEffects.privateDataAccess(object,builder.getInt64Ty()))return 1;
  if(!integerEffects.nonCodeSpan(plainBits,8) ||
     !integerEffects.privateDataAccess(plainBits,builder.getInt64Ty()))return 1;
  // Missing native record metadata does not make a closed scalar stack
  // object an alias of every callback field. Escape, overrun and actual
  // code-slot uses still prevent that exclusion.
  builder.SetInsertPoint(&*entry->getFirstInsertionPt());
  auto *localWord=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"closed_local_word");
  auto *localBytes=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),16),nullptr,"closed_local_bytes");
  auto *localEscape=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"escaped_local_word");
  auto *localCode=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"local_code_bits");
  auto *localView=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),16),nullptr,"local_code_view");
  auto *prefixBytes=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),16),nullptr,"bounded_prefix_bytes");
  auto *prefixOverrun=builder.CreateAlloca(ArrayType::get(builder.getInt8Ty(),16),nullptr,"prefix_overrun_bytes");
  builder.SetInsertPoint(exit->getTerminator());
  builder.CreateStore(builder.getInt64(0),localWord);
  builder.CreateLoad(builder.getInt64Ty(),localWord);
  auto *localPart=builder.CreateConstGEP1_64(builder.getInt8Ty(),localBytes,4);
  builder.CreateStore(builder.getInt32(0),localPart);
  builder.CreateLoad(builder.getInt32Ty(),localPart);
  auto observer=module->getOrInsertFunction("local_storage_observer",
    FunctionType::get(builder.getVoidTy(),{localEscape->getType()},false));
  builder.CreateCall(observer,{localEscape});
  builder.CreateStore(codeBits,localCode);
  auto *viewCode=builder.CreateStructGEP(add->getValueType(),localView,0);
  // This is a retained native source cast of byte storage to an ops record.
  // LLVM's record spelling alone no longer supplies that source view.
  recovered.sourceViews[localView].push_back({localView,0,expected,{localView}});
  builder.CreateLoad(target->getType(),viewCode);
  auto *prefixLength=builder.CreateSelect(condition,builder.getInt64(4),builder.getInt64(12));
  auto *boundedClear=builder.CreateMemSet(prefixBytes,builder.getInt8(0),prefixLength,Align(1));
  auto *boundedCopy=builder.CreateMemCpy(prefixBytes,Align(1),localBytes,Align(1),prefixLength);
  auto *overrunLength=builder.CreateSelect(condition,builder.getInt64(16),builder.getInt64(17));
  auto *overrunClear=builder.CreateMemSet(prefixOverrun,builder.getInt8(0),overrunLength,Align(1));
  auto *codeClear=builder.CreateMemSet(localView,builder.getInt8(0),prefixLength,Align(1));
  // The loop exits only when condition is false. Use an independent input
  // for the unsafe arm, and separately check the proven-small select.
  auto *wrappedLength=builder.CreateSelect(function->getArg(1),builder.getInt64(-1),builder.getInt64(4));
  auto *wrappedClear=builder.CreateMemSet(plainBits,builder.getInt8(0),wrappedLength,Align(1));
  auto *knownLength=builder.CreateSelect(condition,builder.getInt64(-1),builder.getInt64(4));
  auto *knownClear=builder.CreateMemSet(plainBits,builder.getInt8(0),knownLength,Align(1));
  // Readonly, noncapturing calls do not open a private stack writer set.
  // Each alias argument must satisfy both properties; ordering and opaque
  // effects elsewhere in the callee are still separate source effects.
  builder.SetInsertPoint(&*entry->getFirstInsertionPt());
  auto *readSafe=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"readonly_local");
  auto *readNone=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"readnone_local");
  auto *readCapture=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"captured_readonly_local");
  auto *writeSafe=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"writable_nocapture_local");
  auto *readAlias=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"mixed_alias_local");
  auto *readBundle=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"bundled_readonly_local");
  auto *readCode=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"readonly_code_local");
  auto *readNative=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"readonly_native_code_local");
  builder.SetInsertPoint(exit->getTerminator());
  for(auto *local:{readSafe,readNone,readCapture,writeSafe,readAlias,readBundle,readNative})
    builder.CreateStore(builder.getInt64(0),local);
  builder.CreateStore(codeBits,readCode);
  auto readerCall=module->getOrInsertFunction("readonly_storage_reader",
    FunctionType::get(builder.getVoidTy(),{localWord->getType(),localWord->getType()},false));
  auto observe=[&](Value *pointer,bool readonly,bool nocapture,bool bundle=false) {
    SmallVector<OperandBundleDef> bundles;
    if(bundle)bundles.emplace_back("deopt",std::vector<Value *>{pointer});
    auto *call=builder.CreateCall(readerCall,{pointer,ConstantPointerNull::get(cast<PointerType>(pointer->getType()))},bundles);
    if(readonly)call->addParamAttr(0,Attribute::ReadOnly);
    if(nocapture)call->addParamAttr(0,Attribute::NoCapture);
    return call;
  };
  observe(readSafe,true,true);
  auto *noMemory=observe(readNone,false,true);noMemory->setDoesNotAccessMemory();
  observe(readCapture,true,false);observe(writeSafe,false,true);
  auto *aliasCall=observe(readAlias,true,true);aliasCall->setArgOperand(1,readAlias);
  aliasCall->addParamAttr(1,Attribute::NoCapture);
  observe(readBundle,true,true,true);observe(readCode,true,true);
  auto nativeReader=module->getOrInsertFunction("readonly_native_storage_reader",
    FunctionType::get(builder.getVoidTy(),{localWord->getType()},false));
  auto *nativeFormal=cast<Function>(nativeReader.getCallee())->getArg(0);
  recovered.sourceViews[nativeFormal].push_back({nativeFormal,0,expected,{}});
  auto *nativeCall=builder.CreateCall(nativeReader,{readNative});
  nativeCall->addParamAttr(0,Attribute::ReadOnly);nativeCall->addParamAttr(0,Attribute::NoCapture);
  IndirectAnalysis localEffects(recovered);
  errs()<<"readonly_stack safe="<<localEffects.privateDataAccess(readSafe,builder.getInt64Ty())
    <<" readnone="<<localEffects.privateDataAccess(readNone,builder.getInt64Ty())
    <<" captured="<<localEffects.privateDataAccess(readCapture,builder.getInt64Ty())
    <<" writable="<<localEffects.privateDataAccess(writeSafe,builder.getInt64Ty())
    <<" alias="<<localEffects.privateDataAccess(readAlias,builder.getInt64Ty())
    <<" bundle="<<localEffects.privateDataAccess(readBundle,builder.getInt64Ty())
    <<" code="<<localEffects.privateDataAccess(readCode,builder.getInt64Ty())
    <<" native="<<localEffects.privateDataAccess(readNative,builder.getInt64Ty())<<'\n';
  if(!localEffects.privateDataAccess(readSafe,builder.getInt64Ty()) ||
     !localEffects.privateDataAccess(readNone,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(readCapture,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(writeSafe,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(readAlias,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(readBundle,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(readCode,builder.getInt64Ty()) ||
     localEffects.privateDataAccess(readNative,builder.getInt64Ty()))return 1;

  if(!localEffects.privateDataAccess(localWord,builder.getInt64Ty()) ||
     !localEffects.nonCodeSpan(localWord,8) || localEffects.nonCodeSpan(localWord,9) ||
     !localEffects.nonCodeSpan(localPart,4) || !localEffects.nonCodeSpan(localBytes,16) ||
     localEffects.nonCodeSpan(localPart,13) || localEffects.nonCodeSpan(localWord,1,-1) ||
     localEffects.nonCodeSpan(localEscape,8) || localEffects.nonCodeSpan(localCode,8) ||
     localEffects.nonCodeSpan(localView,8) ||
     !localEffects.nonCodeSpan(prefixBytes,16) ||
     localEffects.callEffects(boundedClear).writes ||
     localEffects.callEffects(boundedCopy).writes || localEffects.callEffects(boundedCopy).reads ||
     !localEffects.callEffects(overrunClear).writes ||
     !localEffects.callEffects(codeClear).writes ||
     !localEffects.callEffects(wrappedClear).writes || localEffects.callEffects(knownClear).writes)return 1;
  // Selecting a local address for a bounded observer does not publish it.
  // The foreign address retains its own unknown storage domain, and every
  // use of the selected local alternative must remain within the allocation.
  SmallVector<AllocaInst *,8> observedLocals;
  SmallVector<Value *,8> observedMerges;
  for(unsigned mode=0;mode<7;++mode) {
    auto *probe=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getInt1Ty(),localWord->getType()},false),GlobalValue::ExternalLinkage,
      "private_merge_observer_"+Twine(mode),*module);
    IRBuilder<> observerBuilder(BasicBlock::Create(context,"entry",probe));
    auto *local=observerBuilder.CreateAlloca(builder.getInt64Ty());
    observerBuilder.CreateStore(builder.getInt64(0),local);
    auto *merge=observerBuilder.CreateSelect(probe->getArg(0),local,probe->getArg(1));
    observedLocals.push_back(local);observedMerges.push_back(merge);
    if(mode==1)observerBuilder.CreateStore(builder.getInt64(1),merge);
    else if(mode==2)observerBuilder.CreateCall(observer,{merge});
    else if(mode==3) {
      auto *overrun=observerBuilder.CreateConstGEP1_64(builder.getInt8Ty(),merge,1);
      observerBuilder.CreateLoad(builder.getInt64Ty(),overrun);
    } else if(mode==4) {
      recovered.sourceViews[merge].push_back({merge,0,expected,{cast<Instruction>(merge)}});
      observerBuilder.CreateLoad(builder.getInt64Ty(),merge);
    } else if(mode==5) {
      auto *read=observerBuilder.CreateCall(readerCall,
        {merge,ConstantPointerNull::get(cast<PointerType>(merge->getType()))});
      read->addParamAttr(0,Attribute::ReadOnly);read->addParamAttr(0,Attribute::NoCapture);
    } else if(mode==6) {
      auto *head=BasicBlock::Create(context,"loop",probe);
      auto *leave=BasicBlock::Create(context,"leave",probe);
      auto *incoming=observerBuilder.GetInsertBlock();observerBuilder.CreateBr(head);
      observerBuilder.SetInsertPoint(head);auto *phi=observerBuilder.CreatePHI(merge->getType(),2);
      phi->addIncoming(merge,incoming);
      auto *advance=observerBuilder.CreateConstGEP1_64(builder.getInt8Ty(),phi,1);
      phi->addIncoming(advance,head);observerBuilder.CreateLoad(builder.getInt8Ty(),phi);
      observerBuilder.CreateCondBr(probe->getArg(0),head,leave);observerBuilder.SetInsertPoint(leave);
    } else observerBuilder.CreateLoad(builder.getInt64Ty(),merge);
    observerBuilder.CreateRetVoid();
  }
  IndirectAnalysis observedEffects(recovered);
  for(unsigned mode=0;mode<observedLocals.size();++mode) {
    bool data=observedEffects.privateDataAccess(observedLocals[mode],builder.getInt64Ty());
    if(data!=(mode==0 || mode==5) || observedEffects.nonCodeSpan(observedMerges[mode],8))return 1;
  }
  outs()<<"Private addresses selected by bounded load/readonly observers stay confined; foreign storage, writes, capture, overruns, code views and advancing cycles stay unresolved: pass\n";
  // A retained container_of view describes the enclosing native record,
  // while the original SSA pointer still names its small embedded object.
  int interior=btf__add_struct(types.data,"effect_interior",8);
  if(interior<0 || btf__add_field(types.data,"value",word,0,0)<0)return 2;
  int outer=btf__add_struct(types.data,"effect_outer",24);
  if(outer<0 || btf__add_field(types.data,"data",word,0,0)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0 ||
     btf__add_field(types.data,"interior",interior,128,0)<0)return 2;
  int alternate=btf__add_struct(types.data,"effect_alternate_outer",24);
  if(alternate<0 || btf__add_field(types.data,"run",code,0,0)<0 ||
     btf__add_field(types.data,"data",word,64,0)<0 ||
     btf__add_field(types.data,"interior",interior,128,0)<0)return 2;
  int smallParent=btf__add_struct(types.data,"effect_small_parent",16);
  if(smallParent<0 || btf__add_field(types.data,"data",word,0,0)<0 ||
     btf__add_field(types.data,"interior",interior,64,0)<0)return 2;
  int largeParent=btf__add_struct(types.data,"effect_large_parent",24);
  if(largeParent<0 || btf__add_field(types.data,"data",word,0,0)<0 ||
     btf__add_field(types.data,"interior",interior,64,0)<0 ||
     btf__add_field(types.data,"tail",word,128,0)<0)return 2;
  auto *viewControl=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),add->getType(),add->getType(),add->getType(),add->getType()},false),
    GlobalValue::InternalLinkage,"native_enclosing_effect_controls",*module);
  IRBuilder<> views(BasicBlock::Create(context,"entry",viewControl));
  auto address=[&](unsigned argument,int64_t offset) {
    return cast<Instruction>(views.CreateConstGEP1_64(views.getInt8Ty(),viewControl->getArg(argument),offset));
  };
  auto *outerData=address(0,-16),*outerCode=address(0,-8),*outerOverrun=address(0,8);
  auto *ambiguousData=address(1,-16),*nativeCode=address(2,0),*wrongEmbedding=address(3,-8);
  auto *differentExtents=address(4,8);
  auto *dataUse=views.CreateStore(views.getInt64(0),outerData);
  auto *returnView=views.CreateRetVoid();
  for(unsigned i:{0U,1U,3U,4U})recovered.objectAssumptions[viewControl->getArg(i)]=interior;
  recovered.objectAssumptions[viewControl->getArg(2)]=expected;
  recovered.sourceViews[viewControl->getArg(0)].push_back({viewControl->getArg(0),-16,unsigned(outer),{outerData}});
  recovered.sourceViews[viewControl->getArg(1)].push_back({viewControl->getArg(1),-16,unsigned(outer),{ambiguousData}});
  recovered.sourceViews[viewControl->getArg(1)].push_back({viewControl->getArg(1),-16,unsigned(alternate),{ambiguousData}});
  recovered.sourceViews[viewControl->getArg(2)].push_back({viewControl->getArg(2),0,unsigned(data),{nativeCode}});
  recovered.sourceViews[viewControl->getArg(3)].push_back({viewControl->getArg(3),-8,unsigned(outer),{wrongEmbedding}});
  recovered.sourceViews[viewControl->getArg(4)].push_back({viewControl->getArg(4),-8,unsigned(smallParent),{differentExtents}});
  recovered.sourceViews[viewControl->getArg(4)].push_back({viewControl->getArg(4),-8,unsigned(largeParent),{differentExtents}});
  IndirectAnalysis enclosingEffects(recovered);
  if(!enclosingEffects.nonCodeSpan(outerData,8,0,dataUse) ||
     enclosingEffects.nonCodeSpan(outerData,9,0,dataUse) ||
     enclosingEffects.nonCodeSpan(outerCode,1,0,returnView) ||
     enclosingEffects.nonCodeSpan(outerOverrun,1,0,returnView) ||
     enclosingEffects.nonCodeSpan(ambiguousData,8,0,returnView) ||
     enclosingEffects.nonCodeSpan(nativeCode,8,0,returnView) ||
     enclosingEffects.nonCodeSpan(wrongEmbedding,8,0,returnView) ||
     enclosingEffects.nonCodeSpan(differentExtents,8,0,returnView))return 1;
  if(!spans.dataSpan(container,0,40) || !spans.dataSpan(container,3,34) ||
     !spans.dataSpan(container,48,8) || spans.dataSpan(container,32,16) ||
     spans.dataSpan(container,39,2) || spans.dataSpan(container,48,9) ||
     spans.dataSpan(container,0,57) || !spans.dataSpan(records,56,40) ||
     spans.dataSpan(records,48,64) || spans.dataSpan(overlap,0,1))return 1;
  auto *recordArray=new GlobalVariable(*module,ArrayType::get(builder.getInt8Ty(),168),false,
    GlobalValue::ExternalLinkage,ConstantAggregateZero::get(ArrayType::get(builder.getInt8Ty(),168)),
    "span_record_array");
  recovered.sourceStorage[recordArray]={unsigned(records),0};
  IndirectAnalysis::Slots copiedSlots;
  if(!spans.copiedSlots(records,0,0,168,copiedSlots) || copiedSlots.size()!=3 ||
     copiedSlots.at(40)!=std::set<IndirectAnalysis::Field>{{unsigned(container),1}} ||
     copiedSlots.at(96)!=copiedSlots.at(40) || copiedSlots.at(152)!=copiedSlots.at(40))return 1;
  copiedSlots.clear();
  if(spans.copiedSlots(container,0,0,41,copiedSlots))return 1;
  copiedSlots.clear();
  if(spans.copiedSlots(overlap,0,0,8,copiedSlots))return 1;
  auto *recordData=ConstantExpr::getGetElementPtr(builder.getInt8Ty(),recordArray,builder.getInt64(56));
  if(!spans.nonCodeSpan(recordData,40) || spans.nonCodeSpan(recordData,48))return 1;
  // Use existing typed storage for memory intrinsics. A data destination
  // alone is insufficient to erase a read from an unknown source.
  auto *linked=module->getNamedGlobal("linked_object");if(!linked)return 2;
  builder.SetInsertPoint(exit->getTerminator());
  // Different native objects may both exclude callback storage for this
  // exact span. Their nominal callback fields must still remain distinct.
  auto *joinedData=builder.CreateSelect(condition,recordArray,linked);
  auto *joinedCode=builder.CreateSelect(condition,recordArray,add);
  auto *joinedUnknown=builder.CreateSelect(condition,recordArray,UndefValue::get(recordArray->getType()));
  auto *joinedNull=builder.CreateSelect(condition,recordArray,ConstantPointerNull::get(cast<PointerType>(recordArray->getType())));
  // A typed LLVM GEP cannot select a native record for an unknown or
  // disagreeing input, even when that printed LLVM field would be data.
  auto *typedUnknown=builder.CreateStructGEP(linked->getValueType(),joinedUnknown,0);
  auto *typedCode=builder.CreateStructGEP(linked->getValueType(),joinedCode,0);
  auto *spaceOne=new GlobalVariable(*module,linked->getValueType(),false,GlobalValue::InternalLinkage,
    linked->getInitializer(),"joined_other_address_space",nullptr,GlobalVariable::NotThreadLocal,1);
  recovered.sourceStorage[spaceOne]={recovered.objectType(linked),0};
  auto *joinedSpace=builder.CreateSelect(condition,recordArray,
    builder.CreateAddrSpaceCast(spaceOne,recordArray->getType()));
  auto *joinedInterior=builder.CreateConstGEP1_64(builder.getInt8Ty(),joinedData,4);
  IRBuilder<> joinedPhis(loop->getFirstNonPHI());
  auto *joinedLoop=joinedPhis.CreatePHI(recordArray->getType(),2);
  auto *advancingLoop=joinedPhis.CreatePHI(recordArray->getType(),2);
  joinedLoop->addIncoming(recordArray,entry);
  joinedLoop->addIncoming(joinedPhis.CreateSelect(condition,joinedLoop,linked),loop);
  advancingLoop->addIncoming(recordArray,entry);
  advancingLoop->addIncoming(joinedPhis.CreateConstGEP1_64(builder.getInt8Ty(),advancingLoop,8),loop);
  errs()<<"joined_spans data="<<spans.nonCodeSpan(joinedData,8)
        <<" frozen="<<spans.nonCodeSpan(builder.CreateFreeze(joinedData),8)
        <<" loop="<<spans.nonCodeSpan(joinedLoop,8)
        <<" advancing="<<spans.nonCodeSpan(advancingLoop,8)
        <<" interior="<<spans.nonCodeSpan(joinedInterior,8)
        <<" crossing="<<spans.nonCodeSpan(joinedData,33)
        <<" negative="<<spans.nonCodeSpan(joinedData,8,-1)
        <<" code="<<spans.nonCodeSpan(joinedCode,1)
        <<" unknown="<<spans.nonCodeSpan(joinedUnknown,8)
        <<" null="<<spans.nonCodeSpan(joinedNull,8)
        <<" typed_unknown="<<spans.nonCodeSpan(typedUnknown,8)
        <<" typed_code="<<spans.nonCodeSpan(typedCode,8)
        <<" other_space="<<spans.nonCodeSpan(joinedSpace,8)<<'\n';
  if(recovered.objectType(joinedData) ||
     !spans.nonCodeSpan(joinedData,8) || !spans.nonCodeSpan(builder.CreateFreeze(joinedData),8) ||
     !spans.nonCodeSpan(joinedLoop,8) || spans.nonCodeSpan(advancingLoop,8) ||
     spans.nonCodeSpan(joinedInterior,8) || spans.nonCodeSpan(joinedData,33) ||
     spans.nonCodeSpan(joinedData,8,-1) || spans.nonCodeSpan(joinedCode,1) ||
     spans.nonCodeSpan(joinedUnknown,8) || spans.nonCodeSpan(joinedNull,8) ||
     spans.nonCodeSpan(typedUnknown,8) || spans.nonCodeSpan(typedCode,8) ||
     spans.nonCodeSpan(joinedSpace,8))return 1;
  // A NULL alternative selects no storage after an explicit check of this
  // exact merged pointer. The surviving data/overlay/unknown domains remain.
  {
    struct GuardedSpan {Value *selected;Instruction *anchor,*before,*inside,*outside;};
    auto make=[&](const char *name,unsigned variant) {
      auto *f=Function::Create(FunctionType::get(builder.getVoidTy(),
        {builder.getInt1Ty(),builder.getInt1Ty(),recordArray->getType()},false),
        GlobalValue::InternalLinkage,name,*module);
      f->addFnAttr(Attribute::NullPointerIsValid);
      auto *entry=BasicBlock::Create(context,"entry",f);
      auto *yes=BasicBlock::Create(context,"nonnull",f),*no=BasicBlock::Create(context,"null",f);
      IRBuilder<> b(entry);Value *seed=variant==5 || variant==14 ? add : variant==4 || variant==9 || variant==13 ?
        static_cast<Value *>(f->getArg(2)) : recordArray;
      Value *selected=b.CreateSelect(f->getArg(0),seed,ConstantPointerNull::get(cast<PointerType>(seed->getType())));
      if(variant==2 || variant==8)selected=b.CreateSelect(f->getArg(1),selected,
        ConstantPointerNull::get(cast<PointerType>(seed->getType())));
      if(variant==9)selected=b.CreateFreeze(selected);
      auto *before=b.CreateICmpEQ(f->getArg(2),ConstantPointerNull::get(cast<PointerType>(seed->getType())));
      Value *checked=variant==3 || variant==16 ? static_cast<Value *>(f->getArg(2)) : variant==6 ?
        b.CreateConstGEP1_64(b.getInt8Ty(),selected,8) : selected;
      Value *left=variant==7 ? ConstantPointerNull::get(cast<PointerType>(seed->getType())) : checked;
      Value *right=variant==7 ? checked : ConstantPointerNull::get(cast<PointerType>(seed->getType()));
      Value *condition=variant==1 || variant==15 ? b.CreateICmpEQ(left,right) : b.CreateICmpNE(left,right);
      if(variant>=10)condition=variant==11 || variant==15 ?
        b.CreateOr(condition,f->getArg(1)) : b.CreateAnd(condition,f->getArg(1));
      bool inverse=variant==1 || variant==12 || variant==15;
      b.CreateCondBr(condition,inverse ? no : yes,inverse ? yes : no);
      b.SetInsertPoint(yes);auto *view=b.CreateICmpEQ(f->getArg(2),ConstantPointerNull::get(cast<PointerType>(seed->getType())));
      auto *inside=b.CreateStore(b.getInt64(0),selected);b.CreateRetVoid();
      b.SetInsertPoint(no);auto *outside=b.CreateStore(b.getInt64(0),selected);b.CreateRetVoid();
      if(verifyFunction(*f,&errs()))report_fatal_error("invalid guarded span control");
      return GuardedSpan{selected,cast<Instruction>(view),cast<Instruction>(before),inside,outside};
    };
    auto checked=make("checked_null_span",0),inverse=make("inverse_null_span",1);
    auto nested=make("nested_null_span",2),stale=make("other_pointer_null_check",3);
    auto unknown=make("unknown_null_span",4),code=make("callback_null_span",5);
    auto shifted=make("shifted_pointer_null_check",6),swapped=make("swapped_null_span",7);
    auto overlay=make("overlay_null_span",8),frozen=make("frozen_unknown_null_span",9);
    auto compound=make("compound_null_span",10),disjunction=make("disjunctive_null_span",11);
    auto wrongEdge=make("compound_wrong_edge",12),compoundUnknown=make("compound_unknown_span",13);
    auto compoundCode=make("compound_callback_span",14),negative=make("negative_compound_span",15);
    auto otherCompound=make("compound_other_pointer",16);
    recovered.sourceViews[overlay.selected].push_back({overlay.selected,0,expected,{overlay.anchor}});
    IndirectAnalysis guardedSpans(recovered);unsigned checks=0;
    auto require=[&](bool value,StringRef label) {++checks;if(!value)report_fatal_error(Twine("NULL span guard: ")+label);};
    require(guardedSpans.nonCodeSpan(checked.selected,8,0,checked.inside),"checked data");
    require(!guardedSpans.nonCodeSpan(checked.selected,8),"missing context");
    require(!guardedSpans.nonCodeSpan(checked.selected,8,0,checked.before),"late check");
    require(!guardedSpans.nonCodeSpan(checked.selected,8,0,checked.outside),"opposite edge");
    require(guardedSpans.nonCodeSpan(inverse.selected,8,0,inverse.inside),"inverse comparison");
    require(guardedSpans.nonCodeSpan(swapped.selected,8,0,swapped.inside),"NULL on left");
    require(guardedSpans.nonCodeSpan(nested.selected,8,0,nested.inside),"nested selections");
    require(!guardedSpans.nonCodeSpan(stale.selected,8,0,stale.inside),"different pointer checked");
    require(!guardedSpans.nonCodeSpan(shifted.selected,8,0,shifted.inside),"nonzero offset checked");
    require(!guardedSpans.nonCodeSpan(unknown.selected,8,0,unknown.inside),"unknown surviving input");
    require(!guardedSpans.nonCodeSpan(frozen.selected,8,0,frozen.inside),"frozen unknown input");
    require(!guardedSpans.nonCodeSpan(code.selected,8,0,code.inside),"callback surviving input");
    std::set<IndirectAnalysis::Field> affected;
    require(guardedSpans.writeSpanFields(code.selected,8,0,code.inside,affected) &&
      affected==std::set<IndirectAnalysis::Field>{{expected,0}},"callback write stays on its field");
    require(!guardedSpans.nonCodeSpan(overlay.selected,8,0,overlay.inside),"intermediate callback view");
    require(guardedSpans.nonCodeSpan(compound.selected,8,0,compound.inside),"compound condition");
    require(!guardedSpans.nonCodeSpan(negative.selected,8,0,negative.inside),"unproved negative compound condition");
    require(!guardedSpans.nonCodeSpan(compound.selected,8),"compound condition needs context");
    require(!guardedSpans.nonCodeSpan(compound.selected,8,0,compound.before),"compound condition is later");
    require(!guardedSpans.nonCodeSpan(compound.selected,8,0,compound.outside),"compound opposite edge");
    require(!guardedSpans.nonCodeSpan(disjunction.selected,8,0,disjunction.inside),"disjunction permits NULL");
    require(!guardedSpans.nonCodeSpan(wrongEdge.selected,8,0,wrongEdge.inside),"false conjunction permits NULL");
    require(!guardedSpans.nonCodeSpan(compoundUnknown.selected,8,0,compoundUnknown.inside),"compound unknown storage");
    require(!guardedSpans.nonCodeSpan(compoundCode.selected,8,0,compoundCode.inside),"compound callable storage");
    require(!guardedSpans.nonCodeSpan(otherCompound.selected,8,0,otherCompound.inside),"compound checks another pointer");
    require(!guardedSpans.nonCodeSpan(compound.selected,169,0,compound.inside),"compound overrun");
    require(!guardedSpans.nonCodeSpan(compound.selected,41,0,compound.inside),"compound crosses callback");
    outs()<<"Explicit NULL span guards: "<<checks<<" controls pass; stale, shifted, unknown, frozen and callback domains remain unresolved\n";
  }
  // An exact guard constrains this dynamic SSA value even in a cyclic
  // merge graph. It supplies no bound for an advancing address or another
  // value checked in a previous iteration.
  {
    struct GuardedCycle {Value *selected,*next;Instruction *before,*inside,*outside;};
    auto make=[&](const char *name,unsigned variant) {
      auto *f=Function::Create(FunctionType::get(builder.getVoidTy(),
        {builder.getInt1Ty(),recordArray->getType()},false),GlobalValue::InternalLinkage,name,*module);
      auto *entry=BasicBlock::Create(context,"entry",f),*loop=BasicBlock::Create(context,"loop",f);
      auto *yes=BasicBlock::Create(context,"nonnull",f),*no=BasicBlock::Create(context,"null",f);
      auto *latch=BasicBlock::Create(context,"latch",f);IRBuilder<> b(entry);b.CreateBr(loop);
      b.SetInsertPoint(loop);auto *p=b.CreatePHI(recordArray->getType(),2);
      p->addIncoming(variant==1 ? add : variant==2 ? static_cast<Value *>(f->getArg(1)) : recordArray,entry);
      // An anchor must not dereference the nullable value before its check:
      // that would itself imply non-null on functions where NULL is invalid.
      auto *before=b.CreateICmpEQ(f->getArg(1),ConstantPointerNull::get(b.getPtrTy()));
      Value *checked=variant==6 ? static_cast<Value *>(f->getArg(1)) : variant==7 ? b.CreateConstGEP1_64(b.getInt8Ty(),p,8) : p;
      auto *condition=variant==5 ? b.CreateICmpEQ(ConstantPointerNull::get(b.getPtrTy()),checked) :
        b.CreateICmpNE(checked,ConstantPointerNull::get(b.getPtrTy()));
      b.CreateCondBr(condition,variant==5 ? no : yes,variant==5 ? yes : no);
      b.SetInsertPoint(yes);auto *inside=b.CreateStore(b.getInt64(0),p);b.CreateBr(latch);
      b.SetInsertPoint(no);auto *outside=b.CreateStore(b.getInt64(0),p);b.CreateRetVoid();
      b.SetInsertPoint(latch);Value *value=variant==3 ? b.CreateConstGEP1_64(b.getInt8Ty(),p,8) : p;
      auto *next=b.CreateSelect(f->getArg(0),value,ConstantPointerNull::get(b.getPtrTy()));
      p->addIncoming(next,latch);b.CreateBr(loop);
      if(verifyFunction(*f,&errs()))report_fatal_error("invalid cyclic NULL span control");
      return GuardedCycle{p,next,cast<Instruction>(before),inside,outside};
    };
    auto data=make("checked_cyclic_data",0),code=make("checked_cyclic_callback",1);
    auto unknown=make("checked_cyclic_unknown",2),advancing=make("checked_cyclic_advancing",3);
    auto overlay=make("checked_cyclic_overlay",4),inverse=make("checked_cyclic_inverse",5);
    auto effectOverlay=make("checked_cyclic_effect_overlay",4);
    auto stale=make("checked_cyclic_other_guard",6),shifted=make("checked_cyclic_shifted_guard",7);
    recovered.sourceViews[overlay.next].push_back({overlay.next,0,expected,{cast<Instruction>(overlay.next)}});
    recovered.effectSourceViews[effectOverlay.next].push_back({effectOverlay.next,0,expected,{cast<Instruction>(effectOverlay.next)}});
    IndirectAnalysis cyclic(recovered);unsigned checks=0;
    auto require=[&](bool valid,StringRef label){++checks;if(!valid)report_fatal_error(Twine("Cyclic NULL span guard: ")+label);};
    require(cyclic.nonCodeSpan(data.selected,8,0,data.inside),"checked data");
    require(cyclic.nonCodeSpan(inverse.selected,8,0,inverse.inside),"inverse NULL on left");
    require(!cyclic.nonCodeSpan(data.selected,8),"missing guard context");
    require(!cyclic.nonCodeSpan(data.selected,8,0,data.before),"before guard");
    require(!cyclic.nonCodeSpan(data.selected,8,0,data.outside),"opposite edge");
    require(!cyclic.nonCodeSpan(code.selected,8,0,code.inside),"callback domain");
    require(!cyclic.nonCodeSpan(unknown.selected,8,0,unknown.inside),"unknown domain");
    require(!cyclic.nonCodeSpan(advancing.selected,8,0,advancing.inside),"advancing cycle");
    require(!cyclic.nonCodeSpan(overlay.selected,8,0,overlay.inside),"intermediate overlay");
    require(!cyclic.nonCodeSpan(stale.selected,8,0,stale.inside),"other pointer checked");
    require(!cyclic.nonCodeSpan(shifted.selected,8,0,shifted.inside),"shifted pointer checked");
    require(!cyclic.nonCodeSpan(data.selected,169,0,data.inside),"overrun");
    require(!cyclic.nonCodeSpan(data.selected,41,0,data.inside),"crossing code field");
    require(!cyclic.nonCodeSpan(effectOverlay.selected,8,0,effectOverlay.inside),"intermediate effect overlay");
    require(!cyclic.nonCodeSpan(data.selected,8,-1,data.inside),"negative span");
    std::set<IndirectAnalysis::Field> affected;
    require(cyclic.writeSpanFields(code.selected,8,0,code.inside,affected) &&
      affected==std::set<IndirectAnalysis::Field>{{expected,0}},"callback field retained");
    outs()<<"Cyclic explicit NULL span guards: "<<checks<<" controls pass; other inputs, views, addresses and contexts retain their checks\n";
  }
  auto *unknownIndex=builder.CreateLoad(builder.getInt64Ty(),recordArray);
  auto *boundedIndex=builder.CreateAnd(unknownIndex,builder.getInt64(3));
  auto *boundedWords=builder.CreateGEP(builder.getInt64Ty(),recordArray,boundedIndex);
  auto *crossingWords=builder.CreateGEP(builder.getInt64Ty(),recordArray,
    builder.CreateAdd(boundedIndex,builder.getInt64(3)));
  auto *overrunWords=builder.CreateGEP(builder.getInt64Ty(),recordArray,
    builder.CreateAdd(boundedIndex,builder.getInt64(20)));
  auto *negativeWords=builder.CreateGEP(builder.getInt64Ty(),recordArray,
    builder.CreateSub(boundedIndex,builder.getInt64(1)));
  auto *unboundedWords=builder.CreateGEP(builder.getInt64Ty(),recordArray,unknownIndex);
  auto *partialCode=builder.CreateGEP(builder.getInt8Ty(),boundedWords,builder.getInt64(40));
  auto *erasedWords=builder.CreateGEP(builder.getInt64Ty(),
    UndefValue::get(recordArray->getType()),boundedIndex);
  auto *boundedNested=builder.CreateGEP(builder.getInt8Ty(),boundedWords,builder.getInt64(8));
  if(!spans.nonCodeSpan(boundedWords,8) || !spans.nonCodeSpan(boundedNested,8) ||
     spans.nonCodeSpan(crossingWords,8) || spans.nonCodeSpan(overrunWords,8) ||
     spans.nonCodeSpan(negativeWords,8) || spans.nonCodeSpan(unboundedWords,8) ||
     spans.nonCodeSpan(partialCode,1) || spans.nonCodeSpan(erasedWords,8) ||
     spans.nonCodeSpan(boundedWords,17))return 1;
  // A branch constrains this access, not the same index on another path.
  // Signed-negative values and bounded callback overlap stay unresolved.
  auto *guarded=Function::Create(FunctionType::get(builder.getVoidTy(),
    {builder.getInt64Ty(),builder.getInt64Ty()},false),GlobalValue::InternalLinkage,
    "guarded_native_span_controls",*module);
  auto *guardEntry=BasicBlock::Create(context,"entry",guarded);
  auto *inside=BasicBlock::Create(context,"inside",guarded);
  auto *outside=BasicBlock::Create(context,"outside",guarded);
  IRBuilder<> guard(guardEntry);
  guard.CreateCondBr(guard.CreateICmpULT(guarded->getArg(0),guard.getInt64(4)),inside,outside);
  guard.SetInsertPoint(inside);
  auto *guardedAddress=guard.CreateGEP(guard.getInt64Ty(),recordArray,guarded->getArg(0));
  auto *guardedUse=guard.CreateStore(guard.getInt64(0),guardedAddress);
  auto *crossedAddress=guard.CreateGEP(guard.getInt64Ty(),guardedAddress,guard.getInt64(3));
  auto *crossedUse=guard.CreateStore(guard.getInt64(0),crossedAddress);
  auto *unrelatedAddress=guard.CreateGEP(guard.getInt64Ty(),recordArray,guarded->getArg(1));
  auto *unrelatedUse=guard.CreateStore(guard.getInt64(0),unrelatedAddress);
  auto *guardedClear=guard.CreateMemSet(recordArray,guard.getInt8(0),guarded->getArg(0),MaybeAlign());
  guard.CreateRetVoid();guard.SetInsertPoint(outside);
  auto *unguardedAddress=guard.CreateGEP(guard.getInt64Ty(),recordArray,guarded->getArg(0));
  auto *unguardedUse=guard.CreateStore(guard.getInt64(0),unguardedAddress);
  auto *unguardedClear=guard.CreateMemSet(recordArray,guard.getInt8(0),guarded->getArg(0),MaybeAlign());
  guard.CreateRetVoid();
  if(!spans.nonCodeSpan(guardedAddress,8,0,guardedUse) ||
     spans.nonCodeSpan(crossedAddress,8,0,crossedUse) ||
     spans.nonCodeSpan(unrelatedAddress,8,0,unrelatedUse) ||
     spans.nonCodeSpan(unguardedAddress,8,0,unguardedUse) ||
     spans.callEffects(guardedClear).writes || !spans.callEffects(unguardedClear).writes)return 1;
  auto *linksAddress=builder.CreateConstGEP1_64(Type::getInt8Ty(context),linked,16);
  auto *eraseData=builder.CreateMemSet(linksAddress,builder.getInt8(0),16,MaybeAlign());
  auto *eraseCode=builder.CreateMemSet(linked,builder.getInt8(0),16,MaybeAlign());
  auto *copyData=builder.CreateMemCpy(linksAddress,MaybeAlign(),linksAddress,MaybeAlign(),16);
  auto *copyUnknown=builder.CreateMemCpy(linksAddress,MaybeAlign(),UndefValue::get(linked->getType()),MaybeAlign(),16);
  auto *copyCallbacks=cast<MemTransferInst>(builder.CreateMemCpy(recordArray,MaybeAlign(),recordArray,MaybeAlign(),168));
  if(!spans.transferEffects(copyCallbacks) || spans.transfers.at(copyCallbacks).size()!=3)return 1;
  auto *copyPartial=builder.CreateMemCpy(recordArray,MaybeAlign(),recordArray,MaybeAlign(),41);
  if(spans.transferEffects(cast<MemTransferInst>(copyPartial)))return 1;
  int wordPointer=btf__add_ptr(types.data,word);
  int wrongPrototype=btf__add_func_proto(types.data,word);
  if(wordPointer<0 || wrongPrototype<0 || btf__add_func_param(types.data,"argument",wordPointer)<0)return 2;
  int wrongCode=btf__add_ptr(types.data,wrongPrototype);
  int wrongRecord=btf__add_struct(types.data,"span_incompatible",8);
  if(wrongCode<0 || wrongRecord<0 || btf__add_field(types.data,"run",wrongCode,0,0)<0)return 2;
  auto *incompatible=new GlobalVariable(*module,ArrayType::get(builder.getInt8Ty(),8),false,
    GlobalValue::ExternalLinkage,ConstantAggregateZero::get(ArrayType::get(builder.getInt8Ty(),8)),"span_incompatible");
  recovered.sourceStorage[incompatible]={unsigned(wrongRecord),0};
  auto *codeAddress=builder.CreateConstGEP1_64(builder.getInt8Ty(),recordArray,40);
  auto *wrongCopy=builder.CreateMemCpy(codeAddress,MaybeAlign(),incompatible,MaybeAlign(),8);
  auto *erasedCopy=builder.CreateMemCpy(codeAddress,MaybeAlign(),UndefValue::get(codeAddress->getType()),MaybeAlign(),8);
  if(spans.transferEffects(cast<MemTransferInst>(wrongCopy)) ||
     spans.transferEffects(cast<MemTransferInst>(erasedCopy)))return 1;
  auto dataEffects=spans.callEffects(eraseData),codeEffects=spans.callEffects(eraseCode);
  auto copyEffects=spans.callEffects(copyData),unknownEffects=spans.callEffects(copyUnknown);
  if(dataEffects.reads || dataEffects.writes || codeEffects.reads || !codeEffects.writes ||
     copyEffects.reads || copyEffects.writes || !unknownEffects.reads || unknownEffects.writes ||
     spans.nonCodeSpan(UndefValue::get(linked->getType()),8))return 1;
  auto *reg=MetadataAsValue::get(context,MDNode::get(context,MDString::get(context,"rsp")));
  for(auto id:{Intrinsic::read_register,Intrinsic::write_register,Intrinsic::read_volatile_register}) {
    auto *declaration=Intrinsic::getDeclaration(module.get(),id,{builder.getInt64Ty()});
    auto attributes=declaration->getAttributes();SmallVector<Value *> arguments{reg};
    if(id==Intrinsic::write_register)arguments.push_back(builder.getInt64(1));
    auto *call=builder.CreateCall(declaration,arguments);auto effect=spans.callEffects(call);
    if(effect.reads || effect.writes || declaration->getAttributes()!=attributes)return 1;
    if(id==Intrinsic::write_register && !call->mayWriteToMemory())return 1;
  }
  auto assemblyEffect=[&](StringRef text,StringRef constraints,Value *address) {
    auto *signature=FunctionType::get(builder.getVoidTy(),{address->getType()},false);
    auto *call=builder.CreateCall(InlineAsm::get(signature,text,constraints,true),{address});
    if(cast<InlineAsm>(call->getCalledOperand())->ParseConstraints().front().isIndirect)
      call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt8Ty()));
    return spans.callEffects(call);
  };
  // The same cached expansion with different source operands must retain a
  // callback write while excluding a data write. Decode the actual width;
  // a starting data byte does not justify a wider overlapping access.
  auto assemblyData=assemblyEffect("movq %rax, $0","=*m,~{memory}",recordArray);
  auto assemblyCode=assemblyEffect("movq %rax, $0","=*m,~{memory}",codeAddress);
  auto assemblyWide=assemblyEffect("movq %rax, 36($0)","r,~{memory}",recordArray);
  auto assemblyNarrow=assemblyEffect("movw %ax, 36($0)","r,~{memory}",recordArray);
  auto assemblyRead=assemblyEffect("movq $0, %rax","*m,~{rax},~{memory}",recordArray);
  auto assemblyCodeRead=assemblyEffect("movq $0, %rax","*m,~{rax},~{memory}",codeAddress);
  auto assemblyChanged=assemblyEffect("xorq $0, $0; movq %rax, ($0)","r,~{memory},~{cc}",recordArray);
  auto assemblyErased=assemblyEffect("movq %rax, $0","=*m,~{memory}",UndefValue::get(recordArray->getType()));
  if(assemblyData.reads || assemblyData.writes || !assemblyCode.writes ||
     !assemblyWide.writes || assemblyNarrow.writes || assemblyRead.reads ||
     !assemblyCodeRead.reads || !assemblyChanged.writes || !assemblyErased.writes)return 1;
  // A lock record changes no callback residence. Cache only the instruction
  // footprint: the same template's actual data/code addresses differ.
  const std::string lockRecord=".pushsection .smp_locks,\"a\"\n.balign 4\n.long 671f - .\n.popsection\n671: lock; ";
  auto lockedData=assemblyEffect(lockRecord+"incq $0","=*m,~{memory},~{cc}",recordArray);
  auto lockedCode=assemblyEffect(lockRecord+"incq $0","=*m,~{memory},~{cc}",codeAddress);
  auto lockedCrossing=assemblyEffect(lockRecord+"incq 36($0)","r,~{memory},~{cc}",recordArray);
  auto lockedOverrun=assemblyEffect(lockRecord+"incq 164($0)","r,~{memory},~{cc}",recordArray);
  if(lockedData.reads || lockedData.writes || !lockedCode.reads || !lockedCode.writes ||
     !lockedCrossing.reads || !lockedCrossing.writes || !lockedOverrun.reads || !lockedOverrun.writes)return 1;
  auto bitEffect=[&](Value *address,Value *index,StringRef text="btsq $1, $0",StringRef constraints="=*m,r,~{memory},~{cc}") {
    auto *signature=FunctionType::get(builder.getVoidTy(),{address->getType(),index->getType()},false);
    auto *call=builder.CreateCall(InlineAsm::get(signature,text,constraints,true),{address,index});
    call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt64Ty()));
    return spans.callEffects(call);
  };
  auto bitData=bitEffect(recordArray,builder.getInt64(255));
  auto bitCallbackEffect=bitEffect(recordArray,builder.getInt64(320));
  auto bitNegative=bitEffect(recordArray,builder.getInt64(-1));
  auto bitPriorData=bitEffect(codeAddress,builder.getInt64(-1));
  auto bitBounded=bitEffect(recordArray,builder.CreateAnd(unknownIndex,builder.getInt64(255)));
  auto bitCrossing=bitEffect(recordArray,builder.CreateAnd(unknownIndex,builder.getInt64(511)));
  auto bitUnbounded=bitEffect(recordArray,unknownIndex);
  auto bitImmediate=bitEffect(recordArray,builder.getInt64(200),"btsq $1, $0","=*m,i,~{memory},~{cc}");
  auto bitImmediateCode=bitEffect(codeAddress,builder.getInt64(200),"btsq $1, $0","=*m,i,~{memory},~{cc}");
  auto bitLocked=bitEffect(recordArray,builder.getInt64(255),lockRecord+"btsq $1, $0");
  auto bitChanged=bitEffect(recordArray,builder.getInt64(255),"xorq $1, $1; btsq $1, $0");
  auto bitRead=bitEffect(recordArray,builder.getInt64(255),"btq $1, $0","*m,r,~{memory},~{cc}");
  auto bitReadCode=bitEffect(recordArray,builder.getInt64(320),"btq $1, $0","*m,r,~{memory},~{cc}");
  auto bit32=bitEffect(recordArray,builder.getInt32(255),"btsl $1, $0");
  auto bit16=bitEffect(recordArray,builder.getInt16(255),"btsw $1, $0");
  auto bit32Prior=bitEffect(codeAddress,builder.getInt32(-33),"btsl $1, $0");
  auto bit16Prior=bitEffect(codeAddress,builder.getInt16(-17),"btsw $1, $0");
  auto bit32Truncated=bitEffect(recordArray,builder.getInt64(0x1000000ff),"btsl ${1:k}, $0");
  auto bit16Truncated=bitEffect(recordArray,builder.getInt64(0x100ff),"btsw ${1:w}, $0");
  auto point=builder.saveIP();builder.SetInsertPoint(inside->getTerminator());
  auto guardedBitSpan=bitEffect(recordArray,guarded->getArg(0));
  auto bitOtherInput=bitEffect(recordArray,guarded->getArg(1));
  builder.SetInsertPoint(outside->getTerminator());
  auto bitOtherPath=bitEffect(recordArray,guarded->getArg(0));builder.restoreIP(point);
  if(bitData.reads || bitData.writes || !bitCallbackEffect.writes || !bitNegative.writes ||
     bitPriorData.writes || bitBounded.writes || !bitCrossing.writes || !bitUnbounded.writes ||
     bitImmediate.writes || !bitImmediateCode.writes || bitLocked.writes || !bitChanged.writes ||
     bitRead.reads || !bitReadCode.reads || bitReadCode.writes || bit32.writes || bit16.writes ||
     bit32Prior.writes || bit16Prior.writes || bit32Truncated.writes || bit16Truncated.writes ||
     guardedBitSpan.writes || !bitOtherInput.writes || !bitOtherPath.writes) {
    errs()<<"native bit-string spans lost source index or callback bounds\n";return 1;
  }
  auto stateEffect=assemblyEffect("cli; pause; lfence; sti","r,~{memory},~{cc}",recordArray);
  if(stateEffect.reads || stateEffect.writes)return 1;
  const std::string controlAlternative=
    "771: jmp 6f\n.skip 3,0x90\n772:\n"
    ".pushsection .altinstructions,\"aM\",@progbits,14\n"
    ".long 771b-.\n.long 774f-.\n.long 0\n.byte 772b-771b\n.byte 775f-774f\n.popsection\n"
    ".pushsection .altinstr_replacement,\"ax\"\n774: jmp ${1:l}\n775:\n.popsection\n"
    ".pushsection .altinstr_aux,\"ax\"\n6: testb $$1, ${0:c}\njnz ${1:l}\njmp ${1:l}\n.popsection";
  auto *controlType=FunctionType::get(builder.getVoidTy(),{recordArray->getType()},false);
  auto *controlFunction=Function::Create(controlType,GlobalValue::InternalLinkage,
    "alternative_memory_effect_controls",*module);
  auto *controlEntry=BasicBlock::Create(context,"entry",controlFunction);
  auto *controlFallthrough=BasicBlock::Create(context,"fallthrough",controlFunction);
  auto *controlTaken=BasicBlock::Create(context,"taken",controlFunction);
  IRBuilder<> control(controlEntry);
  auto *controlCall=control.CreateCallBr(controlType,
    InlineAsm::get(controlType,controlAlternative,"i,!i,~{memory}",true),controlFallthrough,{controlTaken},{recordArray});
  control.SetInsertPoint(controlFallthrough);control.CreateRetVoid();
  control.SetInsertPoint(controlTaken);control.CreateRetVoid();
  auto controlEffect=spans.callEffects(controlCall);
  if(!controlEffect.reads || controlEffect.writes || !controlCall->mayWriteToMemory() ||
     controlCall->getNumIndirectDests()!=1) {
    errs()<<"source alternatives lost feature reads or retained nonexistent callback writes\n";return 1;
  }
  auto *flagsSignature=FunctionType::get(builder.getInt64Ty(),false);
  auto saveFlags=[&]() {
    return builder.CreateCall(InlineAsm::get(flagsSignature,"pushfq; popq $0","=r,~{memory}",true));
  };
  auto unsafeFlags=spans.callEffects(saveFlags());
  if(!unsafeFlags.reads || !unsafeFlags.writes)return 1;
  auto stackFence=[&]() {
    return builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),
      "lock; addl $$0, -4(%rsp)","~{memory},~{cc}",true));
  };
  auto unsafeFence=spans.callEffects(stackFence());
  if(!unsafeFence.reads || !unsafeFence.writes)return 1;
  function->addFnAttr(Attribute::NoRedZone);
  auto privateFlags=spans.callEffects(saveFlags());
  if(privateFlags.reads || privateFlags.writes)return 1;
  auto privateFence=spans.callEffects(stackFence());
  auto retainedTrap=assemblyEffect("ud2","r,~{memory}",recordArray);
  if(privateFence.reads || privateFence.writes || retainedTrap.reads || retainedTrap.writes) {
    errs()<<"private assembly stack or terminal trap poisoned callback fields\n";return 1;
  }
  // A naked entry has no compiler-managed C frame contract.
  function->addFnAttr(Attribute::Naked);
  auto nakedFlags=spans.callEffects(saveFlags());function->removeFnAttr(Attribute::Naked);
  if(!nakedFlags.reads || !nakedFlags.writes)return 1;
  auto *stackInputSignature=FunctionType::get(builder.getInt64Ty(),{builder.getInt64Ty()},false);
  auto *stackInput=builder.CreateCall(InlineAsm::get(stackInputSignature,
    "pushfq; popq $0","=r,{rsp},~{memory}",true),{builder.getInt64(8)});
  auto changedStackFlags=spans.callEffects(stackInput);
  if(!changedStackFlags.reads || !changedStackFlags.writes)return 1;
  auto flagsCode=assemblyEffect("pushfq; popq %rax; movq %rax, $0","=*m,~{rax},~{memory}",codeAddress);
  auto flagsData=assemblyEffect("pushfq; popq %rax; movq %rax, $0","=*m,~{rax},~{memory}",recordArray);
  if(!flagsCode.writes || flagsData.writes)return 1;
  auto *scalar=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::ExternalLinkage,
    builder.getInt64(0),"span_scalar");
  recovered.sourceStorage[scalar]={unsigned(word),0};
  auto scalarEffect=assemblyEffect("incl %gs:$0","=*m,~{memory},~{cc}",scalar);
  if(!scalarEffect.writes || !scalarEffect.reads)return 1;
  scalar->setSection(".data..percpu");
  // Per-call memory-effect caches contain register banks, not source values.
  auto cpuEffect=assemblyEffect("incl %gs:$0","=*m,~{memory},~{cc}",scalar);
  auto cpuRegister=assemblyEffect("incl %gs:($0)","r,~{memory},~{cc}",scalar);
  auto cpuOverrun=assemblyEffect("incq %gs:4$0","=*m,~{memory},~{cc}",scalar);
  if(cpuEffect.writes || cpuEffect.reads || !cpuRegister.writes || !cpuOverrun.writes ||
     !spans.nonCodeSpan(scalar,8) || spans.nonCodeSpan(scalar,8,1) ||
     spans.nonCodeSpan(scalar,1,-1))return 1;
  // Dynamic per-CPU pointers retain their native pointee's type tag.
  // Qualification alone cannot make callback bytes or an overrun data.
  int cpuTag=btf__add_type_tag(types.data,"percpu",data);
  int rcuTag=btf__add_type_tag(types.data,"rcu",data);
  int cpuPointer=btf__add_ptr(types.data,cpuTag);
  int plainPointer=btf__add_ptr(types.data,data);
  int rcuPointer=btf__add_ptr(types.data,rcuTag);
  int cpuContainerTag=btf__add_type_tag(types.data,"percpu",container);
  int cpuContainerPointer=btf__add_ptr(types.data,cpuContainerTag);
  int cpuHolder=btf__add_struct(types.data,"cpu_pointer_storage",32);
  if(cpuTag<0 || rcuTag<0 || cpuPointer<0 || plainPointer<0 || rcuPointer<0 ||
     cpuContainerTag<0 || cpuContainerPointer<0 || cpuHolder<0 ||
     btf__add_field(types.data,"cpu",cpuPointer,0,0)<0 ||
     btf__add_field(types.data,"plain",plainPointer,64,0)<0 ||
     btf__add_field(types.data,"rcu",rcuPointer,128,0)<0 ||
     btf__add_field(types.data,"callbacks",cpuContainerPointer,192,0)<0)return 2;
  auto *holderType=StructType::get(add->getType(),add->getType(),add->getType(),add->getType());
  auto *holder=new GlobalVariable(*module,holderType,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(holderType),"cpu_pointer_storage");
  recovered.sourceStorage[holder]={unsigned(cpuHolder),0};
  auto cpuLoad=[&](unsigned field) {
    return builder.CreateLoad(add->getType(),builder.CreateStructGEP(holderType,holder,field));
  };
  auto *cpuData=cpuLoad(0),*plainData=cpuLoad(1),*rcuData=cpuLoad(2),*cpuCallbacks=cpuLoad(3);
  auto *cpuSame=builder.CreateSelect(condition,cpuData,cpuLoad(0));
  auto *cpuMixed=builder.CreateSelect(condition,cpuData,plainData);
  auto *cpuMissing=builder.CreateSelect(condition,cpuData,UndefValue::get(add->getType()));
  auto *cpuNullable=builder.CreateSelect(condition,cpuData,ConstantPointerNull::get(cast<PointerType>(add->getType())));
  auto *cpuChanged=builder.CreateIntToPtr(builder.CreateAdd(builder.CreatePtrToInt(cpuData,
    builder.getInt64Ty()),builder.getInt64(1)),add->getType());
  auto *foreignCpu=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(0),"foreign_cpu_domain",nullptr,GlobalVariable::NotThreadLocal,1);
  foreignCpu->setSection(".data..percpu");recovered.sourceStorage[foreignCpu]={unsigned(word),0};
  auto *foreignCast=builder.CreateAddrSpaceCast(foreignCpu,add->getType());
  auto *cpuInterior=builder.CreateGEP(builder.getInt8Ty(),cpuData,builder.getInt64(32));
  auto cpuWrite=[&](Value *address) {return assemblyEffect("incq %gs:$0","=*m,~{memory},~{cc}",address);};
  auto cpuDataEffect=cpuWrite(cpuData),cpuInteriorEffect=cpuWrite(cpuInterior);
  auto cpuCallbackEffect=cpuWrite(builder.CreateGEP(builder.getInt8Ty(),cpuCallbacks,builder.getInt64(40)));
  auto cpuCrossingEffect=cpuWrite(builder.CreateGEP(builder.getInt8Ty(),cpuCallbacks,builder.getInt64(36)));
  auto cpuOverrunEffect=cpuWrite(builder.CreateGEP(builder.getInt8Ty(),cpuData,builder.getInt64(40)));
  // Native pointee identity does not make a loaded pointer defined.
  // Its freeze retains an unknown writer without a noundef source contract.
  if(cpuDataEffect.reads || cpuDataEffect.writes || cpuInteriorEffect.reads || cpuInteriorEffect.writes ||
     cpuWrite(cpuSame).writes || !cpuWrite(builder.CreateFreeze(cpuSame)).writes ||
     !cpuCallbackEffect.writes || !cpuCrossingEffect.writes || !cpuOverrunEffect.writes ||
     !cpuWrite(plainData).writes || !cpuWrite(rcuData).writes || !cpuWrite(cpuMixed).writes ||
     !cpuWrite(cpuMissing).writes || !cpuWrite(cpuNullable).writes || !cpuWrite(cpuChanged).writes ||
     !cpuWrite(foreignCast).writes || recovered.perCpuAddress(foreignCast))return 1;
  {
    // The exact current-CPU selector preserves a qualified input's storage
    // obligations. Recheck the actual input and every declaration on the
    // selected address; the selector supplies no new bounds or permission.
    auto *selected=rebase(cpuData,currentOffset);
    auto *selectedCode=rebase(cpuCallbacks,currentOffset);
    unsigned checks=0;
    auto require=[&](bool ok) {++checks;if(!ok)report_fatal_error(Twine("current CPU input domains check ")+Twine(checks));};
    require(recovered.objectType(selected)!=0);
    require(recovered.objectType(selected)==recovered.objectType(cpuData));
    require(spans.nonCodeSpan(selected,40));
    require(!spans.nonCodeSpan(selected,41));
    require(!spans.nonCodeSpan(selected,1,-1));
    require(spans.nonCodeSpan(selectedCode,40));
    require(!spans.nonCodeSpan(selectedCode,1,40));
    require(!spans.nonCodeSpan(selectedCode,8,36));
    require(!recovered.objectType(rebase(plainData,currentOffset)));
    require(!recovered.objectType(rebase(rcuData,currentOffset)));
    require(!recovered.objectType(rebase(cpuData,
      cpuOffsetRead("movq %fs:$1, $0",cpuOffset))));
    require(!recovered.objectType(rebase(cpuData,machineReads.CreateZExt(condition,builder.getInt64Ty()))));
    require(!recovered.objectType(rebase(cpuChanged,currentOffset)));
    require(!recovered.objectType(rebase(machineReads.CreateFreeze(cpuData),currentOffset)));
    recovered.sourceViews[selected].push_back({selected,0,unsigned(overlap),{cast<Instruction>(selected)}});
    require(!spans.nonCodeSpan(selected,1,0,exit->getTerminator()));
    require(!spans.visitSpanDomains(selected,1,0,exit->getTerminator(),
      [&](unsigned type,int64_t at,uint64_t width){return at>=0 && spans.dataSpan(type,at,width);}));
    recovered.sourceViews[selected].clear();
    recovered.effectSourceViews[selected].push_back({selected,0,unsigned(overlap),{cast<Instruction>(selected)}});
    require(!spans.nonCodeSpan(selected,1,0,exit->getTerminator()));recovered.effectSourceViews[selected].clear();
    recovered.sourceViews[selectedCode].push_back({selectedCode,0,unsigned(data),{cast<Instruction>(selectedCode)}});
    require(spans.nonCodeSpan(selectedCode,8,48,exit->getTerminator()));
    require(spans.visitSpanDomains(selectedCode,8,48,exit->getTerminator(),
      [&](unsigned type,int64_t at,uint64_t width){return at>=0 && spans.dataSpan(type,at,width);}));
    require(!spans.nonCodeSpan(selectedCode,1,40,exit->getTerminator()));
    recovered.sourceViews[selectedCode].clear();
    auto *literal=builder.CreatePtrToInt(firstCallback,builder.getInt64Ty());
    auto *transport=machineReads.CreateStore(literal,selected);
    IndirectAnalysis erased(recovered);
    require(!erased.nonCodeSpan(selected,8));
    require(!erased.nonCodeSpan(cpuData,8));
    require(!erased.nonCodeSpan(rebase(cpuData,currentOffset),8));
    transport->eraseFromParent();
    int inputProto=btf__add_func_proto(types.data,0);
    if(inputProto<0 || btf__add_func_param(types.data,"state",cpuPointer)<0)return 2;
    int inputFunc=btf__add_func(types.data,"qualified_cpu_input_controls",BTF_FUNC_STATIC,inputProto);
    if(inputFunc<0)return 2;
    // This control extends an already parsed test graph. Keep its name
    // index consistent with the added FUNC, as parsing the graph would.
    types.index[{BTF_KIND_FUNC,"qualified_cpu_input_controls"}].push_back(inputFunc);
    auto *inputOwner=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false),
      GlobalValue::InternalLinkage,"qualified_cpu_input_controls",*module);
    IRBuilder<> inputBody(BasicBlock::Create(context,"entry",inputOwner));
    auto *inputOffset=cast<CallInst>(currentOffset->clone());inputBody.Insert(inputOffset);
    auto *inputBits=inputBody.CreatePtrToInt(inputOwner->getArg(0),builder.getInt64Ty());
    auto *inputSelected=inputBody.CreateIntToPtr(inputBody.CreateAdd(inputOffset,inputBits),builder.getPtrTy());
    auto *inputUse=inputBody.CreateRetVoid();
    require(recovered.objectType(inputSelected)==unsigned(data));
    require(spans.nonCodeSpan(inputSelected,40,0,inputUse));
    require(!spans.nonCodeSpan(inputSelected,41,0,inputUse));
    int inputOverlay=btf__add_union(types.data,"qualified_cpu_input_overlay",40);
    if(inputOverlay<0 || btf__add_field(types.data,"data",data,0,0)<0 ||
       btf__add_field(types.data,"run",code,0,0)<0)return 2;
    recovered.sourceViews[inputOwner->getArg(0)].push_back({inputOwner->getArg(0),0,unsigned(inputOverlay),{inputOffset}});
    require(!spans.nonCodeSpan(inputSelected,1,0,inputUse));
    recovered.sourceViews[inputOwner->getArg(0)].clear();
    require(!verifyFunction(*inputOwner,&errs()));
    outs()<<"Current-CPU input storage/type/bounds/overlay/erased-code controls: "<<checks<<" pass\n";
  }
  auto *clearRecords=cast<MemSetInst>(builder.CreateMemSet(recordArray,builder.getInt8(0),168,MaybeAlign()));
  auto *clearSlot=cast<MemSetInst>(builder.CreateMemSet(codeAddress,builder.getInt8(0),8,MaybeAlign()));
  auto *clearPartial=cast<MemSetInst>(builder.CreateMemSet(codeAddress,builder.getInt8(0),4,MaybeAlign()));
  auto *clearOverrun=cast<MemSetInst>(builder.CreateMemSet(recordArray,builder.getInt8(0),169,MaybeAlign()));
  auto *clearBits=cast<MemSetInst>(builder.CreateMemSet(codeAddress,builder.getInt8(1),8,MaybeAlign()));
  auto *clearUnknown=cast<MemSetInst>(builder.CreateMemSet(codeAddress,builder.getInt8(0),unknownIndex,MaybeAlign()));
  auto *clearErased=cast<MemSetInst>(builder.CreateMemSet(UndefValue::get(codeAddress->getType()),
    builder.getInt8(0),8,MaybeAlign()));
  auto *clearMixed=cast<MemSetInst>(builder.CreateMemSet(recordArray,builder.getInt8(0),98,MaybeAlign()));
  auto before=spans.fields.at({unsigned(container),1}).sources.size();
  if(spans.clearEffects(clearPartial) || spans.clearEffects(clearOverrun) ||
     spans.clearEffects(clearBits) || spans.clearEffects(clearUnknown) ||
     spans.clearEffects(clearErased) || spans.clearEffects(clearMixed) ||
     spans.fields.at({unsigned(container),1}).sources.size()!=before)return 1;
  if(!spans.clearEffects(clearRecords) || !spans.clearEffects(clearSlot) ||
     spans.clears.at(clearRecords)!=std::set<IndirectAnalysis::Field>{{unsigned(container),1}})return 1;
  auto &cleared=spans.fields.at({unsigned(container),1}).sources.back();
  if(!isa<ConstantPointerNull>(cleared.value) || cleared.destinationAddress!=codeAddress ||
     !spans.sourceValues(cleared,nullptr,nullptr).null)return 1;
  // Complete stack declarations recover native storage independently of
  // LLVM record names. No declaration grants a larger object or a callback
  // prototype for bytes whose native storage does not contain that slot.
  DIBuilder localDebug(*module);auto *localFile=localDebug.createFile("stack_storage","compiler");
  localDebug.createCompileUnit(dwarf::DW_LANG_C,localFile,"compiler control",true,"",0);
  auto *localScope=localDebug.createFunction(localFile,function->getName(),function->getName(),localFile,0,
    localDebug.createSubroutineType(localDebug.getOrCreateTypeArray({nullptr,
      localDebug.createBasicType("condition",1,dwarf::DW_ATE_boolean)})),0,DINode::FlagPrototyped,
    DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
  function->setSubprogram(localScope);
  auto *numberType=dyn_cast<DIType>(target->getSubprogram()->getType()->getTypeArray()[1]);
  SmallVector<DIGlobalVariableExpression *> linkedDescriptions;linked->getDebugInfo(linkedDescriptions);
  if(!numberType || linkedDescriptions.size()!=1)return 2;
  auto *linkedType=linkedDescriptions.front()->getVariable()->getType();
  auto declare=[&](AllocaInst *storage,DIType *type,DIExpression *expression) {
    auto *variable=localDebug.createAutoVariable(localScope,storage->getName(),localFile,0,type);
    localDebug.insertDeclare(storage,variable,expression,DILocation::get(context,0,0,localScope),exit->getTerminator());
  };
  auto describeAddress=[&](AllocaInst *storage,DIType *type,DIExpression *expression) {
    auto *variable=localDebug.createAutoVariable(localScope,storage->getName(),localFile,0,type);
    localDebug.insertDbgValueIntrinsic(storage,variable,expression,
      DILocation::get(context,0,0,localScope),exit->getTerminator());
  };
  auto *optimizedNumber=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"optimized_number");
  auto *pointerValueOnly=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"pointer_value_only");
  auto *optimizedErased=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"optimized_erased");
  auto *optimizedFragment=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"optimized_fragment");
  auto *optimizedAdjusted=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"optimized_adjusted");
  auto *optimizedWrongWidth=builder.CreateAlloca(builder.getInt32Ty(),nullptr,"optimized_wrong_width");
  describeAddress(optimizedNumber,numberType,localDebug.createExpression({dwarf::DW_OP_deref}));
  describeAddress(pointerValueOnly,numberType,localDebug.createExpression());
  describeAddress(optimizedErased,numberType,localDebug.createExpression({dwarf::DW_OP_deref}));
  builder.CreateStore(builder.CreatePtrToInt(firstCallback,builder.getInt64Ty()),optimizedErased);
  describeAddress(optimizedFragment,numberType,localDebug.createExpression({dwarf::DW_OP_deref,dwarf::DW_OP_LLVM_fragment,0,32}));
  describeAddress(optimizedAdjusted,numberType,localDebug.createExpression({dwarf::DW_OP_deref,dwarf::DW_OP_plus_uconst,1}));
  describeAddress(optimizedWrongWidth,numberType,localDebug.createExpression({dwarf::DW_OP_deref}));
  auto *stackNumber=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"stack_number");
  auto *stackNumberOther=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"stack_number_other");
  auto *stackFragment=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"stack_fragment");
  auto *stackWrong=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"stack_wrong");
  auto *stackMany=builder.CreateAlloca(builder.getInt64Ty(),builder.getInt64(2),"stack_many");
  auto *stackDynamic=builder.CreateAlloca(builder.getInt64Ty(),unknownIndex,"stack_dynamic");
  auto *stackErased=builder.CreateAlloca(builder.getInt64Ty(),nullptr,"stack_erased");
  auto *nativeRecord=cast<StructType>(linked->getValueType());
  auto *literalRecord=StructType::get(context,nativeRecord->elements(),nativeRecord->isPacked());
  auto *optimizedRecord=builder.CreateAlloca(literalRecord,nullptr,"optimized_record");
  auto *optimizedConflict=builder.CreateAlloca(literalRecord,nullptr,"optimized_conflict");
  auto *optimizedMixedFragment=builder.CreateAlloca(literalRecord,nullptr,"optimized_mixed_fragment");
  describeAddress(optimizedRecord,linkedType,localDebug.createExpression({dwarf::DW_OP_deref}));
  describeAddress(optimizedConflict,linkedType,localDebug.createExpression({dwarf::DW_OP_deref}));
  declare(optimizedMixedFragment,linkedType,localDebug.createExpression());
  describeAddress(optimizedMixedFragment,linkedType,localDebug.createExpression({dwarf::DW_OP_deref,dwarf::DW_OP_LLVM_fragment,0,64}));
  auto *stackRecord=builder.CreateAlloca(literalRecord,nullptr,"stack_record");
  auto *stackConflict=builder.CreateAlloca(literalRecord,nullptr,"stack_conflict");
  auto *stackNamedConflict=builder.CreateAlloca(nativeRecord,nullptr,"stack_named_conflict");
  auto *stackNamedFragment=builder.CreateAlloca(nativeRecord,nullptr,"stack_named_fragment");
  declare(stackNumber,numberType,localDebug.createExpression());
  declare(stackNumberOther,numberType,localDebug.createExpression());
  declare(stackFragment,numberType,localDebug.createExpression({dwarf::DW_OP_LLVM_fragment,0,32}));
  declare(stackWrong,linkedType,localDebug.createExpression());
  declare(stackMany,numberType,localDebug.createExpression());
  declare(stackDynamic,numberType,localDebug.createExpression());
  declare(stackRecord,linkedType,localDebug.createExpression());
  declare(stackConflict,linkedType,localDebug.createExpression());
  declare(stackNamedConflict,linkedType,localDebug.createExpression());
  declare(stackNamedFragment,linkedType,localDebug.createExpression({dwarf::DW_OP_LLVM_fragment,0,64}));
  // Both nominal records have the same physical fields. They must not merge.
  SmallVector<DIGlobalVariableExpression *> otherDescriptions;
  module->getNamedGlobal("other_linked_object")->getDebugInfo(otherDescriptions);
  if(otherDescriptions.size()!=1)return 2;
  declare(stackConflict,otherDescriptions.front()->getVariable()->getType(),localDebug.createExpression());
  declare(stackNamedConflict,otherDescriptions.front()->getVariable()->getType(),localDebug.createExpression());
  describeAddress(optimizedConflict,otherDescriptions.front()->getVariable()->getType(),localDebug.createExpression({dwarf::DW_OP_deref}));
  // The core's xa_state allocation has a complete matching storage layout,
  // but its pointer members' pointee graphs do not match the native graph.
  // Storage effects can retain callback bytes without selecting that graph
  // as an object identity or accepting a mismatched function prototype.
  auto *linkedDescription=dyn_cast<DICompositeType>(linkedType);if(!linkedDescription)return 2;
  auto *originalData=dyn_cast<DIDerivedType>(linkedDescription->getElements()[0]);
  auto *originalCode=dyn_cast<DIDerivedType>(linkedDescription->getElements()[1]);
  if(!originalData || !originalCode)return 2;
  auto *differentSignature=localDebug.createSubroutineType(localDebug.getOrCreateTypeArray(
    {numberType,localDebug.createPointerType(numberType,64)}));
  auto storageDescription=[&](DIType *pointer) {
    auto *codeMember=localDebug.createMemberType(localScope,originalCode->getName(),localFile,0,
      originalCode->getSizeInBits(),originalCode->getAlignInBits(),originalCode->getOffsetInBits(),
      originalCode->getFlags(),pointer);
    SmallVector<Metadata *,8> members;
    for(auto *member:linkedDescription->getElements())members.push_back(member);
    members[1]=codeMember;
    return localDebug.createStructType(localScope,linkedDescription->getName(),localFile,0,
      linkedDescription->getSizeInBits(),linkedDescription->getAlignInBits(),linkedDescription->getFlags(),
      nullptr,localDebug.getOrCreateArray(members));
  };
  IRBuilder<> storageAllocations(entry->getTerminator());
  auto *localStorageOnly=storageAllocations.CreateAlloca(literalRecord,nullptr,"stack_storage_only");
  auto *wrongPointerKind=storageAllocations.CreateAlloca(literalRecord,nullptr,"stack_wrong_pointer_kind");
  declare(localStorageOnly,storageDescription(localDebug.createPointerType(differentSignature,64)),localDebug.createExpression());
  declare(wrongPointerKind,storageDescription(localDebug.createPointerType(numberType,64)),localDebug.createExpression());
  auto *localStorageOnlyCode=builder.CreateStructGEP(literalRecord,localStorageOnly,1);
  auto *wrongPointerCode=builder.CreateStructGEP(literalRecord,wrongPointerKind,1);
  builder.CreateStore(firstCallback,localStorageOnlyCode);builder.CreateStore(firstCallback,wrongPointerCode);
  // The pointer cell's byte layout is independent of its data pointee's
  // complete native identity. Keep that ambiguity and all code-use refusals.
  auto *dataPointerDescription=localDebug.createPointerType(
      storageDescription(localDebug.createPointerType(differentSignature,64)),64);
  auto *pointerCell=builder.CreateAlloca(builder.getPtrTy(),nullptr,"data_pointer_cell");
  auto *pointerCellFragment=builder.CreateAlloca(builder.getPtrTy(),nullptr,"partial_pointer_cell");
  auto *pointerCellValue=builder.CreateAlloca(builder.getPtrTy(),nullptr,"pointer_address_only");
  auto *pointerCellSmall=builder.CreateAlloca(builder.getInt32Ty(),nullptr,"short_pointer_cell");
  auto *pointerCellMany=builder.CreateAlloca(builder.getPtrTy(),builder.getInt64(2),"multiple_pointer_cells");
  auto *pointerCellCode=builder.CreateAlloca(builder.getPtrTy(),nullptr,"code_in_data_pointer_cell");
  auto *pointerCellBits=builder.CreateAlloca(builder.getPtrTy(),nullptr,"code_bits_in_pointer_cell");
  auto *pointerCellCall=builder.CreateAlloca(builder.getPtrTy(),nullptr,"called_data_pointer_cell");
  for(auto *cell:{pointerCell,pointerCellSmall,pointerCellMany,pointerCellCode,pointerCellBits,pointerCellCall})
    describeAddress(cell,dataPointerDescription,localDebug.createExpression({dwarf::DW_OP_deref}));
  describeAddress(pointerCellFragment,dataPointerDescription,
      localDebug.createExpression({dwarf::DW_OP_deref,dwarf::DW_OP_LLVM_fragment,0,32}));
  describeAddress(pointerCellValue,dataPointerDescription,localDebug.createExpression());
  builder.CreateStore(ConstantPointerNull::get(builder.getPtrTy()),pointerCell);
  builder.CreateStore(firstCallback,pointerCellCode);
  builder.CreateStore(builder.CreatePtrToInt(firstCallback,builder.getInt64Ty()),pointerCellBits);
  auto *calledCell=builder.CreateLoad(builder.getPtrTy(),pointerCellCall);
  builder.CreateCall(firstCallback->getFunctionType(),calledCell,{builder.getInt64(0)});
  auto *pointerEscape=new GlobalVariable(*module,builder.getPtrTy(),false,GlobalValue::ExternalLinkage,
      ConstantPointerNull::get(builder.getPtrTy()),"pointer_cell_escape");
  SmallVector<StoreInst *,8> pointerEscapes;
  for(auto *cell:{pointerCell,pointerCellFragment,pointerCellValue,pointerCellSmall,pointerCellMany,
                 pointerCellCode,pointerCellBits,pointerCellCall})pointerEscapes.push_back(builder.CreateStore(cell,pointerEscape));
  localDebug.finalize();
  Analysis stackSource(*module,argv[2],false);IndirectAnalysis stackEffects(stackSource);
  unsigned pointerCellChecks=0;
  auto pointerCellCheck=[&](bool valid,StringRef label) {
    ++pointerCellChecks;if(!valid)report_fatal_error(Twine("data pointer storage: ")+label);
  };
  pointerCellCheck(!stackSource.localEffectStorage[pointerCell].empty(),"all native pointer alternatives retained");
  pointerCellCheck(!stackSource.objectType(pointerCell),"no nominal cell identity");
  pointerCellCheck(!stackSource.objectType(calledCell),"no loaded pointee identity");
  pointerCellCheck(stackEffects.nonCodeSpan(pointerCell,8),"complete data cell");
  pointerCellCheck(stackEffects.nonCodeSpan(pointerCell,4),"partial data bytes");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCell,9),"cell overrun");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCell,1,-1),"negative cell offset");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCell,2,7),"cross cell end");
  pointerCellCheck(stackSource.localEffectStorage[pointerCellFragment].empty(),"fragment remains incomplete");
  pointerCellCheck(stackSource.localEffectStorage[pointerCellValue].empty(),"address value is not contents");
  pointerCellCheck(stackSource.localEffectStorage[pointerCellSmall].empty(),"physical width mismatch");
  pointerCellCheck(stackSource.localEffectStorage[pointerCellMany].empty(),"multiple allocation elements");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCellCode,8),"direct code transport");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCellBits,8),"integer code transport");
  pointerCellCheck(!stackEffects.nonCodeSpan(pointerCellCall,8),"callable load marks the whole cell");
  for(auto *escape:pointerEscapes)escape->eraseFromParent();pointerEscape->eraseFromParent();
  outs()<<"Data pointer cells: "<<pointerCellChecks<<" controls pass; pointee identity, extents and code use remain checked\n";
  errs()<<"storage_effect_views="<<stackSource.localEffectStorage[localStorageOnly].size()<<" object="<<stackSource.objectType(localStorageOnly)
    <<" field="<<stackSource.addressField(localStorageOnlyCode).first<<" erased="<<stackEffects.erasedCodeObjects.count(localStorageOnly)
    <<" data="<<stackEffects.nonCodeSpan(localStorageOnly,8)<<" crossing="<<stackEffects.nonCodeSpan(localStorageOnly,9)
    <<" code="<<stackEffects.nonCodeSpan(localStorageOnlyCode,1)<<" wrong_views="<<stackSource.localEffectStorage[wrongPointerKind].size()<<"\n";
  if(stackSource.objectType(localStorageOnly) || stackSource.addressField(localStorageOnlyCode).first ||
     stackSource.localEffectStorage[localStorageOnly].empty() ||
     !stackEffects.nonCodeSpan(localStorageOnly,8) || stackEffects.nonCodeSpan(localStorageOnly,9) ||
     stackEffects.nonCodeSpan(localStorageOnlyCode,1) || stackEffects.nonCodeSpan(localStorageOnly,module->getDataLayout().getTypeAllocSize(literalRecord).getFixedValue()+1) ||
     !stackSource.localEffectStorage[wrongPointerKind].empty() || stackEffects.nonCodeSpan(wrongPointerKind,8)) {
    errs()<<"native storage-only pointer graph lost callback bytes or selected a call identity\n";return 1;
  }
  json::Object storageWrite=stackSource.site(cast<Instruction>(localStorageOnlyCode));
  if(!stackEffects.scopeUnknownWrite(localStorageOnlyCode,1,cast<Instruction>(localStorageOnlyCode),storageWrite))return 1;
  outs()<<"Native stack storage effects stop at pointer members; full call identities, code/data distinctions, partial callback writes and allocation bounds retained: pass\n";
  auto *optimizedCode=builder.CreateStructGEP(literalRecord,optimizedRecord,1);
  errs()<<"optimized_storage_number="<<stackSource.objectType(optimizedNumber)
    <<" record="<<stackSource.objectType(optimizedRecord)<<" code="<<stackEffects.residence(optimizedCode).first<<"\n";
  if(!stackSource.objectType(optimizedNumber) || !stackSource.objectType(optimizedRecord) ||
     stackSource.objectType(pointerValueOnly) || stackSource.objectType(optimizedFragment) ||
     stackSource.objectType(optimizedAdjusted) || stackSource.objectType(optimizedWrongWidth) ||
     stackSource.objectType(optimizedConflict) || stackSource.objectType(optimizedMixedFragment) ||
     !stackEffects.nonCodeSpan(optimizedNumber,8) || stackEffects.nonCodeSpan(optimizedNumber,9) ||
     !stackEffects.nonCodeSpan(optimizedRecord,8) || stackEffects.nonCodeSpan(optimizedRecord,16) ||
     !stackEffects.residence(optimizedCode).first || stackEffects.nonCodeSpan(optimizedCode,1) ||
     stackEffects.nonCodeSpan(optimizedErased,8) ||
     stackEffects.nonCodeSpan(pointerValueOnly,8) || stackEffects.nonCodeSpan(optimizedMixedFragment,8)) {
    errs()<<"optimized storage address lost native callback identity or admitted an incomplete description\n";return 1;
  }
  if(!stackSource.objectType(stackNumber) || stackSource.objectType(stackRecord)!=stackSource.objectType(linked) ||
     stackSource.objectType(stackFragment) || stackSource.objectType(stackWrong) ||
     stackSource.objectType(stackMany) || stackSource.objectType(stackDynamic) ||
     stackSource.objectType(stackErased) || stackSource.objectType(stackConflict) ||
     stackSource.objectType(stackNamedConflict) || stackSource.objectType(stackNamedFragment))return 1;
  if(!stackEffects.nonCodeSpan(stackNumber,8) || stackEffects.nonCodeSpan(stackNumber,9) ||
     stackEffects.nonCodeSpan(stackNumber,8,1) || stackEffects.nonCodeSpan(stackNumber,1,-1) ||
     stackEffects.nonCodeSpan(stackErased,8) || stackEffects.nonCodeSpan(stackFragment,8) ||
     stackEffects.nonCodeSpan(stackConflict,8) || !stackEffects.nonCodeSpan(stackRecord,8) ||
     stackEffects.nonCodeSpan(stackRecord,16))return 1;
  auto *stackCode=builder.CreateStructGEP(literalRecord,stackRecord,1);
  if(!stackEffects.residence(stackCode).first || stackEffects.nonCodeSpan(stackCode,8))return 1;
  auto *conflictIndex=builder.CreateGEP(nativeRecord,stackNamedConflict,unknownIndex);
  auto *conflictCode=builder.CreateStructGEP(nativeRecord,conflictIndex,1);
  if(stackEffects.residence(conflictCode).first || stackEffects.nonCodeSpan(conflictCode,8))return 1;
  // Private pointer parameters retain all their actual storage, even when
  // the helper has no native FUNC or its declaration erases the pointee.
  auto helper=[&](StringRef name,bool exported=false) {
    auto *f=Function::Create(FunctionType::get(builder.getVoidTy(),{linked->getType()},false),
      exported ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage,name,*module);
    IRBuilder<> body(BasicBlock::Create(context,"entry",f));body.CreateRetVoid();return f;
  };
  auto *recordHelper=helper("private_record_address");
  auto *mixedHelper=helper("private_mixed_address");
  auto *scalarHelper=helper("private_scalar_address");
  auto *crossingHelper=helper("private_crossing_address");
  auto *unknownHelper=helper("private_unknown_address");
  auto *publicHelper=helper("public_record_address",true);
  auto *takenHelper=helper("taken_record_address");
  auto *recursiveHelper=helper("recursive_record_address");
  builder.CreateCall(recordHelper,{linked});builder.CreateCall(recordHelper,{stackRecord});
  builder.CreateCall(mixedHelper,{linked});builder.CreateCall(mixedHelper,{unrelated});
  builder.CreateCall(scalarHelper,{stackNumber});builder.CreateCall(scalarHelper,{stackNumberOther});
  builder.CreateCall(crossingHelper,{stackNumber});
  builder.CreateCall(crossingHelper,{builder.CreateConstGEP1_64(builder.getInt8Ty(),stackNumber,1)});
  builder.CreateCall(unknownHelper,{linked});
  builder.CreateCall(unknownHelper,{UndefValue::get(linked->getType())});
  builder.CreateCall(publicHelper,{linked});builder.CreateCall(takenHelper,{linked});
  auto *escaped=new GlobalVariable(*module,takenHelper->getType(),true,
    GlobalValue::ExternalLinkage,takenHelper,"taken_address_seed");(void)escaped;
  builder.CreateCall(recursiveHelper,{linked});
  IRBuilder<> recursive(recursiveHelper->getEntryBlock().getTerminator());
  recursive.CreateCall(recursiveHelper,{recursiveHelper->getArg(0)});
  Analysis privateSource(*module,argv[2],false);IndirectAnalysis privateEffects(privateSource);
  auto *recordArgument=recordHelper->getArg(0);
  if(privateSource.objectType(recordArgument)!=privateSource.objectType(linked) ||
     privateSource.objectType(mixedHelper->getArg(0)) || privateSource.objectType(unknownHelper->getArg(0)) ||
     privateSource.objectType(publicHelper->getArg(0)) || privateSource.objectType(takenHelper->getArg(0)) ||
     privateSource.objectType(recursiveHelper->getArg(0)))return 1;
  // Equal LLVM records can carry different native ops tables after LTO.
  // A dynamic array GEP retains its actual source element, while a bare
  // LLVM record name on an unknown address supplies no nominal producer set.
  auto *arrayLayout=ArrayType::get(unrelated->getValueType(),2);
  auto *arrayObject=new GlobalVariable(*module,arrayLayout,true,GlobalValue::InternalLinkage,
    ConstantArray::get(arrayLayout,{
      ConstantStruct::get(cast<StructType>(unrelated->getValueType()),{firstCallback}),
      ConstantStruct::get(cast<StructType>(unrelated->getValueType()),{secondCallback})}),"indexed_source_operations");
  int indexType=btf__add_int(privateSource.btf.data,"indexed_source_index",8,BTF_INT_SIGNED);
  int arrayType=btf__add_array(privateSource.btf.data,indexType,expected,2);
  if(indexType<0 || arrayType<0 ||
     btf__add_var(privateSource.btf.data,arrayObject->getName().str().c_str(),BTF_VAR_STATIC,arrayType)<0)return 2;
  auto *nestedLayout=StructType::get(arrayLayout);
  auto *nestedObject=new GlobalVariable(*module,nestedLayout,true,GlobalValue::InternalLinkage,
    ConstantStruct::get(nestedLayout,{arrayObject->getInitializer()}),"nested_indexed_source_operations");
  int nestedType=btf__add_struct(privateSource.btf.data,"nested_indexed_source_storage",16);
  if(nestedType<0 || btf__add_field(privateSource.btf.data,"operations",arrayType,0,0)<0 ||
     btf__add_var(privateSource.btf.data,nestedObject->getName().str().c_str(),BTF_VAR_STATIC,nestedType)<0)return 2;
  uint32_t indexedSize=0;auto *indexedRaw=btf__raw_data(privateSource.btf.data,&indexedSize);if(!indexedRaw)return 2;
  auto indexedPath=std::string(argv[2])+".indexed.btf";
  raw_fd_ostream indexedOutput(indexedPath,error);if(error)return 2;
  indexedOutput.write(static_cast<const char *>(indexedRaw),indexedSize);indexedOutput.close();
  Analysis indexedSource(*module,indexedPath.c_str(),false);
  auto *arrayAddress=builder.CreateGEP(arrayLayout,arrayObject,
    {builder.getInt64(0),unknownIndex,builder.getInt32(0)});
  auto nativeArrayField=indexedSource.addressField(arrayAddress);
  auto *nestedAddress=builder.CreateGEP(nestedLayout,nestedObject,
    {builder.getInt64(0),builder.getInt32(0),unknownIndex,builder.getInt32(0)});
  IRBuilder<> unknownBody(unknownHelper->getEntryBlock().getTerminator());
  auto *unknownField=unknownBody.CreateStructGEP(add->getValueType(),unknownHelper->getArg(0),0);
  IRBuilder<> publicBody(publicHelper->getEntryBlock().getTerminator());
  auto *unknownDataField=publicBody.CreateStructGEP(linked->getValueType(),publicHelper->getArg(0),0);
  // The scalar index does not authorize a span or an allocation. A GEP
  // whose physical element has drifted cannot supply the field identity.
  auto *driftLayout=ArrayType::get(builder.getInt64Ty(),2);
  auto *driftAddress=builder.CreateGEP(driftLayout,arrayObject,{builder.getInt64(0),unknownIndex});
  IndirectAnalysis arrayEffects(indexedSource);
  auto arrayInitializers=indexedSource.initializerObjects(arrayAddress,nativeArrayField);
  if(nativeArrayField!=Analysis::Field{expected,0} ||
     indexedSource.addressField(nestedAddress)!=Analysis::Field{expected,0} ||
     indexedSource.addressField(unknownField).first ||
     indexedSource.addressField(driftAddress).first ||
     arrayEffects.nonCodeSpan(unknownDataField,8) ||
     !arrayInitializers.count({arrayObject,0}) || !arrayInitializers.count({arrayObject,8}) ||
     arrayInitializers.count({unrelated,0})) {
    errs()<<"native indexed field / layout-only refusal control failed\n";return 1;
  }
  IRBuilder<> privateBody(recordHelper->getEntryBlock().getTerminator());
  auto *privateCode=privateBody.CreateConstGEP1_64(builder.getInt8Ty(),recordArgument,8);
  if(!privateEffects.nonCodeSpan(recordArgument,8) ||
     !privateEffects.residence(privateCode).first || privateEffects.nonCodeSpan(privateCode,8) ||
     !privateEffects.nonCodeSpan(scalarHelper->getArg(0),8) ||
     privateEffects.nonCodeSpan(scalarHelper->getArg(0),9) ||
     privateEffects.nonCodeSpan(crossingHelper->getArg(0),8) ||
     privateEffects.nonCodeSpan(unknownHelper->getArg(0),8) ||
     privateEffects.nonCodeSpan(publicHelper->getArg(0),8) ||
     privateEffects.nonCodeSpan(takenHelper->getArg(0),8) ||
     privateEffects.nonCodeSpan(recursiveHelper->getArg(0),8))return 1;
  // A union can reuse an ordinary data subobject as a callback record.
  // Follow the actual enclosing source view, not its merged LLVM spelling,
  // and protect that object's overlay without erasing the data field globally.
  int unionData=btf__add_struct(types.data,"union_native_data",16);
  if(unionData<0 || btf__add_field(types.data,"first",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"second",erasedPointer,64,0)<0)return 2;
  int unionCallback=btf__add_struct(types.data,"union_native_callback",16);
  if(unionCallback<0 || btf__add_field(types.data,"next",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0)return 2;
  int unionAlternative=btf__add_struct(types.data,"union_other_callback",16);
  if(unionAlternative<0 || btf__add_field(types.data,"next",erasedPointer,0,0)<0 ||
     btf__add_field(types.data,"run",wrongCode,64,0)<0)return 2;
  int unionCodeArray=btf__add_array(types.data,word,code,2);
  if(unionCodeArray<0)return 2;
  auto overlayParent=[&](const char *name,unsigned callback,bool ambiguous=false,bool arrayAlternative=false) {
    int overlay=btf__add_union(types.data,(std::string(name)+"_storage").c_str(),16);
    if(overlay<0 || btf__add_field(types.data,"data",unionData,0,0)<0 ||
       btf__add_field(types.data,"callback",callback,0,0)<0 ||
       (ambiguous && btf__add_field(types.data,"other",unionAlternative,0,0)<0) ||
       (arrayAlternative && btf__add_field(types.data,"array",unionCodeArray,0,0)<0))return -1;
    int parent=btf__add_struct(types.data,name,24);
    if(parent<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
       btf__add_field(types.data,"storage",overlay,64,0)<0)return -1;
    return parent;
  };
  int unionParent=overlayParent("union_native_parent",unionCallback);
  int badUnionParent=overlayParent("union_incompatible_parent",unionAlternative);
  int ambiguousUnionParent=overlayParent("union_ambiguous_parent",unionCallback,true);
  int arrayUnionParent=overlayParent("union_callback_array_parent",unionCallback,false,true);
  if(unionParent<0 || badUnionParent<0 || ambiguousUnionParent<0 || arrayUnionParent<0)return 2;
  auto *unionControl=Function::Create(FunctionType::get(builder.getVoidTy(),{add->getType(),builder.getInt64Ty()},false),
    GlobalValue::InternalLinkage,"native_union_code_store_controls",*module);
  IRBuilder<> unionBuilder(BasicBlock::Create(context,"entry",unionControl));
  auto *unionBase=unionControl->getArg(0);
  auto *unionDefinition=cast<Instruction>(unionBuilder.CreateConstGEP1_64(builder.getInt8Ty(),unionBase,-8));
  auto *unionAddress=unionBuilder.CreateConstGEP1_64(builder.getInt8Ty(),unionBase,8);
  auto *unionStore=unionBuilder.CreateStore(target,unionAddress);
  auto *unionIndex=unionControl->getArg(1);
  auto *unionDataIndex=unionBuilder.CreateAnd(unionIndex,unionBuilder.getInt64(7));
  auto *unionDataAddress=unionBuilder.CreateGEP(unionBuilder.getInt8Ty(),unionBase,unionDataIndex);
  auto *unionCodeIndex=unionBuilder.CreateMul(
    unionBuilder.CreateAnd(unionIndex,unionBuilder.getInt64(1)),unionBuilder.getInt64(8));
  auto *unionIndexedAddress=unionBuilder.CreateGEP(unionBuilder.getInt8Ty(),unionBase,unionCodeIndex);
  auto *unionIndexedStore=unionBuilder.CreateStore(unionBuilder.getInt64(0),unionIndexedAddress);
  unionBuilder.CreateRetVoid();
  recovered.objectAssumptions[unionBase]=unionData;
  recovered.sourceViews[unionBase]={{unionBase,-8,unsigned(unionParent),{unionDefinition}}};
  auto projected=recovered.addressField(unionAddress,0,unionStore);
  IndirectAnalysis unionEffects(recovered);
  if(projected!=Analysis::Field{unsigned(unionCallback),8} ||
     unionEffects.erasedCodeFields.count({unsigned(unionData),1}) ||
     unionEffects.residence(unionAddress,unionStore)!=IndirectAnalysis::Field{unsigned(unionCallback),1} ||
     !unionEffects.nonCodeSpan(unionBase,8,0,unionStore) ||
     unionEffects.nonCodeSpan(unionAddress,8,0,unionStore) ||
     unionEffects.nonCodeSpan(unionBase,16,0,unionStore)) {
    errs()<<"native union callback projection/span controls failed\n";return 1;
  }
  if(!unionEffects.nonCodeSpan(unionDataAddress,1,0,unionIndexedStore) ||
     unionEffects.nonCodeSpan(unionIndexedAddress,8,0,unionIndexedStore) ||
     unionEffects.boundedDataSpan(unionIndexedAddress,8,0,unionIndexedStore)) {
    errs()<<"bounded native union span ignored enclosing callback storage\n";return 1;
  }
  // Aggregate producers must cover the actual containing views on both
  // sides. An ordinary native child alone misses the other union callback.
  IRBuilder<> aggregateBuilder(unionControl->getEntryBlock().getTerminator());
  auto *aggregateBytes=ArrayType::get(builder.getInt8Ty(),16);
  auto *aggregateObject=new GlobalVariable(*module,aggregateBytes,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(aggregateBytes),"aggregate_callback_storage");
  recovered.sourceStorage[aggregateObject]={unsigned(unionCallback),0};
  auto *extraDestination=cast<MemTransferInst>(aggregateBuilder.CreateMemCpy(
    unionBase,Align(1),aggregateObject,Align(1),16));
  auto *extraSource=cast<MemTransferInst>(aggregateBuilder.CreateMemCpy(
    aggregateObject,Align(1),unionBase,Align(1),16));
  auto *ordinaryAggregate=cast<MemTransferInst>(aggregateBuilder.CreateMemCpy(
    aggregateObject,Align(1),aggregateObject,Align(1),16));
  auto *fullUnionClear=cast<MemSetInst>(aggregateBuilder.CreateMemSet(unionBase,builder.getInt8(0),16,Align(1)));
  auto *partialUnionClear=cast<MemSetInst>(aggregateBuilder.CreateMemSet(unionAddress,builder.getInt8(0),7,Align(1)));
  auto *nonzeroUnionClear=cast<MemSetInst>(aggregateBuilder.CreateMemSet(unionBase,builder.getInt8(1),16,Align(1)));
  auto *overrunUnionClear=cast<MemSetInst>(aggregateBuilder.CreateMemSet(unionBase,builder.getInt8(0),17,Align(1)));
  recovered.objectAssumptions[unionBase]=unionCallback;
  recovered.sourceViews[unionBase][0].record=ambiguousUnionParent;
  IndirectAnalysis aggregateEffects(recovered);
  bool destinationRefused=!aggregateEffects.transferEffects(extraDestination);
  bool sourceRefused=!aggregateEffects.transferEffects(extraSource);
  bool ordinaryCopied=aggregateEffects.transferEffects(ordinaryAggregate);
  bool zeroPublished=aggregateEffects.clearEffects(fullUnionClear);
  auto aggregateSources=aggregateEffects.fields.size();auto aggregateClears=aggregateEffects.clears.size();
  bool badClearsRefused=!aggregateEffects.clearEffects(partialUnionClear) &&
    !aggregateEffects.clearEffects(nonzeroUnionClear) && !aggregateEffects.clearEffects(overrunUnionClear) &&
    aggregateEffects.clears.size()==aggregateClears && aggregateEffects.fields.size()==aggregateSources;
  errs()<<"aggregate_callback_domains destination="<<destinationRefused<<" source="<<sourceRefused
    <<" ordinary="<<ordinaryCopied<<" zero="<<zeroPublished<<" refused_clears="<<badClearsRefused<<"\n";
  if(!destinationRefused || !sourceRefused || !ordinaryCopied || !zeroPublished || !badClearsRefused ||
     aggregateEffects.transfers.size()!=1 ||
     aggregateEffects.clears.at(fullUnionClear)!=std::set<IndirectAnalysis::Field>{
       {unsigned(unionCallback),1},{unsigned(unionAlternative),1}})return 1;
  for(auto field:aggregateEffects.clears.at(fullUnionClear)) {
    auto &effect=aggregateEffects.fields.at(field);
    if(!effect.writers.count(unionControl) || !effect.targets.empty() ||
       llvm::none_of(effect.sources,[&](auto &source) {
         return source.instruction==fullUnionClear && isa<ConstantPointerNull>(source.value);
       }))return 1;
  }
  recovered.objectAssumptions[unionBase]=unionData;
  recovered.sourceViews[unionBase][0].record=unionParent;
  // One allocation can retain both its enclosing source declaration and
  // an embedded prefix declaration. Exact native containment combines
  // those views; the complete parent still protects its union callbacks.
  recovered.objectAssumptions.erase(unionBase);
  recovered.sourceViews[unionBase].push_back({unionBase,0,unsigned(unionData),{unionDefinition}});
  if(!unionEffects.nonCodeSpan(unionBase,8,0,unionStore) ||
     !unionEffects.nonCodeSpan(unionDataAddress,1,0,unionIndexedStore) ||
     unionEffects.nonCodeSpan(unionAddress,8,0,unionStore) ||
     unionEffects.nonCodeSpan(unionIndexedAddress,8,0,unionIndexedStore) ||
     unionEffects.nonCodeSpan(unionBase,24,0,unionStore) ||
     unionEffects.nonCodeSpan(unionBase,1,-9,unionStore)) {
    errs()<<"compatible native source views lost their containing span\n";return 1;
  }
  recovered.sourceViews[unionBase].back().record=unionAlternative; // equal size, not a member of this parent
  if(unionEffects.nonCodeSpan(unionBase,8,0,unionStore) ||
     unionEffects.nonCodeSpan(unionDataAddress,1,0,unionIndexedStore))return 1;
  recovered.sourceViews[unionBase].pop_back();
  recovered.objectAssumptions[unionBase]=unionData;
  for(unsigned parent:{unsigned(badUnionParent),unsigned(ambiguousUnionParent),unsigned(arrayUnionParent)}) {
    recovered.sourceViews[unionBase][0].record=parent;
    if(recovered.addressField(unionAddress,0,unionStore)!=Analysis::Field{unsigned(unionData),8})return 1;
  }
  recovered.sourceViews[unionBase][0].record=unionParent;
  recovered.sourceViews[unionBase][0].offset=-16; // no actual embedding at this offset
  if(recovered.addressField(unionAddress,0,unionStore)!=Analysis::Field{unsigned(unionData),8})return 1;
  recovered.sourceViews[unionBase][0].offset=-8;
  recovered.sourceViews[unionBase][0].definitions={unionControl->getEntryBlock().getTerminator()};
  if(recovered.addressField(unionAddress,0,unionStore)!=Analysis::Field{unsigned(unionData),8} ||
     !unionEffects.nonCodeSpan(unionAddress,8,0,unionStore))return 1;
  recovered.sourceViews[unionBase][0].definitions={unionDefinition};
  auto *unionReturn=unionControl->getEntryBlock().getTerminator();
  unionBuilder.SetInsertPoint(unionReturn);
  auto *unionExchange=unionBuilder.CreateAtomicRMW(AtomicRMWInst::Xchg,unionAddress,target,
    MaybeAlign(8),AtomicOrdering::SequentiallyConsistent);
  auto *unionCompare=unionBuilder.CreateAtomicCmpXchg(unionAddress,
    ConstantPointerNull::get(cast<PointerType>(target->getType())),target,MaybeAlign(8),
    AtomicOrdering::SequentiallyConsistent,AtomicOrdering::SequentiallyConsistent);
  auto *unionBitUpdate=unionBuilder.CreateAtomicRMW(AtomicRMWInst::And,unionAddress,
    ConstantExpr::getPtrToInt(target,builder.getInt64Ty()),MaybeAlign(8),AtomicOrdering::SequentiallyConsistent);
  if(recovered.addressField(unionAddress,0,unionExchange)!=projected ||
     recovered.addressField(unionAddress,0,unionCompare)!=projected ||
     recovered.addressField(unionAddress,0,unionBitUpdate)!=Analysis::Field{unsigned(unionData),8})return 1;
  // Native bitfields can share one physical integer element. Their bit
  // intervals must fit it without overlapping each other or a code slot;
  // equal byte size and an unrelated pointer/byte-array layout prove nothing.
  int flagWord=btf__add_int(types.data,"native_storage_flags",4,0);
  int bitRecord=btf__add_struct(types.data,"native_bitfield_callbacks",16);
  if(flagWord<0 || bitRecord<0 ||
     btf__add_field(types.data,"low",flagWord,0,3)<0 ||
     btf__add_field(types.data,"high",flagWord,3,5)<0 ||
     btf__add_field(types.data,"rest",flagWord,8,24)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0)return 2;
  int overlapBits=btf__add_struct(types.data,"overlapping_native_bits",16);
  if(overlapBits<0 || btf__add_field(types.data,"first",flagWord,0,3)<0 ||
     btf__add_field(types.data,"second",flagWord,2,5)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0)return 2;
  int overlapCallback=btf__add_struct(types.data,"native_bits_over_code",16);
  if(overlapCallback<0 || btf__add_field(types.data,"run",code,0,0)<0 ||
     btf__add_field(types.data,"bits",flagWord,0,3)<0)return 2;
  int bitArray=btf__add_array(types.data,word,bitRecord,2);
  auto *bitLayout=StructType::get(builder.getInt32Ty(),target->getType());
  auto *shortBits=StructType::get(builder.getInt16Ty(),target->getType());
  auto *pointerBits=StructType::get(target->getType(),target->getType());
  auto *byteBits=StructType::get(ArrayType::get(builder.getInt8Ty(),4),target->getType());
  auto *bitTemplate=new GlobalVariable(*module,bitLayout,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(bitLayout),"current_cpu_bitfield_template");
  bitTemplate->setSection(".data..percpu");
  if(bitArray<0 || btf__add_var(types.data,bitTemplate->getName().str().c_str(),
       BTF_VAR_STATIC,bitRecord)<0)return 2;
  uint32_t bitRawSize=0;auto *bitRaw=btf__raw_data(types.data,&bitRawSize);if(!bitRaw)return 2;
  auto bitPath=std::string(argv[2])+".bitfield-storage.btf";
  raw_fd_ostream bitOutput(bitPath,error);if(error)return 2;
  bitOutput.write(static_cast<const char *>(bitRaw),bitRawSize);bitOutput.close();
  ImageTypes bitTypes(bitPath.c_str(),module->getDataLayout());
  if(!matchesStorage(bitTypes,bitLayout,bitRecord) ||
     !matchesStorage(bitTypes,ArrayType::get(bitLayout,2),bitArray) ||
     matchesStorage(bitTypes,shortBits,bitRecord) ||
     matchesStorage(bitTypes,pointerBits,bitRecord) ||
     matchesStorage(bitTypes,byteBits,bitRecord) ||
     matchesStorage(bitTypes,bitLayout,overlapBits) ||
     matchesStorage(bitTypes,bitLayout,overlapCallback)) {
    errs()<<"native bitfield storage controls failed\n";return 1;
  }
  auto *bitCpu=rebase(bitTemplate,currentOffset);
  auto *bitCode=machineReads.CreateConstGEP1_64(builder.getInt8Ty(),bitCpu,8);
  Analysis bitSource(*module,bitPath.c_str(),false);IndirectAnalysis bitEffects(bitSource);
  if(bitSource.objectType(bitCpu)!=unsigned(bitRecord) ||
     !bitEffects.nonCodeSpan(bitCpu,8) || bitEffects.nonCodeSpan(bitCpu,9) ||
     bitEffects.nonCodeSpan(bitCpu,17) || bitEffects.nonCodeSpan(bitCpu,1,-1) ||
     !bitEffects.residence(bitCode).first || bitEffects.nonCodeSpan(bitCode,8)) {
    errs()<<"native bitfield current CPU span controls failed\n";return 1;
  }
  auto *bitWrite=machineReads.CreateStore(builder.getInt16(0),bitCode);
  json::Object cpuCallbackWrite;
  if(!bitEffects.scopeUnknownWrite(bitCode,2,bitWrite,cpuCallbackWrite))return 1;
  auto cpuScopedCount=bitEffects.scopedWrites.size();
  // Rebasing to the per-CPU template must retain declarations of the
  // actual CPU pointer as additional storage extents.
  int shortCpuView=btf__add_struct(bitSource.btf.data,"short_cpu_write_view",8);
  if(shortCpuView<0 || btf__add_field(bitSource.btf.data,"word",word,0,0)<0)return 2;
  bitSource.effectSourceViews[bitCpu]={{bitCpu,0,unsigned(shortCpuView),{cast<Instruction>(bitCode)}}};
  json::Object cpuOverrunWrite;
  if(bitEffects.scopeUnknownWrite(bitCode,2,bitWrite,cpuOverrunWrite) ||
     bitEffects.scopedWrites.size()!=cpuScopedCount) {
    errs()<<"current CPU write dropped the original pointer's storage extent\n";return 1;
  }
  bitSource.effectSourceViews.erase(bitCpu);
  // A native parent whose first member is a record shares that member's
  // address. Index the retained source declaration, then check accesses
  // beyond the member, including the parent's callback and final boundary.
  int firstParent=btf__add_struct(types.data,"effect_first_member_parent",24);
  if(firstParent<0 || btf__add_field(types.data,"interior",interior,0,0)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0 ||
     btf__add_field(types.data,"tail",word,128,0)<0 ||
     btf__add_ptr(types.data,firstParent)<0)return 2;
  DIBuilder firstDebug(*module);
  auto *firstFile=reader->getSubprogram()->getFile();
  auto *firstWord=firstDebug.createBasicType("span_word",64,dwarf::DW_ATE_signed);
  auto *firstChild=firstDebug.createStructType(firstFile,"effect_interior",firstFile,0,64,64,
    DINode::FlagZero,nullptr,firstDebug.getOrCreateArray({firstDebug.createMemberType(
      firstFile,"value",firstFile,0,64,64,0,DINode::FlagZero,firstWord)}));
  auto *firstCode=firstDebug.createPointerType(target->getSubprogram()->getType(),64,64);
  auto *firstRecord=firstDebug.createStructType(firstFile,"effect_first_member_parent",firstFile,0,192,64,
    DINode::FlagZero,nullptr,firstDebug.getOrCreateArray({
      firstDebug.createMemberType(firstFile,"interior",firstFile,0,64,64,0,DINode::FlagZero,firstChild),
      firstDebug.createMemberType(firstFile,"run",firstFile,0,64,64,64,DINode::FlagZero,firstCode),
      firstDebug.createMemberType(firstFile,"tail",firstFile,0,64,64,128,DINode::FlagZero,firstWord)}));
  auto *firstPointer=firstDebug.createPointerType(firstRecord,64,64);
  auto *firstFunction=Function::Create(FunctionType::get(builder.getVoidTy(),{add->getType()},false),
    GlobalValue::InternalLinkage,"native_first_member_view_controls",*module);
  auto *firstScope=firstDebug.createFunction(firstFile,firstFunction->getName(),firstFunction->getName(),
    firstFile,0,firstDebug.createSubroutineType(firstDebug.getOrCreateTypeArray({nullptr,
      firstDebug.createPointerType(firstChild,64,64)})),0,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  firstScope->replaceUnit(reader->getSubprogram()->getUnit());
  firstFunction->setSubprogram(firstScope);
  IRBuilder<> firstBuilder(BasicBlock::Create(context,"entry",firstFunction));
  auto *firstRoot=firstFunction->getArg(0);
  auto *firstTail=firstBuilder.CreateConstGEP1_64(firstBuilder.getInt8Ty(),firstRoot,16);
  auto *firstMemberCallback=firstBuilder.CreateConstGEP1_64(firstBuilder.getInt8Ty(),firstRoot,8);
  auto *firstUse=firstBuilder.CreateStore(firstBuilder.getInt64(0),firstTail);
  auto *firstCallbackStore=firstBuilder.CreateStore(firstBuilder.getInt16(1),firstMemberCallback);
  auto *firstReturn=firstBuilder.CreateRetVoid();
  firstDebug.insertDbgValueIntrinsic(firstRoot,firstDebug.createAutoVariable(firstScope,"parent",firstFile,0,
    firstPointer),firstDebug.createExpression(),DILocation::get(context,0,0,firstScope),firstUse);
  firstDebug.finalize();
  uint32_t firstSize=0;auto *firstRaw=btf__raw_data(types.data,&firstSize);if(!firstRaw)return 2;
  auto firstPath=std::string(argv[2])+".first-member.btf";
  raw_fd_ostream firstOutput(firstPath,error);if(error)return 2;
  firstOutput.write(static_cast<const char *>(firstRaw),firstSize);firstOutput.close();
  Analysis firstSource(*module,firstPath.c_str(),false);
  ImageTypes firstTypes(firstPath.c_str(),module->getDataLayout());
  firstSource.objectAssumptions[firstRoot]=interior;
  firstSource.indexSourceViews(firstTypes);
  IndirectAnalysis firstEffects(firstSource);
  if(!firstEffects.nonCodeSpan(firstTail,8,0,firstUse) ||
     firstEffects.nonCodeSpan(firstTail,9,0,firstUse) ||
     firstEffects.nonCodeSpan(firstMemberCallback,1,0,firstUse) ||
     firstEffects.nonCodeSpan(firstRoot,1,-1,firstUse)) {
    errs()<<"native first-member container view lost data/code extents\n";return 1;
  }
  auto parentCallbackWrite=firstSource.site(firstCallbackStore);
  bool parentCallbackScoped=firstEffects.scopeUnknownWrite(firstMemberCallback,2,firstCallbackStore,parentCallbackWrite);
  errs()<<"native_parent_callback_scope="<<parentCallbackScoped<<"\n";
  if(!parentCallbackScoped || firstSource.objectType(firstRoot)!=unsigned(interior) ||
     !firstEffects.fields.at({unsigned(firstParent),1}).unknown.count("unresolved_field_write") ||
     !firstEffects.fields.at({unsigned(firstParent),1}).writers.count(firstFunction) ||
     firstEffects.scopedWrites.back().getAsObject()->getArray("fields")->size()!=1)return 1;
  auto savedParentViews=firstSource.sourceViews[firstRoot];
  auto parentCallbackScopes=firstEffects.scopedWrites.size();
  int shortParent=btf__add_struct(firstSource.btf.data,"short_native_callback_parent",8);
  if(shortParent<0 || btf__add_field(firstSource.btf.data,"interior",interior,0,0)<0)return 2;
  int otherParent=btf__add_struct(firstSource.btf.data,"other_native_callback_parent",24);
  if(otherParent<0 || btf__add_field(firstSource.btf.data,"interior",interior,0,0)<0 ||
     btf__add_field(firstSource.btf.data,"run",code,64,0)<0 ||
     btf__add_field(firstSource.btf.data,"tail",word,128,0)<0)return 2;
  firstSource.sourceViews[firstRoot].push_back({firstRoot,0,unsigned(shortParent),{firstUse}});
  auto shortParentWrite=firstSource.site(firstCallbackStore);
  if(firstEffects.scopeUnknownWrite(firstMemberCallback,2,firstCallbackStore,shortParentWrite) ||
     firstEffects.scopedWrites.size()!=parentCallbackScopes)return 1;
  firstSource.sourceViews[firstRoot]=savedParentViews;
  firstSource.sourceViews[firstRoot].push_back({firstRoot,0,unsigned(otherParent),{firstUse}});
  auto ambiguousParentWrite=firstSource.site(firstCallbackStore);
  if(firstEffects.scopeUnknownWrite(firstMemberCallback,2,firstCallbackStore,ambiguousParentWrite) ||
     firstEffects.scopedWrites.size()!=parentCallbackScopes)return 1;
  firstSource.sourceViews[firstRoot]=savedParentViews;
  firstSource.sourceViews[firstRoot].front().definitions={firstCallbackStore};
  auto lateParentWrite=firstSource.site(firstUse);
  if(firstEffects.scopeUnknownWrite(firstMemberCallback,2,firstUse,lateParentWrite) ||
     firstEffects.scopedWrites.size()!=parentCallbackScopes)return 1;
  firstSource.sourceViews[firstRoot]=savedParentViews;
  auto parentOverrunWrite=firstSource.site(firstCallbackStore);
  if(firstEffects.scopeUnknownWrite(firstTail,9,firstCallbackStore,parentOverrunWrite) ||
     firstEffects.scopedWrites.size()!=parentCallbackScopes)return 1;
  int prefixParent=btf__add_struct(firstSource.btf.data,"prefix_native_callback_parent",16);
  if(prefixParent<0 || btf__add_field(firstSource.btf.data,"run",code,0,0)<0 ||
     btf__add_field(firstSource.btf.data,"interior",interior,64,0)<0)return 2;
  firstSource.sourceViews[firstRoot]={{firstRoot,-8,unsigned(prefixParent),{firstUse}}};
  IRBuilder<> prefixBuilder(firstReturn);
  auto *prefixSlot=prefixBuilder.CreateConstGEP1_64(builder.getInt8Ty(),firstRoot,-8);
  auto *prefixWrite=prefixBuilder.CreateStore(builder.getInt16(1),prefixSlot);
  auto prefixCallbackWrite=firstSource.site(prefixWrite);
  if(!firstEffects.scopeUnknownWrite(prefixSlot,2,prefixWrite,prefixCallbackWrite) ||
     !firstEffects.fields.at({unsigned(prefixParent),0}).unknown.count("unresolved_field_write") ||
     firstSource.objectType(firstRoot)!=unsigned(interior))return 1;
  firstSource.sourceViews[firstRoot]=savedParentViews;
  // Same-sized source objects that are not this parent's actual member
  // cannot use its declaration to widen their field or effect domain.
  firstSource.objectAssumptions[firstRoot]=expected;
  firstSource.indexSourceViews(firstTypes);
  if(firstEffects.nonCodeSpan(firstTail,8,0,firstUse) ||
     firstEffects.nonCodeSpan(firstMemberCallback,1,0,firstReturn))return 1;
  // Duplicate native definitions cannot identify a callback field. A
  // complete stack declaration can nevertheless exclude data effects by
  // checking every matching record, including records with erased code.
  int consensusDuplicate=btf__add_struct(types.data,"effect_first_member_parent",24);
  if(consensusDuplicate<0 || btf__add_field(types.data,"interior",interior,0,0)<0 ||
     btf__add_field(types.data,"run",code,64,0)<0 ||
     btf__add_field(types.data,"tail",word,128,0)<0)return 2;
  DIBuilder consensusDebug(*module);
  auto *consensusFunction=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
    GlobalValue::InternalLinkage,"native_ambiguous_record_effect_controls",*module);
  auto *consensusScope=consensusDebug.createFunction(firstFile,consensusFunction->getName(),consensusFunction->getName(),
    firstFile,0,consensusDebug.createSubroutineType(consensusDebug.getOrCreateTypeArray({nullptr,firstWord})),
    0,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  consensusScope->replaceUnit(reader->getSubprogram()->getUnit());consensusFunction->setSubprogram(consensusScope);
  IRBuilder<> consensusBuilder(BasicBlock::Create(context,"entry",consensusFunction));
  auto *consensusLayout=StructType::get(StructType::get(builder.getInt64Ty()),target->getType(),builder.getInt64Ty());
  auto *consensusLocal=consensusBuilder.CreateAlloca(consensusLayout);
  auto *consensusMany=consensusBuilder.CreateAlloca(consensusLayout,consensusBuilder.getInt64(2));
  auto *consensusFragment=consensusBuilder.CreateAlloca(consensusLayout);
  auto *consensusDrift=consensusBuilder.CreateAlloca(StructType::get(builder.getInt64Ty(),builder.getInt64Ty(),target->getType()));
  auto *consensusTail=consensusBuilder.CreateConstGEP1_64(builder.getInt8Ty(),consensusLocal,16);
  auto *consensusCode=consensusBuilder.CreateConstGEP1_64(builder.getInt8Ty(),consensusLocal,8);
  auto *consensusIndex=consensusBuilder.CreateAnd(consensusFunction->getArg(0),consensusBuilder.getInt64(7));
  auto *consensusBounded=consensusBuilder.CreateGEP(builder.getInt8Ty(),consensusTail,consensusIndex);
  auto *consensusUnbounded=consensusBuilder.CreateGEP(builder.getInt8Ty(),consensusTail,consensusFunction->getArg(0));
  auto *consensusUse=consensusBuilder.CreateStore(consensusBuilder.getInt64(0),consensusTail);
  for(auto *allocation:{consensusLocal,consensusMany,consensusFragment,consensusDrift})
    consensusBuilder.CreateCall(observer,{allocation});
  auto *consensusReturn=consensusBuilder.CreateRetVoid();
  unsigned consensusVariable=0;
  for(auto *allocation:{consensusLocal,consensusMany,consensusFragment,consensusDrift}) {
    auto *description=consensusDebug.createAutoVariable(consensusScope,"record"+std::to_string(consensusVariable++),
      firstFile,0,firstRecord);
    auto *expression=allocation==consensusFragment ? consensusDebug.createExpression({dwarf::DW_OP_LLVM_fragment,0,64}) :
      consensusDebug.createExpression();
    consensusDebug.insertDeclare(allocation,description,expression,DILocation::get(context,0,0,consensusScope),consensusUse);
  }
  consensusDebug.finalize();
  uint32_t consensusSize=0;auto *consensusRaw=btf__raw_data(types.data,&consensusSize);if(!consensusRaw)return 2;
  auto consensusPath=std::string(argv[2])+".ambiguous-effect.btf";
  raw_fd_ostream consensusOutput(consensusPath,error);if(error)return 2;
  consensusOutput.write(static_cast<const char *>(consensusRaw),consensusSize);consensusOutput.close();
  Analysis consensusSource(*module,consensusPath.c_str(),false);IndirectAnalysis consensusEffects(consensusSource);
  if(consensusSource.objectType(consensusLocal) || consensusEffects.residence(consensusCode,consensusUse).first ||
     !consensusEffects.nonCodeSpan(consensusTail,8,0,consensusUse) ||
     !consensusEffects.nonCodeSpan(consensusBounded,1,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusTail,9,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusBounded,2,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusUnbounded,1,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusCode,1,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusLocal,1,-1,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusMany,1,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusFragment,1,0,consensusUse) ||
     consensusEffects.nonCodeSpan(consensusDrift,1,0,consensusUse)) {
    errs()<<"ambiguous native stack record data/code span controls failed\n";return 1;
  }
  consensusEffects.erasedCodeFields.insert({unsigned(consensusDuplicate),2});
  if(consensusEffects.nonCodeSpan(consensusTail,1,0,consensusUse))return 1;
  consensusEffects.erasedCodeFields.clear();
  // The same declarations also constrain an erased SSA pointer's effects.
  // Neither duplicate gets selected as a field or a source of callees.
  DIBuilder pointerConsensusDebug(*module);
  auto *pointerConsensus=Function::Create(FunctionType::get(builder.getVoidTy(),{add->getType()},false),
    GlobalValue::ExternalLinkage,"ambiguous_pointer_effect_controls",*module);
  auto *pointerScope=pointerConsensusDebug.createFunction(firstFile,pointerConsensus->getName(),
    pointerConsensus->getName(),firstFile,0,pointerConsensusDebug.createSubroutineType(
      pointerConsensusDebug.getOrCreateTypeArray({nullptr,pointerConsensusDebug.createPointerType(nullptr,64,64)})),
    0,DINode::FlagZero,DISubprogram::SPFlagDefinition);
  pointerScope->replaceUnit(reader->getSubprogram()->getUnit());pointerConsensus->setSubprogram(pointerScope);
  IRBuilder<> pointerBuilder(BasicBlock::Create(context,"entry",pointerConsensus));
  auto *pointerRoot=pointerConsensus->getArg(0);
  auto *pointerTail=pointerBuilder.CreateConstGEP1_64(builder.getInt8Ty(),pointerRoot,16);
  auto *pointerCode=pointerBuilder.CreateConstGEP1_64(builder.getInt8Ty(),pointerRoot,8);
  auto *pointerEarly=pointerBuilder.CreateStore(builder.getInt64(0),pointerTail);
  auto *pointerUse=pointerBuilder.CreateStore(builder.getInt64(0),pointerTail);
  auto *pointerCodeUse=pointerBuilder.CreateStore(builder.getInt16(0),pointerCode);
  auto *pointerReturn=pointerBuilder.CreateRetVoid();
  pointerConsensusDebug.insertDbgValueIntrinsic(pointerRoot,pointerConsensusDebug.createAutoVariable(
    pointerScope,"record",firstFile,0,firstPointer),pointerConsensusDebug.createExpression(),
    DILocation::get(context,0,0,pointerScope),pointerUse);
  pointerConsensusDebug.finalize();
  Analysis pointerSource(*module,consensusPath.c_str(),false);
  IndirectAnalysis pointerEffects(pointerSource);
  if(pointerSource.objectType(pointerRoot) || pointerSource.addressField(pointerCode,0,pointerCodeUse).first ||
     !pointerSource.sourceViews[pointerRoot].empty() ||
     !pointerEffects.nonCodeSpan(pointerTail,8,0,pointerUse) ||
     pointerEffects.nonCodeSpan(pointerTail,9,0,pointerUse) ||
     pointerEffects.nonCodeSpan(pointerCode,1,0,pointerCodeUse) ||
     pointerEffects.nonCodeSpan(pointerTail,1,0,pointerEarly) ||
     pointerEffects.nonCodeSpan(pointerRoot,1,-1,pointerUse)) {
    errs()<<"ambiguous SSA storage views selected a call field or lost effects/bounds/dominance\n";return 1;
  }
  pointerEffects.erasedCodeFields.insert({unsigned(consensusDuplicate),2});
  if(pointerEffects.nonCodeSpan(pointerTail,1,0,pointerUse)) {
    errs()<<"ambiguous SSA effect ignored an erased native alternative\n";return 1;
  }
  pointerEffects.erasedCodeFields.clear();
  // Duplicate nominal graphs remain separate read/producer domains. A
  // retained declaration supplies every alternative, never an object type
  // or permission to choose a single callback implementation.
  std::set<IndirectAnalysis::Field> duplicateReads{
    {unsigned(firstParent),1},{unsigned(consensusDuplicate),1}};
  if(pointerEffects.readResidences(pointerCode,pointerCodeUse)!=duplicateReads ||
     !pointerEffects.readResidences(pointerCode,pointerEarly).empty() ||
     !pointerEffects.readResidences(pointerTail,pointerUse).empty() ||
     pointerSource.objectType(pointerRoot) ||
     pointerSource.addressField(pointerCode,0,pointerCodeUse).first)return 1;
  auto savedReadViews=pointerSource.effectSourceViews[pointerRoot];
  pointerSource.effectSourceViews[pointerRoot].back().offset=-8;
  if(!pointerEffects.readResidences(pointerCode,pointerCodeUse).empty())return 1;
  pointerSource.effectSourceViews[pointerRoot]=savedReadViews;
  for(auto &view:pointerSource.effectSourceViews[pointerRoot])view.definitions={pointerReturn};
  if(!pointerEffects.readResidences(pointerCode,pointerCodeUse).empty())return 1;
  pointerSource.effectSourceViews[pointerRoot]=savedReadViews;
  std::set<IndirectAnalysis::Field> pointerWritten;
  if(!pointerEffects.writeSpanFields(pointerCode,2,0,pointerCodeUse,pointerWritten) ||
     pointerWritten!=std::set<IndirectAnalysis::Field>{{unsigned(firstParent),1},{unsigned(consensusDuplicate),1}}) {
    errs()<<"ambiguous SSA write did not retain every native callback field\n";return 1;
  }
  json::Object pointerWriteRow;
  if(!pointerEffects.scopeUnknownWrite(pointerCode,2,pointerCodeUse,pointerWriteRow) ||
     !pointerEffects.info({unsigned(firstParent),1}).unknown.count("unresolved_field_write") ||
     !pointerEffects.info({unsigned(consensusDuplicate),1}).unknown.count("unresolved_field_write") ||
     pointerSource.objectType(pointerRoot) || pointerSource.addressField(pointerCode,0,pointerCodeUse).first) {
    errs()<<"ambiguous SSA write selected a call field or lost an unknown value\n";return 1;
  }
  auto scopedPointerWrites=pointerEffects.scopedWrites.size();
  json::Object earlyWrite,oversizedWrite;
  if(pointerEffects.scopeUnknownWrite(pointerCode,2,pointerEarly,earlyWrite) ||
     pointerEffects.scopeUnknownWrite(pointerCode,17,pointerCodeUse,oversizedWrite) ||
     pointerEffects.scopedWrites.size()!=scopedPointerWrites) {
    errs()<<"ambiguous SSA write ignored dominance/overrun or published a failed proof\n";return 1;
  }
  int pointerShort=btf__add_struct(pointerSource.btf.data,"short_ambiguous_pointer_view",16);
  if(pointerShort<0 || btf__add_field(pointerSource.btf.data,"first",word,0,0)<0 ||
     btf__add_field(pointerSource.btf.data,"second",word,64,0)<0)return 2;
  pointerSource.sourceViews[pointerRoot]={{pointerRoot,0,unsigned(pointerShort),{pointerEarly}}};
  if(!pointerEffects.readResidences(pointerCode,pointerCodeUse).empty())return 1;
  json::Object additionalViewWrite;
  if(pointerEffects.nonCodeSpan(pointerTail,1,0,pointerUse) ||
     pointerEffects.scopeUnknownWrite(pointerCode,9,pointerCodeUse,additionalViewWrite) ||
     pointerEffects.scopedWrites.size()!=scopedPointerWrites) {
    errs()<<"ambiguous SSA effect ignored an additional ordinary view\n";return 1;
  }
  pointerSource.sourceViews.erase(pointerRoot);
  pointerSource.effectSourceViews[pointerRoot].back().record=pointerShort;
  if(!pointerEffects.readResidences(pointerCode,pointerCodeUse).empty())return 1;
  pointerSource.effectSourceViews[pointerRoot]=savedReadViews;
  if(pointerEffects.readResidences(pointerCode,pointerCodeUse)!=duplicateReads)return 1;
  auto *unknownReadFreeze=new FreezeInst(UndefValue::get(pointerRoot->getType()),
    "unknown_read_freeze",pointerUse);
  pointerSource.effectSourceViews[unknownReadFreeze]=savedReadViews;
  for(auto &view:pointerSource.effectSourceViews[unknownReadFreeze])view.root=unknownReadFreeze;
  std::set<unsigned> frozenRecords;std::set<Value *> frozenActive;
  if(pointerEffects.readObjectTypes(unknownReadFreeze,frozenRecords,frozenActive,0,pointerUse) ||
     !frozenRecords.empty())return 1;
  outs()<<"Exact duplicate BTF read domains keep all fields; dominance, graph drift, shifted views, unknown freeze and additional declarations refuse; nominal/write facts unchanged: 11 controls pass\n";
  {
    auto *pointer=PointerType::getUnqual(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getInt1Ty(),pointer,pointer},false),GlobalValue::InternalLinkage,
      "incoming_callback_read_controls",*module);
    auto *entry=BasicBlock::Create(context,"entry",owner);
    auto *left=BasicBlock::Create(context,"left",owner);
    auto *right=BasicBlock::Create(context,"right",owner);
    auto *join=BasicBlock::Create(context,"join",owner);
    IRBuilder<> readBuilder(entry);readBuilder.CreateCondBr(owner->getArg(0),left,right);
    readBuilder.SetInsertPoint(left);
    auto *leftDescription=cast<Instruction>(readBuilder.CreateIsNotNull(owner->getArg(1)));
    auto *leftSlot=readBuilder.CreateConstGEP1_64(builder.getInt8Ty(),owner->getArg(1),8);
    auto *leftRead=readBuilder.CreateLoad(pointer,leftSlot);readBuilder.CreateBr(join);
    readBuilder.SetInsertPoint(right);
    auto *rightDescription=cast<Instruction>(readBuilder.CreateIsNotNull(owner->getArg(2)));
    readBuilder.CreateBr(join);readBuilder.SetInsertPoint(join);
    auto *selected=readBuilder.CreatePHI(pointer,2);
    selected->addIncoming(owner->getArg(1),left);selected->addIncoming(owner->getArg(2),right);
    auto *slot=readBuilder.CreateConstGEP1_64(builder.getInt8Ty(),selected,8);
    auto *read=readBuilder.CreateLoad(pointer,slot);
    auto *unselectedSlot=readBuilder.CreateConstGEP1_64(builder.getInt8Ty(),owner->getArg(1),8);
    auto *unselectedRead=readBuilder.CreateLoad(pointer,unselectedSlot);
    auto *finish=readBuilder.CreateRetVoid();
    pointerSource.sourceViews[owner->getArg(1)]={{owner->getArg(1),0,unsigned(firstParent),{leftDescription}}};
    pointerSource.sourceViews[owner->getArg(2)]={{owner->getArg(2),0,unsigned(consensusDuplicate),{rightDescription}}};
    unsigned checks=0;
    auto require=[&](bool condition,StringRef label) {
      ++checks;if(!condition)report_fatal_error(Twine("incoming callback read: ")+label);
    };
    require(pointerEffects.readResidences(leftSlot,leftRead)==
      std::set<IndirectAnalysis::Field>{{unsigned(firstParent),1}},"ordinary branch read");
    require(pointerEffects.readResidences(slot,read)==duplicateReads,"all actual incoming domains");
    require(pointerEffects.readResidences(unselectedSlot,unselectedRead).empty(),"unrelated use after join");
    require(!pointerSource.objectType(selected) && !pointerSource.addressField(slot,0,read).first,
      "no nominal or write identity from a read schema");
    auto saved=pointerSource.sourceViews[owner->getArg(2)];
    pointerSource.sourceViews.erase(owner->getArg(2));
    require(pointerEffects.readResidences(slot,read).empty(),"unknown incoming source");
    pointerSource.sourceViews[owner->getArg(2)]=saved;
    pointerSource.sourceViews[owner->getArg(2)].front().definitions={finish};
    require(pointerEffects.readResidences(slot,read).empty(),"late source declaration");
    pointerSource.sourceViews[owner->getArg(2)]=saved;
    pointerSource.sourceViews[owner->getArg(2)].front().offset=-8;
    require(pointerEffects.readResidences(slot,read).empty(),"shifted source declaration");
    pointerSource.sourceViews[owner->getArg(2)]=saved;
    pointerSource.sourceViews[owner->getArg(2)].push_back(
      {owner->getArg(2),0,unsigned(pointerShort),{rightDescription}});
    require(pointerEffects.readResidences(slot,read).empty(),"disagreeing declaration");
    pointerSource.sourceViews[owner->getArg(2)]=saved;
    auto *unknown=new FreezeInst(UndefValue::get(pointer),"unknown_incoming",right->getTerminator());
    pointerSource.sourceViews[unknown]={{unknown,0,unsigned(consensusDuplicate),{rightDescription}}};
    selected->setIncomingValue(1,unknown);
    require(pointerEffects.readResidences(slot,read).empty(),"unknown frozen input");
    selected->setIncomingValue(1,owner->getArg(2));
    pointerSource.sourceViews[owner->getArg(1)].push_back(
      {owner->getArg(1),0,unsigned(consensusDuplicate),{leftDescription}});
    require(pointerEffects.readResidences(slot,read)==duplicateReads,"repeated complete graph domains");
    if(verifyFunction(*owner,&errs()))return 1;
    outs()<<"Incoming source declarations retain every callback read domain on its PHI edge; late/shifted/conflicting/unknown/frozen inputs refuse; pointer/write facts unchanged: "
          <<checks<<" controls pass\n";
  }
  pointerBuilder.SetInsertPoint(pointerReturn);
  auto *pointerTransportBits=pointerBuilder.CreateLoad(builder.getInt64Ty(),pointerTail);
  pointerBuilder.CreateCall(target->getFunctionType(),pointerBuilder.CreateIntToPtr(pointerTransportBits,target->getType()),
    {builder.getInt64(0)});
  Analysis erasedPointerSource(*module,consensusPath.c_str(),false);
  IndirectAnalysis erasedPointerEffects(erasedPointerSource);
  json::Object erasedPointerWrite;
  if(erasedPointerEffects.erasedCodeObjects.count(pointerRoot) ||
     !erasedPointerEffects.erasedCodeFields.count({unsigned(firstParent),2}) ||
     !erasedPointerEffects.erasedCodeFields.count({unsigned(consensusDuplicate),2}) ||
     erasedPointerEffects.nonCodeSpan(pointerTail,8,0,pointerUse) ||
     !erasedPointerEffects.nonCodeSpan(pointerRoot,8,0,pointerUse) ||
     !erasedPointerEffects.scopeUnknownWrite(pointerCode,2,pointerCodeUse,erasedPointerWrite) ||
     erasedPointerSource.objectType(pointerRoot) || erasedPointerSource.addressField(pointerTail,0,pointerUse).first) {
    errs()<<"ambiguous SSA transport lost code fields or selected a call type\n";return 1;
  }
  // A crossing transport or any incomplete alternative still protects the
  // whole address; neither publishes a subset of the candidate fields.
  erasedPointerEffects.erasedCodeFields.clear();
  auto *pointerCross=pointerBuilder.CreateConstGEP1_64(builder.getInt8Ty(),pointerRoot,12);
  erasedPointerEffects.markErasedCode(pointerCross,pointerTransportBits);
  if(!erasedPointerEffects.erasedCodeObjects.count(pointerRoot) ||
     !erasedPointerEffects.erasedCodeFields.empty())return 1;
  erasedPointerEffects.erasedCodeObjects.clear();
  erasedPointerEffects.markErasedCode(pointerTail,pointerEarly);
  if(!erasedPointerEffects.erasedCodeObjects.count(pointerRoot) ||
     !erasedPointerEffects.erasedCodeFields.empty())return 1;
  erasedPointerEffects.erasedCodeObjects.clear();
  int erasedShortView=btf__add_struct(erasedPointerSource.btf.data,"short_transport_view",16);
  if(erasedShortView<0 || btf__add_field(erasedPointerSource.btf.data,"first",word,0,0)<0 ||
     btf__add_field(erasedPointerSource.btf.data,"second",word,64,0)<0)return 2;
  erasedPointerSource.sourceViews[pointerRoot]={{pointerRoot,0,unsigned(erasedShortView),{pointerEarly}}};
  erasedPointerEffects.markErasedCode(pointerTail,pointerTransportBits);
  if(!erasedPointerEffects.erasedCodeObjects.count(pointerRoot) ||
     !erasedPointerEffects.erasedCodeFields.empty())return 1;
  erasedPointerEffects.erasedCodeObjects.clear();
  erasedPointerSource.sourceViews.erase(pointerRoot);
  erasedPointerEffects.markErasedCode(pointerTail,pointerTransportBits);
  if(!erasedPointerEffects.erasedCodeFields.count({unsigned(firstParent),2}) ||
     !erasedPointerEffects.erasedCodeFields.count({unsigned(consensusDuplicate),2}))return 1;
  erasedPointerEffects.markErasedCode(pointerCross,pointerTransportBits);
  if(!erasedPointerEffects.erasedCodeObjects.count(pointerRoot))return 1;
  outs()<<"Ambiguous native SSA declarations constrain all memory views without selecting callees; code uses, overlays, overruns and dominance retained: pass\n";
  outs()<<"Ambiguous native SSA writes retain unknown values on every callback field without selecting callees: pass\n";
  outs()<<"Exact code transport retains all native field alternatives; crossing, undominated and incomplete views keep whole storage open: pass\n";
  consensusBuilder.SetInsertPoint(consensusReturn);
  auto *consensusBits=consensusBuilder.CreateLoad(builder.getInt64Ty(),consensusTail);
  auto *consensusCallee=consensusBuilder.CreateIntToPtr(consensusBits,target->getType());
  consensusBuilder.CreateCall(target->getFunctionType(),consensusCallee,{builder.getInt64(0)});
  Analysis erasedConsensus(*module,consensusPath.c_str(),false);IndirectAnalysis erasedConsensusEffects(erasedConsensus);
  if(erasedConsensusEffects.nonCodeSpan(consensusTail,8,0,consensusReturn))return 1;
  // Identical embedded record types can live in different native parents.
  // A merge must preserve each parent's extent and callback overlay even
  // when objectType has a common nominal child for all incoming pointers.
  int mergeChild=btf__add_struct(types.data,"merge_native_child",16);
  if(mergeChild<0 || btf__add_field(types.data,"first",word,0,0)<0 ||
     btf__add_field(types.data,"second",word,64,0)<0)return 2;
  int mergeUnion=btf__add_union(types.data,"merge_native_overlay",16);
  if(mergeUnion<0 || btf__add_field(types.data,"data",mergeChild,0,0)<0 ||
     btf__add_field(types.data,"callback",unionCallback,0,0)<0)return 2;
  int mergeParent=btf__add_struct(types.data,"merge_native_parent",24);
  if(mergeParent<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
     btf__add_field(types.data,"storage",mergeUnion,64,0)<0)return 2;
  int ordinaryParent=btf__add_struct(types.data,"ordinary_merge_parent",24);
  if(ordinaryParent<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
     btf__add_field(types.data,"storage",mergeChild,64,0)<0)return 2;
  auto *mergeFunction=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),add->getType(),add->getType(),builder.getInt1Ty(),builder.getInt64Ty()},false),
    GlobalValue::InternalLinkage,"native_equal_child_merge_controls",*module);
  IRBuilder<> mergeBuilder(BasicBlock::Create(context,"entry",mergeFunction));
  for(unsigned index=0;index<3;++index) {
    auto *root=mergeFunction->getArg(index);
    auto *definition=cast<Instruction>(mergeBuilder.CreateConstGEP1_64(mergeBuilder.getInt8Ty(),root,-8));
    recovered.objectAssumptions[root]=mergeChild;
    recovered.sourceViews[root].push_back({root,-8,unsigned(index==2 ? mergeParent : ordinaryParent),{definition}});
  }
  auto *equalData=mergeBuilder.CreateSelect(mergeFunction->getArg(3),mergeFunction->getArg(0),mergeFunction->getArg(1));
  auto *equalOverlay=mergeBuilder.CreateSelect(mergeFunction->getArg(3),mergeFunction->getArg(0),mergeFunction->getArg(2));
  auto *nestedMerge=mergeBuilder.CreateSelect(mergeFunction->getArg(3),equalData,mergeFunction->getArg(0));
  auto *nestedSlot=mergeBuilder.CreateConstGEP1_64(mergeBuilder.getInt8Ty(),nestedMerge,8);
  auto *equalSlot=mergeBuilder.CreateConstGEP1_64(mergeBuilder.getInt8Ty(),equalOverlay,8);
  auto *equalDataSlot=mergeBuilder.CreateConstGEP1_64(mergeBuilder.getInt8Ty(),equalData,8);
  auto *equalIndex=mergeBuilder.CreateAnd(mergeFunction->getArg(4),mergeBuilder.getInt64(7));
  auto *equalBoundedData=mergeBuilder.CreateGEP(mergeBuilder.getInt8Ty(),equalDataSlot,equalIndex);
  auto *equalBoundedOverlay=mergeBuilder.CreateGEP(mergeBuilder.getInt8Ty(),equalSlot,equalIndex);
  auto *equalUse=mergeBuilder.CreateStore(mergeBuilder.getInt8(1),equalSlot);
  mergeBuilder.CreateRetVoid();IndirectAnalysis mergeEffects(recovered);
  errs()<<"equal_child_spans types="<<recovered.objectType(equalData)<<","<<recovered.objectType(equalOverlay)
    <<" prefix="<<mergeEffects.nonCodeSpan(equalData,8,-8,equalUse)
    <<" data="<<mergeEffects.nonCodeSpan(equalDataSlot,8,0,equalUse)
    <<" bounded="<<mergeEffects.nonCodeSpan(equalBoundedData,1,0,equalUse)
    <<" overlay_prefix="<<mergeEffects.nonCodeSpan(equalOverlay,8,0,equalUse)
    <<" code="<<mergeEffects.nonCodeSpan(equalSlot,1,0,equalUse)
    <<" bounded_code="<<mergeEffects.nonCodeSpan(equalBoundedOverlay,1,0,equalUse)
    <<" negative="<<mergeEffects.nonCodeSpan(equalData,1,-9,equalUse)
    <<" overrun="<<mergeEffects.nonCodeSpan(equalDataSlot,9,0,equalUse)<<"\n";
  if(recovered.objectType(equalData)!=unsigned(mergeChild) || recovered.objectType(equalOverlay)!=unsigned(mergeChild) ||
     !mergeEffects.nonCodeSpan(equalData,8,-8,equalUse) ||
     !mergeEffects.nonCodeSpan(equalDataSlot,8,0,equalUse) ||
     !mergeEffects.nonCodeSpan(equalBoundedData,1,0,equalUse) ||
     !mergeEffects.nonCodeSpan(equalOverlay,8,0,equalUse) ||
     mergeEffects.nonCodeSpan(equalSlot,1,0,equalUse) ||
     mergeEffects.nonCodeSpan(equalBoundedOverlay,1,0,equalUse) ||
     mergeEffects.nonCodeSpan(equalData,1,-9,equalUse) ||
     mergeEffects.nonCodeSpan(equalDataSlot,9,0,equalUse)) {
    errs()<<"common nominal child lost an incoming native parent's data/code extent\n";return 1;
  }
  // A container declaration on the selected pointer describes this write,
  // without becoming a fact about unrelated uses of either incoming value.
  auto selectedRecord=[&](const char *name,unsigned tail) {
    int parent=btf__add_struct(types.data,name,32);
    if(parent<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
       btf__add_field(types.data,"child",mergeChild,64,0)<0 ||
       btf__add_field(types.data,"tail",tail,192,0)<0)return -1;
    return parent;
  };
  int selectedParent=selectedRecord("selected_span_parent",word);
  int selectedCodeParent=selectedRecord("selected_span_code_parent",btf_members(types.type(unionCallback))[1].type);
  if(selectedParent<0 || selectedCodeParent<0)return 2;
  auto *selectedFunction=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),add->getType(),builder.getInt1Ty()},false),
    GlobalValue::ExternalLinkage,"selected_native_span_controls",*module);
  IRBuilder<> selectedBuilder(BasicBlock::Create(context,"entry",selectedFunction));
  auto *selectedPointer=selectedBuilder.CreateSelect(selectedFunction->getArg(2),
    selectedFunction->getArg(0),selectedFunction->getArg(1));
  auto *selectedDeclaration=cast<Instruction>(selectedBuilder.CreateConstGEP1_64(
    builder.getInt8Ty(),selectedPointer,-8));
  auto *selectedTail=selectedBuilder.CreateConstGEP1_64(builder.getInt8Ty(),selectedPointer,16);
  auto *selectedWrite=selectedBuilder.CreateStore(builder.getInt64(1),selectedTail);
  auto *selectedReturn=selectedBuilder.CreateRetVoid();
  for(unsigned index=0;index<2;++index)
    recovered.objectAssumptions[selectedFunction->getArg(index)]=mergeChild;
  recovered.sourceViews[selectedPointer]={{selectedPointer,0,unsigned(mergeChild),{selectedDeclaration}},
    {selectedPointer,-8,unsigned(selectedParent),{selectedDeclaration}}};
  IndirectAnalysis selectedEffects(recovered);
  errs()<<"selected native span positive="<<selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)
    <<" overrun="<<selectedEffects.nonCodeSpan(selectedTail,9,0,selectedWrite)
    <<" unrelated="<<selectedEffects.nonCodeSpan(selectedFunction->getArg(0),8,16,selectedWrite)
    <<" field="<<recovered.addressField(selectedTail,0,selectedWrite).first
    <<" child="<<recovered.objectType(selectedPointer)<<" parent="<<selectedParent<<"\n";
  if(!selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite) ||
     selectedEffects.nonCodeSpan(selectedTail,9,0,selectedWrite) ||
     selectedEffects.nonCodeSpan(selectedFunction->getArg(0),8,16,selectedWrite) ||
     recovered.objectType(selectedPointer)!=unsigned(mergeChild))return 1;
  auto *selectedRight=selectedFunction->getArg(1);
  recovered.sourceViews[selectedRight]={{selectedRight,-8,unsigned(selectedCodeParent),{selectedDeclaration}}};
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 1 failed\n";return 1;}
  recovered.sourceViews[selectedRight][0].record=ordinaryParent;
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 2 failed\n";return 1;}
  recovered.sourceViews.erase(selectedRight);
  recovered.sourceViews[selectedPointer][1].record=selectedCodeParent;
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 3 failed\n";return 1;}
  recovered.sourceViews[selectedPointer][1].record=selectedParent;
  recovered.sourceViews[selectedPointer][1].definitions={selectedReturn};
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 4 failed\n";return 1;}
  recovered.sourceViews[selectedPointer][1].definitions={selectedDeclaration};
  auto *selectedInst=cast<SelectInst>(selectedPointer);
  selectedInst->setFalseValue(ConstantPointerNull::get(cast<PointerType>(add->getType())));
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 5 failed\n";return 1;}
  selectedInst->setFalseValue(selectedRight);
  recovered.objectAssumptions.erase(selectedRight);
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 6 failed\n";return 1;}
  recovered.objectAssumptions[selectedRight]=mergeChild;
  selectedEffects.erasedCodeObjects.insert(selectedRight);
  if(selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite)){errs()<<"selected refusal 7 failed\n";return 1;}
  selectedEffects.erasedCodeObjects.erase(selectedRight);
  if(!selectedEffects.nonCodeSpan(selectedTail,8,0,selectedWrite) ||
     verifyFunction(*selectedFunction,&errs()))return 1;
  outs()<<"Selected source containers cover only the selected span; incoming overlays, smaller parents, NULL/unknown, erased code, extent and dominance refusals retained: pass\n";
  // Integer reconstruction supplies no nominal pointer type. Independent
  // native child declarations at the actual PHI edges can still constrain
  // the selected write, including every enclosing callback/extent view.
  {
    if(btf__add_ptr(types.data,mergeChild)<0 || btf__add_ptr(types.data,selectedParent)<0)return 2;
    DIBuilder debug(*module);auto *file=reader->getSubprogram()->getFile();
    auto *scalar=debug.createBasicType("span_word",64,dwarf::DW_ATE_signed);
    auto *child=debug.createStructType(file,"merge_native_child",file,0,128,64,
      DINode::FlagZero,nullptr,debug.getOrCreateArray({
        debug.createMemberType(file,"first",file,0,64,64,0,DINode::FlagZero,scalar),
        debug.createMemberType(file,"second",file,0,64,64,64,DINode::FlagZero,scalar)}));
    auto *parent=debug.createStructType(file,"selected_span_parent",file,0,256,64,
      DINode::FlagZero,nullptr,debug.getOrCreateArray({
        debug.createMemberType(file,"prefix",file,0,64,64,0,DINode::FlagZero,scalar),
        debug.createMemberType(file,"child",file,0,128,64,64,DINode::FlagZero,child),
        debug.createMemberType(file,"tail",file,0,64,64,192,DINode::FlagZero,scalar)}));
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getInt64Ty(),builder.getInt1Ty()},false),GlobalValue::InternalLinkage,
      "erased_selected_span_controls",*module);
    auto *scope=debug.createFunction(file,owner->getName(),owner->getName(),file,0,
      debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr,scalar,
        debug.createBasicType("bool",1,dwarf::DW_ATE_boolean)})),0,
      DINode::FlagZero,DISubprogram::SPFlagDefinition);
    scope->replaceUnit(reader->getSubprogram()->getUnit());owner->setSubprogram(scope);
    auto location=DILocation::get(context,0,0,scope);
    auto *entry=BasicBlock::Create(context,"entry",owner);
    auto *loop=BasicBlock::Create(context,"loop",owner);
    auto *exit=BasicBlock::Create(context,"exit",owner);
    IRBuilder<> ir(entry);auto *initial=ir.CreateIntToPtr(owner->getArg(0),builder.getPtrTy());
    auto *entryEdge=ir.CreateBr(loop);
    ir.SetInsertPoint(loop);auto *selection=ir.CreatePHI(builder.getPtrTy(),2);
    auto *tail=ir.CreateConstGEP1_64(builder.getInt8Ty(),selection,16);
    auto *write=ir.CreateStore(builder.getInt64(1),tail);
    auto *bits=ir.CreateLoad(builder.getInt64Ty(),selection);
    auto *next=ir.CreateIntToPtr(ir.CreateAnd(bits,ir.getInt64(-4)),builder.getPtrTy());
    auto *backedge=ir.CreateCondBr(owner->getArg(1),loop,exit);
    selection->addIncoming(initial,entry);selection->addIncoming(next,loop);
    ir.SetInsertPoint(exit);ir.CreateRetVoid();
    auto declare=[&](Value *value,DIType *record,DIExpression *expression,Instruction *before) {
      return debug.insertDbgValueIntrinsic(value,debug.createAutoVariable(scope,"view",file,0,
        debug.createPointerType(record,64,64)),expression,location,before);
    };
    auto *initialChild=declare(initial,child,debug.createExpression(),entryEdge);
    auto *mergeChildDeclaration=declare(selection,child,debug.createExpression(),write);
    auto *mergeParentDeclaration=declare(selection,parent,debug.createExpression({
      dwarf::DW_OP_constu,8,dwarf::DW_OP_minus,dwarf::DW_OP_stack_value}),write);
    auto *nextChild=declare(next,child,debug.createExpression(),backedge);
    debug.finalize();
    uint32_t size=0;auto *raw=btf__raw_data(types.data,&size);if(!raw)return 2;
    auto path=std::string(argv[2])+".erased-selected.btf";
    raw_fd_ostream output(path,error);if(error)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    Analysis native(*module,path.c_str(),false);IndirectAnalysis effects(native);
    auto positive=[&] {
      return effects.nonCodeSpan(tail,8,0,write) && !effects.nonCodeSpan(tail,9,0,write) &&
        !native.objectType(selection) && !native.objectType(next) &&
        !native.addressField(tail,0,write).first &&
        llvm::none_of(native.sourceViews[selection],[&](auto &v){return v.offset<0;}) &&
        llvm::any_of(native.effectSourceViews[selection],[&](auto &v) {
          return v.offset==-8 && v.record==unsigned(selectedParent);
        });
    };
    errs()<<"erased selected positive="<<positive()<<" data="<<effects.nonCodeSpan(tail,8,0,write)
      <<" over="<<effects.nonCodeSpan(tail,9,0,write)<<" object="<<native.objectType(selection)
      <<" next="<<native.objectType(next)<<" field="<<native.addressField(tail,0,write).first
      <<" source="<<native.sourceViews[selection].size()<<" effects="<<native.effectSourceViews[selection].size()
      <<" initial="<<native.sourceViews[initial].size()<<" nextViews="<<native.sourceViews[next].size()<<"\n";
    for(auto &view:native.sourceViews[selection])errs()<<" ordinary "<<view.record<<" at "<<view.offset<<"\n";
    for(auto &view:native.effectSourceViews[selection])errs()<<" effect "<<view.record<<" at "<<view.offset<<"\n";
    if(!positive() || verifyFunction(*owner,&errs())) {
      errs()<<"erased selected source span failed positive/index/identity control\n";return 1;
    }
    native.sourceViews[next].clear();
    if(effects.nonCodeSpan(tail,8,0,write))return 1;
    native.sourceViews[next]={{next,0,unsigned(mergeChild),{nextChild}}};
    native.effectSourceViews[next]={{next,-8,unsigned(selectedCodeParent),{nextChild}}};
    if(effects.nonCodeSpan(tail,8,0,write))return 1;
    native.effectSourceViews.erase(next);
    native.sourceViews[next].push_back({next,0,unsigned(interior),{nextChild}});
    if(effects.nonCodeSpan(tail,8,0,write))return 1;
    native.sourceViews[next].pop_back();
    effects.erasedCodeObjects.insert(next);
    if(effects.nonCodeSpan(tail,8,0,write))return 1;
    effects.erasedCodeObjects.erase(next);
    native.effectSourceViews[selection][0].record=selectedCodeParent;
    if(effects.nonCodeSpan(tail,8,0,write))return 1;
    native.effectSourceViews[selection][0].record=selectedParent;
    if(!positive())return 1;
    // Without the preceding independently validated child description, a
    // negative source conversion cannot create its own anchor.
    mergeChildDeclaration->removeFromParent();
    Analysis unanchored(*module,path.c_str(),false);IndirectAnalysis unknown(unanchored);
    if(!unanchored.effectSourceViews[selection].empty() || unknown.nonCodeSpan(tail,8,0,write))return 1;
    mergeChildDeclaration->insertBefore(write);
    Analysis late(*module,path.c_str(),false);IndirectAnalysis undominated(late);
    if(!late.effectSourceViews[selection].empty() || undominated.nonCodeSpan(tail,8,0,write))return 1;
    mergeChildDeclaration->moveBefore(mergeParentDeclaration);
    Analysis restored(*module,path.c_str(),false);IndirectAnalysis checked(restored);
    if(!checked.nonCodeSpan(tail,8,0,write) || verifyFunction(*owner,&errs()))return 1;
    (void)initialChild;
    outs()<<"Erased PHI source containers constrain only effects; missing/late anchors, overlays, overruns, unknown inputs and erased code refuse: pass\n";
  }
  json::Object mergedWrite=recovered.site(equalUse);
  bool mergedScoped=mergeEffects.scopeUnknownWrite(equalSlot,1,equalUse,mergedWrite);
  errs()<<"equal_child_write_scope="<<mergedScoped<<"\n";
  if(!mergedScoped ||
     !mergeEffects.fields.at({unsigned(unionCallback),1}).unknown.count("unresolved_field_write"))return 1;
  recovered.sourceViews[equalData].push_back({equalData,-8,unsigned(mergeParent),{cast<Instruction>(equalData)}});
  bool mergedDeclaredCode=mergeEffects.nonCodeSpan(equalDataSlot,1,0,equalUse);
  errs()<<"equal_child_merged_view_data="<<mergedDeclaredCode<<"\n";
  json::Object nestedWrite=recovered.site(equalUse);
  bool nestedScoped=mergeEffects.scopeUnknownWrite(nestedSlot,1,equalUse,nestedWrite);
  bool nestedData=mergeEffects.nonCodeSpan(nestedSlot,1,0,equalUse);
  errs()<<"equal_child_nested_view_data="<<nestedData<<" scoped="<<nestedScoped<<"\n";
  if(mergedDeclaredCode || nestedData || !nestedScoped)return 1;
  recovered.sourceViews.erase(equalData);
  recovered.effectSourceViews[equalData]={{equalData,-8,unsigned(mergeParent),{cast<Instruction>(equalData)}}};
  json::Object alternativeMergeWrite;
  if(mergeEffects.nonCodeSpan(nestedSlot,1,0,equalUse) ||
     !mergeEffects.scopeUnknownWrite(nestedSlot,1,equalUse,alternativeMergeWrite)) {
    errs()<<"nested SSA write dropped an alternative native effect domain\n";return 1;
  }
  recovered.effectSourceViews.erase(equalData);
  // LCSSA can move a container declaration onto an identity PHI. Carry its
  // effects to the actual child without choosing a nominal parent for calls.
  auto *identityFunction=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),add->getType(),builder.getInt1Ty(),builder.getInt64Ty()},false),GlobalValue::InternalLinkage,
    "native_identity_phi_span_controls",*module);
  auto *identityEntry=BasicBlock::Create(context,"entry",identityFunction);
  auto *identityAlias=BasicBlock::Create(context,"alias",identityFunction);
  auto *identityExit=BasicBlock::Create(context,"exit",identityFunction);
  IRBuilder<> identityBuilder(identityEntry);
  auto *identityChild=identityFunction->getArg(0);
  identityBuilder.CreateCondBr(identityFunction->getArg(2),identityAlias,identityAlias);
  identityBuilder.SetInsertPoint(identityAlias);
  auto *identityChildPhi=identityBuilder.CreatePHI(add->getType(),2);
  identityChildPhi->addIncoming(identityChild,identityEntry);
  identityChildPhi->addIncoming(identityChild,identityEntry);
  auto *identityParent=identityBuilder.CreateConstGEP1_64(builder.getInt8Ty(),identityChildPhi,-8);
  identityBuilder.CreateBr(identityExit);identityBuilder.SetInsertPoint(identityExit);
  auto *identityPhi=identityBuilder.CreatePHI(add->getType(),1);
  identityPhi->addIncoming(identityParent,identityAlias);
  auto *identityPrefix=identityBuilder.CreateConstGEP1_64(builder.getInt8Ty(),identityPhi,0);
  auto *identityCode=identityBuilder.CreateConstGEP1_64(builder.getInt8Ty(),identityPhi,16);
  auto *identityWrite=identityBuilder.CreateStore(builder.getInt8(1),identityCode);
  identityBuilder.CreateRetVoid();
  recovered.objectAssumptions[identityChild]=mergeChild;
  recovered.sourceViews[identityChild]={{identityChild,0,unsigned(mergeChild),{identityEntry->getTerminator()}}};
  recovered.sourceViews[identityChildPhi]={{identityChildPhi,0,unsigned(mergeChild),{identityChildPhi}}};
  recovered.effectSourceViews[identityPhi]={{identityPhi,0,unsigned(ordinaryParent),{identityPhi}}};
  IndirectAnalysis identityEffects(recovered);
  if(identityEffects.nonCodeSpan(identityPrefix,8,0,identityWrite)) {
    errs()<<"identity source unexpectedly available before alias indexing\n";return 1;
  }
  recovered.indexIdentityEffects();
  if(!identityEffects.nonCodeSpan(identityPrefix,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(identityPrefix,25,0,identityWrite) ||
     recovered.objectType(identityParent) || recovered.objectType(identityPhi) ||
     recovered.addressField(identityPrefix,0,identityWrite).first) {
    errs()<<"identity source effects changed native call identity or extent\n";return 1;
  }
  // The controls extend the native image in memory. Give layout matching
  // that same image rather than the original fixture's earlier type table.
  int instanceAlternative=btf__add_struct(types.data,"merge_native_parent",24);
  if(instanceAlternative<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
     btf__add_field(types.data,"storage",mergeUnion,64,0)<0)return 2;
  int powerRecord=btf__add_struct(types.data,"power_of_two_effect_record",32);
  if(powerRecord<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
     btf__add_field(types.data,"storage",mergeUnion,64,0)<0 ||
     btf__add_field(types.data,"tail",word,192,0)<0)return 2;
  int strideCallbacks=btf__add_struct(types.data,"strided_callback_members",24);
  unsigned stridePointer=btf_members(types.type(unionCallback))[1].type;
  if(strideCallbacks<0 || btf__add_field(types.data,"prefix",word,0,0)<0 ||
     btf__add_field(types.data,"first",stridePointer,64,0)<0 ||
     btf__add_field(types.data,"second",stridePointer,128,0)<0)return 2;
  int dataStride=btf__add_struct(types.data,"whole_data_stride",24);
  if(dataStride<0 || btf__add_field(types.data,"first",word,0,0)<0 ||
     btf__add_field(types.data,"second",word,64,0)<0 ||
     btf__add_field(types.data,"third",word,128,0)<0)return 2;
  int dataStrideOverlay=btf__add_union(types.data,"whole_data_stride_overlay",24);
  if(dataStrideOverlay<0 || btf__add_field(types.data,"data",dataStride,0,0)<0 ||
     btf__add_field(types.data,"code",stridePointer,0,0)<0)return 2;
  int dataStrideParent=btf__add_struct(types.data,"whole_data_stride_parent",32);
  if(dataStrideParent<0 || btf__add_field(types.data,"data",dataStride,0,0)<0 ||
     btf__add_field(types.data,"tail",word,192,0)<0)return 2;
  int dataStrideCodeParent=btf__add_struct(types.data,"whole_data_stride_code_parent",32);
  if(dataStrideCodeParent<0 || btf__add_field(types.data,"data",dataStride,0,0)<0 ||
     btf__add_field(types.data,"tail",stridePointer,192,0)<0)return 2;
  uint32_t instanceBTFSize=0;auto *instanceBTF=btf__raw_data(types.data,&instanceBTFSize);
  if(!instanceBTF)return 2;
  auto instancePath=std::string(argv[2])+".instances.btf";
  raw_fd_ostream instanceOutput(instancePath,error);if(error)return 2;
  instanceOutput.write(static_cast<const char *>(instanceBTF),instanceBTFSize);instanceOutput.close();
  recovered.sourceTypes=std::make_unique<ImageTypes>(instancePath.c_str(),module->getDataLayout());
  auto *instanceLayout=StructType::get(builder.getInt64Ty(),
    StructType::get(builder.getInt64Ty(),builder.getInt64Ty()));
  IRBuilder<> instanceBuilder(identityWrite);
  // 24 * 1537228672809129302 wraps to byte 16: the callback overlay,
  // although the source GEP's final member index names the data prefix.
  auto wrappedIndex=APInt(64,1537228672809129302ULL);
  if(wrappedIndex*APInt(64,24)!=APInt(64,16))return 1;
  auto *instanceNarrow=instanceBuilder.CreateGEP(instanceLayout,identityPhi,
    {instanceBuilder.CreateTrunc(identityFunction->getArg(3),builder.getInt32Ty()),builder.getInt32(0)});
  if(!identityEffects.nonCodeSpan(instanceNarrow,8,0,identityWrite)) {
    errs()<<"narrow signed native record index lost its no-wrap interval\n";return 1;
  }
  auto *powerLayout=StructType::get(builder.getInt64Ty(),StructType::get(instanceLayout->getElementType(1)),builder.getInt64Ty());
  auto *powerObject=new GlobalVariable(*module,powerLayout,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(powerLayout),"power_of_two_effect_object");
  recovered.sourceStorage[powerObject]={unsigned(powerRecord),0};
  auto *powerData=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {identityFunction->getArg(3),builder.getInt32(0)});
  auto *powerCode=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {identityFunction->getArg(3),builder.getInt32(1),builder.getInt32(0),builder.getInt32(1)});
  json::Object powerRow;
  if(!identityEffects.nonCodeSpan(powerData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(powerCode,8,0,identityWrite) ||
     !identityEffects.scopeUnknownWrite(powerCode,8,identityWrite,powerRow)) {
    errs()<<"power-of-two record stride lost data/callback effect domains\n";return 1;
  }
  // Constant record instances retain the exact native field effects, not
  // allocation capacity, a nominal pointer type or a callback target.
  auto *constantData=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {builder.getInt64(2),builder.getInt32(0)});
  auto *constantCode=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {builder.getInt64(2),builder.getInt32(1),builder.getInt32(0),builder.getInt32(1)});
  auto *negativeData=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {builder.getInt64(-1),builder.getInt32(0)});
  auto *overflowData=instanceBuilder.CreateGEP(powerLayout,powerObject,
    {builder.getInt64(uint64_t(INT64_MAX)/32+1),builder.getInt32(0)});
  auto *changedData=instanceBuilder.CreateGEP(instanceLayout,powerObject,
    {builder.getInt64(2),builder.getInt32(0)});
  auto constantNative=recovered.objectType(constantData);
  auto constantField=recovered.addressField(constantData,0,identityWrite);
  json::Object constantRow;
  if(!identityEffects.nonCodeSpan(constantData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(constantCode,8,0,identityWrite) ||
     !identityEffects.scopeUnknownWrite(constantCode,8,identityWrite,constantRow) ||
     identityEffects.nonCodeSpan(negativeData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(overflowData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(changedData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(constantData,17,0,identityWrite) ||
     recovered.objectType(constantData)!=constantNative ||
     recovered.addressField(constantData,0,identityWrite)!=constantField) {
    errs()<<"constant record instance lost effects or discarded a refusal\n";return 1;
  }
  recovered.sourceViews[powerObject].push_back({powerObject,0,unsigned(ordinaryParent),{identityPhi}});
  if(identityEffects.nonCodeSpan(constantData,8,0,identityWrite) ||
     identityEffects.scopeUnknownWrite(constantCode,8,identityWrite,constantRow)) {
    errs()<<"constant record instance discarded an incompatible parent\n";return 1;
  }
  recovered.sourceViews[powerObject].pop_back();
  auto *constantTransport=instanceBuilder.CreateStore(
    instanceBuilder.CreatePtrToInt(module->getFunction("target_add"),builder.getInt64Ty()),constantData);
  identityEffects.markErasedCode(constantData,constantTransport);
  if(identityEffects.nonCodeSpan(constantData,8,0,identityWrite) ||
     !identityEffects.erasedCodeFields.count({unsigned(powerRecord),0})) {
    errs()<<"constant record instance discarded transported code\n";return 1;
  }
  identityEffects.erasedCodeFields.erase({unsigned(powerRecord),0});
  identityEffects.erasedCodeObjects.erase(powerObject);constantTransport->eraseFromParent();
  outs()<<"Constant record instances retain native fields, code transport and all input domains; negative, wrapping, changed-stride and crossing accesses refuse: pass\n";
  auto *strideLayout=StructType::get(builder.getInt64Ty(),add->getType(),add->getType());
  auto *strideObject=new GlobalVariable(*module,strideLayout,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(strideLayout),"strided_callback_member_object");
  recovered.sourceStorage[strideObject]={unsigned(strideCallbacks),0};
  auto *strideUnknown=instanceBuilder.CreateGEP(strideLayout,strideObject,
    {identityFunction->getArg(3),builder.getInt32(1)});
  auto *strideBounded=instanceBuilder.CreateGEP(strideLayout,strideObject,
    {instanceBuilder.CreateAnd(identityFunction->getArg(3),builder.getInt64(1)),builder.getInt32(1)});
  auto *strideWrapped=instanceBuilder.CreateGEP(strideLayout,strideObject,
    {builder.getInt64(768614336404564651ULL),builder.getInt32(1)});
  auto unknownMember=recovered.addressField(strideUnknown,0,identityWrite);
  auto boundedMember=recovered.addressField(strideBounded,0,identityWrite);
  auto wrappedMember=recovered.addressField(strideWrapped,0,identityWrite);
  if(unknownMember.first || boundedMember!=Analysis::Field{unsigned(strideCallbacks),8} ||
     wrappedMember!=Analysis::Field{unsigned(strideCallbacks),16}) {
    errs()<<"unbounded native record stride erased a wrapped callback write (field identity)\n";return 1;
  }
  errs()<<"record_address_wrap_controls unbounded_field=0 bounded_member=8 exact_wrapped_member=16\n";
  auto *dataStrideLayout=StructType::get(builder.getInt64Ty(),builder.getInt64Ty(),builder.getInt64Ty());
  auto *dataStrideObject=new GlobalVariable(*module,dataStrideLayout,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(dataStrideLayout),"whole_data_stride_object");
  recovered.sourceStorage[dataStrideObject]={unsigned(dataStride),0};
  auto *dataStrideUnknown=instanceBuilder.CreateGEP(dataStrideLayout,dataStrideObject,
    {identityFunction->getArg(3),builder.getInt32(0)});
  auto *dataStrideMember=instanceBuilder.CreateGEP(dataStrideLayout,dataStrideObject,
    {identityFunction->getArg(3),builder.getInt32(1)});
  auto *dataStrideWrong=instanceBuilder.CreateGEP(StructType::get(builder.getInt64Ty(),builder.getInt64Ty()),
    dataStrideObject,{identityFunction->getArg(3),builder.getInt32(0)});
  if(!identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite) ||
     !identityEffects.nonCodeSpan(dataStrideMember,4,0,identityWrite) ||
     identityEffects.nonCodeSpan(dataStrideUnknown,9,0,identityWrite) ||
     identityEffects.nonCodeSpan(dataStrideUnknown,8,1,identityWrite) ||
     identityEffects.nonCodeSpan(dataStrideWrong,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(strideUnknown,8,0,identityWrite) ||
     recovered.addressField(dataStrideUnknown,0,identityWrite).first) {
    errs()<<"complete wrapped data record effect or retained field refusal failed\n";return 1;
  }
  recovered.effectSourceViews[dataStrideObject].push_back({dataStrideObject,0,unsigned(dataStrideOverlay),{identityPhi}});
  if(identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite)) {
    errs()<<"wrapped data record discarded its callback overlay\n";return 1;
  }
  recovered.effectSourceViews[dataStrideObject].pop_back();
  recovered.sourceViews[dataStrideObject].push_back({dataStrideObject,0,unsigned(dataStrideParent),{identityPhi}});
  if(!identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite))return 1;
  recovered.sourceViews[dataStrideObject].pop_back();
  recovered.sourceViews[dataStrideObject].push_back({dataStrideObject,0,unsigned(dataStrideCodeParent),{identityPhi}});
  if(identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite)) {
    errs()<<"wrapped index discarded a callback outside its initial child span\n";return 1;
  }
  recovered.sourceViews[dataStrideObject].pop_back();
  // Coincident source record/container declarations constrain effects even
  // when they cannot choose one nominal type for the address.
  auto *viewedSource=Function::Create(FunctionType::get(add->getType(),false),
    GlobalValue::ExternalLinkage,"viewed_record_source",module.get());
  auto *viewedSeed=instanceBuilder.CreateCall(viewedSource);
  auto *viewedStride=instanceBuilder.CreateGEP(dataStrideLayout,viewedSeed,
    {identityFunction->getArg(3),builder.getInt32(0)});
  auto *viewedBounded=instanceBuilder.CreateGEP(dataStrideLayout,viewedSeed,
    {instanceBuilder.CreateAnd(identityFunction->getArg(3),builder.getInt64(3)),builder.getInt32(0)});
  auto *viewedWrong=instanceBuilder.CreateGEP(StructType::get(builder.getInt64Ty(),builder.getInt64Ty()),
    viewedSeed,{identityFunction->getArg(3),builder.getInt32(0)});
  auto &viewedViews=recovered.effectSourceViews[viewedSeed];
  viewedViews={{viewedSeed,0,unsigned(dataStride),{viewedSeed}},
               {viewedSeed,0,unsigned(dataStrideParent),{viewedSeed}}};
  if(recovered.objectType(viewedSeed) || recovered.objectType(viewedStride) ||
     !identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite) ||
     !identityEffects.nonCodeSpan(viewedBounded,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(viewedStride,9,0,identityWrite) ||
     identityEffects.nonCodeSpan(viewedWrong,8,0,identityWrite) ||
     recovered.addressField(viewedStride,0,identityWrite).first) {
    errs()<<"complete coincident record views lost data effects or invented field identity\n";return 1;
  }
  viewedViews[1].record=dataStrideCodeParent;
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(viewedBounded,8,0,identityWrite))return 1;
  viewedViews[1].record=dataStrideOverlay;
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  viewedViews.pop_back();
  viewedViews[0].offset=1;
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  viewedViews[0].offset=0;viewedViews[0].definitions={identityWrite};
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  viewedViews[0].definitions={viewedSeed};
  identityEffects.erasedCodeObjects.insert(viewedSeed);
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  identityEffects.erasedCodeObjects.erase(viewedSeed);
  recovered.sourceViews[viewedStride]={{viewedStride,0,unsigned(dataStrideCodeParent),{cast<Instruction>(viewedStride)}}};
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  recovered.sourceViews.erase(viewedStride);viewedViews.clear();
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite))return 1;
  viewedViews={{viewedSeed,0,unsigned(dataStride),{viewedSeed}},
               {viewedSeed,0,unsigned(dataStrideParent),{viewedSeed}}};
  auto *viewedCodeStore=instanceBuilder.CreateStore(module->getFunction("target_add"),viewedBounded);
  if(!identityEffects.sourceCodeValue(viewedCodeStore->getValueOperand()))return 1;
  identityEffects.markErasedCode(viewedBounded,viewedCodeStore);
  if(identityEffects.nonCodeSpan(viewedStride,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(viewedBounded,8,0,identityWrite) ||
     !identityEffects.erasedCodeRecords.count(dataStride) ||
     !identityEffects.erasedCodeRecords.count(dataStrideParent)) {
    errs()<<"indexed code transport lost coincident native domains\n";return 1;
  }
  identityEffects.erasedCodeRecords.erase(dataStride);
  identityEffects.erasedCodeRecords.erase(dataStrideParent);viewedViews.clear();
  viewedCodeStore->eraseFromParent();
  outs()<<"Coincident record/container views prove only complete data effects; callback parents, overlays, changed strides, offsets, widths, late declarations and erased storage refuse without pointer/field identity: pass\n";
  identityEffects.erasedCodeObjects.insert(dataStrideObject);
  if(identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite))return 1;
  identityEffects.erasedCodeObjects.erase(dataStrideObject);
  identityEffects.markErasedCode(dataStrideUnknown,identityWrite);
  if(!identityEffects.erasedCodeRecords.count(dataStride) ||
     identityEffects.nonCodeSpan(dataStrideUnknown,8,0,identityWrite) ||
     identityEffects.dataSpan(dataStride,8,8)) {
    errs()<<"wrapped code transport did not protect its complete native record\n";return 1;
  }
  outs()<<"Wrapped data-only records retain all native views, complete access widths, erased code and field identity refusals: pass\n";
  auto *instanceIndex=instanceBuilder.CreateAnd(identityFunction->getArg(3),builder.getInt64(1));
  auto *instanceData=instanceBuilder.CreateGEP(instanceLayout,identityPhi,
    {instanceIndex,builder.getInt32(0)});
  auto *instanceCode=instanceBuilder.CreateGEP(instanceLayout,identityPhi,
    {instanceIndex,builder.getInt32(1),builder.getInt32(1)});
  auto *instanceWrongStride=instanceBuilder.CreateGEP(StructType::get(builder.getInt64Ty(),builder.getInt64Ty()),
    identityPhi,{identityFunction->getArg(3),builder.getInt32(0)});
  if(!identityEffects.nonCodeSpan(instanceData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(instanceWrongStride,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(instanceData,25,0,identityWrite)) {
    errs()<<"indexed native record field/stride/extent control failed\n";return 1;
  }
  // Every actual parent remains: the second view exposes a callback overlay.
  recovered.effectSourceViews[identityPhi].push_back({identityPhi,0,unsigned(mergeParent),{identityPhi}});
  recovered.indexIdentityEffects();json::Object identityRow;
  if(identityEffects.nonCodeSpan(identityCode,1,0,identityWrite) ||
     !identityEffects.scopeUnknownWrite(identityCode,1,identityWrite,identityRow) ||
     !identityEffects.fields.at({unsigned(unionCallback),1}).unknown.count("unresolved_field_write")) {
    errs()<<"identity source lost callback overlay\n";return 1;
  }
  json::Object instanceRow;
  if(identityEffects.nonCodeSpan(instanceData,8,0,identityWrite) ||
     identityEffects.scopeUnknownWrite(instanceCode,1,identityWrite,instanceRow)) {
    errs()<<"incompatible native record representations supplied an instance schema\n";return 1;
  }
  recovered.effectSourceViews.erase(identityChild);
  recovered.effectSourceViews.erase(identityChildPhi);
  recovered.effectSourceViews[identityPhi]={{identityPhi,0,unsigned(mergeParent),{identityPhi}},
    {identityPhi,0,unsigned(instanceAlternative),{identityPhi}}};
  recovered.indexIdentityEffects();
  auto *instanceUnionLayout=StructType::get(builder.getInt64Ty(),StructType::get(
    StructType::get(builder.getInt64Ty(),builder.getInt64Ty())));
  auto *instanceUnionData=instanceBuilder.CreateGEP(instanceUnionLayout,identityPhi,
    {instanceIndex,builder.getInt32(0)});
  auto *instanceUnionCode=instanceBuilder.CreateGEP(instanceUnionLayout,identityPhi,
    {instanceIndex,builder.getInt32(1),builder.getInt32(0),builder.getInt32(1)});
  if(!identityEffects.nonCodeSpan(instanceUnionData,8,0,identityWrite) ||
     identityEffects.nonCodeSpan(instanceUnionCode,1,0,identityWrite) ||
     !identityEffects.scopeUnknownWrite(instanceUnionCode,1,identityWrite,instanceRow)) {
    errs()<<"indexed native union lost data/callback field distinction\n";return 1;
  }
  auto *wrappedObject=new GlobalVariable(*module,instanceUnionLayout,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(instanceUnionLayout),"wrapped_callback_effect_object");
  recovered.sourceStorage[wrappedObject]={unsigned(mergeParent),0};
  auto *instanceUnbounded=instanceBuilder.CreateGEP(instanceUnionLayout,wrappedObject,
    {identityFunction->getArg(3),builder.getInt32(0)});
  auto *instanceWrapped=instanceBuilder.CreateGEP(instanceUnionLayout,wrappedObject,
    {ConstantInt::get(builder.getInt64Ty(),wrappedIndex),builder.getInt32(0)});
  json::Object unboundedRow,wrappedRow;
  if(identityEffects.nonCodeSpan(instanceUnbounded,8,0,identityWrite) ||
     identityEffects.scopeUnknownWrite(instanceUnbounded,8,identityWrite,unboundedRow) ||
     identityEffects.nonCodeSpan(instanceWrapped,8,0,identityWrite) ||
     !identityEffects.scopeUnknownWrite(instanceWrapped,8,identityWrite,wrappedRow)) {
    errs()<<"unbounded native record stride erased a wrapped callback write\n";return 1;
  }
  cast<GetElementPtrInst>(instanceUnbounded)->setIsInBounds(true);
  if(identityEffects.nonCodeSpan(instanceUnbounded,8,0,identityWrite))return 1;
  cast<GetElementPtrInst>(instanceUnbounded)->setIsInBounds(false);
  errs()<<"record_instance_wrap_controls unbounded=0 unbounded_scope=0 inbounds_unbounded=0 narrow_data=1 power_data=1 power_callback_data=0 power_callback_scope=1 wrapped_callback_data=0 wrapped_callback_scope=1\n";
  // Code addresses transported in an ordinary indexed scalar field remain
  // code storage under every native alternative, without a guessed prototype.
  auto *instanceErasedWrite=instanceBuilder.CreateStore(instanceBuilder.CreatePtrToInt(firstCallback,builder.getInt64Ty()),instanceUnionData);
  identityEffects.markErasedCode(instanceUnionData,instanceErasedWrite);
  if(identityEffects.nonCodeSpan(instanceUnionData,8,0,identityWrite) ||
     !identityEffects.erasedCodeFields.count({unsigned(mergeParent),0}) ||
     !identityEffects.erasedCodeFields.count({unsigned(instanceAlternative),0})) {
    errs()<<"indexed scalar code transport lost an alternative\n";return 1;
  }
  identityEffects.erasedCodeFields.erase({unsigned(mergeParent),0});
  identityEffects.erasedCodeFields.erase({unsigned(instanceAlternative),0});
  instanceErasedWrite->eraseFromParent();
  recovered.effectSourceViews.erase(identityChild);
  recovered.effectSourceViews.erase(identityChildPhi);
  // Distinct/NULL/cyclic/frozen inputs cannot establish pointer identity.
  recovered.objectAssumptions[identityFunction->getArg(1)]=mergeChild;
  identityChildPhi->setIncomingValue(1,identityFunction->getArg(1));
  recovered.indexIdentityEffects();
  if(recovered.effectSourceViews.count(identityChild) ||
     recovered.effectSourceViews.count(identityFunction->getArg(1)) ||
     identityEffects.nonCodeSpan(instanceUnionData,8,0,identityWrite)) {
    errs()<<"distinct source inputs supplied an instance schema\n";return 1;
  }
  identityChildPhi->setIncomingValue(1,identityChild);
  auto rejectIdentity=[&](Value *input) {
    identityPhi->setIncomingValue(0,input);recovered.indexIdentityEffects();
    return !recovered.effectSourceViews.count(identityChild);
  };
  if(!rejectIdentity(identityFunction->getArg(1)) ||
     !rejectIdentity(ConstantPointerNull::get(cast<PointerType>(add->getType()))) ||
     !rejectIdentity(identityPhi))return 1;
  identityPhi->setIncomingValue(0,identityParent);
  IRBuilder<> identityBefore(identityAlias->getTerminator());
  if(!rejectIdentity(identityBefore.CreateFreeze(identityParent)))return 1;
  identityPhi->setIncomingValue(0,identityParent);
  recovered.effectSourceViews[identityPhi]={{identityPhi,0,unsigned(ordinaryParent),{identityWrite}}};
  recovered.indexIdentityEffects();
  if(identityEffects.nonCodeSpan(identityPrefix,8,0,identityPhi))return 1;
  recovered.effectSourceViews.erase(identityChild);
  recovered.effectSourceViews.erase(identityChildPhi);
  recovered.effectSourceViews.erase(identityPhi);
  errs()<<"identity_phi_container_effects_and_refusals=pass\n";
  errs()<<"indexed_record_field_effects_code_transport_and_refusals=pass\n";
  // Bounded native array indices retain the selected fields in every
  // element and every complete storage alternative, including code overlays.
  int memberArray=btf__add_array(types.data,word,mergeParent,2);
  int memberAlternativeArray=btf__add_array(types.data,word,instanceAlternative,2);
  int emptyMarker=btf__add_array(types.data,word,word,0);
  int memberRecord=btf__add_struct(types.data,"native_member_array",56);
  if(memberArray<0 || memberAlternativeArray<0 || emptyMarker<0 || memberRecord<0 ||
     btf__add_field(types.data,"head",word,0,0)<0 ||
     btf__add_field(types.data,"empty",emptyMarker,64,0)<0 ||
     btf__add_field(types.data,"elements",memberArray,64,0)<0)return 2;
  int memberAlternative=btf__add_struct(types.data,"native_member_array",56);
  if(memberAlternative<0 || btf__add_field(types.data,"head",word,0,0)<0 ||
     btf__add_field(types.data,"empty",emptyMarker,64,0)<0 ||
     btf__add_field(types.data,"elements",memberAlternativeArray,64,0)<0)return 2;
  uint32_t memberBTFSize=0;auto *memberBTF=btf__raw_data(types.data,&memberBTFSize);
  if(!memberBTF)return 2;
  auto memberPath=std::string(argv[2])+".arrays.btf";
  raw_fd_ostream memberOutput(memberPath,error);if(error)return 2;
  memberOutput.write(static_cast<const char *>(memberBTF),memberBTFSize);memberOutput.close();
  recovered.sourceTypes=std::make_unique<ImageTypes>(memberPath.c_str(),module->getDataLayout());
  auto *memberFunction=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),builder.getInt64Ty()},false),GlobalValue::ExternalLinkage,
    "native_array_member_span_controls",*module);
  auto *memberEntry=BasicBlock::Create(context,"entry",memberFunction);
  IRBuilder<> memberBuilder(memberEntry);auto *memberRoot=memberFunction->getArg(0);
  auto *memberLayout=StructType::get(builder.getInt64Ty(),ArrayType::get(builder.getInt64Ty(),0),ArrayType::get(instanceUnionLayout,2));
  auto *memberIndex=memberBuilder.CreateAnd(memberFunction->getArg(1),builder.getInt64(1));
  auto *memberData=memberBuilder.CreateGEP(memberLayout,memberRoot,
    {builder.getInt64(0),builder.getInt32(2),memberIndex,builder.getInt32(0)});
  auto *memberCode=memberBuilder.CreateGEP(memberLayout,memberRoot,
    {builder.getInt64(0),builder.getInt32(2),memberIndex,builder.getInt32(1),builder.getInt32(0),builder.getInt32(1)});
  auto *memberWrite=memberBuilder.CreateStore(builder.getInt8(1),memberCode);
  memberBuilder.CreateRetVoid();
  recovered.effectSourceViews[memberRoot]={{memberRoot,0,unsigned(memberRecord),{cast<Instruction>(memberData)}},
    {memberRoot,0,unsigned(memberAlternative),{cast<Instruction>(memberData)}}};
  IndirectAnalysis memberEffects(recovered);json::Object memberRow;
  std::set<IndirectAnalysis::Field> completeMemberFields;
  if(!memberEffects.codeSpanFields(memberRecord,0,56,completeMemberFields) ||
     completeMemberFields.empty() || !memberEffects.nonCodeSpan(memberRoot,16,0,memberWrite) ||
     memberEffects.dataSpan(emptyMarker,0,1) ||
     memberEffects.codeSpanFields(emptyMarker,0,1,completeMemberFields) ||
     !memberEffects.nonCodeSpan(memberData,8,0,memberWrite) ||
     memberEffects.nonCodeSpan(memberCode,1,0,memberWrite) ||
     !memberEffects.scopeUnknownWrite(memberCode,1,memberWrite,memberRow) ||
     memberEffects.nonCodeSpan(memberData,9,0,memberWrite) ||
     memberEffects.nonCodeSpan(memberData,8,-1,memberWrite)) {
    errs()<<"native array member lost field/overlay/extent distinction\n";return 1;
  }
  IRBuilder<> memberBefore(memberWrite);
  auto *memberErased=memberBefore.CreateStore(memberBefore.CreatePtrToInt(firstCallback,builder.getInt64Ty()),memberData);
  memberEffects.markErasedCode(memberData,memberErased);
  if(memberEffects.nonCodeSpan(memberData,8,0,memberWrite) ||
     !memberEffects.erasedCodeFields.count({unsigned(mergeParent),0}) ||
     !memberEffects.erasedCodeFields.count({unsigned(instanceAlternative),0})) {
    errs()<<"native array member dropped transported code in a storage alternative\n";return 1;
  }
  memberEffects.erasedCodeFields.clear();memberErased->eraseFromParent();
  recovered.effectSourceViews.erase(memberRoot);
  if(memberEffects.nonCodeSpan(memberData,8,0,memberWrite)) {
    errs()<<"unknown array input supplied a native member schema\n";return 1;
  }
  recovered.effectSourceViews[memberRoot]={{memberRoot,0,unsigned(memberRecord),{cast<Instruction>(memberData)}}};
  auto *wrongMemberLayout=StructType::get(builder.getInt64Ty(),ArrayType::get(builder.getInt64Ty(),0),ArrayType::get(instanceUnionLayout,3));
  auto *wrongMember=memberBefore.CreateGEP(wrongMemberLayout,memberRoot,
    {builder.getInt64(0),builder.getInt32(2),memberFunction->getArg(1),builder.getInt32(0)});
  if(memberEffects.nonCodeSpan(wrongMember,8,0,memberWrite)) {
    errs()<<"changed native array extent supplied a member schema\n";return 1;
  }
  recovered.effectSourceViews.erase(memberRoot);
  errs()<<"native_array_member_fields_code_transport_and_refusals=pass\n";
  // Incoming declarations name actual objects on the selected PHI path.
  // Neither branch's declaration dominates the final write on its own.
  auto *edgeFunction=Function::Create(FunctionType::get(builder.getVoidTy(),
    {add->getType(),add->getType(),builder.getInt1Ty()},false),
    GlobalValue::InternalLinkage,"native_phi_edge_span_controls",*module);
  edgeFunction->getArg(0)->addAttr(Attribute::NoUndef);
  edgeFunction->getArg(1)->addAttr(Attribute::NoUndef);
  edgeFunction->getArg(2)->addAttr(Attribute::NoUndef);
  auto *edgeEntry=BasicBlock::Create(context,"entry",edgeFunction);
  auto *edgeLeft=BasicBlock::Create(context,"left",edgeFunction);
  auto *edgeRight=BasicBlock::Create(context,"right",edgeFunction);
  auto *edgeJoin=BasicBlock::Create(context,"join",edgeFunction);
  IRBuilder<> edgeBuilder(edgeEntry);
  edgeBuilder.CreateCondBr(edgeFunction->getArg(2),edgeLeft,edgeRight);
  edgeBuilder.SetInsertPoint(edgeLeft);
  auto *leftView=cast<Instruction>(edgeBuilder.CreateConstGEP1_64(builder.getInt8Ty(),edgeFunction->getArg(0),-8));
  edgeBuilder.CreateBr(edgeJoin);edgeBuilder.SetInsertPoint(edgeRight);
  auto *rightView=cast<Instruction>(edgeBuilder.CreateConstGEP1_64(builder.getInt8Ty(),edgeFunction->getArg(1),-8));
  edgeBuilder.CreateBr(edgeJoin);edgeBuilder.SetInsertPoint(edgeJoin);
  auto *edgePhi=edgeBuilder.CreatePHI(add->getType(),2);
  edgePhi->addIncoming(edgeFunction->getArg(0),edgeLeft);edgePhi->addIncoming(edgeFunction->getArg(1),edgeRight);
  auto *edgePrefix=edgeBuilder.CreateConstGEP1_64(builder.getInt8Ty(),edgePhi,-8);
  auto *edgeCode=edgeBuilder.CreateConstGEP1_64(builder.getInt8Ty(),edgePhi,8);
  auto *edgeWrite=edgeBuilder.CreateStore(builder.getInt8(1),edgeCode);edgeBuilder.CreateRetVoid();
  for(unsigned index=0;index<2;++index)recovered.objectAssumptions[edgeFunction->getArg(index)]=mergeChild;
  recovered.sourceViews[edgeFunction->getArg(0)]={{edgeFunction->getArg(0),-8,unsigned(ordinaryParent),{leftView}}};
  recovered.sourceViews[edgeFunction->getArg(1)]={{edgeFunction->getArg(1),-8,unsigned(mergeParent),{rightView}}};
  IndirectAnalysis edgeEffects(recovered);json::Object edgeRow=recovered.site(edgeWrite);
  bool edgeData=edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite);
  bool edgeOverlay=edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite);
  bool edgeScoped=edgeEffects.scopeUnknownWrite(edgeCode,1,edgeWrite,edgeRow);
  bool edgeOverrun=edgeEffects.nonCodeSpan(edgePrefix,25,0,edgeWrite);
  errs()<<"phi_edge_spans data="<<edgeData<<" overlay_data="<<edgeOverlay
    <<" scoped="<<edgeScoped<<" overrun="<<edgeOverrun<<"\n";
  if(!edgeData || edgeOverlay || !edgeScoped || edgeOverrun ||
     !edgeEffects.fields.at({unsigned(unionCallback),1}).unknown.count("unresolved_field_write"))return 1;
  // A different path to the same incoming SSA value must independently
  // establish its native parent; another edge's declaration cannot fill it.
  auto *leftInput=edgePhi->getIncomingValue(0),*rightInput=edgePhi->getIncomingValue(1);
  edgePhi->setIncomingValue(1,leftInput);
  if(edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite))return 1;
  edgePhi->setIncomingValue(1,rightInput);
  // Declarations at the actual write add overlays even when both incoming
  // edge declarations independently describe data-only parents.
  recovered.sourceViews[edgeFunction->getArg(1)][0].record=ordinaryParent;
  if(!edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite))return 1;
  recovered.sourceViews[edgeFunction->getArg(0)].push_back({edgeFunction->getArg(0),-8,
    unsigned(mergeParent),{cast<Instruction>(edgeCode)}});
  if(edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite))return 1;
  recovered.sourceViews[edgeFunction->getArg(0)].pop_back();
  // Unknown/NULL inputs, views after the incoming edge and unrelated casts
  // remain unresolved. The final write's nominal parent cannot erase them.
  edgePhi->setIncomingValue(1,ConstantPointerNull::get(cast<PointerType>(add->getType())));
  json::Object nullEdgeRow=recovered.site(edgeWrite);auto edgeScopeCount=edgeEffects.scopedWrites.size();
  if(edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite) ||
     edgeEffects.scopeUnknownWrite(edgeCode,1,edgeWrite,nullEdgeRow) ||
     edgeEffects.scopedWrites.size()!=edgeScopeCount || !edgeEffects.spanSourceUses.empty())return 1;
  edgePhi->setIncomingValue(1,rightInput);
  auto savedRight=recovered.sourceViews[edgeFunction->getArg(1)];
  recovered.sourceViews[edgeFunction->getArg(1)][0].definitions={edgeWrite};
  if(edgeEffects.nonCodeSpan(edgePrefix,8,0,edgePhi))return 1;
  recovered.sourceViews[edgeFunction->getArg(1)]=savedRight;
  recovered.sourceViews[edgeFunction->getArg(1)][0].offset=-7;
  if(edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite))return 1;
  recovered.sourceViews[edgeFunction->getArg(1)]=savedRight;
  errs()<<"phi_edge_span_refusals_and_write_overlays=pass\n";
  // A PHI input can itself be a select/freeze. Native declarations on
  // that incoming path still constrain each actual object and intermediate
  // merge; flattening the DAG loses those callback overlays.
  IRBuilder<> nestedEdgeBuilder(edgeLeft->getTerminator());
  auto *edgeFrozen=nestedEdgeBuilder.CreateFreeze(leftInput);
  auto *edgeSelected=nestedEdgeBuilder.CreateSelect(edgeFunction->getArg(2),edgeFrozen,leftInput);
  edgePhi->setIncomingValue(0,edgeSelected);
  bool nestedEdgeData=edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite);
  recovered.sourceViews[edgeFunction->getArg(1)][0].record=mergeParent;
  bool nestedEdgeCode=edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite);
  json::Object nestedEdgeRow=recovered.site(edgeWrite);
  bool nestedEdgeScope=edgeEffects.scopeUnknownWrite(edgeCode,1,edgeWrite,nestedEdgeRow);
  errs()<<"nested_phi_spans data="<<nestedEdgeData<<" code_data="<<nestedEdgeCode
    <<" scoped="<<nestedEdgeScope<<"\n";
  if(!nestedEdgeData || nestedEdgeCode || !nestedEdgeScope)return 1;
  // An intermediate merge's declaration is an additional storage view,
  // even if both leaf declarations describe data-only parents.
  recovered.sourceViews[edgeFunction->getArg(1)][0].record=ordinaryParent;
  auto *nestedOverlay=cast<Instruction>(nestedEdgeBuilder.CreateConstGEP1_64(builder.getInt8Ty(),edgeFrozen,-8));
  recovered.sourceViews[edgeFrozen]={{edgeFrozen,-8,unsigned(mergeParent),{nestedOverlay}}};
  json::Object nestedOverlayRow=recovered.site(edgeWrite);
  if(edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite) ||
     !edgeEffects.scopeUnknownWrite(edgeCode,1,edgeWrite,nestedOverlayRow))return 1;
  recovered.sourceViews.erase(edgeFrozen);
  if(!edgeEffects.nonCodeSpan(edgeCode,1,0,edgeWrite))return 1;
  recovered.sourceViews[edgeFunction->getArg(1)][0].record=mergeParent;
  if(edgeEffects.nonCodeSpan(edgePrefix,25,0,edgeWrite))return 1;
  edgePhi->setIncomingValue(1,ConstantPointerNull::get(cast<PointerType>(add->getType())));
  json::Object nestedNullRow=recovered.site(edgeWrite);auto nestedScopeCount=edgeEffects.scopedWrites.size();
  if(edgeEffects.nonCodeSpan(edgePrefix,8,0,edgeWrite) ||
     edgeEffects.scopeUnknownWrite(edgeCode,1,edgeWrite,nestedNullRow) ||
     edgeEffects.scopedWrites.size()!=nestedScopeCount)return 1;
  edgePhi->setIncomingValue(1,rightInput);edgePhi->setIncomingValue(0,leftInput);
  recovered.sourceViews[edgeFunction->getArg(1)]=savedRight;
  if(!edgeEffects.spanSourceUses.empty())return 1;
  errs()<<"nested_phi_intermediate_overlays_refusals=pass\n";
  // A private helper receives the same native child from different parent
  // objects. Its parameter declaration cannot erase a caller's union view.
  auto privateSpan=[&](StringRef name) {
    auto *helper=Function::Create(FunctionType::get(builder.getVoidTy(),{add->getType()},false),
      GlobalValue::InternalLinkage,name,*module);
    IRBuilder<> body(BasicBlock::Create(context,"entry",helper));
    auto *slot=body.CreateConstGEP1_64(body.getInt8Ty(),helper->getArg(0),8);
    auto *write=body.CreateStore(body.getInt8(1),slot);body.CreateRetVoid();
    recovered.objectAssumptions[helper->getArg(0)]=mergeChild;
    return std::make_pair(helper,write);
  };
  auto [privateOverlay,privateOverlayWrite]=privateSpan("private_parent_overlay_write");
  auto [privateData,privateDataWrite]=privateSpan("private_parent_data_write");
  IRBuilder<> inputBuilder(mergeFunction->getEntryBlock().getTerminator());
  for(auto [helper,index]:{std::make_pair(privateOverlay,0U),std::make_pair(privateOverlay,2U),
                         std::make_pair(privateData,0U),std::make_pair(privateData,1U)})
    recovered.indexSourceInputs(inputBuilder.CreateCall(helper,{mergeFunction->getArg(index)}),helper);
  IndirectAnalysis privateInputEffects(recovered);
  auto *privateOverlaySlot=privateOverlayWrite->getPointerOperand();
  auto *privateDataSlot=privateDataWrite->getPointerOperand();
  bool privateOverlayData=privateInputEffects.nonCodeSpan(privateOverlaySlot,1,0,privateOverlayWrite);
  bool privateOnlyData=privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite);
  json::Object privateWrite=recovered.site(privateOverlayWrite);
  bool privateScoped=privateInputEffects.scopeUnknownWrite(privateOverlaySlot,1,privateOverlayWrite,privateWrite);
  errs()<<"private_parameter_spans overlay_data="<<privateOverlayData
    <<" data="<<privateOnlyData<<" scoped="<<privateScoped<<"\n";
  if(privateOverlayData || !privateOnlyData || !privateScoped ||
     !privateInputEffects.fields.at({unsigned(unionCallback),1}).unknown.count("unresolved_field_write")) {
    errs()<<"private input lost an actual parent's callback overlay\n";return 1;
  }
  // Exporting a body changes neither its callers' storage nor their union
  // overlays. Open public inputs must not become finite callback values.
  privateOverlay->setLinkage(GlobalValue::ExternalLinkage);
  privateData->setLinkage(GlobalValue::ExternalLinkage);
  json::Object exportedRow;
  if(recovered.closedInputs(privateOverlay) || recovered.closedInputs(privateData) ||
     privateInputEffects.nonCodeSpan(privateOverlaySlot,1,0,privateOverlayWrite) ||
     !privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite) ||
     !privateInputEffects.scopeUnknownWrite(privateOverlaySlot,1,privateOverlayWrite,exportedRow) ||
     !recovered.effectFlow(privateData->getArg(0),nullptr).unknown.count("parameter_flow")) {
    errs()<<"exported input lost known caller storage or closed public values\n";return 1;
  }
  // Actual data-only callers cannot supply the absent storage contract of
  // a public primitive pointer, or permit an access beyond its native type.
  recovered.objectAssumptions[privateData->getArg(0)]=word;
  if(privateInputEffects.nonCodeSpan(privateData->getArg(0),1,0,privateDataWrite))return 1;
  recovered.objectAssumptions[privateData->getArg(0)]=mergeChild;
  if(privateInputEffects.nonCodeSpan(privateDataSlot,17,0,privateDataWrite))return 1;
  privateOverlay->setLinkage(GlobalValue::InternalLinkage);
  privateData->setLinkage(GlobalValue::InternalLinkage);
  auto *escapedPrivate=new GlobalVariable(*module,privateOverlay->getType(),false,
    GlobalValue::InternalLinkage,privateOverlay,"escaped_parent_overlay_writer");
  if(recovered.closedInputs(privateOverlay) ||
     privateInputEffects.nonCodeSpan(privateOverlaySlot,1,0,privateOverlayWrite))return 1;
  escapedPrivate->eraseFromParent();
  errs()<<"known_caller_storage_survives_exports_and_address_taken_open_inputs=pass\n";
  // A formal declaration can add an overlay even when all callers supply
  // data objects. Refusing one actual must not publish the others' effects.
  recovered.sourceViews[privateData->getArg(0)].push_back({privateData->getArg(0),-8,
    unsigned(mergeParent),{cast<Instruction>(privateDataSlot)}});
  json::Object declaredWrite=recovered.site(privateDataWrite);
  if(privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite) ||
     !privateInputEffects.scopeUnknownWrite(privateDataSlot,1,privateDataWrite,declaredWrite))return 1;
  recovered.sourceViews.erase(privateData->getArg(0));
  recovered.effectSourceViews[privateData->getArg(0)]={{privateData->getArg(0),-8,
    unsigned(mergeParent),{cast<Instruction>(privateDataSlot)}}};
  json::Object alternativeArgumentWrite;
  if(privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite) ||
     !privateInputEffects.scopeUnknownWrite(privateDataSlot,1,privateDataWrite,alternativeArgumentWrite)) {
    errs()<<"private SSA write dropped an alternative native parameter domain\n";return 1;
  }
  recovered.effectSourceViews.erase(privateData->getArg(0));
  recovered.indexSourceInputs(inputBuilder.CreateCall(privateOverlay,
    {UndefValue::get(add->getType())}),privateOverlay);
  json::Object unknownInputWrite=recovered.site(privateOverlayWrite);
  auto privateScopedCount=privateInputEffects.scopedWrites.size();
  if(privateInputEffects.nonCodeSpan(privateOverlaySlot,1,0,privateOverlayWrite) ||
     privateInputEffects.scopeUnknownWrite(privateOverlaySlot,1,privateOverlayWrite,unknownInputWrite) ||
     privateInputEffects.scopedWrites.size()!=privateScopedCount)return 1;
  // Cyclic, missing and externally callable input sets remain open.
  IRBuilder<> recursiveInput(privateDataWrite);
  recovered.indexSourceInputs(recursiveInput.CreateCall(privateData,{privateData->getArg(0)}),privateData);
  json::Object recursiveWrite=recovered.site(privateDataWrite);
  if(privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite) ||
     privateInputEffects.scopeUnknownWrite(privateDataSlot,1,privateDataWrite,recursiveWrite))return 1;
  privateData->setLinkage(GlobalValue::ExternalLinkage);
  recovered.objectAssumptions[privateData->getArg(0)]=word;
  if(privateInputEffects.nonCodeSpan(privateDataSlot,1,0,privateDataWrite))return 1;
  // A partial byte store into an ops slot remains an unknown producer of
  // that field. Its complete native extent does not poison an unrelated
  // ops record. Exercise discovery and propagation, not just span helpers.
  Module scopedModule("native_scoped_write_controls",context);
  scopedModule.setDataLayout(module->getDataLayout());
  scopedModule.setTargetTriple(module->getTargetTriple());
  auto *scopedTarget=Function::Create(target->getFunctionType(),GlobalValue::ExternalLinkage,
    target->getName(),scopedModule);
  IRBuilder<> scopedBody(BasicBlock::Create(context,"entry",scopedTarget));
  scopedBody.CreateRet(scopedTarget->getArg(0));
  auto *scopedDataLayout=StructType::get(ArrayType::get(builder.getInt64Ty(),4),builder.getInt64Ty());
  auto *scopedLayout=StructType::get(scopedDataLayout,scopedTarget->getType(),builder.getInt64Ty());
  auto *scopedInitial=ConstantStruct::get(scopedLayout,{
    ConstantAggregateZero::get(scopedDataLayout),scopedTarget,builder.getInt64(0)});
  auto *scopedArray=new GlobalVariable(scopedModule,ArrayType::get(scopedLayout,3),false,
    GlobalValue::ExternalLinkage,ConstantArray::get(ArrayType::get(scopedLayout,3),{
      scopedInitial,scopedInitial,scopedInitial}),"scoped_native_records");
  auto *scopedOther=new GlobalVariable(scopedModule,add->getValueType(),false,
    GlobalValue::ExternalLinkage,ConstantStruct::get(cast<StructType>(add->getValueType()),{scopedTarget}),
    "scoped_unrelated_ops");
  auto *scopedUnion=new GlobalVariable(scopedModule,ArrayType::get(builder.getInt8Ty(),24),false,
    GlobalValue::ExternalLinkage,ConstantAggregateZero::get(ArrayType::get(builder.getInt8Ty(),24)),
    "scoped_native_union");
  auto *scopedFunction=Function::Create(FunctionType::get(builder.getVoidTy(),{add->getType()},false),
    GlobalValue::ExternalLinkage,"native_scoped_byte_writes",scopedModule);
  IRBuilder<> scopedBuilder(BasicBlock::Create(context,"entry",scopedFunction));
  auto *partialSlot=scopedBuilder.CreateConstGEP1_64(builder.getInt8Ty(),scopedArray,42);
  scopedBuilder.CreateStore(scopedBuilder.getInt16(1),partialSlot);
  // Both native union alternatives are damaged, even when their prototypes
  // differ. Neither its data spelling nor one fitting prototype chooses it.
  auto *partialUnion=scopedBuilder.CreateConstGEP1_64(builder.getInt8Ty(),scopedUnion,18);
  scopedBuilder.CreateStore(scopedBuilder.getInt16(1),partialUnion);
  auto nativeAssembly=[&](StringRef text,ArrayRef<Value *> addresses) {
    SmallVector<Type *> parameters;std::string constraints;
    for(auto *address:addresses) {
      parameters.push_back(address->getType());constraints+="r,";
    }
    constraints+="~{rax},~{memory},~{cc}";
    return scopedBuilder.CreateCall(InlineAsm::get(
      FunctionType::get(builder.getVoidTy(),parameters,false),text,constraints,true),addresses);
  };
  // Fixed native MC write spans retain unknown callback values on every
  // union alternative. A read-only overrun remains a read effect, rather
  // than changing the proven write domain of the same instruction sequence.
  nativeAssembly("lock; incb 42($0)",{scopedArray});
  nativeAssembly("movb $$1,42($0); movb $$1,18($1)",{scopedArray,scopedUnion});
  nativeAssembly("movb $$1,42($0); movq 200($0),%rax",{scopedArray});
  auto *scopedReturn=scopedBuilder.CreateRetVoid();
  auto scopedSource=[&]() {
    auto result=std::make_unique<Analysis>(scopedModule,consensusPath.c_str(),false);
    result->sourceStorage[scopedArray]={unsigned(records),0};
    result->sourceStorage[scopedOther]={expected,0};
    result->sourceStorage[scopedUnion]={unsigned(ambiguousUnionParent),0};
    return result;
  };
  auto scopedSourceProof=scopedSource();IndirectAnalysis scopedEffects(*scopedSourceProof);
  scopedEffects.discover();auto scopedReport=scopedEffects.report();
  auto *scopedRows=scopedReport.getArray("scoped_unknown_writes");
  errs()<<"native_assembly_scope rows="<<(scopedRows ? scopedRows->size() : 0)
    <<" global="<<scopedEffects.unattributedWrites.size()<<" reads="<<scopedEffects.opaqueReads<<"\n";
  if(!scopedRows || scopedRows->size()!=5 || !scopedEffects.unattributedWrites.empty() ||
     scopedEffects.opaqueWrites || !scopedEffects.opaqueReads ||
     !scopedEffects.fields.at({expected,0}).unknown.empty() ||
     !scopedEffects.fields.at({unsigned(container),1}).unknown.count("unresolved_field_write") ||
     !scopedEffects.fields.at({unsigned(unionCallback),1}).unknown.count("unresolved_field_write") ||
     !scopedEffects.fields.at({unsigned(unionAlternative),1}).unknown.count("unresolved_field_write") ||
     scopedEffects.fields.at({unsigned(container),1}).targets!=std::set<Function *>{scopedTarget} ||
     scopedEffects.effects.at({{unsigned(container),1},nullptr}).unknown.empty()) {
    errs()<<"bounded unknown write lost its native field domain or poisoned unrelated ops\n";return 1;
  }
  scopedEffects.info({expected,0}).sources.push_back({nullptr,nullptr,scopedOther,0,
    {unsigned(container),1},scopedArray});
  scopedEffects.solveFields();
  if(!scopedEffects.fields.at({expected,0}).unknown.count("unresolved_field_write") ||
     scopedEffects.opaqueWrites)return 1;
  scopedBuilder.SetInsertPoint(scopedReturn);
  auto *overrunSlot=scopedBuilder.CreateConstGEP1_64(builder.getInt8Ty(),scopedArray,167);
  scopedBuilder.CreateStore(scopedBuilder.getInt16(1),overrunSlot);
  scopedBuilder.CreateStore(scopedBuilder.getInt8(1),scopedFunction->getArg(0));
  // Scope publication is atomic: one valid write cannot hide a second
  // unknown/overrunning write, or a changed address inside the template.
  nativeAssembly("movb $$1,42($0); movb $$1,200($1)",{scopedArray,scopedUnion});
  nativeAssembly("xorq $0,$0; movb $$1,($0)",{scopedArray});
  auto openScopedSource=scopedSource();IndirectAnalysis openScopedEffects(*openScopedSource);
  openScopedEffects.discover();
  if(!openScopedEffects.opaqueWrites || openScopedEffects.unattributedWrites.size()!=4 || openScopedEffects.scopedWrites.size()!=5 ||
     !openScopedEffects.fields.at({expected,0}).unknown.count("unattributed_memory_writes") ||
     verifyModule(scopedModule,&errs()))return 1;
  // A direct assembly CALL delegates to its complete zero-argument body,
  // including real stores and opaque effects in that body. It cannot erase
  // those effects by looking like a register-only outer instruction.
  Module bodyModule("assembly_body_effect_controls",context);
  bodyModule.setDataLayout(module->getDataLayout());
  bodyModule.setTargetTriple(module->getTargetTriple());
  auto *noArguments=FunctionType::get(builder.getVoidTy(),false);
  auto defineBody=[&](StringRef name) {
    auto *result=Function::Create(noArguments,GlobalValue::InternalLinkage,name,bodyModule);
    IRBuilder<>(BasicBlock::Create(context,"entry",result)).CreateRetVoid();return result;
  };
  auto *initialBody=defineBody("assembly_callback_initial");
  auto *writtenBody=defineBody("assembly_callback_written");
  auto *calledBody=defineBody("assembly_effect_writer");
  auto *bodySlot=new GlobalVariable(bodyModule,initialBody->getType(),false,
    GlobalValue::InternalLinkage,initialBody,"assembly_callback_slot");
  auto *externalBody=Function::Create(noArguments,GlobalValue::ExternalLinkage,
    "assembly_unavailable_body",bodyModule);
  IRBuilder<> bodyWriter(calledBody->getEntryBlock().getTerminator());
  bodyWriter.CreateStore(writtenBody,bodySlot);auto *retainedOpaque=bodyWriter.CreateCall(externalBody);
  auto *bodyCaller=defineBody("assembly_body_caller");
  bodyCaller->addFnAttr(Attribute::NoRedZone);
  IRBuilder<> bodyBuilder(bodyCaller->getEntryBlock().getTerminator());
  auto *readStack=Intrinsic::getDeclaration(&bodyModule,Intrinsic::read_register,{builder.getInt64Ty()});
  auto *stackRegister=MetadataAsValue::get(context,MDNode::get(context,MDString::get(context,"rsp")));
  auto makeBodyCall=[&](StringRef text,Value *input=nullptr,ArrayRef<OperandBundleDef> bundles={}) {
    SmallVector<Value *> arguments;if(input)arguments.push_back(input);
    auto *type=FunctionType::get(builder.getInt64Ty(),input ? ArrayRef<Type *>{input->getType()} : ArrayRef<Type *>{},false);
    return bodyBuilder.CreateCall(InlineAsm::get(type,text,
      input ? "={rsp},{rsp},~{memory}" : "={rsp},~{memory}",true),arguments,bundles);
  };
  auto *stackRead=bodyBuilder.CreateCall(readStack,{stackRegister});
  auto *delegated=makeBodyCall("call assembly_effect_writer",stackRead);
  auto *badStack=makeBodyCall("call assembly_effect_writer",bodyBuilder.getInt64(0));
  auto *missingBody=makeBodyCall("call assembly_unavailable_body");
  auto *mixedBody=makeBodyCall("call assembly_effect_writer; movq %rax,(%rdi)");
  auto *offsetBody=makeBodyCall("call assembly_effect_writer+1");
  auto *literalBody=makeBodyCall(".byte 0xe8; .long assembly_effect_writer - . - 4");
  SmallVector<OperandBundleDef> bodyBundles{OperandBundleDef("deopt",ArrayRef<Value *>{bodyBuilder.getInt64(0)})};
  auto *bundledBody=makeBodyCall("call assembly_effect_writer",nullptr,bodyBundles);
  auto *argumentBody=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
    GlobalValue::InternalLinkage,"assembly_argument_body",bodyModule);
  IRBuilder<>(BasicBlock::Create(context,"entry",argumentBody)).CreateRetVoid();
  auto *argumentCall=makeBodyCall("call assembly_argument_body");
  auto *untypedBody=defineBody("assembly_untyped_body");
  auto *untypedCall=makeBodyCall("call assembly_untyped_body");
  auto *wrongContractBody=defineBody("assembly_wrong_contract");
  auto *wrongContractCall=makeBodyCall("call assembly_wrong_contract");
  auto *fastBody=defineBody("assembly_fast_body");fastBody->setCallingConv(CallingConv::Fast);
  auto *fastCall=makeBodyCall("call assembly_fast_body");
  auto *protectedValue=defineBody("assembly_callback_protected_input");
  auto *protectedType=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
  auto *protectedBody=Function::Create(protectedType,GlobalValue::InternalLinkage,
    "assembly_protected_writer",bodyModule);
  IRBuilder<> protectedWriter(BasicBlock::Create(context,"entry",protectedBody));
  auto *protectedStore=protectedWriter.CreateStore(protectedBody->getArg(0),bodySlot);
  protectedWriter.CreateRetVoid();
  auto *protectedDeclaration=Function::Create(protectedType,GlobalValue::ExternalLinkage,
    "assembly_protected_missing",bodyModule);
  auto makeProtectedCall=[&](Function *target,StringRef name,Function *metadataTarget=nullptr,
                            ArrayRef<Value *> supplied={}) {
    auto *owner=Function::Create(noArguments,GlobalValue::InternalLinkage,name,bodyModule);
    auto *entry=BasicBlock::Create(context,"entry",owner),
         *normal=BasicBlock::Create(context,"normal",owner),
         *fault=BasicBlock::Create(context,"fault",owner);
    SmallVector<Value *> operands{target},inputs(supplied);
    if(inputs.empty())inputs.push_back(protectedValue);
    SmallVector<Type *> types{target->getType()};std::string constraints="i";
    for(auto *input:inputs) {
      constraints+=",{r"+std::to_string(operands.size())+"}";
      types.push_back(input->getType());operands.push_back(input);
    }
    auto *type=FunctionType::get(builder.getVoidTy(),types,false);
    auto *assembly=InlineAsm::get(type,
      ".8byte 229 | (2 << 16)\ncall $0\n.8byte 5 | (1 << 16)\n"
      ".8byte 5 | ((((${"+std::to_string(operands.size())+":l} - . - 8) / 8) & 65535) << 16)",
      constraints+",!i,~{r0},~{r1},~{r2},~{r3},~{r4},~{r5},~{memory}",true);
    auto *call=IRBuilder<>(entry).CreateCallBr(type,assembly,normal,{fault},operands);
    call->setMetadata("ebpfos.asm.protected-call",MDNode::get(context,{
      ValueAsMetadata::get(metadataTarget ? metadataTarget : target),
      ConstantAsMetadata::get(builder.getInt32(1))}));
    IRBuilder<>(normal).CreateRetVoid();IRBuilder<>(fault).CreateRetVoid();return call;
  };
  auto *protectedCall=makeProtectedCall(protectedBody,"assembly_protected_caller");
  auto *protectedMissing=makeProtectedCall(protectedDeclaration,"assembly_protected_missing_caller");
  auto *protectedMalformed=makeProtectedCall(protectedBody,"assembly_protected_bad_caller",protectedDeclaration);
  auto *protectedKeyType=StructType::get(context,{builder.getPtrTy(),builder.getInt64Ty()});
  auto *protectedKey=new GlobalVariable(bodyModule,protectedKeyType,false,GlobalValue::ExternalLinkage,
    ConstantStruct::get(protectedKeyType,{initialBody,builder.getInt64(1)}),"__SCK__sample");
  auto *protectedTrampoline=Function::Create(noArguments,GlobalValue::ExternalLinkage,"__SCT__sample",bodyModule);
  auto *protectedUpdate=Function::Create(FunctionType::get(builder.getVoidTy(),
    {builder.getPtrTy(),builder.getPtrTy(),builder.getPtrTy()},false),
    GlobalValue::ExternalLinkage,"__static_call_update",bodyModule);
  IRBuilder<> protectedUpdateBody(BasicBlock::Create(context,"entry",protectedUpdate));
  protectedUpdateBody.CreateStore(protectedUpdate->getArg(2),protectedUpdate->getArg(0));
  protectedUpdateBody.CreateRetVoid();
  auto *protectedUpdateCall=makeProtectedCall(protectedUpdate,"assembly_protected_update",nullptr,
    {protectedKey,protectedTrampoline,protectedValue});
  auto *protectedRegister=Function::Create(FunctionType::get(builder.getVoidTy(),
    {builder.getPtrTy(),builder.getPtrTy()},false),GlobalValue::ExternalLinkage,
    "tracepoint_probe_register",bodyModule);
  IRBuilder<> protectedRegisterBody(BasicBlock::Create(context,"entry",protectedRegister));
  protectedRegisterBody.CreateStore(protectedRegister->getArg(1),bodySlot);
  protectedRegisterBody.CreateRetVoid();
  auto *protectedRegistration=makeProtectedCall(protectedRegister,"assembly_protected_registration",nullptr,
    {ConstantPointerNull::get(builder.getPtrTy()),protectedValue});
  auto isolatedProtected=[&](Function *owner) {
    ValueToValueMapTy mapping;
    return CloneModule(bodyModule,mapping,[&](const GlobalValue *value) {
      return value==owner || value==protectedBody || value==protectedValue || value==bodySlot;
    });
  };
  auto protectedOnly=isolatedProtected(protectedCall->getFunction());
  auto malformedOnly=isolatedProtected(protectedMalformed->getFunction());
  ebpfos::RegisteredObjectTables protectedEntries(*protectedOnly,nullptr),
    malformedEntries(*malformedOnly,nullptr);
  if(protectedEntries.unindexedAssemblyCallers || !protectedEntries.assemblyWrites ||
     !malformedEntries.unindexedAssemblyCallers ||
     verifyModule(*protectedOnly,&errs()) || verifyModule(*malformedOnly,&errs()))return 1;
  Analysis protectedInputs(*protectedOnly,argv[2],false);
  auto *isolatedBody=protectedOnly->getFunction(protectedBody->getName());
  auto *isolatedValue=protectedOnly->getFunction(protectedValue->getName());
  if(!protectedInputs.closedInputs(isolatedBody))return 1;
  auto isolatedFlow=protectedInputs.effectFlow(isolatedBody->getArg(0),nullptr);
  if(isolatedFlow.targets!=std::set<Function *>{isolatedValue} || !isolatedFlow.unknown.empty())return 1;
  auto *escapedProtected=new GlobalVariable(*protectedOnly,isolatedBody->getType(),true,
    GlobalValue::ExternalLinkage,isolatedBody,"protected_body_escape");
  if(protectedInputs.closedInputs(isolatedBody))return 1;
  escapedProtected->eraseFromParent();
  Analysis bodySource(bodyModule,argv[2]);
  int bodyPrototype=btf__add_func_proto(bodySource.btf.data,0);
  if(bodyPrototype<0)return 2;
  for(auto *target:{initialBody,writtenBody,calledBody,externalBody,argumentBody,fastBody,protectedValue})
    bodySource.prototypes[target]=bodyPrototype;
  int argumentInteger=btf__add_int(bodySource.btf.data,"assembly_argument_integer",8,BTF_INT_SIGNED);
  int argumentPrototype=btf__add_func_proto(bodySource.btf.data,0);
  if(argumentPrototype<0 || argumentInteger<0 ||
     btf__add_func_param(bodySource.btf.data,"argument",argumentInteger)<0)return 2;
  bodySource.prototypes[wrongContractBody]=argumentPrototype;
  bodySource.prototypes[protectedTrampoline]=bodyPrototype;
  int bodyPointer=btf__add_ptr(bodySource.btf.data,bodyPrototype);
  int bodyRecord=btf__add_struct(bodySource.btf.data,"assembly_effect_operations",8);
  if(bodyPointer<0 || bodyRecord<0 || btf__add_field(bodySource.btf.data,"run",bodyPointer,0,0)<0)return 2;
  bodySource.sourceStorage[bodySlot]={unsigned(bodyRecord),0};
  // This module creates its own static key; the indirect-call test image
  // supplies no VAR for it. Keep its native schema with the control rather
  // than relying on an unrelated static-call fixture's BTF.
  int keyWord=btf__add_int(bodySource.btf.data,"assembly_key_word",8,0);
  int keyRecord=btf__add_struct(bodySource.btf.data,"static_call_key",16);
  if(keyWord<0 || keyRecord<0 ||
     btf__add_field(bodySource.btf.data,"func",bodyPointer,0,0)<0 ||
     btf__add_field(bodySource.btf.data,"type",keyWord,64,0)<0)return 2;
  int keyVariable=btf__add_var(bodySource.btf.data,protectedKey->getName().str().c_str(),
    BTF_VAR_GLOBAL_ALLOCATED,keyRecord);
  if(keyVariable<0)return 2;
  bodySource.btf.index[{BTF_KIND_VAR,protectedKey->getName().str()}]={unsigned(keyVariable)};
  bodySource.discover();
  if(bodySource.updateSites!=std::vector<CallBase *>{protectedUpdateCall} ||
     !bodySource.bindings.count(protectedKey) ||
     bodySource.bindings.at(protectedKey).updates!=std::vector<CallBase *>{protectedUpdateCall} ||
     !bodySource.bindings.at(protectedKey).targets.count(protectedValue) ||
     bodySource.registrationEffects.size()!=1 ||
     *bodySource.registrationEffects[0].getAsObject()->getString("interface")!="tracepoint_probe_register")return 1;
  // Exercise the per-binding rendering with an already-associated effect.
  bodySource.bindings.at(protectedKey).registrations.emplace_back(protectedRegistration,0);
  auto protectedReport=bodySource.report();
  auto *protectedRows=protectedReport.getArray("bindings");
  auto *protectedRegistrations=protectedRows && protectedRows->size()==1 ?
    protectedRows->front().getAsObject()->getArray("probe_registration_sites") : nullptr;
  if(!protectedRows || protectedRows->size()!=1 ||
     !protectedRegistrations || protectedRegistrations->size()!=1)return 1;
  IndirectAnalysis bodyEffects(bodySource);
  auto protectedInput=bodySource.effectFlow(protectedBody->getArg(0),nullptr);
  if(bodySource.actualArgument(protectedCall,protectedBody->getArg(0))!=protectedValue ||
     bodySource.effectCallers[protectedBody]!=std::vector<CallBase *>{protectedCall} ||
     protectedInput.targets!=std::set<Function *>{protectedValue} ||
     !protectedInput.unknown.count("parameter_flow") ||
     bodyEffects.callEffects(protectedCall).writes ||
     !bodyEffects.callEffects(protectedMissing).writes ||
     !bodyEffects.callEffects(protectedMalformed).writes)return 1;
  auto delegatedEffects=bodyEffects.callEffects(delegated);
  errs()<<"assembly_body_call reads="<<delegatedEffects.reads<<" writes="<<delegatedEffects.writes<<"\n";
  if(!delegatedEffects.reads || delegatedEffects.writes || !retainedOpaque->mayWriteToMemory() ||
     bodyEffects.callEffects(retainedOpaque).writes!=true)return 1;
  for(auto *refused:{badStack,missingBody,mixedBody,offsetBody,literalBody,bundledBody,argumentCall,untypedCall,wrongContractCall,fastCall})
    if(!bodyEffects.callEffects(refused).writes)return 1;
  bodyCaller->removeFnAttr(Attribute::NoRedZone);IndirectAnalysis redZoneEffects(bodySource);
  if(!redZoneEffects.callEffects(delegated).writes)return 1;
  bodyCaller->addFnAttr(Attribute::NoRedZone);bodyCaller->addFnAttr(Attribute::Naked);
  IndirectAnalysis nakedEffects(bodySource);
  if(!nakedEffects.callEffects(delegated).writes)return 1;
  bodyCaller->removeFnAttr(Attribute::Naked);
  bodyEffects.discover();
  auto &bodyField=bodyEffects.fields.at({unsigned(bodyRecord),0});
  if(bodyField.targets!=std::set<Function *>{initialBody,writtenBody,protectedValue} ||
     !bodyField.writers.count(calledBody) || !bodyEffects.opaqueWrites ||
     !bodyField.writers.count(protectedBody) ||
     !bodyField.unknown.count("unattributed_memory_writes") ||
     bodyEffects.assemblyBodyCalls.at(delegated)!=calledBody ||
     bodyEffects.assemblyBodyCalls.at(missingBody) || verifyModule(bodyModule,&errs()))return 1;
  outs()<<"Protected compiled CALLs retain actual input producers and body writers; missing/malformed calls remain opaque: pass\n";
  // A native field can hold code bits without declaring a function-pointer
  // prototype. A bounded unknown write has a storage identity nonetheless.
  // Retain that producer separately, and poison every real callback overlay.
  Module erasedModule("erased_code_effect_controls",context);
  erasedModule.setDataLayout(module->getDataLayout());
  erasedModule.setTargetTriple(module->getTargetTriple());
  auto *erasedFunction=Function::Create(noArguments,GlobalValue::InternalLinkage,"erased_effect_writer",erasedModule);
  IRBuilder<> erasedBuilder(BasicBlock::Create(context,"entry",erasedFunction));
  auto *erasedBytes=new GlobalVariable(erasedModule,ArrayType::get(builder.getInt8Ty(),8),false,
    GlobalValue::InternalLinkage,ConstantAggregateZero::get(ArrayType::get(builder.getInt8Ty(),8)),"erased_effect_bytes");
  auto *erasedHalf=erasedBuilder.CreateStore(erasedBuilder.getInt32(0),erasedBytes);
  auto *erasedOverlay=erasedBuilder.CreateStore(erasedBuilder.getInt32(0),erasedBytes);
  auto *erasedCrossing=erasedBuilder.CreateStore(erasedBuilder.getInt16(0),
    erasedBuilder.CreateConstGEP1_64(builder.getInt8Ty(),erasedBytes,7));
  auto *erasedUnknown=erasedBuilder.CreateStore(erasedBuilder.getInt32(0),UndefValue::get(erasedBytes->getType()));
  erasedBuilder.CreateRetVoid();
  Analysis erasedSource(erasedModule,argv[2],false);
  int erasedWord=btf__add_int(erasedSource.btf.data,"erased_effect_word",8,0);
  int erasedStorage=btf__add_struct(erasedSource.btf.data,"erased_effect_storage",8);
  if(erasedWord<0 || erasedStorage<0 || btf__add_field(erasedSource.btf.data,"bits",erasedWord,0,0)<0)return 2;
  int erasedPrototype=btf__add_func_proto(erasedSource.btf.data,0);
  int erasedCallback=btf__add_ptr(erasedSource.btf.data,erasedPrototype);
  int erasedNative=btf__add_struct(erasedSource.btf.data,"erased_native_callback",8);
  if(erasedPrototype<0 || erasedCallback<0 || erasedNative<0 ||
     btf__add_field(erasedSource.btf.data,"run",erasedCallback,0,0)<0)return 2;
  int erasedParent=btf__add_union(erasedSource.btf.data,"erased_callback_overlay",8);
  if(erasedParent<0 || btf__add_field(erasedSource.btf.data,"bytes",erasedStorage,0,0)<0 ||
     btf__add_field(erasedSource.btf.data,"callback",erasedNative,0,0)<0)return 2;
  erasedSource.sourceStorage[erasedBytes]={unsigned(erasedStorage),0};
  IndirectAnalysis erasedStorageEffects(erasedSource);
  erasedStorageEffects.erasedCodeFields.insert({unsigned(erasedStorage),0});
  auto storageOnly=erasedSource.site(erasedHalf);
  bool scopedErased=erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedHalf,storageOnly);
  errs()<<"erased_storage_scope="<<scopedErased<<"\n";
  if(!scopedErased || erasedStorageEffects.nonCodeSpan(erasedBytes,4,0,erasedHalf) ||
     erasedStorageEffects.fields.size()!=1 ||
     !erasedStorageEffects.fields.at({unsigned(erasedStorage),0}).unknown.count("missing_btf_prototype") ||
     !erasedStorageEffects.fields.at({unsigned(erasedStorage),0}).writers.count(erasedFunction) ||
     erasedStorageEffects.opaqueWrites ||
     !erasedStorageEffects.scopedWrites.front().getAsObject()->getArray("fields")->front().getAsObject()->getBoolean("erased_storage").value_or(false))return 1;
  erasedSource.sourceViews[erasedBytes]={{erasedBytes,0,unsigned(erasedParent),{erasedHalf}}};
  auto overlayWrite=erasedSource.site(erasedOverlay);
  if(!erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,overlayWrite) ||
     erasedStorageEffects.scopedWrites.back().getAsObject()->getArray("fields")->size()!=2 ||
     !erasedStorageEffects.fields.at({unsigned(erasedNative),0}).unknown.count("unresolved_field_write") ||
     !erasedStorageEffects.fields.at({unsigned(erasedNative),0}).writers.count(erasedFunction) ||
     !erasedStorageEffects.fields.at({unsigned(erasedStorage),0}).unknown.count("unresolved_field_write") ||
     erasedStorageEffects.opaqueWrites)return 1;
  auto crossingWrite=erasedSource.site(erasedCrossing),unknownWrite=erasedSource.site(erasedUnknown);
  auto scopesBefore=erasedStorageEffects.scopedWrites.size();
  if(erasedStorageEffects.scopeUnknownWrite(erasedCrossing->getPointerOperand(),2,erasedCrossing,crossingWrite) ||
     erasedStorageEffects.scopeUnknownWrite(erasedUnknown->getPointerOperand(),4,erasedUnknown,unknownWrite) ||
     erasedStorageEffects.scopedWrites.size()!=scopesBefore || verifyModule(erasedModule,&errs()))return 1;
  // An erased SSA address has no pointee identity. Its complete native
  // source declaration can identify effects, including every callback view,
  // without changing the address's type or discovering a call target.
  erasedSource.sourceStorage.erase(erasedBytes);
  if(erasedSource.objectType(erasedBytes))return 1;
  auto nativeViewWrite=erasedSource.site(erasedOverlay);
  bool scopedNativeView=erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,nativeViewWrite);
  errs()<<"erased_address_native_view_scope="<<scopedNativeView<<"\n";
  if(!scopedNativeView || erasedSource.objectType(erasedBytes) ||
     erasedStorageEffects.scopedWrites.back().getAsObject()->getArray("fields")->size()!=2 ||
     !erasedStorageEffects.fields.at({unsigned(erasedStorage),0}).unknown.count("missing_btf_prototype") ||
     !erasedStorageEffects.fields.at({unsigned(erasedNative),0}).unknown.count("unresolved_field_write"))return 1;
  auto nativeViewScopes=erasedStorageEffects.scopedWrites.size();
  erasedSource.sourceViews[erasedBytes].push_back({erasedBytes,0,unsigned(erasedNative),{erasedHalf}});
  auto nestedNativeWrite=erasedSource.site(erasedOverlay);
  if(!erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,nestedNativeWrite))return 1;
  int unrelatedNativeView=btf__add_struct(erasedSource.btf.data,"unrelated_native_view",8);
  if(unrelatedNativeView<0 || btf__add_field(erasedSource.btf.data,"run",erasedCallback,0,0)<0)return 2;
  erasedSource.sourceViews[erasedBytes].push_back({erasedBytes,0,unsigned(unrelatedNativeView),{erasedHalf}});
  auto conflictingNativeWrite=erasedSource.site(erasedOverlay);
  if(erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,conflictingNativeWrite))return 1;
  erasedSource.sourceViews[erasedBytes]={{erasedBytes,0,unsigned(erasedParent),{erasedOverlay}}};
  auto undominatedNativeWrite=erasedSource.site(erasedHalf);
  if(erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedHalf,undominatedNativeWrite))return 1;
  erasedSource.sourceViews[erasedBytes]={{erasedBytes,-7,unsigned(erasedParent),{erasedHalf}}};
  auto overrunNativeWrite=erasedSource.site(erasedOverlay);
  if(erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,overrunNativeWrite))return 1;
  erasedSource.sourceViews.erase(erasedBytes);
  auto missingNativeWrite=erasedSource.site(erasedOverlay);
  if(erasedStorageEffects.scopeUnknownWrite(erasedBytes,4,erasedOverlay,missingNativeWrite) ||
     erasedStorageEffects.scopedWrites.size()!=nativeViewScopes+1)return 1;
  IRBuilder<> erasedClearBuilder(erasedFunction->getEntryBlock().getTerminator());
  auto *fullErasedClear=cast<MemSetInst>(erasedClearBuilder.CreateMemSet(erasedBytes,builder.getInt8(0),8,Align(1)));
  auto *partialErasedClear=cast<MemSetInst>(erasedClearBuilder.CreateMemSet(erasedBytes,builder.getInt8(0),4,Align(1)));
  erasedSource.sourceViews[erasedBytes]={{erasedBytes,0,unsigned(erasedParent),{erasedHalf}}};
  if(!erasedStorageEffects.clearEffects(fullErasedClear) ||
     erasedStorageEffects.clearEffects(partialErasedClear) ||
     !erasedStorageEffects.fields.at({unsigned(erasedStorage),0}).unknown.count("missing_btf_prototype") ||
     erasedStorageEffects.clears.at(fullErasedClear)!=std::set<IndirectAnalysis::Field>{
       {unsigned(erasedNative),0},{unsigned(erasedStorage),0}})
    return 1;
  if(verifyModule(*module,&errs()))return 1;
  outs()<<"Native containing records retain unknown callback writes before/after a child; ambiguous, smaller, non-dominating parents and overruns refused without partial effects: pass\n";
  outs()<<"Aggregate callback copies preserve both containing domains; full zero clears publish NULL for every prototype overlay, partial/nonzero/overrunning clears publish nothing: pass\n";
  outs()<<"Erased addresses retain unknown effects on complete dominating native views; containing callback overlays preserved, conflicting/missing/non-dominating views and overruns refused: pass\n";
  outs()<<"Unknown code bits retain their bounded native storage field without a guessed prototype or binding; callback overlays preserved, overruns and unknown addresses refused: pass\n";
  outs()<<"Single MC/ELF direct CALL delegates to a complete zero-argument BTF body; stores and opaque effects retained; frame, stack-input, mixed/literal/offset, bundle, argument, missing-body and missing-prototype refusals: pass\n";
  outs()<<"Closed private pointer inputs preserve every actual native parent's callback overlays and formal declarations; unknown/cyclic/external inputs remain open: pass\n";
  outs()<<"Common native child merges preserve every incoming parent's constant/bounded data spans and callback overlays; merged declarations, overruns and partial code writes remain protected: pass\n";
  outs()<<"Decoded MC writes retain unknown values on every native callback span; multiple operands, union overlays and read effects preserved, mixed overruns/changed addresses remain global: pass\n";
  outs()<<"Bounded partial stores retain unknown producers on every native callback overlay; unrelated ops remain independent, overruns and erased inputs remain global: pass\n";
  outs()<<"Ambiguous native record allocations exclude effects only across every matching source view; callback/erased slots, fragments, physical drift, multiple objects and overruns remain unknown: pass\n";
  outs()<<"Native first-member container declarations retain enclosing data spans and callback overlays; unrelated records and overruns refused: pass\n";
  outs()<<"Union code stores use the unique overlapping native callback field; data spans check every applicable parent; ambiguous/incompatible/non-dominating/unembedded views refused: pass\n";
  outs()<<"Containing native source views combine only at exact embedded offsets; constant/bounded spans preserve callbacks and refuse unrelated views/overruns: pass\n";
  outs()<<"Complete native bitfield storage retains per-CPU data/callback spans; overlapping bits/code, narrow integers and pointer/byte-array replacements refused: pass\n";
  outs()<<"Nominal pointer merges, seeded pointer-load loops, unknown/NULL, changed-record and conflicting-view refusals: pass\n";
  outs()<<"Erased-pointer source cast recovers its field without object authority; conflicting views and unanchored duplicate nominal records refused: pass\n";
  outs()<<"Definition source contract without native FUNC recovered; reduced specialization retains source contract; changed IR ABI refused: pass\n";
  outs()<<"Array/nested data spans and memory intrinsics distinguished; crossing, union callback and unknown-source effects retained: pass\n";
  outs()<<"Bounded variable GEP spans avoid callback slots; crossing, partial code, negative, overrun, unbounded and erased-root accesses refused: pass\n";
  outs()<<"Complete callback slots copied through nested records and arrays; partial slots, union views, incompatible prototypes and erased sources refused: pass\n";
  outs()<<"MC memory operands retain callback reads/writes, actual widths and source identities; native data/per-CPU spans excluded without changing assembly: pass\n";
  outs()<<"Complete zeroed callback slots produce NULL; arrays/nested records resolved, partial/nonzero/unknown/erased/overrun clears leave no partial producer: pass\n";
  outs()<<"Named register reads/writes have no addressable callback effect; instructions and conservative LLVM attributes retained: pass\n";
  outs()<<"Complete native stack declarations recover scalar and unnamed record storage; callbacks retained, fragments/size drift/multiple/dynamic/conflicting/erased objects refused: pass\n";
  outs()<<"Private address parameters retain every actual object/span; mixed, unknown, public, address-taken, recursive and crossing flows stay unresolved; callback fields retained: pass\n";
  outs()<<"Seeded native record strides preserve nominal types; changed and byte strides refused; erased callee/store slots retain code effects without guessed prototypes: pass\n";
  outs()<<"Local callback/key merge backedges retain all finite inputs; undefined seeds and mutable memory remain unresolved: pass\n";
  outs()<<"Indexed aggregate fields retain native BTF identity; layout-only producer guesses and changed physical storage refused: pass\n";
  outs()<<"Exact current CPU rebasing retains native fields and spans; unknown selectors, changed GS loads, non-CPU templates and code/crossing spans refused: pass\n";
  // Effect intervals may use all retained inputs of a private scalar
  // parameter. They never become nominal pointer or callee identities.
  Module intervalModule("private-input-intervals",context);
  intervalModule.setDataLayout(module->getDataLayout());
  Analysis intervalSource(intervalModule,argv[2],false);
  int intervalWord=btf__add_int(intervalSource.btf.data,"interval_word",8,BTF_INT_SIGNED);
  int intervalPointer=btf__add_ptr(intervalSource.btf.data,intervalSource.prototype(firstCallback));
  int intervalArray=btf__add_array(intervalSource.btf.data,intervalWord,intervalWord,11);
  int intervalRecord=btf__add_struct(intervalSource.btf.data,"interval_effect_record",96);
  if(intervalWord<0 || intervalPointer<0 || intervalArray<0 || intervalRecord<0 ||
     btf__add_field(intervalSource.btf.data,"data",intervalArray,0,0)<0 ||
     btf__add_field(intervalSource.btf.data,"callback",intervalPointer,704,0)<0)return 2;
  auto *intervalPhysical=StructType::get(ArrayType::get(builder.getInt64Ty(),11),add->getType());
  auto *intervalObject=new GlobalVariable(intervalModule,intervalPhysical,false,
    GlobalValue::InternalLinkage,ConstantAggregateZero::get(intervalPhysical),"interval_data_object");
  intervalSource.objectAssumptions[intervalObject]=intervalRecord;
  auto *intervalHelper=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt32Ty()},false),
    GlobalValue::InternalLinkage,"private_interval_write",intervalModule);
  auto *intervalEntry=BasicBlock::Create(context,"entry",intervalHelper);
  auto *intervalLoop=BasicBlock::Create(context,"loop",intervalHelper);
  auto *intervalExit=BasicBlock::Create(context,"exit",intervalHelper);
  IRBuilder<> intervals(intervalEntry);intervals.CreateBr(intervalLoop);intervals.SetInsertPoint(intervalLoop);
  auto *intervalIndex=intervals.CreatePHI(builder.getInt32Ty(),2);
  intervalIndex->addIncoming(intervalHelper->getArg(0),intervalEntry);
  auto *intervalWide=intervals.CreateSExt(intervalIndex,builder.getInt64Ty());
  auto *intervalAddress=intervals.CreateGEP(builder.getInt64Ty(),intervalObject,intervalWide);
  auto *intervalWrite=intervals.CreateStore(builder.getInt64(0),intervalAddress);
  auto *intervalNext=intervals.CreateAdd(intervalIndex,builder.getInt32(1));
  auto *intervalEnd=intervals.CreateICmpEQ(intervalNext,builder.getInt32(11));
  intervals.CreateCondBr(intervalEnd,intervalExit,intervalLoop);
  intervalIndex->addIncoming(intervalNext,intervalLoop);intervals.SetInsertPoint(intervalExit);intervals.CreateRetVoid();
  auto *intervalCaller=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt32Ty()},false),
    GlobalValue::ExternalLinkage,"guarded_interval_entry",intervalModule);
  auto *callerEntry=BasicBlock::Create(context,"entry",intervalCaller);
  auto *callerGood=BasicBlock::Create(context,"good",intervalCaller);
  auto *callerExit=BasicBlock::Create(context,"exit",intervalCaller);
  intervals.SetInsertPoint(callerEntry);
  intervals.CreateCondBr(intervals.CreateICmpULT(intervalCaller->getArg(0),builder.getInt32(11)),callerGood,callerExit);
  intervals.SetInsertPoint(callerGood);auto *intervalCall=intervals.CreateCall(intervalHelper,{intervalCaller->getArg(0)});
  intervalSource.indexSourceInputs(intervalCall,intervalHelper);intervals.CreateBr(callerExit);
  intervals.SetInsertPoint(callerExit);intervals.CreateRetVoid();
  IndirectAnalysis intervalEffects(intervalSource);
  auto below11=ConstantRange(APInt(32,0),APInt(32,11));
  auto initialRange=intervalEffects.integerRange(intervalHelper->getArg(0),false,intervalWrite);
  auto loopRange=intervalEffects.integerRange(intervalIndex,false,intervalWrite);
  errs()<<"private_interval_initial="<<initialRange<<" loop="<<loopRange<<"\n";
  if(!below11.contains(initialRange) || initialRange.isEmptySet() ||
     !below11.contains(loopRange) || loopRange.isEmptySet() ||
     !intervalEffects.nonCodeAccess(intervalAddress,builder.getInt64Ty(),intervalWrite) ||
     intervalEffects.nonCodeSpan(intervalAddress,9,0,intervalWrite)) {
    errs()<<"private input interval failed or hid callback overlap\n";return 1;
  }
  // A member-array GEP is still inbounds at the adjacent callback's byte
  // offset. Only source index facts distinguish the member's elements from
  // other storage in the same native object; its declared length is no fact.
  int narrowArray=btf__add_array(intervalSource.btf.data,intervalWord,intervalWord,256);
  int narrowRecord=btf__add_struct(intervalSource.btf.data,"narrow_index_record",2056);
  if(narrowArray<0 || narrowRecord<0 ||
     btf__add_field(intervalSource.btf.data,"callback",intervalPointer,0,0)<0 ||
     btf__add_field(intervalSource.btf.data,"data",narrowArray,64,0)<0)return 2;
  uint32_t indexBTFSize=0;auto *indexBTF=btf__raw_data(intervalSource.btf.data,&indexBTFSize);
  auto indexPath=std::string(argv[2])+".array-index.btf";
  raw_fd_ostream indexOutput(indexPath,error);if(error || !indexBTF)return 2;
  indexOutput.write(static_cast<const char *>(indexBTF),indexBTFSize);indexOutput.close();
  intervalSource.sourceTypes=std::make_unique<ImageTypes>(indexPath.c_str(),intervalModule.getDataLayout());
  auto *arrayFunction=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
    GlobalValue::ExternalLinkage,"array_index_effect_controls",intervalModule);
  auto *arrayEntry=BasicBlock::Create(context,"entry",arrayFunction);
  auto *arrayNear=BasicBlock::Create(context,"near",arrayFunction);
  auto *arrayInside=BasicBlock::Create(context,"inside",arrayFunction);
  auto *arrayExit=BasicBlock::Create(context,"exit",arrayFunction);
  IRBuilder<> arrayBuilder(arrayEntry);auto *arrayIndex=arrayFunction->getArg(0);
  auto addressAt=[&](Value *index) {
    return arrayBuilder.CreateInBoundsGEP(intervalPhysical,intervalObject,
      {builder.getInt64(0),builder.getInt32(0),index});
  };
  auto *arrayUnknown=addressAt(arrayIndex);
  auto *arrayBounded=addressAt(arrayBuilder.CreateAnd(arrayIndex,builder.getInt64(7)));
  auto *arrayUnknownWrite=arrayBuilder.CreateStore(builder.getInt64(7),arrayUnknown);
  arrayBuilder.CreateCondBr(arrayBuilder.CreateICmpULT(arrayIndex,builder.getInt64(12)),arrayNear,arrayExit);
  arrayBuilder.SetInsertPoint(arrayNear);
  auto *arrayCrossingWrite=arrayBuilder.CreateStore(builder.getInt64(7),arrayUnknown);
  arrayBuilder.CreateCondBr(arrayBuilder.CreateICmpULT(arrayIndex,builder.getInt64(11)),arrayInside,arrayExit);
  arrayBuilder.SetInsertPoint(arrayInside);
  auto *arrayInsideWrite=arrayBuilder.CreateStore(builder.getInt64(7),arrayUnknown);
  arrayBuilder.CreateBr(arrayExit);arrayBuilder.SetInsertPoint(arrayExit);arrayBuilder.CreateRetVoid();
  IndirectAnalysis arrayIndexEffects(intervalSource);std::set<IndirectAnalysis::Field> arrayFields;
  if(arrayIndexEffects.nonCodeSpan(arrayUnknown,8,0,arrayUnknownWrite) ||
     arrayIndexEffects.writeSpanFields(arrayUnknown,8,0,arrayUnknownWrite,arrayFields) ||
     arrayIndexEffects.nonCodeSpan(arrayUnknown,8,0,arrayCrossingWrite) ||
     arrayIndexEffects.nonCodeSpan(arrayUnknown,8,-1,arrayInsideWrite) ||
     arrayIndexEffects.nonCodeSpan(arrayUnknown,9,0,arrayInsideWrite) ||
     !arrayIndexEffects.nonCodeSpan(arrayBounded,8,0,arrayUnknownWrite) ||
     !arrayIndexEffects.nonCodeSpan(arrayUnknown,8,0,arrayInsideWrite)) {
    errs()<<"array member extent concealed an unbounded/crossing source index\n";return 1;
  }
  errs()<<"native_array_member_source_index_bounds_and_adjacent_callbacks=pass\n";
  // A raw i8 GEP index is signed even when every unsigned bit pattern fits
  // the array's declared count. -1 reaches the callback before this member;
  // an explicit zero extension or nonnegative source guard preserves data.
  auto *narrowPhysical=StructType::get(add->getType(),ArrayType::get(builder.getInt64Ty(),256));
  auto *narrowObject=new GlobalVariable(intervalModule,narrowPhysical,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(narrowPhysical),"narrow_index_object");
  intervalSource.objectAssumptions[narrowObject]=narrowRecord;
  auto *narrowFunction=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt8Ty()},false),
    GlobalValue::ExternalLinkage,"narrow_index_effect_controls",intervalModule);
  auto *narrowEntry=BasicBlock::Create(context,"entry",narrowFunction);
  auto *narrowInside=BasicBlock::Create(context,"inside",narrowFunction);
  auto *narrowExit=BasicBlock::Create(context,"exit",narrowFunction);
  arrayBuilder.SetInsertPoint(narrowEntry);auto *narrowIndex=narrowFunction->getArg(0);
  auto *narrowAddress=arrayBuilder.CreateInBoundsGEP(narrowPhysical,narrowObject,
    {builder.getInt64(0),builder.getInt32(1),narrowIndex});
  auto *unsignedAddress=arrayBuilder.CreateInBoundsGEP(narrowPhysical,narrowObject,
    {builder.getInt64(0),builder.getInt32(1),arrayBuilder.CreateZExt(narrowIndex,builder.getInt64Ty())});
  auto *narrowWrite=arrayBuilder.CreateStore(builder.getInt64(7),narrowAddress);
  arrayBuilder.CreateCondBr(arrayBuilder.CreateICmpSGE(narrowIndex,builder.getInt8(0)),narrowInside,narrowExit);
  arrayBuilder.SetInsertPoint(narrowInside);
  auto *nonnegativeWrite=arrayBuilder.CreateStore(builder.getInt64(7),narrowAddress);
  arrayBuilder.CreateBr(narrowExit);arrayBuilder.SetInsertPoint(narrowExit);arrayBuilder.CreateRetVoid();
  IndirectAnalysis narrowIndexEffects(intervalSource);
  if(narrowIndexEffects.nonCodeSpan(narrowAddress,8,0,narrowWrite) ||
     !narrowIndexEffects.nonCodeSpan(unsignedAddress,8,0,narrowWrite) ||
     !narrowIndexEffects.nonCodeSpan(narrowAddress,8,0,nonnegativeWrite)) {
    errs()<<"GEP index extension lost negative callback overlap\n";return 1;
  }
  errs()<<"native_array_member_signed_index_extension_and_source_guards=pass\n";
  // The source counter may be widened, with its low bits compared at
  // the backedge. Keep that representation only inside a proven interval.
  intervals.SetInsertPoint(cast<Instruction>(intervalEnd));
  auto *maskedNext=intervals.CreateAnd(intervalNext,builder.getInt32(255));
  cast<ICmpInst>(intervalEnd)->setOperand(0,maskedNext);
  intervals.SetInsertPoint(intervalWrite);
  auto *maskedWide=intervals.CreateAnd(intervalWide,builder.getInt64(255));
  auto *maskedAddress=intervals.CreateGEP(builder.getInt64Ty(),intervalObject,maskedWide);
  if(!below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)) ||
     !intervalEffects.nonCodeAccess(maskedAddress,builder.getInt64Ty(),intervalWrite) ||
     intervalEffects.nonCodeSpan(maskedAddress,9,0,intervalWrite))return 1;
  // A comparison whose two successors coincide proves no condition.
  auto *callerBranch=cast<BranchInst>(callerEntry->getTerminator());
  callerBranch->setSuccessor(1,callerGood);intervalEffects.ranges.erase(intervalCaller);
  if(below11.contains(intervalEffects.integerRange(intervalHelper->getArg(0),false,intervalWrite)))return 1;
  callerBranch->setSuccessor(1,callerExit);intervalEffects.ranges.erase(intervalCaller);
  auto savedScalarInput=intervalSource.sourceInputs.at({intervalCall,intervalHelper});
  intervalSource.sourceInputs.erase({intervalCall,intervalHelper});
  if(below11.contains(intervalEffects.integerRange(intervalHelper->getArg(0),false,intervalWrite)))return 1;
  intervalSource.sourceInputs[{intervalCall,intervalHelper}]=std::move(savedScalarInput);
  // A new unrestricted caller reopens the incoming range and the effect.
  auto *unknownInterval=Function::Create(intervalCaller->getFunctionType(),GlobalValue::ExternalLinkage,
    "unknown_interval_entry",intervalModule);
  intervals.SetInsertPoint(BasicBlock::Create(context,"entry",unknownInterval));
  auto *unknownIntervalCall=intervals.CreateCall(intervalHelper,{unknownInterval->getArg(0)});
  intervalSource.indexSourceInputs(unknownIntervalCall,intervalHelper);intervals.CreateRetVoid();
  if(below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)) ||
     intervalEffects.nonCodeAccess(intervalAddress,builder.getInt64Ty(),intervalWrite) ||
     intervalEffects.nonCodeAccess(maskedAddress,builder.getInt64Ty(),intervalWrite))return 1;
  intervalSource.effectCallers[intervalHelper].pop_back();unknownIntervalCall->eraseFromParent();
  // External/address-taken definitions cannot inherit a closed caller set.
  intervalHelper->setLinkage(GlobalValue::ExternalLinkage);
  if(below11.contains(intervalEffects.integerRange(intervalHelper->getArg(0),false,intervalWrite)))return 1;
  intervalHelper->setLinkage(GlobalValue::InternalLinkage);
  auto *intervalEscape=new GlobalVariable(intervalModule,intervalHelper->getType(),false,
    GlobalValue::InternalLinkage,intervalHelper,"address_taken_interval");
  if(below11.contains(intervalEffects.integerRange(intervalHelper->getArg(0),false,intervalWrite)))return 1;
  intervalEscape->eraseFromParent();
  // An endpoint seed and a skipped endpoint do not satisfy the induction.
  intervals.SetInsertPoint(callerGood->getTerminator());
  auto *endpointCall=intervals.CreateCall(intervalHelper,{builder.getInt32(11)});
  intervalSource.indexSourceInputs(endpointCall,intervalHelper);
  if(below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)))return 1;
  intervalSource.effectCallers[intervalHelper].pop_back();endpointCall->eraseFromParent();
  auto *negativeCall=intervals.CreateCall(intervalHelper,{builder.getInt32(-1)});
  intervalSource.indexSourceInputs(negativeCall,intervalHelper);
  if(below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)))return 1;
  intervalSource.effectCallers[intervalHelper].pop_back();negativeCall->eraseFromParent();

  cast<BinaryOperator>(intervalNext)->setOperand(1,builder.getInt32(2));
  if(below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)))return 1;
  cast<BinaryOperator>(intervalNext)->setOperand(1,builder.getInt32(1));
  cast<BinaryOperator>(maskedNext)->setOperand(1,builder.getInt32(10));
  if(below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)))return 1;
  cast<BinaryOperator>(maskedNext)->setOperand(1,builder.getInt32(255));
  if(!below11.contains(intervalEffects.integerRange(intervalIndex,false,intervalWrite)) ||
     verifyModule(intervalModule,&errs()))return 1;
  outs()<<"Closed private scalar inputs and guarded unit induction retain bounded native effects; public, address-taken, unknown inputs, endpoint seeds, skipped endpoints and callback crossings refused: pass\n";

  {
    Module constraints("unused_operand_effects",context);
    constraints.setDataLayout(module->getDataLayout());
    constraints.setTargetTriple("x86_64-pc-linux-gnu");
    auto *word=Type::getInt64Ty(context);
    auto *pointer=PointerType::getUnqual(context);
    auto *physical=StructType::get(word,pointer);
    auto *object=new GlobalVariable(constraints,physical,false,GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(physical),"constraint_storage");
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),false),
      GlobalValue::InternalLinkage,"constraint_effects",constraints);
    IRBuilder<> outputs(BasicBlock::Create(context,"entry",owner));
    Analysis native(constraints,argv[2],false);
    int integer=btf__add_int(native.btf.data,"constraint_word",8,0);
    int prototype=btf__add_func_proto(native.btf.data,integer);
    int callback=btf__add_ptr(native.btf.data,prototype);
    int record=btf__add_struct(native.btf.data,"constraint_record",16);
    if(integer<0 || prototype<0 || callback<0 || record<0 ||
       btf__add_field(native.btf.data,"data",integer,0,0)<0 ||
       btf__add_field(native.btf.data,"callback",callback,64,0)<0)return 2;
    native.objectAssumptions[object]=record;
    IndirectAnalysis effect(native);
    auto emit=[&](StringRef code,Value *destination,bool element=true) {
      auto *assembly=InlineAsm::get(FunctionType::get(outputs.getVoidTy(),{pointer,word},false),
        code,"=*rm,0,~{memory},~{dirflag},~{fpsr},~{flags}",true);
      auto *call=outputs.CreateCall(assembly,{destination,outputs.getInt64(0)});
      if(element)call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
      return call;
    };
    auto *data=outputs.CreateStructGEP(physical,object,0);
    auto *slot=outputs.CreateStructGEP(physical,object,1);
    auto *empty=emit("",data),*nop=emit("nop",data),*code=emit("",slot);
    auto *missing=emit("",data,false);
    auto *referenced=emit("movq $1, $0",data);
    auto *implicit=emit("movq %rax, (%rbx)",data);
    auto *past=emit("",outputs.CreateGEP(outputs.getInt8Ty(),object,outputs.getInt64(16)));
    auto before=std::string();raw_string_ostream beforeStream(before);constraints.print(beforeStream,nullptr);
    if(effect.callEffects(empty).writes || effect.callEffects(nop).writes ||
       !effect.callEffects(code).writes || !effect.callEffects(past).writes ||
       effect.unusedOperandAssembly(missing) || effect.unusedOperandAssembly(referenced) ||
       effect.unusedOperandAssembly(implicit))return 1;
    auto footprint=effect.unusedOperandAssembly(code);
    if(!footprint || footprint->accesses.size()!=1 || footprint->accesses[0].address!=slot ||
       footprint->accesses[0].bytes!=8 || !footprint->accesses[0].writes)return 1;
    json::Object codeWrite,overrunWrite;
    if(!effect.scopeAssemblyWrite(code,codeWrite) || effect.scopeAssemblyWrite(past,overrunWrite) ||
       !effect.fields.count({unsigned(record),1}) ||
       !effect.fields.at({unsigned(record),1}).unknown.count("unresolved_field_write"))return 1;
    auto after=std::string();raw_string_ostream afterStream(after);constraints.print(afterStream,nullptr);
    if(before!=after)return 1;
    missing->eraseFromParent();outputs.CreateRetVoid();
    if(verifyModule(constraints,&errs()))return 1;
    outs()<<"Unused mixed operands retain complete output spills: data/decoded NOP accepted; callbacks, overruns, missing widths, operand references and implicit memory remain protected; IR unchanged: pass\n";
  }

  {
    Module carriers("wrapped_code_carriers",context);
    carriers.setDataLayout(module->getDataLayout());
    carriers.setTargetTriple("x86_64-pc-linux-gnu");
    auto *signature=FunctionType::get(Type::getVoidTy(context),
      {PointerType::get(context,0),Type::getInt64Ty(context)},false);
    auto *writer=Function::Create(signature,GlobalValue::ExternalLinkage,"wrapped_callback_source",carriers);
    IRBuilder<> build(BasicBlock::Create(context,"entry",writer));
    auto *layout=StructType::get(build.getInt64Ty(),build.getInt64Ty(),build.getInt64Ty());
    auto *object=new GlobalVariable(carriers,layout,false,GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(layout),"wrapped_callback_destination");
    auto *address=build.CreateGEP(layout,object,{writer->getArg(1),build.getInt32(0)});
    auto *encoded=build.CreatePtrToInt(writer->getArg(0),build.getInt64Ty());
    auto *stored=build.CreateStore(encoded,address);auto *end=build.CreateRetVoid();
    Analysis native(carriers,argv[2],false);
    int word=btf__add_int(native.btf.data,"wrapped_carrier_word",8,0);
    int record=btf__add_struct(native.btf.data,"wrapped_carrier_record",24);
    if(word<0 || record<0 || btf__add_field(native.btf.data,"a",word,0,0)<0 ||
       btf__add_field(native.btf.data,"b",word,64,0)<0 ||
       btf__add_field(native.btf.data,"c",word,128,0)<0)return 2;
    int callbackProto=btf__add_func_proto(native.btf.data,0);
    int callbackPointer=btf__add_ptr(native.btf.data,callbackProto);
    int writerProto=btf__add_func_proto(native.btf.data,0);
    if(callbackProto<0 || callbackPointer<0 || writerProto<0 ||
       btf__add_func_param(native.btf.data,"callback",callbackPointer)<0 ||
       btf__add_func_param(native.btf.data,"index",word)<0)return 2;
    int writerFunction=btf__add_func(native.btf.data,"wrapped_callback_source",BTF_FUNC_GLOBAL,writerProto);
    if(writerFunction<0)return 2;
    native.btf.index[{BTF_KIND_FUNC,"wrapped_callback_source"}].push_back(writerFunction);
    uint32_t bytes=0;auto *raw=btf__raw_data(native.btf.data,&bytes);if(!raw)return 2;
    std::error_code error;auto path=std::string(argv[2])+".wrapped-carriers.btf";
    raw_fd_ostream output(path,error);if(error)return 2;
    output.write(static_cast<const char *>(raw),bytes);output.close();
    native.sourceTypes=std::make_unique<ImageTypes>(path.c_str(),carriers.getDataLayout());
    native.sourceStorage[object]={unsigned(record),0};
    native.prototypes.clear();
    if(native.objectType(writer->getArg(0))!=unsigned(callbackProto) ||
       IndirectAnalysis::codeValue(encoded)){errs()<<"wrapped callable source identity failed\n";return 1;}
    IndirectAnalysis storeEffects(native);
    if(!storeEffects.sourceCodeValue(encoded) || !storeEffects.erasedCodeRecords.count(record) ||
       storeEffects.nonCodeSpan(address,8,0,stored)){errs()<<"wrapped callable store protection failed\n";return 1;}
    stored->eraseFromParent();build.SetInsertPoint(end);
    auto *assembly=InlineAsm::get(FunctionType::get(build.getVoidTy(),
      {build.getPtrTy(),build.getInt64Ty()},false),"movq $1,$0","=*m,r,~{memory}",true);
    auto *call=build.CreateCall(assembly,{address,encoded});
    call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,build.getInt64Ty()));
    IndirectAnalysis assemblyEffects(native);
    auto span=assemblyEffects.resolvedAssembly(call);
    if(!span || span->accesses.size()!=1 || !span->accesses[0].resolved ||
       !span->accesses[0].writes || span->accesses[0].bytes!=8 ||
       !assemblyEffects.erasedCodeRecords.count(record) ||
       assemblyEffects.nonCodeSpan(address,8,0,call) ||
       !assemblyEffects.callEffects(call).writes || verifyModule(carriers,&errs())){errs()<<"wrapped callable assembly protection failed: "<<bool(span)<<" "<<(span?span->accesses.size():0)<<" "<<assemblyEffects.erasedCodeRecords.count(record)<<"\n";return 1;}
    // A literal encoded function is protected by the same assembly rule.
    call->setArgOperand(1,build.CreatePtrToInt(writer,build.getInt64Ty()));
    IndirectAnalysis literalEffects(native);
    if(!literalEffects.erasedCodeRecords.count(record) ||
       !literalEffects.callEffects(call).writes || verifyModule(carriers,&errs())){errs()<<"wrapped literal assembly protection failed\n";return 1;}
    call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),
      "movq $1,8($0)","=*m,r,~{memory}",true));
    IndirectAnalysis displacedEffects(native);auto displaced=displacedEffects.resolvedAssembly(call);
    if(!displaced || displaced->accesses.size()!=1 || displaced->accesses[0].offset!=8 ||
       !displacedEffects.erasedCodeRecords.count(record) ||
       !displacedEffects.callEffects(call).writes || verifyModule(carriers,&errs())) {
      errs()<<"wrapped displaced assembly code protection failed\n";return 1;
    }
    outs()<<"Wrapped erased stores and assembly outputs retain native callback formals, literal code values and instruction displacements: pass\n";
  }
  {
    Module choices("finite-native-fields",context);choices.setDataLayout(module->getDataLayout());
    choices.setTargetTriple(module->getTargetTriple());Analysis native(choices,argv[2],false);
    int word=btf__add_int(native.btf.data,"finite_field_word",8,0);
    unsigned node=btf__type_cnt(native.btf.data)+1;
    int pointer=btf__add_ptr(native.btf.data,node);
    int record=btf__add_struct(native.btf.data,"finite_field_node",24);
    if(word<0 || pointer<0 || record!=int(node) ||
       btf__add_field(native.btf.data,"bits",word,0,0)<0 ||
       btf__add_field(native.btf.data,"left",pointer,64,0)<0 ||
       btf__add_field(native.btf.data,"right",pointer,128,0)<0)return 2;
    int other=btf__add_struct(native.btf.data,"finite_field_other",8);
    if(other<0 || btf__add_field(native.btf.data,"value",word,0,0)<0)return 2;
    int different=btf__add_ptr(native.btf.data,other);
    int table=btf__add_struct(native.btf.data,"finite_field_table",32);
    if(different<0 || table<0 || btf__add_field(native.btf.data,"a",pointer,0,0)<0 ||
       btf__add_field(native.btf.data,"b",pointer,64,0)<0 ||
       btf__add_field(native.btf.data,"other",different,128,0)<0 ||
       btf__add_field(native.btf.data,"scalar",word,192,0)<0)return 2;
    IRBuilder<> build(context);
    auto *physical=StructType::get(context,{build.getPtrTy(),build.getPtrTy(),build.getPtrTy(),build.getInt64Ty()});
    auto *object=new GlobalVariable(choices,physical,false,GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(physical),"finite_field_object");
    native.sourceStorage[object]={unsigned(table),0};
    auto *f=Function::Create(FunctionType::get(build.getVoidTy(),{build.getInt1Ty(),build.getInt64Ty()},false),
      GlobalValue::InternalLinkage,"finite_field_choices",choices);
    f->getArg(0)->addAttr(Attribute::NoUndef);
    build.SetInsertPoint(BasicBlock::Create(context,"entry",f));
    auto load=[&](Value *index) {
      auto *address=build.CreateGEP(build.getInt8Ty(),object,index);
      return build.CreateLoad(build.getPtrTy(),address);
    };
    auto *selected=build.CreateSelect(f->getArg(0),build.getInt64(0),build.getInt64(8));
    auto *same=load(selected),*frozen=load(build.CreateFreeze(selected));
    if(native.objectType(same)!=node || native.objectType(frozen)!=node ||
       native.addressField(same->getPointerOperand()).first)return 1;
    for(int64_t offset:std::initializer_list<int64_t>{-8,4,16,24,32,INT64_MAX}) {
      auto *mixed=load(build.CreateSelect(f->getArg(0),build.getInt64(0),build.getInt64(offset)));
      if(native.objectType(mixed)){errs()<<"finite native field refusal failed at "<<offset<<"\n";return 1;}
    }
    if(native.objectType(load(f->getArg(1))) ||
       native.objectType(load(build.CreateAdd(selected,f->getArg(1)))))return 1;
    build.CreateRetVoid();
    // Freezing a possibly poison select result can choose any integer, not
    // merely one of its finite arms. Freeze the condition instead to retain
    // those arms, or require a defined operand before traversing a freeze.
    auto *undefined=Function::Create(FunctionType::get(build.getVoidTy(),{build.getInt1Ty()},false),
      GlobalValue::InternalLinkage,"finite_field_poison_condition",choices);
    build.SetInsertPoint(BasicBlock::Create(context,"entry",undefined));
    auto *unsafe=build.CreateSelect(undefined->getArg(0),build.getInt64(0),build.getInt64(8));
    auto *unsafeLoad=load(build.CreateFreeze(unsafe));
    auto *safe=build.CreateSelect(build.CreateFreeze(undefined->getArg(0)),build.getInt64(0),build.getInt64(8));
    auto *safeLoad=load(build.CreateFreeze(safe));
    if(native.objectType(unsafeLoad) || native.objectType(safeLoad)!=node) {
      errs()<<"frozen poison selector supplied a finite native field set\n";return 1;
    }
    build.CreateRetVoid();
    auto *cycle=Function::Create(FunctionType::get(build.getVoidTy(),{build.getInt1Ty()},false),
      GlobalValue::InternalLinkage,"finite_field_cycle",choices);
    auto *entry=BasicBlock::Create(context,"entry",cycle),*header=BasicBlock::Create(context,"header",cycle);
    auto *back=BasicBlock::Create(context,"back",cycle),*exit=BasicBlock::Create(context,"exit",cycle);
    build.SetInsertPoint(entry);auto *seed=build.CreateLoad(build.getPtrTy(),object);build.CreateBr(header);
    build.SetInsertPoint(header);auto *phi=build.CreatePHI(build.getPtrTy(),2);
    auto *offset=build.CreateSelect(cycle->getArg(0),build.getInt64(8),build.getInt64(16));
    auto *next=build.CreateLoad(build.getPtrTy(),build.CreateGEP(build.getInt8Ty(),phi,offset));
    build.CreateCondBr(cycle->getArg(0),back,exit);
    build.SetInsertPoint(back);build.CreateBr(header);phi->addIncoming(seed,entry);phi->addIncoming(next,back);
    build.SetInsertPoint(exit);build.CreateRetVoid();
    if(native.objectType(phi)!=node || native.objectType(next)!=node ||
       native.addressField(next->getPointerOperand()).first || verifyModule(choices,&errs()))return 1;
    // Remove the independent seed: a pointer cycle alone supplies no type.
    phi->setIncomingValue(0,UndefValue::get(build.getPtrTy()));
    if(native.objectType(phi) || native.objectType(next))return 1;
    outs()<<"Finite native pointer fields retain only common pointees; possibly poison frozen selectors, mixed/unaligned/scalar/unknown/overrun fields and seedless cycles refuse: pass\n";
  }

  // A private caller's scalar input can make one destination path infeasible.
  // Retain the caller on every other path and every feasible callback overlay.
  {
    Module guards("private_caller_span_guards",context);guards.setDataLayout(module->getDataLayout());
    IRBuilder<> build(context);
    auto buffer=[&](StringRef name,unsigned bytes) {
      auto *physical=ArrayType::get(build.getInt8Ty(),bytes);
      return new GlobalVariable(guards,physical,false,GlobalValue::InternalLinkage,
        ConstantAggregateZero::get(physical),name);
    };
    auto *small=buffer("small_buffer",8),*large=buffer("large_buffer",16);
    auto *helper=Function::Create(FunctionType::get(build.getVoidTy(),{build.getPtrTy(),build.getInt32Ty()},false),
      GlobalValue::InternalLinkage,"conditional_span",guards);
    auto *entry=BasicBlock::Create(context,"entry",helper),*near=BasicBlock::Create(context,"near",helper),
         *far=BasicBlock::Create(context,"far",helper),*join=BasicBlock::Create(context,"join",helper);
    build.SetInsertPoint(entry);
    auto *shift=cast<BinaryOperator>(build.CreateLShr(helper->getArg(1),build.getInt32(8)));
    auto *condition=build.CreateICmpULT(shift,build.getInt32(1));
    auto *branch=build.CreateCondBr(condition,near,far);
    build.SetInsertPoint(near);build.CreateBr(join);
    build.SetInsertPoint(far);
    auto *advanced=build.CreateGEP(build.getInt8Ty(),helper->getArg(0),build.getInt64(8));
    auto *farStore=build.CreateStore(build.getInt64(0),advanced);build.CreateBr(join);
    build.SetInsertPoint(join);
    auto *merged=build.CreatePHI(build.getPtrTy(),2);
    merged->addIncoming(helper->getArg(0),near);merged->addIncoming(advanced,far);
    auto *joinStore=build.CreateStore(build.getInt64(0),merged);build.CreateRetVoid();
    auto *cyclic=Function::Create(helper->getFunctionType(),GlobalValue::InternalLinkage,"changing_selector",guards);
    auto *seed=BasicBlock::Create(context,"seed",cyclic),*loop=BasicBlock::Create(context,"loop",cyclic),
         *next=BasicBlock::Create(context,"next",cyclic),*exit=BasicBlock::Create(context,"exit",cyclic);
    build.SetInsertPoint(seed);build.CreateBr(loop);
    build.SetInsertPoint(loop);auto *counter=build.CreatePHI(build.getInt32Ty(),2);
    counter->addIncoming(cyclic->getArg(1),seed);
    build.CreateCondBr(build.CreateICmpULT(counter,build.getInt32(256)),next,exit);
    build.SetInsertPoint(next);auto *step=build.CreateAdd(counter,build.getInt32(256));
    counter->addIncoming(step,next);build.CreateBr(loop);
    build.SetInsertPoint(exit);auto *cyclicAddress=build.CreateGEP(build.getInt8Ty(),cyclic->getArg(0),build.getInt64(8));
    auto *cyclicStore=build.CreateStore(build.getInt64(0),cyclicAddress);build.CreateRetVoid();
    auto *caller=Function::Create(FunctionType::get(build.getVoidTy(),{build.getInt8Ty(),build.getInt32Ty()},false),
      GlobalValue::ExternalLinkage,"conditional_span_inputs",guards);
    build.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    auto *bounded=build.CreateZExt(caller->getArg(0),build.getInt32Ty());
    auto *smallCall=build.CreateCall(helper,{small,bounded});
    auto *largeCall=build.CreateCall(helper,{large,caller->getArg(1)});
    build.CreateCall(cyclic,{small,bounded});build.CreateRetVoid();
    Analysis native(guards,argv[2],false);
    int byte=btf__add_int(native.btf.data,"guard_byte",1,0),word=btf__add_int(native.btf.data,"guard_word",8,0);
    int smallType=btf__add_array(native.btf.data,byte,byte,8),largeType=btf__add_array(native.btf.data,byte,byte,16);
    int code=btf__add_ptr(native.btf.data,native.prototype(module->getFunction("target_add")));
    int overlay=btf__add_struct(native.btf.data,"guard_callback_overlay",16);
    if(byte<0 || word<0 || smallType<0 || largeType<0 || code<0 || overlay<0 ||
       btf__add_field(native.btf.data,"data",word,0,0)<0 ||
       btf__add_field(native.btf.data,"run",code,64,0)<0)return 2;
    native.sourceStorage[small]={unsigned(smallType),0};native.sourceStorage[large]={unsigned(largeType),0};
    auto check=[&](StringRef label,bool expected) {
      IndirectAnalysis effects(native);
      bool direct=effects.nonCodeSpan(advanced,8,0,farStore),joined=effects.nonCodeSpan(merged,8,0,joinStore);
      if(direct!=expected || joined!=expected) {
        errs()<<"Private caller path control failed: "<<label<<" direct="<<direct<<" joined="<<joined<<"\n";return false;
      }
      return true;
    };
    if(!check("bounded small input",true))return 1;
    // Analysis retains the pre-lowering actuals, including redirected calls.
    // Keep this deliberate source mutation consistent with that snapshot.
    smallCall->setArgOperand(1,caller->getArg(1));
    native.sourceInputs[{smallCall,helper}][1]=caller->getArg(1);
    if(!check("unknown small input",false))return 1;
    smallCall->setArgOperand(1,bounded);
    native.sourceInputs[{smallCall,helper}][1]=bounded;
    // Use an actual native callback object, then an alternative native effect
    // domain. An unrelated cast view of a byte array is not its storage type.
    native.sourceStorage[large]={unsigned(overlay),0};
    if(!check("feasible callback storage",false))return 1;
    {
      IndirectAnalysis effects(native);std::set<IndirectAnalysis::Field> affected;
      if(!effects.writeSpanFields(advanced,8,0,farStore,affected) ||
         affected!=std::set<IndirectAnalysis::Field>{{unsigned(overlay),1}})return 1;
    }
    native.sourceStorage[large]={unsigned(largeType),0};
    native.effectSourceViews[large].push_back({large,0,unsigned(overlay),{cast<Instruction>(bounded)}});
    if(!check("callback effect alternative",false))return 1;
    native.effectSourceViews[large].clear();
    helper->setLinkage(GlobalValue::ExternalLinkage);
    if(!check("public input",false))return 1;
    helper->setLinkage(GlobalValue::InternalLinkage);
    auto *escaped=new GlobalVariable(guards,build.getPtrTy(),false,GlobalValue::ExternalLinkage,helper,"escaped_guarded_helper");
    if(!check("escaped input",false))return 1;
    escaped->eraseFromParent();
    build.SetInsertPoint(shift);auto *frozen=build.CreateFreeze(helper->getArg(1));shift->setOperand(0,frozen);
    if(!check("frozen selector",false))return 1;
    shift->setOperand(0,helper->getArg(1));cast<Instruction>(frozen)->eraseFromParent();
    build.SetInsertPoint(branch);
    auto *pointerCondition=build.CreateICmpNE(helper->getArg(0),ConstantPointerNull::get(build.getPtrTy()));
    branch->setCondition(pointerCondition);
    if(!check("pointer comparison",false))return 1;
    branch->setCondition(condition);cast<Instruction>(pointerCondition)->eraseFromParent();
    IndirectAnalysis cyclicEffects(native);
    if(!check("restored private source",true) ||
       cyclicEffects.nonCodeSpan(cyclicAddress,8,0,cyclicStore) || verifyModule(guards,&errs()))return 1;
    outs()<<"Private caller paths retain bounded scalar/CFG correlations for direct and PHI spans; unknown, public, escaped, frozen, pointer and feasible callback inputs refuse: pass\n";
  }

  // An available private helper can return an exact projection of a passed
  // object. The projection retains the actual object's full storage domain.
  {
    Module returns("returned_argument_spans",context);returns.setDataLayout(module->getDataLayout());
    IRBuilder<> build(context);
    auto *physical=StructType::get(context,{build.getInt64Ty(),build.getInt64Ty(),
                                          build.getInt64Ty(),build.getPtrTy()});
    auto *object=new GlobalVariable(returns,physical,false,GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(physical),"returned_storage");
    auto helper=[&](StringRef name,int64_t offset,bool mixed=false,bool frozen=false) {
      auto *f=Function::Create(FunctionType::get(build.getPtrTy(),{build.getPtrTy(),build.getInt1Ty()},false),
        GlobalValue::InternalLinkage,name,returns);
      build.SetInsertPoint(BasicBlock::Create(context,"entry",f));
      Value *value=build.CreateGEP(build.getInt8Ty(),f->getArg(0),build.getInt64(offset));
      if(mixed)value=build.CreateSelect(f->getArg(1),value,
        build.CreateGEP(build.getInt8Ty(),f->getArg(0),build.getInt64(offset+8)));
      if(frozen)value=build.CreateFreeze(value);
      if(name=="writing_return")build.CreateStore(ConstantPointerNull::get(build.getPtrTy()),
        build.CreateGEP(build.getInt8Ty(),object,build.getInt64(24)));
      build.CreateRet(value);return f;
    };
    auto *data=helper("data_return",8),*code=helper("code_return",24);
    auto *past=helper("past_return",32),*negative=helper("negative_return",-8);
    auto *mixed=helper("mixed_return",8,true),*frozen=helper("frozen_return",8,false,true);
    auto *writing=helper("writing_return",8),*viewed=helper("viewed_return",8),*publicHelper=helper("public_return",8);
    publicHelper->setLinkage(GlobalValue::ExternalLinkage);
    auto exits=[&](StringRef name,int64_t secondOffset) {
      auto *f=Function::Create(data->getFunctionType(),GlobalValue::InternalLinkage,name,returns);
      auto *entry=BasicBlock::Create(context,"entry",f),*left=BasicBlock::Create(context,"left",f),
           *right=BasicBlock::Create(context,"right",f);
      build.SetInsertPoint(entry);build.CreateCondBr(f->getArg(1),left,right);
      build.SetInsertPoint(left);build.CreateRet(build.CreateGEP(build.getInt8Ty(),f->getArg(0),build.getInt64(8)));
      build.SetInsertPoint(right);build.CreateRet(build.CreateGEP(build.getInt8Ty(),f->getArg(0),build.getInt64(secondOffset)));
      return f;
    };
    auto *sameExits=exits("same_exits",8),*differentExits=exits("different_exits",16);
    auto *caller=Function::Create(FunctionType::get(build.getVoidTy(),{build.getPtrTy()},false),
      GlobalValue::ExternalLinkage,"returned_span_caller",returns);
    build.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    auto call=[&](Function *f,Value *actual=nullptr) {
      return build.CreateCall(f,{actual ? actual : object,build.getFalse()});
    };
    auto *positive=call(data),*callback=call(code),*overrun=call(past);
    auto *before=call(negative),*back=call(negative,
      build.CreateGEP(build.getInt8Ty(),object,build.getInt64(8)));
    auto *ambiguous=call(mixed),*poison=call(frozen),*publicCall=call(publicHelper);
    auto *open=call(data,caller->getArg(0)),*writer=call(writing),*returnView=call(viewed);
    auto *copied=call(data),*small=call(data),*overlay=call(data);
    auto *allExits=call(sameExits),*changedExit=call(differentExits);
    auto *use=build.CreateStore(build.getInt64(0),positive);build.CreateRetVoid();
    Analysis native(returns,argv[2],false);
    int word=btf__add_int(native.btf.data,"returned_word",8,0);
    int functionPointer=btf__add_ptr(native.btf.data,source.prototype(module->getFunction("target_add")));
    int record=btf__add_struct(native.btf.data,"returned_record",32);
    if(word<0 || functionPointer<0 || record<0 ||
       btf__add_field(native.btf.data,"a",word,0,0)<0 ||
       btf__add_field(native.btf.data,"b",word,64,0)<0 ||
       btf__add_field(native.btf.data,"c",word,128,0)<0 ||
       btf__add_field(native.btf.data,"run",functionPointer,192,0)<0)return 2;
    int shortRecord=btf__add_struct(native.btf.data,"returned_short",8);
    if(shortRecord<0 || btf__add_field(native.btf.data,"word",word,0,0)<0)return 2;
    int callbackRecord=btf__add_struct(native.btf.data,"returned_overlay",8);
    if(callbackRecord<0 || btf__add_field(native.btf.data,"run",functionPointer,0,0)<0)return 2;
    native.sourceStorage[object]={unsigned(record),0};
    IndirectAnalysis effects(native);
    auto accepted=[&](CallBase *c,int64_t offset=0) {return effects.nonCodeSpan(c,8,offset,use);};
    auto check=[&](StringRef label,bool condition) {
      if(!condition)errs()<<"Returned argument span control failed: "<<label<<"\n";
      return condition;
    };
    if(!check("data",accepted(positive)) || !check("backward",accepted(back)) ||
       !check("other writes",accepted(writer)) || !check("callback",!accepted(callback)) ||
       !check("overrun",!accepted(overrun)) || !check("before object",!accepted(before)) ||
       !check("ambiguous",!accepted(ambiguous)) || !check("frozen",!accepted(poison)) ||
       !check("public callee",!accepted(publicCall)) || !check("open input",!accepted(open)) ||
       !check("all exits",accepted(allExits)) || !check("different exits",!accepted(changedExit)))return 1;
    std::set<IndirectAnalysis::Field> affected;
    if(!check("callback field",effects.writeSpanFields(callback,8,0,use,affected) &&
       affected==std::set<IndirectAnalysis::Field>{{unsigned(record),3}}))return 1;
    copied->addParamAttr(0,Attribute::getWithByValType(context,physical));
    if(!check("copied input",!accepted(copied)))return 1;
    copied->removeParamAttr(0,Attribute::ByVal);
    native.sourceViews[small].push_back({small,0,unsigned(shortRecord),{small}});
    native.sourceViews[overlay].push_back({overlay,0,unsigned(callbackRecord),{overlay}});
    auto *ret=cast<ReturnInst>(viewed->getEntryBlock().getTerminator());
    auto *returned=ret->getReturnValue();
    native.sourceViews[returned].push_back({returned,0,unsigned(callbackRecord),{cast<Instruction>(returned)}});
    if(!check("short view",!accepted(small,8)) || !check("result overlay",!accepted(overlay)) ||
       !check("callee overlay",!accepted(returnView)) || !check("overflow",!accepted(positive,INT64_MAX)))return 1;
    effects.erasedCodeObjects.insert(data->getArg(0));
    if(!check("erased callee storage",!accepted(positive)))return 1;
    effects.erasedCodeObjects.erase(data->getArg(0));
    effects.discover();
    auto field=effects.fields.find({unsigned(record),3});
    if(!check("retained writer",field!=effects.fields.end() && field->second.writers.count(writing)) ||
       !check("LLVM module",!verifyModule(returns,&errs())))return 1;
    outs()<<"Returned argument spans retain exact offsets and actual parent storage; callback/overrun/ambiguous/frozen/public/copied inputs refuse and other callee writes remain: pass\n";
  }

  // Ops callbacks retain their source result type without acquiring a target
  // set, return capability or write authority. Embedded records require the
  // exact source byte displacement and one complete nominal source projection.
  for(StringRef mode:{"field","formal","cycle","equivalent-prefix","wrong-argument","wrong-result","variadic",
                       "bundle","untyped","freeze","wrong-layout","stride","ambiguous"}) {
    Module results("callback_object_results",context);results.setDataLayout(module->getDataLayout());
    results.setTargetTriple("x86_64-pc-linux-gnu");IRBuilder<> build(context);
    auto *pointer=build.getPtrTy();auto *word=build.getInt64Ty();
    auto *child=cast<StructType>(add->getValueType());
    auto *parent=StructType::get(context,{word,child});
    auto *physical=mode=="wrong-layout" ? StructType::get(context,{word,word,child}) :
      mode=="equivalent-prefix" ? StructType::get(context,{build.getInt32Ty(),build.getInt32Ty(),child}) : parent;
    auto *factory=Function::Create(FunctionType::get(pointer,{pointer},false),GlobalValue::ExternalLinkage,
      "result_factory",results);
    auto *opsType=StructType::get(context,ArrayRef<Type *>{pointer});
    auto *ops=new GlobalVariable(results,opsType,false,GlobalValue::InternalLinkage,
      ConstantStruct::get(opsType,{factory}),"result_ops");
    auto *caller=Function::Create(FunctionType::get(build.getVoidTy(),{pointer,pointer,build.getInt1Ty()},false),
      GlobalValue::ExternalLinkage,"result_caller",results);
    auto *entry=BasicBlock::Create(context,"entry",caller);build.SetInsertPoint(entry);
    Value *callee=mode=="formal" || mode=="untyped" ? (Value *)caller->getArg(0) : build.CreateLoad(pointer,ops);
    if(mode=="freeze")callee=build.CreateFreeze(callee);
    PHINode *input=nullptr;BasicBlock *loop=nullptr;
    if(mode=="cycle") {
      loop=BasicBlock::Create(context,"loop",caller);build.CreateBr(loop);build.SetInsertPoint(loop);
      input=build.CreatePHI(pointer,2);input->addIncoming(caller->getArg(1),entry);
    }
    auto *returnType=mode=="wrong-result" ? (Type *)word : (Type *)pointer;
    auto *argumentType=mode=="wrong-argument" ? (Type *)build.getInt32Ty() : (Type *)pointer;
    auto *signature=FunctionType::get(returnType,{argumentType},mode=="variadic");
    Value *argument=mode=="wrong-argument" ? (Value *)build.getInt32(0) : input ? (Value *)input : caller->getArg(1);
    SmallVector<OperandBundleDef,1> bundles;
    if(mode=="bundle")bundles.emplace_back("deopt",ArrayRef<Value *>{});
    auto *call=build.CreateCall(signature,callee,{argument},bundles);
    Value *projection=call;
    if(returnType->isPointerTy())
      projection=build.CreateGEP(physical,call,{build.getInt64(mode=="stride" ? 1 : 0),build.getInt32(physical->getNumElements()-1)});
    if(input) {
      auto *finish=BasicBlock::Create(context,"finish",caller);
      input->addIncoming(projection,loop);build.CreateCondBr(caller->getArg(2),loop,finish);build.SetInsertPoint(finish);
    }
    build.CreateRetVoid();Analysis native(results,argv[2],false);
    int integer=btf__add_int(native.btf.data,"result_word",8,0);
    int container=btf__add_struct(native.btf.data,"result_parent",16);
    if(integer<0 || container<0 || btf__add_field(native.btf.data,"prefix",integer,0,0)<0 ||
       btf__add_field(native.btf.data,"child",expected,64,0)<0)return 2;
    int resultPointer=btf__add_ptr(native.btf.data,container),childPointer=btf__add_ptr(native.btf.data,expected);
    int callback=btf__add_func_proto(native.btf.data,resultPointer);
    if(resultPointer<0 || childPointer<0 || callback<0 ||
       btf__add_func_param(native.btf.data,"input",childPointer)<0)return 2;
    int callbackPointer=btf__add_ptr(native.btf.data,callback);
    int operation=btf__add_struct(native.btf.data,"result_operations",8);
    if(callbackPointer<0 || operation<0 || btf__add_field(native.btf.data,"make",callbackPointer,0,0)<0)return 2;
    int boolean=btf__add_int(native.btf.data,"result_bool",1,BTF_INT_BOOL),owner=btf__add_func_proto(native.btf.data,0);
    if(owner<0 || boolean<0 || btf__add_func_param(native.btf.data,"make",callbackPointer)<0 ||
       btf__add_func_param(native.btf.data,"input",childPointer)<0 ||
       btf__add_func_param(native.btf.data,"condition",boolean)<0)return 2;
    native.prototypes[factory]=callback;native.prototypes[caller]=mode=="untyped" ? 0 : unsigned(owner);
    native.sourceStorage[ops]={unsigned(operation),0};
    if(mode=="ambiguous") {
      int other=btf__add_struct(native.btf.data,"result_other_child",8);
      auto *layout=native.btf.type(expected);auto member=btf_members(layout)[0];
      if(other<0 || btf__add_field(native.btf.data,"run",member.type,0,0)<0)return 2;
      int overlay=btf__add_union(native.btf.data,"result_overlay",8);
      if(overlay<0 ||
         btf__add_field(native.btf.data,"first",expected,0,0)<0 ||
         btf__add_field(native.btf.data,"second",other,0,0)<0)return 2;
      // Refresh the callback result as a source parent with two nominal
      // records at its selected byte offset, both with the same layout.
      int ambiguous=btf__add_struct(native.btf.data,"result_ambiguous_parent",16);
      if(ambiguous<0 || btf__add_field(native.btf.data,"prefix",integer,0,0)<0 ||
         btf__add_field(native.btf.data,"child",overlay,64,0)<0)return 2;
      int ambiguousPointer=btf__add_ptr(native.btf.data,ambiguous);
      int replacement=btf__add_func_proto(native.btf.data,ambiguousPointer);
      if(ambiguousPointer<0 || replacement<0 || btf__add_func_param(native.btf.data,"input",childPointer)<0)return 2;
      native.prototypes[factory]=replacement;
      // The loaded slot uses the same replacement callback prototype.
      int replacementPointer=btf__add_ptr(native.btf.data,replacement);
      int replacementOps=btf__add_struct(native.btf.data,"result_ambiguous_ops",8);
      if(replacementPointer<0 || replacementOps<0 ||
         btf__add_field(native.btf.data,"make",replacementPointer,0,0)<0)return 2;
      native.sourceStorage[ops]={unsigned(replacementOps),0};
    }
    uint32_t size=0;auto *raw=btf__raw_data(native.btf.data,&size);
    auto path=std::string(argv[2])+".call-results.btf";std::error_code error;
    raw_fd_ostream output(path,error);if(error || !raw)return 2;
    output.write(static_cast<const char *>(raw),size);output.close();
    native.sourceTypes=std::make_unique<ImageTypes>(path.c_str(),results.getDataLayout());
    bool accepted=mode=="field" || mode=="formal" || mode=="cycle" || mode=="equivalent-prefix";
    if((native.objectType(projection)==expected)!=accepted ||
       (input && native.objectType(input)!=expected) || verifyModule(results,&errs())) {
      errs()<<"Callback result control failed: "<<mode<<"\n";return 1;
    }
    IndirectAnalysis effects(native);effects.discover();
    if(effects.sites.empty() || effects.sites.front().closed) {
      errs()<<"Source result typing closed an unknown caller: "<<mode<<"\n";return 1;
    }
    outs()<<"Callback result "<<mode<<": pass\n";
  }
  // Known calls constrain only their own source path. Exported functions
  // retain unknown public values outside the selected call frame.
  {
    Module guards("public_guard_contexts",context);
    guards.setDataLayout(module->getDataLayout());
    IRBuilder<> build(context);
    auto *word=build.getInt64Ty();
    auto *cell=new GlobalVariable(guards,word,false,GlobalValue::InternalLinkage,
      build.getInt64(0),"guard_cell");
    auto *callee=Function::Create(FunctionType::get(build.getVoidTy(),{word},false),
      GlobalValue::ExternalLinkage,"public_guard",guards);
    auto *entry=BasicBlock::Create(context,"entry",callee);
    auto *yes=BasicBlock::Create(context,"yes",callee);
    auto *no=BasicBlock::Create(context,"no",callee);
    build.SetInsertPoint(entry);
    auto *branch=build.CreateCondBr(build.CreateICmpEQ(callee->getArg(0),build.getInt64(0)),yes,no);
    build.SetInsertPoint(yes);auto *write=build.CreateStore(build.getInt64(1),cell);build.CreateRetVoid();
    build.SetInsertPoint(no);build.CreateRetVoid();
    auto *caller=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,
      "public_guard_caller",guards);
    build.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    auto *zero=build.CreateCall(callee,{build.getInt64(0)});
    auto *one=build.CreateCall(callee,{build.getInt64(1)});
    auto *unknown=build.CreateCall(callee,{caller->getArg(0)});build.CreateRetVoid();
    Analysis native(guards,argv[2],false);IndirectAnalysis effects(native);
    auto full=ConstantRange::getFull(64);
    if(native.closedInputs(callee) ||
       !effects.callerPathImpossible(callee,one,write) ||
       effects.callerPathImpossible(callee,zero,write) ||
       effects.callerPathImpossible(callee,unknown,write) ||
       !effects.rangeCallers.empty() ||
       effects.integerRange(callee->getArg(0),false,branch)!=full)return 1;
    effects.rangeCallers.push_back({callee,one});
    if(effects.integerRange(callee->getArg(0),false,branch)!=ConstantRange(APInt(64,1)))return 1;
    effects.rangeCallers.pop_back();
    if(effects.integerRange(callee->getArg(0),false,branch)!=full)return 1;
    // The same condition in a cycle cannot justify omitting its caller.
    auto *loop=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,
      "public_cyclic_guard",guards);
    auto *pre=BasicBlock::Create(context,"entry",loop);
    auto *head=BasicBlock::Create(context,"head",loop);
    auto *body=BasicBlock::Create(context,"body",loop);
    auto *exit=BasicBlock::Create(context,"exit",loop);
    build.SetInsertPoint(pre);build.CreateBr(head);build.SetInsertPoint(head);
    build.CreateCondBr(build.CreateICmpEQ(loop->getArg(0),build.getInt64(0)),body,exit);
    build.SetInsertPoint(body);auto *cyclicWrite=build.CreateStore(build.getInt64(1),cell);build.CreateBr(head);
    build.SetInsertPoint(exit);build.CreateRetVoid();
    auto *ret=cast<ReturnInst>(caller->back().getTerminator());build.SetInsertPoint(ret);
    auto *cyclicCall=build.CreateCall(loop,{build.getInt64(1)});
    if(effects.callerPathImpossible(loop,cyclicCall,cyclicWrite) || verifyModule(guards,&errs()))return 1;
    outs()<<"Known public caller guards; unknown inputs, frame restoration and cycles remain open: pass\n";
  }
}
