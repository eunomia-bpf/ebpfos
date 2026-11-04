// SPDX-License-Identifier: GPL-2.0-only
#include "required_object_arguments.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
#include <cstdlib>
using namespace llvm;
static unsigned cases;
static void control(StringRef name,StringRef body,bool expected,
                    bool marker=true,bool extra=false,bool local=false) {
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseAssemblyString("define i64 @entry(ptr %p,i1 %c) null_pointer_is_valid {\n"+
      body.str()+"\n}\n",diagnostic,context);
  if(!module){diagnostic.print("required object",errs());std::exit(1);}
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  module->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *function=module->getFunction("entry");
  if(local)function->setLinkage(GlobalValue::InternalLinkage);
  if(marker)function->getArg(0)->addAttr(Attribute::get(context,"ebpfos.typed.object"));
  DIBuilder debug(*module);auto *file=debug.createFile("required-object.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
  auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *member=debug.createMemberType(file,"value",file,1,64,64,0,DINode::FlagZero,word);
  auto *record=debug.createStructType(file,"record",file,1,128,64,DINode::FlagZero,nullptr,
      debug.getOrCreateArray({member}));
  auto *pointer=debug.createPointerType(record,64);
  auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray({word,pointer,word}));
  auto *scope=debug.createFunction(file,"entry","entry",file,1,type,1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function->setSubprogram(scope);
  SmallVector<Metadata *,4> tags;
  for(StringRef tag:{"arg:trusted","arg:nullable"})
    tags.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,tag)}));
  if(extra)tags.push_back(MDTuple::get(context,{
      MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:context")}));
  auto *variable=debug.createParameterVariable(scope,"p",1,file,1,pointer,true,
      DINode::FlagZero,debug.getOrCreateArray(tags));
  debug.insertDbgValueIntrinsic(function->getArg(0),variable,debug.createExpression(),
      DILocation::get(context,1,1,scope),function->getEntryBlock().getTerminator());
  debug.finalize();
  unsigned before=0;for(Instruction &instruction:instructions(function))++before;
  auto changed=ebpfos::requireInferredObjectArguments(*function);
  unsigned after=0;for(Instruction &instruction:instructions(function))++after;
  unsigned nullable=0;
  for(DINode *node:scope->getRetainedNodes())if(auto *value=dyn_cast<DILocalVariable>(node))
    for(Metadata *metadata:value->getAnnotations()->operands())
      nullable+=cast<MDString>(cast<MDTuple>(metadata)->getOperand(1))->getString()=="arg:nullable";
  if(changed!=unsigned(expected) || nullable!=unsigned(!expected) || before!=after ||
      function->getArg(0)->hasNonNullAttr() || verifyModule(*module,&errs()) ||
      ebpfos::requireInferredObjectArguments(*function)) {
    errs()<<"required object mismatch "<<name<<" changed="<<changed<<" nullable="<<nullable<<'\n';std::exit(2);
  }
  ++cases;
}
int main() {
  control("required load","%v=load i64,ptr %p\nret i64 %v",true);
  control("required store","store i64 7,ptr %p\nret i64 7",true);
  control("required pointer store","store ptr null,ptr %p\nret i64 7",true);
  control("required atomic","%v=atomicrmw add ptr %p,i64 1 seq_cst\nret i64 %v",true);
  control("bounded interior access","%q=getelementptr i8,ptr %p,i64 8\n%v=load i64,ptr %q\nret i64 %v",true);
  control("outside source extent","%q=getelementptr i8,ptr %p,i64 16\n%v=load i64,ptr %q\nret i64 %v",false);
  control("publication without pointee access","%v=ptrtoint ptr %p to i64\nret i64 %v",false);
  control("optional access",R"(br i1 %c,label %read,label %done
read: %v=load i64,ptr %p
ret i64 %v
done: ret i64 0)",false);
  control("source NULL check",R"(%null=icmp eq ptr %p,null
br i1 %null,label %done,label %read
read: %v=load i64,ptr %p
ret i64 %v
done: ret i64 0)",false);
  control("explicit source contract","%v=load i64,ptr %p\nret i64 %v",false,false);
  control("other source role","%v=load i64,ptr %p\nret i64 %v",false,true,true);
  control("local definition","%v=load i64,ptr %p\nret i64 %v",false,true,false,true);
  control("late NULL observation","%v=load i64,ptr %p\n%n=icmp eq ptr %p,null\n%x=zext i1 %n to i64\nret i64 %x",false);
  control("each source branch requires memory",R"(br i1 %c,label %a,label %b
a: %v=load i64,ptr %p
ret i64 %v
b: store i64 9,ptr %p
ret i64 9)",true);
  std::printf("required object controls passed: %u\n",cases);
}
