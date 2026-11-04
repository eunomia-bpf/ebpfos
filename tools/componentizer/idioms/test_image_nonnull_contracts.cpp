// SPDX-License-Identifier: GPL-2.0-only
#include "image_nonnull_contracts.h"
#include "closed_image_nonnull.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
#include <cstdio>
#include <cstdlib>
#include <cstring>
using namespace llvm;
static unsigned cases;
static void control(const char *name, std::set<std::string> tags,
                    bool supported, bool add, bool local = false, bool unused = false,
                    bool retainedSource = false) {
  LLVMContext context; Module module(name, context);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
  auto *word = Type::getInt64Ty(context);
  auto *function = Function::Create(FunctionType::get(word,
      {PointerType::getUnqual(context)}, false), local ? GlobalValue::InternalLinkage :
      GlobalValue::ExternalLinkage, "callee", module);
  function->getArg(0)->addAttr(Attribute::get(context, retainedSource ?
      ebpfos::ClosedImageNonnullAttribute : ebpfos::InferredNonnullAttribute));
  auto *entry = BasicBlock::Create(context, "entry", function);
  IRBuilder<> values(entry);
  if (unused) values.CreateRet(ConstantInt::get(word, 0));
  else values.CreateRet(values.CreateLoad(word, function->getArg(0)));
  DIBuilder debug(module);
  auto *file = debug.createFile("nonnull.c", ".");
  debug.createCompileUnit(dwarf::DW_LANG_C, file, "test", false, "", 0);
  auto *sourceWord = debug.createBasicType("word", 64, dwarf::DW_ATE_unsigned);
  auto *pointer = debug.createPointerType(sourceWord, 64);
  auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray({sourceWord, pointer}));
  auto *scope = debug.createFunction(file, "callee", "callee", file, 1, signature, 1,
      DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  SmallVector<Metadata *, 4> annotations;
  for (const auto &tag : tags) annotations.push_back(MDTuple::get(context, {
      MDString::get(context, "btf_decl_tag"), MDString::get(context, tag)}));
  auto *variable = debug.createParameterVariable(scope, "p", 1, file, 1, pointer,
      true, DINode::FlagZero, debug.getOrCreateArray(annotations));
  debug.insertDbgValueIntrinsic(function->getArg(0), variable, debug.createExpression(),
      DILocation::get(context, 1, 1, scope), entry->getTerminator());
  debug.finalize();
  unsigned before = entry->size();
  unsigned count = ebpfos::describeImageNonnullArguments(module, supported);
  if (count != unsigned(add) || entry->size() != before ||
      function->getArg(0)->hasNonNullAttr() || verifyModule(module, &errs())) std::exit(1);
  if (add) tags.insert("arg:nonnull");
  for (DINode *node : scope->getRetainedNodes()) {
    auto *argument = dyn_cast<DILocalVariable>(node);
    if (!argument) continue;
    std::set<std::string> actual;
    if (auto *array = argument->getAnnotations().get())
      for (const MDOperand &operand : array->operands())
        actual.insert(cast<MDString>(cast<MDNode>(operand.get())->getOperand(1))->getString().str());
    if (actual != tags) std::exit(2);
  }
  if (ebpfos::describeImageNonnullArguments(module, supported)) std::exit(3);
  ++cases;
}
// Re-run the real caller analysis after BTF emission and a changed source
// caller. A generated non-NULL tag must not become its own source premise.
static void emittedContractIsNotSource() {
  LLVMContext context;Module module("changed callers",context);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *word=Type::getInt64Ty(context);auto *pointer=PointerType::getUnqual(context);
  auto *type=FunctionType::get(word,{pointer},false);
  auto *reader=Function::Create(type,GlobalValue::ExternalLinkage,"reader",module);
  auto *outer=Function::Create(type,GlobalValue::ExternalLinkage,"outer",module);
  IRBuilder<> body(BasicBlock::Create(context,"entry",reader));
  body.CreateRet(body.CreateLoad(word,reader->getArg(0)));
  body.SetInsertPoint(BasicBlock::Create(context,"entry",outer));
  body.CreateRet(body.CreateCall(reader,{outer->getArg(0)}));
  auto *start=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"start",module);
  body.SetInsertPoint(BasicBlock::Create(context,"entry",start));
  auto *cell=new GlobalVariable(module,word,true,GlobalValue::InternalLinkage,ConstantInt::get(word,7),"cell");
  body.CreateRet(body.CreateCall(outer,{cell}));
  DIBuilder debug(module);auto *file=debug.createFile("callers.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  auto *source=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *sourcePointer=debug.createPointerType(source,64);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({source,sourcePointer}));
  for(Function *function:{reader,outer}) {
    auto *scope=debug.createFunction(file,function->getName(),function->getName(),file,1,signature,1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    auto *variable=debug.createParameterVariable(scope,"p",1,file,1,sourcePointer,true);
    debug.insertDbgValueIntrinsic(function->getArg(0),variable,debug.createExpression(),
        DILocation::get(context,1,1,scope),function->getEntryBlock().getTerminator());
    for(Instruction &instruction:instructions(function))instruction.setDebugLoc(DILocation::get(context,1,1,scope));
  }
  debug.finalize();
  ebpfos::retainClosedImageNonnullArguments(module);
  auto fact=[&](Function *function){return function->getAttributes().hasParamAttr(0,ebpfos::ClosedImageNonnullAttribute);};
  if(!fact(reader)||!fact(outer)||ebpfos::describeImageNonnullArguments(module,true)!=2)std::exit(4);
  body.SetInsertPoint(start->getEntryBlock().getTerminator());
  body.CreateCall(outer,{ConstantPointerNull::get(pointer)});
  ebpfos::retainClosedImageNonnullArguments(module);
  if(fact(reader)||fact(outer)||reader->getArg(0)->hasNonNullAttr()||verifyModule(module,&errs()))std::exit(5);
  ++cases;
}

static void callbackRequirement(StringRef name,StringRef body,bool expected,
    bool callbackType=true,unsigned addressSpace=0,unsigned countBits=0,
    bool unsignedCount=true) {
  LLVMContext context;SMDiagnostic error;
  std::string countType=countBits ? "i"+std::to_string(countBits):"i1";
  auto module=parseAssemblyString("declare void @escape(ptr)\n"
      "define i64 @entry(ptr %cb,"+countType+" %c) null_pointer_is_valid {\n"+
      body.str()+"\n}\n",error,context);
  if(!module){error.print("callback",errs());std::exit(20);}
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *function=module->getFunction("entry");
  DIBuilder debug(*module);auto *file=debug.createFile("callback.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({word}));
  auto *pointer=debug.createPointerType(callbackType ? static_cast<DIType *>(prototype) : word,
      64,0,addressSpace ? std::optional<unsigned>(addressSpace) : std::nullopt);
  auto *countTypeSource=countBits ? debug.createBasicType("count",countBits,
      unsignedCount ? dwarf::DW_ATE_unsigned:dwarf::DW_ATE_signed):word;
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer,countTypeSource}));
  auto *scope=debug.createFunction(file,"entry","entry",file,1,signature,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  debug.createParameterVariable(scope,"cb",1,file,1,pointer,true);
  debug.finalize();
  unsigned before=0;for(auto &i:instructions(*function))++before;
  bool required=ebpfos::requiresIncomingCallback(*function->getArg(0),
      countBits ? function->getArg(1):nullptr);
  unsigned count=ebpfos::describeRequiredCallbackArguments(*module);
  unsigned after=0;for(auto &i:instructions(*function))++after;
  if(required!=expected || count!=unsigned(expected) || before!=after ||
      function->getArg(0)->hasNonNullAttr() || verifyModule(*module,&errs()) ||
      ebpfos::describeRequiredCallbackArguments(*module) ||
      (expected && ((!countBits && !ebpfos::checkedNonnullArgument(*function->getArg(0))) ||
                    ebpfos::sourceNonnullArgument(*function->getArg(0))))) {
    errs()<<"callback requirement mismatch "<<name<<" required="<<required<<" count="<<count<<'\n';
    std::exit(21);
  }
  if(expected && countBits) {
    bool tagged=false;
    for(auto *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))
      for(auto &a:v->getAnnotations()->operands())
        tagged|=cast<MDString>(cast<MDNode>(a)->getOperand(1))->getString()=="arg:nonnull-if-count:1";
    if(!tagged)std::exit(22);
  }
  ++cases;
}

static void ownerRequirement(StringRef name,StringRef body,bool expected,
    StringRef original="",bool inferred=false,bool constant=false,bool data=false,
    StringRef typeAnnotation="",bool nullableExpected=false,bool llvmNonnull=false) {
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString("define i64 @entry(ptr %owner,i1 %c) {\n"+
      body.str()+"\n}\n",error,context);
  if(!module){error.print("owner",errs());std::exit(30);}
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *function=module->getFunction("entry");
  DIBuilder debug(*module);auto *file=debug.createFile("owner.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({word}));
  auto *code=debug.createPointerType(data ? static_cast<DIType *>(word):prototype,64);
  auto *field=debug.createMemberType(file,"callback",file,1,64,64,0,DINode::FlagZero,code);
  DINodeArray typeAnnotations;
  if(!typeAnnotation.empty())typeAnnotations=debug.getOrCreateArray({
      MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),
                           MDString::get(context,typeAnnotation)})});
  DIType *record=DICompositeType::getDistinct(context,dwarf::DW_TAG_structure_type,
      "owner",file,1,file,nullptr,64,64,0,DINode::FlagZero,
      debug.getOrCreateArray({field}),0,nullptr,nullptr,"",nullptr,
      nullptr,nullptr,nullptr,nullptr,typeAnnotations);
  if(constant)record=debug.createQualifiedType(dwarf::DW_TAG_const_type,record);
  auto *pointer=debug.createPointerType(record,64);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer,word}));
  auto *scope=debug.createFunction(file,"entry","entry",file,1,signature,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  SmallVector<Metadata *,1> annotations;
  if(!original.empty())annotations.push_back(MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,original)}));
  debug.createParameterVariable(scope,"owner",1,file,1,pointer,true,DINode::FlagZero,
      debug.getOrCreateArray(annotations));
  debug.finalize();
  if(inferred)function->getArg(0)->addAttr(Attribute::get(context,ebpfos::InferredMemoryContractAttribute));
  if(llvmNonnull)function->getArg(0)->addAttr(Attribute::NonNull);
  unsigned before=0;for(auto &i:instructions(*function))++before;
  unsigned count=ebpfos::describeCallbackOwnerArguments(*module);
  unsigned after=0;for(auto &i:instructions(*function))++after;
  bool trusted=false,nullable=false;
  for(auto *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node))
    for(auto &a:v->getAnnotations()->operands())
      {
        auto name=cast<MDString>(cast<MDNode>(a)->getOperand(1))->getString();
        trusted|=name=="arg:trusted";nullable|=name=="arg:nullable";
      }
  if(count!=unsigned(expected) || trusted!=expected || nullable!=nullableExpected || before!=after ||
      function->getArg(0)->hasNonNullAttr()!=llvmNonnull || verifyModule(*module,&errs()) ||
      ebpfos::describeCallbackOwnerArguments(*module)) {
    errs()<<"owner requirement mismatch "<<name<<" count="<<count<<'\n';std::exit(31);
  }
  ++cases;
}

// A callback's exact data formal must not be reduced to a byte-view input.
// Each mode goes through the production descriptor and preserves other args.
static void callbackInputRequirement(unsigned mode,bool expected,bool noAccess=false,
    bool llvmNonnull=false,bool scalarOnly=false) {
  LLVMContext context;SMDiagnostic error;
  bool formalTarget=mode==3 || mode>=12, unguarded=mode==5;
  noAccess|=mode==4 || mode>=12;
  std::string body="define i64 @entry(ptr %data,ptr %target,"+
      std::string(mode>=12 ? "i32 %skip":"i1 %skip")+") {\n";
  if(!noAccess)body+="%observed=load i64,ptr %data\n";
  if(mode>=12) {
    if(mode==18)body+="call void @escape(ptr %target)\n";
    if(mode!=12)body+="%zero=icmp eq i32 %skip,"+std::string(mode==15?"1":"0")+
        "\nbr i1 %zero,label %done,label %call\ncall:\n";
    body+="%v=call i64 %target(ptr %data)\nret i64 0\n";
    if(mode!=12)body+="done: ret i64 0\n";
    body+="}\ndeclare void @escape(ptr)\n";
  } else if(mode>=10)body+=R"(
    br i1 %skip,label %left,label %right
  left: %first=load ptr,ptr %target
    %one=icmp ne ptr %first,null
    br i1 %one,label %join,label %done
  right:
  )"+std::string(mode==11 ? "%address=getelementptr i8,ptr %data,i64 8\n":
                            "%address=getelementptr i8,ptr %target,i64 0\n")+R"(
    %second=load ptr,ptr %address
    %two=icmp ne ptr %second,null
    br i1 %two,label %join,label %done
  join: %chosen=phi ptr [%first,%left],[%second,%right]
    %v=call i64 %chosen(ptr %data)
    ret i64 %observed
  done: ret i64 %observed
  }
  )";
  else if(mode==6)body+="%v=call i64 @direct(ptr %data)\nret i64 %observed\n}\ndeclare i64 @direct(ptr)\n";
  else {
    if(!formalTarget)body+="%fn=load ptr,ptr %target\n";
    std::string fn=formalTarget ? "%target":"%fn";
    if(!unguarded)body+="%ok=icmp ne ptr "+fn+",null\nbr i1 %ok,label %call,label %done\ncall:\n";
    body+="%v=call i64 "+fn+"(ptr %data)\nret i64 "+(noAccess?"0":"%observed")+"\n";
    if(!unguarded)body+="done: ret i64 "+std::string(noAccess?"0":"%observed")+"\n";
    body+="}\n";
  }
  auto module=parseAssemblyString(body,error,context);
  if(!module){error.print("callback input",errs());std::exit(40);}
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *function=module->getFunction("entry");
  DIBuilder debug(*module);auto *file=debug.createFile("callback-input.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",false,"",0);
  auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto record=[&](StringRef name,DIType *fieldType,bool mixed=false) {
    auto *field=debug.createMemberType(file,"value",file,1,64,64,0,DINode::FlagZero,fieldType);
    SmallVector<Metadata *,2> fields{field};
    if(mixed)fields.push_back(debug.createMemberType(file,"link",file,1,64,64,64,
        DINode::FlagZero,debug.createPointerType(nullptr,64)));
    return debug.createStructType(file,name,file,1,mixed?128:64,64,DINode::FlagZero,nullptr,
        debug.getOrCreateArray(fields));
  };
  auto *data=record("payload",word,mode!=9 && !scalarOnly);auto *dataPointer=debug.createPointerType(data,64);
  DIType *formal=mode==1 || mode==17 ? static_cast<DIType *>(record("other",word,true)):
      mode==2 || mode==16 ? nullptr:mode==7 ? static_cast<DIType *>(debug.createQualifiedType(dwarf::DW_TAG_const_type,data)):data;
  auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray({
      word,debug.createPointerType(formal,64)}));
  auto *code=debug.createPointerType(prototype,64);
  DIType *target=formalTarget ? static_cast<DIType *>(code):
      debug.createPointerType(record("callbacks",code),64);
  auto *count=debug.createBasicType("count",32,
      mode==14 ? dwarf::DW_ATE_signed:dwarf::DW_ATE_unsigned);
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({
      word,dataPointer,target,mode>=12 ? count:word}));
  auto *scope=debug.createFunction(file,"entry","entry",file,1,signature,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  SmallVector<Metadata *,1> roles;
  if(mode==8)roles.push_back(MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:readonly")}));
  debug.createParameterVariable(scope,"data",1,file,1,dataPointer,true,DINode::FlagZero,
      debug.getOrCreateArray(roles));
  debug.createParameterVariable(scope,"target",2,file,1,target,true);
  debug.finalize();
  if(llvmNonnull)function->getArg(0)->addAttr(Attribute::NonNull);
  unsigned before=function->getInstructionCount();
  ebpfos::describeCallbackOwnerArguments(*module);
  bool trusted=false,nullable=false;
  for(auto *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
    if(variable->getArg()==1)for(auto &tag:variable->getAnnotations()->operands())
      {
        auto value=cast<MDString>(cast<MDNode>(tag)->getOperand(1))->getString();
        trusted|=value=="arg:trusted";nullable|=value=="arg:nullable";
      }
  if(trusted!=expected || nullable!=(expected && noAccess) ||
      before!=function->getInstructionCount() ||
      function->getArg(0)->hasNonNullAttr()!=llvmNonnull || verifyModule(*module,&errs()) ||
      ebpfos::describeCallbackOwnerArguments(*module)) {
    errs()<<"callback input mismatch mode="<<mode<<" trusted="<<trusted<<'\n';std::exit(41);
  }
  ++cases;
}
int main() {
  for(unsigned mode=0;mode<19;++mode)callbackInputRequirement(mode,
      mode==0 || mode==3 || mode==4 || mode==9 || mode==10 || mode==12 || mode==13);
  for(unsigned mode:{0u,1u,2u,3u,5u,9u})
    callbackInputRequirement(mode,mode==0 || mode==3 || mode==9,true);
  for(unsigned mode=0;mode<19;++mode)callbackInputRequirement(mode,
      mode==0 || mode==3 || mode==4 || mode==9 || mode==10 || mode==12 || mode==13,
      false,false,true);
  callbackInputRequirement(8,false,true);
  callbackInputRequirement(0,false,true,true);
  const char *checkedOwner=R"(
    %fn=load ptr,ptr %owner
    %ok=icmp ne ptr %fn,null
    br i1 %ok,label %call,label %done
  call: %v=call i64 %fn()
    ret i64 %v
  done: ret i64 7
  )";
  const std::string nullableOwner=std::string(
      "%null=icmp eq ptr %owner,null\nbr i1 %null,label %nil,label %live\nlive:\n")+
      checkedOwner+"\nnil: ret i64 0";
  ownerRequirement("nullable owner",nullableOwner,true,"",false,false,false,"",true);
  ownerRequirement("LLVM nonnull retained",nullableOwner,false,"",false,false,false,"",false,true);
  ownerRequirement("nullable generated byte view",nullableOwner,true,"arg:untrusted",true,false,false,"",true);
  ownerRequirement("explicit nullable retained",nullableOwner,true,"arg:nullable",false,false,false,"",true);
  ownerRequirement("explicit nonnull retained",nullableOwner,false,"arg:nonnull");
  ownerRequirement("nullable untrusted retained",nullableOwner,false,"arg:untrusted");
  ownerRequirement("nullable readonly retained",nullableOwner,false,"arg:readonly",true);
  ownerRequirement("nullable optional nonnull path",
      std::string("%null=icmp eq ptr %owner,null\nbr i1 %null,label %nil,label %live\nlive:\n")+
      "br i1 %c,label %read,label %early\nread:\n"+checkedOwner+
      "\nnil: ret i64 0\nearly: ret i64 0",true,"",false,false,false,"",true);
  ownerRequirement("optional nullable missing owner guard",R"(
    %null=icmp eq ptr %owner,null
    br i1 %c,label %read,label %early
  read: %fn=load ptr,ptr %owner
    %ok=icmp ne ptr %fn,null
    br i1 %ok,label %call,label %done
  call: %v=call i64 %fn()
    ret i64 %v
  done: ret i64 0
  early: ret i64 0
  )",false);
  ownerRequirement("nullable shared return",R"(
    %null=icmp eq ptr %owner,null
    br i1 %null,label %done,label %live
  live: %fn=load ptr,ptr %owner
    %ok=icmp ne ptr %fn,null
    br i1 %ok,label %call,label %done
  call: %v=call i64 %fn()
    br label %done
  done: %r=phi i64 [0,%0],[7,%live],[%v,%call]
    ret i64 %r
  )",true,"",false,false,false,"",true);
  ownerRequirement("split owner accesses",R"(
    br i1 %c,label %left,label %right
  left: %fn=load ptr,ptr %owner
    %ok=icmp ne ptr %fn,null
    br i1 %ok,label %call,label %done
  call: %v=call i64 %fn()
    ret i64 %v
  done: ret i64 0
  right: %fn2=load ptr,ptr %owner
    %ok2=icmp ne ptr %fn2,null
    br i1 %ok2,label %call2,label %done2
  call2: %v2=call i64 %fn2()
    ret i64 %v2
  done2: ret i64 0
  )",true);
  const std::string joinedOwner=R"(
  start: br i1 %c,label %left,label %right
  left: %first=load ptr,ptr %owner
    %one=icmp ne ptr %first,null
    br i1 %one,label %join,label %done
  right: %second=load ptr,ptr %owner
    %two=icmp ne ptr %second,null
    br i1 %two,label %join,label %done
  join: %chosen=phi ptr [%first,%left],[%second,%right]
    %v=call i64 %chosen()
    ret i64 %v
  done: ret i64 0
  )";
  ownerRequirement("guarded callback PHI",joinedOwner,true);
  auto missingEdge=joinedOwner;
  auto at=missingEdge.find("br i1 %two,label %join,label %done");
  missingEdge.replace(at,strlen("br i1 %two,label %join,label %done"),"br label %join");
  ownerRequirement("unguarded callback PHI edge",missingEdge,false);
  auto reload=joinedOwner;
  at=reload.find("%one=icmp");reload.insert(at,"%again=load ptr,ptr %owner\n    ");
  at=reload.find("[%first,%left]");reload.replace(at,strlen("[%first,%left]"),"[%again,%left]");
  ownerRequirement("callback reload has no borrowed guard",reload,false);
  const std::string selectedOwner=R"(
    %first=load ptr,ptr %owner
    %second=load ptr,ptr %owner
    %chosen=select i1 %c,ptr %first,ptr %second
    %ok=icmp ne ptr %chosen,null
    br i1 %ok,label %call,label %done
  call: %v=call i64 %chosen()
    ret i64 %v
  done: ret i64 0
  )";
  ownerRequirement("guarded callback select",selectedOwner,true);
  auto nullableSelection=selectedOwner;
  at=nullableSelection.find("ptr %second\n");
  nullableSelection.replace(at,strlen("ptr %second"),"ptr null");
  ownerRequirement("guarded NULL alternative",nullableSelection,true);
  auto encodedSelection=selectedOwner;
  at=encodedSelection.find("%second=load ptr,ptr %owner");
  encodedSelection.replace(at,strlen("%second=load ptr,ptr %owner"),"%second=inttoptr i64 1 to ptr");
  ownerRequirement("integer callback alternative",encodedSelection,false);
  ownerRequirement("callback PHI cycle",R"(
  start: %first=load ptr,ptr %owner
    %ok=icmp ne ptr %first,null
    br i1 %ok,label %loop,label %done
  loop: %chosen=phi ptr [%first,%start],[%chosen,%loop]
    %v=call i64 %chosen()
    br i1 %c,label %loop,label %done
  done: ret i64 0
  )",false);
  ownerRequirement("typed owner",checkedOwner,true);
  ownerRequirement("source ABI layout",checkedOwner,true,"",false,false,false,"bpf:abi-align:8");
  ownerRequirement("malformed ABI layout",checkedOwner,false,"",false,false,false,"bpf:abi-align:3");
  ownerRequirement("semantic source tag",checkedOwner,false,"",false,false,false,"__rcu");
  ownerRequirement("inferred byte view",checkedOwner,true,"arg:nonnull",true);
  ownerRequirement("inferred untrusted byte view",checkedOwner,true,"arg:untrusted",true);
  ownerRequirement("explicit untrusted",checkedOwner,false,"arg:untrusted");
  ownerRequirement("read-only role",checkedOwner,false,"arg:readonly",true);
  ownerRequirement("const source",checkedOwner,false,"",false,true);
  ownerRequirement("data field",checkedOwner,false,"",false,false,true);
  ownerRequirement("unguarded optional field","%fn=load ptr,ptr %owner\n%v=call i64 %fn()\nret i64 %v",false);
  ownerRequirement("optional object access",
      std::string("br i1 %c,label %live,label %early\nlive:\n")+checkedOwner+
      "\nearly: ret i64 0",false);

  callbackRequirement("mandatory","%v=call i64 %cb()\nret i64 %v",true);
  callbackRequirement("optional","br i1 %c,label %call,label %done\ncall: %v=call i64 %cb()\nret i64 %v\ndone: ret i64 0",false);
  callbackRequirement("NULL observation","%n=icmp eq ptr %cb,null\n%v=call i64 %cb()\nret i64 %v",false);
  callbackRequirement("escape","call void @escape(ptr %cb)\n%v=call i64 %cb()\nret i64 %v",false);
  callbackRequirement("cast target","%p=getelementptr i8,ptr %cb,i64 0\n%v=call i64 %p()\nret i64 %v",false);
  callbackRequirement("vararg call","%v=call i64 (...) %cb()\nret i64 %v",false);
  callbackRequirement("data pointer","%v=call i64 %cb()\nret i64 %v",false,false);
  callbackRequirement("qualified pointer","%v=call i64 %cb()\nret i64 %v",false,true,1);
  callbackRequirement("bundle","%v=call i64 %cb() [ \"deopt\"(i64 1) ]\nret i64 %v",false);
  callbackRequirement("multiple returns","%v=call i64 %cb()\nbr i1 %c,label %a,label %b\na: ret i64 %v\nb: ret i64 0",true);
  callbackRequirement("mandatory call union",R"(
    br i1 %c,label %left,label %right
  left: %a=call i64 %cb()
    ret i64 %a
  right: %b=call i64 %cb()
    ret i64 %b
  )",true);
  callbackRequirement("union with missing call",R"(
    br i1 %c,label %left,label %right
  left: %a=call i64 %cb()
    ret i64 %a
  right: ret i64 0
  )",false);
  callbackRequirement("call union before shared return",R"(
    br i1 %c,label %left,label %right
  left: %a=call i64 %cb()
    br label %done
  right: %b=call i64 %cb()
    br label %done
  done: %r=phi i64 [%a,%left],[%b,%right]
    ret i64 %r
  )",true);
  callbackRequirement("unreachable uncalled return",R"(
    %a=call i64 %cb()
    ret i64 %a
  unused: ret i64 0
  )",true);
  callbackRequirement("mandatory call union with loop",R"(
    br i1 %c,label %left,label %right
  left: %a=call i64 %cb()
    ret i64 %a
  right: br i1 %c,label %right,label %call
  call: %b=call i64 %cb()
    ret i64 %b
  )",true);

  const std::string counted=R"(
    %zero=icmp eq i32 %c,0
    br i1 %zero,label %done,label %call
  call: %v=call i64 %cb()
    ret i64 %v
  done: ret i64 0
  )";
  callbackRequirement("counted callback",counted,true,true,0,32);
  auto wide=counted;for(size_t pos=0;(pos=wide.find("i32",pos))!=std::string::npos;pos+=3)
    wide.replace(pos,3,"i64");
  callbackRequirement("wide counted callback",wide,true,true,0,64);
  auto shortCount=counted;for(size_t pos=0;(pos=shortCount.find("i32",pos))!=std::string::npos;pos+=3)
    shortCount.replace(pos,3,"i16");
  callbackRequirement("unsupported short count",shortCount,false,true,0,16);
  callbackRequirement("signed count",counted,false,true,0,32,false);
  callbackRequirement("erased counted target",counted,false,false,0,32);
  callbackRequirement("qualified counted target",counted,false,true,1,32);
  auto partial=counted;auto pos=partial.find("eq i32 %c,0");
  partial.replace(pos,strlen("eq i32 %c,0"),"ult i32 %c,2");
  callbackRequirement("one is not zero",partial,false,true,0,32);
  auto zeroOnly=counted;pos=zeroOnly.find("label %done,label %call");
  zeroOnly.replace(pos,strlen("label %done,label %call"),"label %call,label %done");
  callbackRequirement("zero-only callback",zeroOnly,false,true,0,32);
  callbackRequirement("counted callback union",R"(
    %zero=icmp eq i32 %c,0
    br i1 %zero,label %done,label %which
  which: %b=icmp eq i32 %c,7
    br i1 %b,label %first,label %second
  first: %one=call i64 %cb()
    ret i64 %one
  second: %two=call i64 %cb()
    ret i64 %two
  done: ret i64 0
  )",true,true,0,32);
  callbackRequirement("nonzero optional callback",R"(
    %zero=icmp eq i32 %c,0
    br i1 %zero,label %done,label %which
  which: %b=icmp eq i32 %c,7
    br i1 %b,label %first,label %done
  first: %one=call i64 %cb()
    ret i64 %one
  done: ret i64 0
  )",false,true,0,32);
  callbackRequirement("counted callback loop",R"(
    %zero=icmp eq i32 %c,0
    br i1 %zero,label %done,label %loop
  loop: %v=call i64 %cb()
    %b=icmp eq i32 %c,7
    br i1 %b,label %loop,label %done
  done: ret i64 0
  )",true,true,0,32);
  emittedContractIsNotSource();
  control("fixed", {}, false, true);
  control("untrusted old", {"arg:untrusted"}, false, false);
  control("untrusted checked", {"arg:untrusted"}, true, true);
  control("bounded readonly", {"arg:sz:1", "arg:readonly"}, true, true);
  control("nullable", {"arg:nullable"}, true, false);
  control("trusted", {"arg:trusted"}, true, false);
  control("existing", {"arg:nonnull"}, true, false);
  control("address", {"arg:address"}, true, false);
  control("context", {"arg:ctx"}, true, false);
  control("arena", {"arg:arena"}, true, false);
  control("unknown role", {"arg:other"}, true, false);
  control("private", {}, true, false, true);
  control("unused", {}, true, false, false, true);
  control("retained source", {}, true, true, false, false, true);
  control("retained untrusted", {"arg:untrusted"}, true, true, false, false, true);
  std::printf("IMAGE_NONNULL_CONTRACTS cases=%u instructions_preserved=1 contracts_preserved=1\n", cases);
}
