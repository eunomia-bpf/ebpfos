// SPDX-License-Identifier: GPL-2.0-only
// One native entry-padding family, not an admission or kernel execution test.
#include "native_entry_padding.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cstdlib>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext c;Module module("native-entry-padding-family",c);
  module.setTargetTriple("x86_64-unknown-linux-gnu");
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  module.addModuleFlag(Module::Min,"cf-protection-branch",1);
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *word=Type::getInt64Ty(c);auto *ptr=PointerType::getUnqual(c);
  unsigned controls=0;auto check=[&](bool okay){if(!okay){errs()<<"failed control "<<controls<<'\n';std::exit(1);}++controls;};
  DIBuilder debug(module);auto *file=debug.createFile("native-entry-family.c","compiler");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"native-entry-family",true,"",0);
  auto *description=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
  auto *input=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,
    ConstantInt::get(word,0),"entry_family_input");
  auto *output=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,
    ConstantInt::get(word,0),"entry_family_output");
  auto describe=[&](Function *f,unsigned sourceArguments=0) {
    SmallVector<Metadata *,8> types{f->getReturnType()->isVoidTy()?nullptr:description};
    types.resize(sourceArguments+1,description);
    f->setSubprogram(debug.createFunction(file,f->getName(),f->getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)),1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));
  };
  SmallVector<Function *,8> selected;
  for(unsigned n=0;n<8;++n) {
    SmallVector<Type *,8> parameters;
    if(n==7)parameters={ptr,word};else parameters.resize(n,word);
    auto *f=Function::Create(FunctionType::get(n==7?Type::getVoidTy(c):word,parameters,false),
      GlobalValue::ExternalLinkage,"before_"+Twine(n),module);
    f->addFnAttr(Attribute::NoInline);f->addFnAttr("patchable-function-entry","0");
    f->addFnAttr("patchable-function-prefix","16");
    IRBuilder<> b(BasicBlock::Create(c,"entry",f));Value *value=b.getInt64(17);
    if(n==7) {
      for(unsigned k=0;k<3;++k)b.CreateStore(b.CreateAdd(f->getArg(1),b.getInt64(k*19)),
        b.CreateConstGEP1_64(word,f->getArg(0),k));
      b.CreateRetVoid();
    } else {
      for(auto &arg:f->args())value=b.CreateXor(b.CreateMul(value,b.getInt64(33)),&arg);
      b.CreateRet(value);
    }
    ValueToValueMapTy mapping;auto *copy=CloneFunction(f,mapping);copy->setName("after_"+Twine(n));
    auto prefix=copy->getFnAttribute("patchable-function-prefix");
    check(ebpfos::native_set::reserveNativeEntryPadding(*copy).empty());
    check(copy->getFnAttribute("patchable-function-prefix")==prefix);
    check(copy->getInstructionCount()==f->getInstructionCount());selected.push_back(copy);
  }
  auto make=[&](StringRef name){
    auto *f=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,name,module);
    IRBuilder<> b(BasicBlock::Create(c,"entry",f));b.CreateRet(b.getInt64(0));return f;};
  for(unsigned width:{1,8,16,32,64,0}) {
    auto *type=width?static_cast<Type *>(Type::getIntNTy(c,width)):Type::getVoidTy(c);
    auto *f=Function::Create(FunctionType::get(type,false),GlobalValue::ExternalLinkage,
      "fast_zero_"+Twine(width),module);f->setCallingConv(CallingConv::Fast);describe(f);
    f->addFnAttr(Attribute::NoInline);
    IRBuilder<> ir(BasicBlock::Create(c,"entry",f));
    auto *in=ir.CreateLoad(word,input);in->setVolatile(true);
    auto *out=ir.CreateLoad(word,output);out->setVolatile(true);
    auto *value=ir.CreateXor(in,ir.CreateAdd(ir.CreateMul(out,ir.getInt64(33)),ir.getInt64(width)));
    ir.CreateStore(value,output)->setVolatile(true);
    if(width)ir.CreateRet(ir.CreateTruncOrBitCast(value,type));else ir.CreateRetVoid();
    ValueToValueMapTy mapping;auto *original=CloneFunction(f,mapping);
    original->setName("fast_before_"+Twine(width));original->setCallingConv(CallingConv::C);
    original->setSubprogram(nullptr);
    check(ebpfos::native_set::reserveNativeEntryPadding(*f).empty());
    check(f->getCallingConv()==CallingConv::Fast && f->getInstructionCount()==original->getInstructionCount());
    selected.push_back(f);
  }
  for(unsigned kind=0;kind<6;++kind) {
    auto *type=kind==2?static_cast<Type *>(ptr):word;
    auto *f=Function::Create(FunctionType::get(type,kind==1?ArrayRef<Type *>({word}):ArrayRef<Type *>(),kind==3),
      GlobalValue::ExternalLinkage,"fast_refused",module);f->setCallingConv(CallingConv::Fast);
    if(kind!=0)describe(f,kind==4?1:kind==1?1:0);
    IRBuilder<> ir(BasicBlock::Create(c,"entry",f));
    ir.CreateRet(kind==2?static_cast<Value *>(ConstantPointerNull::get(ptr)):ir.getInt64(0));
    auto triple=module.getTargetTriple();if(kind==5)module.setTargetTriple("x86_64-pc-windows-msvc");
    auto attrs=f->getAttributes();
    check(ebpfos::native_set::reserveNativeEntryPadding(*f)=="native_calling_convention" && f->getAttributes()==attrs);
    module.setTargetTriple(triple);f->eraseFromParent();
  }
  {
    auto *f=make("no_ibt");f->addFnAttr(Attribute::NoCfCheck);
    check(ebpfos::native_set::reserveNativeEntryPadding(*f).empty() && f->hasFnAttribute(Attribute::NoCfCheck));
    f->eraseFromParent();
  }
  for(StringRef section:{".entry.text",".head.text",".init.text"}) {
    auto *f=make("context");f->setSection(section);auto attrs=f->getAttributes();
    check(ebpfos::native_set::reserveNativeEntryPadding(*f)=="native_entry_context" && f->getAttributes()==attrs);f->eraseFromParent();
  }
  for(StringRef bytes:{"1","4","8","invalid"}) {
    auto *f=make("padding");f->addFnAttr("patchable-function-entry",bytes);auto attrs=f->getAttributes();
    check(ebpfos::native_set::reserveNativeEntryPadding(*f)=="existing_entry_padding" && f->getAttributes()==attrs);f->eraseFromParent();
  }
  for(unsigned kind=0;kind<5;++kind) {
    auto *f=make("refused");
    if(kind==0)f->deleteBody();
    if(kind==1)f->setLinkage(GlobalValue::WeakAnyLinkage);
    if(kind==2)f->setLinkage(GlobalValue::AvailableExternallyLinkage);
    if(kind==3)f->setCallingConv(CallingConv::Fast);
    if(kind==4)f->addFnAttr(Attribute::Naked);
    auto attrs=f->getAttributes();check(!ebpfos::native_set::reserveNativeEntryPadding(*f).empty() && f->getAttributes()==attrs);f->eraseFromParent();
  }
  auto triple=module.getTargetTriple();module.setTargetTriple("aarch64-unknown-linux-gnu");
  check(ebpfos::native_set::reserveNativeEntryPadding(*selected[0])=="native_architecture");module.setTargetTriple(triple);
  auto layout=module.getDataLayout();module.setDataLayout("e-p:32:32");
  check(ebpfos::native_set::reserveNativeEntryPadding(*selected[0])=="native_architecture");module.setDataLayout(layout);
  auto *instrumented=make("instrumented");instrumented->addFnAttr("fentry-call","true");instrumented->addFnAttr("fentry-record","true");
  check(ebpfos::native_set::reserveNativeEntryPadding(*instrumented).empty());
  check(instrumented->getFnAttribute("fentry-call").getValueAsString()=="true" && instrumented->getFnAttribute("fentry-record").getValueAsString()=="true");instrumented->eraseFromParent();
  auto *noinstr=make("noinstr_entry");noinstr->setSection(".noinstr.text");
  noinstr->addFnAttr(Attribute::NoProfile);noinstr->addFnAttr(Attribute::NoInline);
  noinstr->addFnAttr("patchable-function-prefix","16");
  auto excluded=noinstr->getAttributes();
  check(ebpfos::native_set::reserveNativeEntryPadding(*noinstr).empty());
  auto reserved=noinstr->getAttributes();
  noinstr->removeFnAttr("patchable-function-entry");
  check(noinstr->getAttributes()==excluded && noinstr->getSection()==".noinstr.text");
  noinstr->setAttributes(reserved);selected.push_back(noinstr);
  for(StringRef section:{".entry.text",".head.text",".init.text"}) {
    auto *early=make("early_entry");early->setSection(section);
    auto attributes=early->getAttributes();
    check(ebpfos::native_set::reserveNativeEntryPadding(*early)=="native_entry_context" &&
      early->getAttributes()==attributes && early->getSection()==section);early->eraseFromParent();
  }
  auto attrs=selected[0]->getAttributes();check(ebpfos::native_set::reserveNativeEntryPadding(*selected[0]).empty() && selected[0]->getAttributes()==attrs);
  auto globals=module.global_size();SmallVector<Function *,2> duplicates{selected[0],selected[0]};
  check(!ebpfos::native_set::publishNativeEntryReservations(module,duplicates) && module.global_size()==globals);
  check(ebpfos::native_set::publishNativeEntryReservations(module,selected));
  check(!ebpfos::native_set::publishNativeEntryReservations(module,selected));
  debug.finalize();check(!verifyModule(module,&errs()));
  {
    auto *blacklist=module.getGlobalVariable("__ebpfos_native_entry_kprobe_blacklist",true);
    check(blacklist && blacklist->getSection()=="_kprobe_blacklist" &&
      cast<ArrayType>(blacklist->getValueType())->getNumElements()==selected.size());
    Module consumer("consumer",c);consumer.setTargetTriple(module.getTargetTriple());
    consumer.setDataLayout(module.getDataLayout());
    auto *table=new GlobalVariable(consumer,ptr,true,GlobalValue::ExternalWeakLinkage,
      nullptr,"ebpfos_native_entry_functions");
    auto *count=new GlobalVariable(consumer,Type::getInt32Ty(c),true,
      GlobalValue::ExternalWeakLinkage,nullptr,"ebpfos_native_entry_function_count");
    auto *function=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,
      "reserved",consumer);IRBuilder<> ir(BasicBlock::Create(c,"entry",function));ir.CreateRet(ir.getInt64(1));
    check(ebpfos::native_set::reserveNativeEntryPadding(*function).empty());
    check(ebpfos::native_set::publishNativeEntryReservations(consumer,{function}) &&
      table->hasInitializer() && count->hasInitializer() && !table->hasExternalWeakLinkage());
    check(!verifyModule(consumer,&errs()));
  }
  for(unsigned kind=0;kind<4;++kind) {
    Module bad("consumer-collision",c);bad.setTargetTriple(module.getTargetTriple());
    bad.setDataLayout(module.getDataLayout());
    new GlobalVariable(bad,kind>=2?static_cast<Type *>(word):ptr,kind!=0,
      kind==1?GlobalValue::ExternalLinkage:GlobalValue::ExternalWeakLinkage,nullptr,
      kind==3?"ebpfos_native_entry_function_count":"ebpfos_native_entry_functions");
    auto *function=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,
      "reserved",bad);IRBuilder<> ir(BasicBlock::Create(c,"entry",function));ir.CreateRet(ir.getInt64(1));
    ebpfos::native_set::reserveNativeEntryPadding(*function);auto count=bad.global_size();
    check(!ebpfos::native_set::publishNativeEntryReservations(bad,{function}) && bad.global_size()==count);
  }
  std::error_code error;raw_fd_ostream out(argv[1],error);if(error)return 2;WriteBitcodeToFile(module,out);
  outs()<<"native_entry_cases="<<selected.size()<<" controls="<<controls<<" kernel_execution=0\n";
}
