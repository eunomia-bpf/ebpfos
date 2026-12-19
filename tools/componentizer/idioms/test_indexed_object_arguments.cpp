// SPDX-License-Identifier: GPL-2.0-only
#include "indexed_object_arguments.h"
#include "constant_pointer_arguments.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
static unsigned cases;

static void check(StringRef name,StringRef body,bool accepted,bool local=true,
                  StringRef extra="",unsigned alignment=0,bool optionalOutput=false) {
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString(
      "%R=type {i64,i64}\n@g=global i64 0\n"
      "define internal void @selected(ptr %base,i64 %index,i64 %value){\n"+
      body.str()+"\n}\n"
      "define void @root(ptr %p,i64 %n,i64 %v){"
      "call void @selected(ptr %p,i64 %n,i64 %v)\nret void}\n"+
      extra.str(),error,context);
  if(!module) {error.print("indexed",errs());std::exit(1);}
  module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  DIBuilder debug(*module);auto *file=debug.createFile("indexed.c",".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"test",true,"",0);
  auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
  SmallVector<Metadata *,2> members;
  for(unsigned i=0;i<2;++i)
    members.push_back(debug.createMemberType(file,"field"+std::to_string(i),
        file,1,64,64,i*64,DINode::FlagZero,word));
  auto *record=debug.createStructType(file,"R",file,1,128,64,DINode::FlagZero,
      nullptr,debug.getOrCreateArray(members));
  auto *pointer=debug.createPointerType(record,64);
  auto *signature=debug.createSubroutineType(
      debug.getOrCreateTypeArray({nullptr,pointer,word,word}));
  auto *function=module->getFunction("selected");
  auto flags=DISubprogram::SPFlagDefinition |
      (local ? DISubprogram::SPFlagLocalToUnit : DISubprogram::SPFlagZero);
  auto *scope=debug.createFunction(file,"selected","selected",file,1,
      signature,1,DINode::FlagPrototyped,flags);
  function->setSubprogram(scope);function->addFnAttr(Attribute::NoInline);
  debug.createParameterVariable(scope,"base",1,file,1,pointer,true);
  debug.createParameterVariable(scope,"index",2,file,1,word,true);
  debug.createParameterVariable(scope,"value",3,file,1,word,true);
  debug.finalize();
  for(Instruction &instruction:function->getEntryBlock())
    instruction.setDebugLoc(DILocation::get(context,1,0,scope));
  if(alignment)function->getArg(0)->addAttr(
      Attribute::getWithAlignment(context,Align(alignment)));
  if(verifyModule(*module,&errs()))std::exit(2);
  std::string before;raw_string_ostream original(before);
  module->print(original,nullptr);original.flush();
  unsigned changed=ebpfos::selectIndexedObjectArguments(*module);
  if(bool(changed)!=accepted || verifyModule(*module,&errs())) {
    errs()<<"case "<<name<<" selected "<<changed<<'\n';std::exit(3);
  }
  if(!accepted) {
    std::string after;raw_string_ostream retained(after);
    module->print(retained,nullptr);retained.flush();
    if(before!=after)std::exit(4);
  } else {
    auto *root=module->getFunction("root");CallInst *call=nullptr;
    for(Instruction &instruction:root->getEntryBlock())
      if(auto *candidate=dyn_cast<CallInst>(&instruction))call=candidate;
    auto *address=call ? dyn_cast<GetElementPtrInst>(call->getArgOperand(0)) : nullptr;
    if(!address || address->getPointerOperand()!=root->getArg(0) ||
        address->getOperand(1)!=root->getArg(1))std::exit(5);
    if(ebpfos::selectIndexedObjectArguments(*module))std::exit(6);
  }
  if (optionalOutput) {
    auto *root=module->getFunction("root");
    auto *call=cast<CallInst>(&root->getEntryBlock().front());
    root->setSection("component/root");
    function->setSection(".text");
    function->setCallingConv(CallingConv::Fast);
    call->setCallingConv(CallingConv::Fast);
    auto specialize=[&] {
      return ebpfos::specializeConstantPointerArguments(*module,ebpfos::ConstantArgumentMode::EntrySelector);
    };
    if(specialize())std::exit(7);
    call->setArgOperand(0,ConstantPointerNull::get(PointerType::getUnqual(context)));
    // The same null guard must leave an indirect call target unspecialized
    // regardless of whether the comparison or the call is visited first.
    auto *base=function->getArg(0);
    IRBuilder<> builder(function->getEntryBlock().getTerminator()->getSuccessor(0)->getTerminator());
    auto *invoke=builder.CreateCall(FunctionType::get(builder.getVoidTy(),false),base);
    if(specialize())std::exit(10);
    base->reverseUseList();
    if(specialize())std::exit(11);
    invoke->eraseFromParent();
    if(specialize()!=1 || verifyModule(*module,&errs()))std::exit(8);
    auto *bound=cast<CallInst>(&root->getEntryBlock().front());
    auto *copy=bound->getCalledFunction();
    if(copy==function || bound->arg_size()!=2 || bound->getArgOperand(0)!=root->getArg(1) ||
       bound->getArgOperand(1)!=root->getArg(2) || function->size()!=3 ||
       llvm::any_of(instructions(*copy),[](Instruction &i){return isa<StoreInst>(i);}))std::exit(9);
  }
  ++cases;
}

int main() {
  StringRef write="%q=getelementptr %R,ptr %base,i64 %index,i32 1\n"
      "store i64 %value,ptr %q\nret void";
  check("writer",write,true);
  check("public",write,false,false);
  check("address escaped",write,false,true,"@escape=global ptr @selected\n");
  check("early effect","store i64 %value,ptr @g\n"+write.str(),false);
  check("effect after view",R"(
    %q=getelementptr %R,ptr %base,i64 %index,i32 1
    store i64 %value,ptr @g
    store i64 %value,ptr %q
    ret void)",false);
  check("conditional store","br i1 true,label %write,label %done\nwrite:\n"+
      write.str()+"\ndone: ret void",false);
  check("NULL observation","%z=icmp eq ptr %base,null\n"+write.str(),false);
  check("optional output","%z=icmp ne ptr %base,null\nbr i1 %z,label %write,label %done\nwrite:\n"+
      write.str()+"\ndone: ret void",false,true,"",0,true);
  check("alignment",write,false,true,"",64);
  check("constant element",R"(
    %q=getelementptr %R,ptr %base,i64 1,i32 1
    store i64 %value,ptr %q
    ret void)",false);
  check("two indices",R"(
    %j=add i64 %index,1
    %r=getelementptr %R,ptr %base,i64 %j,i32 0
    %q=getelementptr %R,ptr %base,i64 %index,i32 1
    store i64 %value,ptr %q
    store i64 %value,ptr %r
    ret void)",false);
  check("recursion","call void @selected(ptr %base,i64 %index,i64 %value)\n"+
      write.str(),false);
  check("asm caller",write,false,true,R"(
    define void @asm_user(){
      call void asm sideeffect "call selected",""()
      ret void
    })");
  check("mandatory read",R"(
    %q=getelementptr %R,ptr %base,i64 %index,i32 1
    %v=load volatile i64,ptr %q
    ret void)",true);
  outs()<<"INDEXED_OBJECT_ARGUMENTS cases="<<cases
      <<" refused_unchanged=1 idempotent=1\n";
}
