// SPDX-License-Identifier: GPL-2.0-only
// Host binding controls only: original native functions are never executed.
#include "call_declarations.h"
#include "declarations.h"
#include "stock_kfuncs.h"
#include "../plan/asm_inline_lifter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 if (argc!=3)return 2;
 ebpfos::BTF image(argv[1]);if(!image.data)return 3;
 auto list=ebpfos::native_set::read(argv[2]);
 auto object=llvm::object::ObjectFile::createObjectFile(argv[1]);
 if(!object){consumeError(object.takeError());return 8;}
 auto registered=ebpfos::native_set::registeredKfuncFlags(*object->getBinary());
 struct Case {const char *name,*target,*assembly,*declaration;unsigned expected;bool selected;};
 Case cases[]={
  {"ordinary","preempt_schedule_thunk","call preempt_schedule_thunk","",1,true},
  {"spelling","preempt_schedule_thunk","callq  preempt_schedule_thunk # source comment","",1,true},
  {"encoded","preempt_schedule_thunk",".byte 0xe8\n.long preempt_schedule_thunk-.-4","",1,true},
  {"notrace","preempt_schedule_notrace_thunk","call preempt_schedule_notrace_thunk","",1,true},
  {"not-declared","preempt_schedule_thunk","call preempt_schedule_thunk","",0,false},
  {"return-value","native_read_cr0","call native_read_cr0","",0,true},
  {"argument","__preempt_count_add","call __preempt_count_add","",0,true},
  {"existing","preempt_schedule_thunk","call preempt_schedule_thunk","declare void @preempt_schedule_thunk()\n",0,true},
  {"conflict","preempt_schedule_thunk","call preempt_schedule_thunk","declare i64 @preempt_schedule_thunk(i32)\n",0,true},
  {"unregistered","not_a_native_function","call not_a_native_function","",0,true},
  {"no-call","preempt_schedule_thunk","nop","",0,true},
  {"set-DF","preempt_schedule_thunk","std; call preempt_schedule_thunk","",1,true},
  {"wrong-register","preempt_schedule_thunk","call preempt_schedule_thunk","",0,true},
  {"stack-from-argument","preempt_schedule_thunk","call preempt_schedule_thunk","",0,true},
  {"narrow-stack","preempt_schedule_thunk","call preempt_schedule_thunk","",0,true},
 };
 for(bool imageIdentity:{false,true})for(auto &test:cases) {
  LLVMContext context;auto module=std::make_unique<Module>(test.name,context);
  module->setDataLayout("e-p:64:64");auto *signature=FunctionType::get(Type::getVoidTy(context),false);
  bool argument=StringRef(test.name)=="stack-from-argument",narrow=StringRef(test.name)=="narrow-stack";
  auto *word=narrow?Type::getInt32Ty(context):Type::getInt64Ty(context);
  auto *caller=Function::Create(argument?FunctionType::get(Type::getVoidTy(context),{word},false):signature,GlobalValue::ExternalLinkage,"caller",*module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",caller));
  auto *metadata=MDNode::get(context,{MDString::get(context,"rsp")});
  auto *read=Intrinsic::getDeclaration(module.get(),Intrinsic::read_register,{word});
  Value *stack=argument?static_cast<Value *>(caller->getArg(0)):
      static_cast<Value *>(builder.CreateCall(read,{MetadataAsValue::get(context,metadata)}));
  auto *assembly=InlineAsm::get(FunctionType::get(word,{word},false),test.assembly,
      StringRef(test.name)=="wrong-register"?"={rax},{rax},~{dirflag},~{fpsr},~{flags}":"={rsp},{rsp},~{dirflag},~{fpsr},~{flags}",true);
  auto *call=builder.CreateCall(assembly,{stack});
  auto *write=Intrinsic::getDeclaration(module.get(),Intrinsic::write_register,{word});
  builder.CreateCall(write,{MetadataAsValue::get(context,metadata),call});builder.CreateRetVoid();
  if(StringRef(test.declaration).starts_with("declare void"))Function::Create(signature,GlobalValue::ExternalLinkage,test.target,*module);
  else if(StringRef(test.declaration).starts_with("declare i64"))Function::Create(FunctionType::get(builder.getInt64Ty(),{builder.getInt32Ty()},false),GlobalValue::ExternalLinkage,test.target,*module);
  auto selection=list;if(!test.selected){selection.sources.clear();selection.entries.clear();}
  auto identity=[&](StringRef name,unsigned id) {
   if(imageIdentity)return test.selected && registered.count(id)!=0;
   auto entry=selection.sources.find(name.str());
   return entry!=selection.sources.end() && entry->second==name && selection.entries.count(name.str());
  };
  auto actual=ebpfos::native_set::materializeNativeVoidCallDeclarations(*module,image,identity);
  if(actual!=test.expected || call->getCalledOperand()!=assembly || call->getArgOperand(0)!=stack ||
     assembly->getAsmString()!=test.assembly || call->use_empty() || stack->use_empty())return 4;
  if(actual) {
   auto *target=module->getFunction(test.target);
   if(!target || !target->isDeclaration() || !target->getReturnType()->isVoidTy() || !target->arg_empty() ||
      target->getCallingConv()!=CallingConv::C || target->hasFnAttribute(Attribute::ReadNone) ||
      target->getAttributes().hasFnAttr("ebpfos.asm.stack-identity"))return 5;
  }
  if(ebpfos::native_set::materializeNativeVoidCallDeclarations(*module,image,identity))return 6;
  if(verifyModule(*module,&errs()))return 7;
  if(StringRef(test.name)=="set-DF") {
   std::string diagnostic;
   if(asm_lifter::liftInlineComputation(call,assembly,&diagnostic,nullptr,nullptr,true))return 9;
   outs()<<"set-DF downstream refusal: "<<diagnostic<<'\n';
   if(verifyModule(*module,&errs()))return 10;
  }
  outs()<<(imageIdentity?"image/":"selection/")<<test.name<<" PASS\n";
 }
}
