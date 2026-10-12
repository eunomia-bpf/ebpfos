// SPDX-License-Identifier: GPL-2.0-only
// Source/metadata controls only. No admission or execution claim.
#include "asm_argument_roles.h"
#include "../idioms/image_nonnull_assembly.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static MDTuple *tag(LLVMContext &context,StringRef key,StringRef value) {
  return MDTuple::get(context,{MDString::get(context,key),MDString::get(context,value)});
}
static DISubprogram *debugFunction(DIBuilder &debug,Function &function,
    DIFile *file,ArrayRef<Metadata *> types,std::map<unsigned,SmallVector<Metadata *,2>> annotations={}) {
  auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)),1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function.setSubprogram(scope);
  for (Argument &argument:function.args()) {
    unsigned index=argument.getArgNo();argument.setName("arg"+std::to_string(index));
    auto *variable=debug.createParameterVariable(scope,argument.getName(),index+1,file,1,
        cast<DIType>(types[index+1]),true,DINode::FlagZero,
        MDTuple::get(function.getContext(),annotations[index]));
    auto *location=DILocation::get(function.getContext(),1,0,scope);
    if (auto *terminator=function.getEntryBlock().getTerminator())
      debug.insertDbgValueIntrinsic(&argument,variable,debug.createExpression(),location,terminator);
    else debug.insertDbgValueIntrinsic(&argument,variable,debug.createExpression(),location,&function.getEntryBlock());
  }
  return scope;
}
static bool hasTag(Function &function,unsigned index,StringRef value) {
  if (auto *scope=function.getSubprogram())for (DINode *node:scope->getRetainedNodes())
    if (auto *variable=dyn_cast<DILocalVariable>(node);variable && variable->getArg()==index+1)
      if (auto *annotations=variable->getAnnotations().get())for (auto &operand:annotations->operands()) {
        auto *pair=dyn_cast<MDNode>(operand.get());
        if (pair && pair->getNumOperands()==2)
          if (auto *text=dyn_cast<MDString>(pair->getOperand(1));text && text->getString()==value)return true;
      }
  return false;
}
static unsigned bodyInstructions(Function &function) {
  unsigned count=0;for (Instruction &instruction:instructions(function))
    count+=!isa<DbgInfoIntrinsic>(instruction);return count;
}
static bool synthetic(StringRef mode) {
  LLVMContext context;Module module("role controls",context);
  module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-unknown-linux-gnu");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *word=Type::getInt64Ty(context);
  auto *pointer=PointerType::get(context,0);
  bool alternate=mode=="other-count",reverse=mode=="reverse";
  SmallVector<Type *,4> parameters{word,pointer,pointer};if (alternate)parameters.push_back(word);
  auto *callee=Function::Create(FunctionType::get(word,parameters,false),GlobalValue::ExternalLinkage,"imported",module);
  callee->addFnAttr("ebpfos.asm.register-abi");callee->addFnAttr("ebpfos.asm.requires-clear-df");
  callee->addFnAttr("ebpfos.asm.preserves-ac");
  IRBuilder<> body(BasicBlock::Create(context,"entry",callee));
  body.CreateStore(body.CreateLoad(body.getInt8Ty(),callee->getArg(2)),callee->getArg(1));
  body.CreateRet(callee->getArg(0));
  auto *caller=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,"caller",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",caller));
  DIBuilder debug(module);auto *file=debug.createFile("roles.c","/");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"host source controls",false,"",0);
  auto *integer=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *plain=debug.createPointerType(nullptr,64);
  auto *constant=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,nullptr),64);
  auto *user=debug.createPointerType(nullptr,64,0,std::nullopt,"",
      debug.getOrCreateArray({tag(context,"btf_type_tag","user")}));
  SmallVector<Metadata *,5> calleeTypes{integer,integer,plain,plain};
  if (alternate)calleeTypes.push_back(integer);
  if (mode=="formal-user-conflict")calleeTypes[2]=user;
  if (mode=="formal-domain-conflict")calleeTypes[3]=debug.createPointerType(nullptr,64,0,std::nullopt,"",
      debug.getOrCreateArray({tag(context,"btf_type_tag","rcu")}));
  if (mode=="formal-typedef")calleeTypes[3]=debug.createTypedef(plain,"source_word",file,1,file);
  std::map<unsigned,SmallVector<Metadata *,2>> calleeAnnotations;
  if (mode=="formal-nonnull")calleeAnnotations[1].push_back(tag(context,"btf_decl_tag","arg:nonnull"));
  if (mode=="user-formal-nonnull")calleeAnnotations[2].push_back(tag(context,"btf_decl_tag","arg:nonnull"));
  if (mode=="retained")calleeAnnotations[2].push_back(tag(context,"note","retained"));
  auto *originalScope=debugFunction(debug,*callee,file,calleeTypes,calleeAnnotations);
  SmallVector<Metadata *,5> callerTypes{integer,integer,
      reverse?user:mode=="readonly-destination"?constant:plain,reverse?constant:user};
  if (alternate)callerTypes.push_back(integer);
  std::map<unsigned,SmallVector<Metadata *,2>> annotations;
  if (mode=="checked-nonnull")annotations[1].push_back(tag(context,"btf_decl_tag","arg:nonnull"));
  if (mode=="user-nonnull")annotations[2].push_back(tag(context,"btf_decl_tag","arg:nonnull"));
  if (mode=="conflicting-tags") {
    annotations[1].push_back(tag(context,"btf_decl_tag","arg:address"));
    annotations[1].push_back(tag(context,"btf_decl_tag","arg:sz:0"));
  }
  if (mode=="typed-tags-conflict")annotations[2].push_back(tag(context,"btf_decl_tag","arg:sz:0"));
  if (alternate)annotations[1].push_back(tag(context,"btf_decl_tag","arg:sz:3"));
  auto *scope=debugFunction(debug,*caller,file,callerTypes,annotations);
  if (mode=="inferred-nonnull")caller->addParamAttr(1,Attribute::get(context,ebpfos::InferredNonnullAttribute));
  if (mode=="optimizer-nonnull")caller->addParamAttr(1,Attribute::NonNull);
  Value *source=caller->getArg(2),*destination=caller->getArg(1),*count=caller->getArg(0);
  if (mode=="guarded-nonnull") {
    auto *yes=BasicBlock::Create(context,"nonnull",caller),*no=BasicBlock::Create(context,"null",caller);
    builder.CreateCondBr(builder.CreateICmpNE(destination,ConstantPointerNull::get(pointer)),yes,no);
    builder.SetInsertPoint(no);builder.CreateRet(count);builder.SetInsertPoint(yes);
  }
  if (mode=="cast")source=builder.CreateIntToPtr(builder.CreatePtrToInt(source,word),pointer);
  if (mode=="kernel-offset")destination=builder.CreateGEP(builder.getInt8Ty(),destination,builder.getInt64(1));
  if (mode=="count-changed")count=builder.CreateSub(count,builder.getInt64(1));
  if (mode=="user-phi" || mode=="mixed-phi" || mode=="unknown-phi") {
    auto *entry=builder.GetInsertBlock(),*left=BasicBlock::Create(context,"left",caller),
      *right=BasicBlock::Create(context,"right",caller),*join=BasicBlock::Create(context,"join",caller);
    builder.CreateCondBr(builder.CreateICmpNE(count,builder.getInt64(0)),left,right);
    builder.SetInsertPoint(left);builder.CreateBr(join);
    builder.SetInsertPoint(right);Value *other=mode=="mixed-phi"?destination:
      mode=="unknown-phi"?ConstantExpr::getIntToPtr(builder.getInt64(1),pointer):
      builder.CreateGEP(builder.getInt8Ty(),source,builder.getInt64(1));
    builder.CreateBr(join);builder.SetInsertPoint(join);
    auto *phi=builder.CreatePHI(pointer,2);phi->addIncoming(source,left);phi->addIncoming(other,right);source=phi;
  }
  if (mode=="clamp-debug" || mode=="nonempty-debug") {
    auto *type=FunctionType::get(pointer,{word,pointer},false);
    source=builder.CreateCall(InlineAsm::get(type,"cmp $1,$0;cmova $1,$0",
        "=r,r,0,~{dirflag},~{fpsr},~{flags}",false),{builder.getInt64(7),source});
    auto *variable=debug.createAutoVariable(scope,"from",file,1,user);
    debug.insertDbgValueIntrinsic(source,variable,
        mode=="nonempty-debug"?debug.createExpression({dwarf::DW_OP_plus_uconst,1}):debug.createExpression(),
        DILocation::get(context,1,0,scope),builder.GetInsertBlock());
  }
  SmallVector<Value *,5> actual{count,destination,source};if (alternate)actual.push_back(caller->getArg(3));
  actual.push_back(builder.getInt64(0));
  SmallVector<Type *,5> actualTypes;for (Value *value:actual)actualTypes.push_back(value->getType());
  auto *operation=InlineAsm::get(FunctionType::get(word,actualTypes,false),"call $0",
      "={cx},0,{di},{si}"+std::string(alternate?",{r8}":"")+",{rsp},~{memory}",true);
  auto *call=builder.CreateCall(operation,actual);builder.CreateRet(call);
  bool imageOrder=mode=="image-before-roles" || mode=="image-after-roles" || mode=="image-null-caller";
  if (imageOrder) {
    // Match the complete image's unresolved physical assembly callers:
    // original private C callers can close, generated global variants cannot.
    module.setModuleInlineAsm("call *%rax\n");
    caller->setLinkage(GlobalValue::InternalLinkage);
    auto *entry=Function::Create(FunctionType::get(word,{},false),GlobalValue::ExternalLinkage,"entry",module);
    IRBuilder<> root(BasicBlock::Create(context,"entry",entry));
    auto *object=root.CreateAlloca(root.getInt8Ty(),root.getInt64(16));
    root.CreateRet(root.CreateCall(caller,{root.getInt64(mode=="image-null-caller"?0:8),
        mode=="image-null-caller"?static_cast<Value *>(ConstantPointerNull::get(pointer)):object,
        ConstantPointerNull::get(pointer)}));
  }
  debug.finalize();
  auto imageFacts=[&]() {
    auto assembly=ebpfos::collectImageNonnullAssembly(module);
    ebpfos::ImageNonnullOptions options;options.completeImage=true;
    options.openCallers=[&](const Function &function){return assembly.opens(function);};
    ebpfos::inferImageNonnullArguments(module,options);
  };
  if (imageOrder && mode!="image-after-roles")imageFacts();
  if (verifyModule(module,&errs()))return false;
  asm_lifter::RegisterResultProjection projection;projection.inputs={-1};
  projection.arguments={0,1,2};if (alternate)projection.arguments.push_back(3);
  if (mode=="missing-map")projection.arguments.pop_back();
  asm_lifter::AsmArgumentRoleSpecializer specializer(module);
  unsigned oldSize=bodyInstructions(*callee);
  Function *selected=specializer.select(*call,*callee,projection);
  bool expected=mode=="forward" || mode=="reverse" || mode=="cast" || mode=="user-phi" ||
      mode=="clamp-debug" || mode=="readonly-destination" || mode=="retained" || mode=="formal-typedef" ||
      mode=="checked-nonnull" || mode=="inferred-nonnull" || mode=="optimizer-nonnull" ||
      mode=="guarded-nonnull" || mode=="formal-nonnull" || imageOrder || alternate;
  bool passed=(selected!=callee)==expected;
  if (expected) {
    passed&=specializer.select(*call,*callee,projection)==selected &&
      selected->getFunctionType()==callee->getFunctionType() && bodyInstructions(*selected)==oldSize &&
      selected->getSubprogram()!=originalScope;
    auto originalTypes=originalScope->getType()->getTypeArray();
    auto selectedTypes=selected->getSubprogram()->getType()->getTypeArray();
    passed&=selectedTypes.size()==originalTypes.size();
    for (unsigned i=0;i<originalTypes.size();++i) {
      if (i==(reverse?2U:3U)) {
        auto *logical=ebpfos::userAddressType(dyn_cast_or_null<DIType>(selectedTypes[i]));
        passed&=logical && !logical->getBaseType() && logical->getSizeInBits()==64;
        if (mode=="formal-typedef")passed&=cast<DIDerivedType>(selectedTypes[i])->getName()=="source_word";
      } else passed&=selectedTypes[i]==originalTypes[i];
    }
    passed&=hasTag(*selected,reverse?1:2,"arg:address") &&
      !hasTag(*selected,reverse?1:2,"arg:sz:0") &&
      hasTag(*selected,reverse?2:1,alternate?"arg:sz:3":"arg:sz:0");
    if (reverse || mode=="readonly-destination")passed&=hasTag(*selected,reverse?2:1,"arg:readonly");
    if (mode=="readonly-destination")passed&=!selected->getArg(1)->hasAttribute(Attribute::ReadOnly);
    if (mode=="retained")passed&=hasTag(*selected,2,"retained");
    bool nonnull=mode=="checked-nonnull" || mode=="inferred-nonnull" ||
        mode=="guarded-nonnull" || mode=="formal-nonnull" || mode=="image-before-roles";
    passed&=hasTag(*selected,reverse?2:1,"arg:nonnull")==nonnull;
    if (mode=="checked-nonnull")passed&=hasTag(*caller,1,"arg:nonnull") && hasTag(*caller,1,"arg:sz:0");
    if (imageOrder) {
      IRBuilder<> site(call);SmallVector<Value *,4> inputs;
      for (unsigned index:projection.arguments)inputs.push_back(call->getArgOperand(index));
      auto *bound=site.CreateCall(selected,inputs);
      bound->setDebugLoc(DILocation::get(context,1,0,scope));
      call->replaceAllUsesWith(bound);call->eraseFromParent();call=bound;
    }
    if (mode=="image-after-roles") {
      imageFacts();
      passed&=caller->getAttributes().hasParamAttr(1,ebpfos::InferredNonnullAttribute) &&
          !hasTag(*selected,1,"arg:nonnull") &&
          !selected->getAttributes().hasParamAttr(1,ebpfos::InferredNonnullAttribute);
    }
    if (imageOrder && mode!="image-after-roles")
      passed&=caller->getAttributes().hasParamAttr(1,ebpfos::InferredNonnullAttribute)==
          (mode=="image-before-roles");
    if (mode=="inferred-nonnull") {
      caller->removeParamAttr(1,ebpfos::InferredNonnullAttribute);
      auto *nullable=specializer.select(*call,*callee,projection);
      passed&=nullable!=callee && nullable!=selected && !hasTag(*nullable,1,"arg:nonnull");
    }
  }
  passed&=!verifyModule(module,&errs());
  outs()<<mode<<","<<(selected!=callee?"specialized":"original")<<","<<passed<<","<<specializer.reason()<<"\n";
  return passed;
}
static bool actualSource(StringRef sourcePath,StringRef calleePath) {
  LLVMContext context;SMDiagnostic error;
  auto source=parseIRFile(sourcePath,error,context),body=parseIRFile(calleePath,error,context);
  if (!source || !body) {error.print("roles",errs());return false;}
  if (Linker(*source).linkInModule(std::move(body)))return false;
  auto *owner=source->getFunction("_copy_from_user"),*callee=source->getFunction("rep_movs_alternative");
  if (!owner || !callee || callee->isDeclaration())return false;
  asm_lifter::AsmArgumentRoleSpecializer specializer(*source);
  asm_lifter::RegisterResultProjection projection;projection.inputs={-1};projection.arguments={0,1,2};
  unsigned checked=0;
  for (Instruction &instruction:instructions(*owner))if (auto *call=dyn_cast<CallInst>(&instruction)) {
    auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
    if (!assembly || !call->getType()->isStructTy() || call->arg_size()!=4)continue;
    auto roles=specializer.classify(*call,*callee,projection);
    bool passed=roles && roles->size()==3 && (*roles)[0].kind==asm_lifter::AsmArgumentRole::Scalar &&
      (*roles)[1].kind==asm_lifter::AsmArgumentRole::KernelBuffer && (*roles)[1].sizeArgument==0 &&
      !(*roles)[1].readonly && (*roles)[2].kind==asm_lifter::AsmArgumentRole::UserAddress;
    outs()<<"actual-original,"<<passed<<","<<specializer.reason()<<"\n";
    if (!passed)return false;
    auto *selected=specializer.select(*call,*callee,projection);
    if (selected==callee || bodyInstructions(*selected)!=bodyInstructions(*callee) ||
        !hasTag(*selected,1,"arg:sz:0") || !hasTag(*selected,2,"arg:address") ||
        !ebpfos::userAddressType(dyn_cast_or_null<DIType>(selected->getSubprogram()->getType()->getTypeArray()[3])))return false;
    ++checked;
  }
  return checked==1 && !verifyModule(*source,&errs());
}
int main(int argc,char **argv) {
  if (argc==3)return actualSource(argv[1],argv[2])?0:1;
  if (argc!=1)return 2;
  bool passed=true;
  for (StringRef mode:{"forward","reverse","cast","user-phi","clamp-debug","readonly-destination",
      "retained","other-count","mixed-phi","unknown-phi","count-changed","kernel-offset",
      "conflicting-tags","typed-tags-conflict","nonempty-debug","missing-map","formal-user-conflict","formal-domain-conflict","formal-typedef",
      "checked-nonnull","inferred-nonnull","optimizer-nonnull","guarded-nonnull","formal-nonnull","user-nonnull","user-formal-nonnull","image-before-roles","image-after-roles","image-null-caller"})
    passed=synthetic(mode) && passed;
  return passed?0:1;
}
