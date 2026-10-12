// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_selection.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks=0;
  auto expect=[&](bool value){++checks;if(!value)std::abort();};
  for(unsigned control=0;control<13;++control) {
    LLVMContext context;Module module("initializer witnesses",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64");
    auto *word=Type::getInt64Ty(context);auto *pointer=PointerType::get(context,0);
    auto *leaf=new GlobalVariable(module,word,false,GlobalValue::InternalLinkage,
                                  ConstantInt::get(word,31),"leaf");
    auto *object=new GlobalVariable(module,pointer,false,GlobalValue::ExternalLinkage,
                                    leaf,"object");
    auto *cpu=new GlobalVariable(module,pointer,false,GlobalValue::ExternalLinkage,
                                 object,"cpu");cpu->setSection(".data..percpu");
    DIBuilder debug(module);
    auto *file=debug.createFile("initializer-witness.c",".");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
    auto *type=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
    auto *objectDebug=debug.createGlobalVariableExpression(file,"object","object",file,1,
        debug.createPointerType(type,64),false,true);
    auto *leafDebug=debug.createGlobalVariableExpression(file,"leaf","leaf",file,1,type,false,true);
    object->addDebugInfo(objectDebug);leaf->addDebugInfo(leafDebug);debug.finalize();
    if(control==1)appendToCompilerUsed(module,{object});
    if(control==2)appendToUsed(module,{leaf});
    if(control==3)appendToCompilerUsed(module,{leaf});
    if(control==4)leaf->setExternallyInitialized(true);
    if(control==5)object->setLinkage(GlobalValue::WeakAnyLinkage);
    if(control==8) {
      leaf->setInitializer(nullptr);leaf->setLinkage(GlobalValue::ExternalLinkage);
    }
    if(control==9)leaf->setInitializer(ConstantExpr::getPtrToInt(object,word));
    auto *function=Function::Create(FunctionType::get(word,{},false),
                                    GlobalValue::ExternalLinkage,"read",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    if(control==6)builder.CreateLoad(word,leaf);
    if(control==10) {
      auto *escape=Function::Create(FunctionType::get(builder.getVoidTy(),{pointer},false),
                                    GlobalValue::ExternalLinkage,"escape",module);
      builder.CreateCall(escape,{object});
    }
    if(control==11)builder.CreateCall(InlineAsm::get(
        FunctionType::get(builder.getVoidTy(),false),"# opaque assembler symbol",
        "~{memory}",true));
    if(control==12)module.setModuleInlineAsm(".globl object");
    builder.CreateRet(builder.getInt64(0));
    ebpfos::retainCpuInitializer(*cpu);
    auto *initial=cpu->getInitializer();cpu->setInitializer(nullptr);
    auto objectInitial=object->getInitializer();
    auto *leafInitial=leaf->hasInitializer()?leaf->getInitializer():nullptr;
    ebpfos::preserveInitializerWitnesses(module);
    bool rootAvailable=control!=1 && control!=5 && control!=10 && control<11;
    bool leafAvailable=control==0 || control==7 || control==9;
    expect(object->hasAvailableExternallyLinkage()==rootAvailable);
    expect(leaf->hasAvailableExternallyLinkage()==leafAvailable);
    expect(object->getInitializer()==objectInitial &&
        (leaf->hasInitializer()?leaf->getInitializer():nullptr)==leafInitial);
    expect(object->hasDefinitiveInitializer()==(control!=5));
    expect(mdconst::dyn_extract<Constant>(cpu->getMetadata("ebpfos.percpu.initializer")->getOperand(0))==initial);
    SmallVector<DIGlobalVariableExpression *,2> objectDescriptions,leafDescriptions;
    ebpfos::sourceGlobalDebug(*object,objectDescriptions);
    ebpfos::sourceGlobalDebug(*leaf,leafDescriptions);
    expect(objectDescriptions.size()==1 && objectDescriptions[0]==objectDebug);
    expect(leafDescriptions.size()==1 && leafDescriptions[0]==leafDebug);
    SmallVector<DIGlobalVariableExpression *,2> emitted;
    object->getDebugInfo(emitted);expect(emitted.empty()==rootAvailable);
    expect(!verifyModule(module,&errs()));
    expect(ebpfos::preserveInitializerWitnesses(module)==0);
    if(control==7) {
      // A newly introduced ordinary use must restore the entire dependency graph.
      builder.SetInsertPoint(function->getEntryBlock().getTerminator());
      builder.CreateLoad(pointer,object);
      expect(ebpfos::preserveInitializerWitnesses(module)==4);
      expect(object->hasExternalLinkage() && leaf->hasInternalLinkage());
      emitted.clear();object->getDebugInfo(emitted);expect(emitted.size()==1 && emitted[0]==objectDebug);
      expect(!verifyModule(module,&errs()));
    }
  }
  std::printf("INITIALIZER_WITNESS_CHECKS %u\n",checks);
}
