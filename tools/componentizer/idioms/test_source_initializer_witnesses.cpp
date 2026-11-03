// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_selection.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
  unsigned checks=0;
  auto expect=[&](bool value){
    ++checks;if(!value) {
      std::fprintf(stderr,"INITIALIZER_WITNESS_FAILED check=%u\n",checks);
      std::abort();
    }
  };
  for(unsigned control=0;control<16;++control) {
    LLVMContext context;Module module("initializer witnesses",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64");
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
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
    auto *bindingDebug=debug.createGlobalVariableExpression(file,"object","object",file,1,type,false,false);
    object->addDebugInfo(objectDebug);leaf->addDebugInfo(leafDebug);debug.finalize();
    if(control==1)appendToCompilerUsed(module,{object});
    if(control==2)appendToUsed(module,{leaf});
    if(control==3)appendToCompilerUsed(module,{leaf});
    if(control==4)leaf->setExternallyInitialized(true);
    if(control==5)object->setLinkage(GlobalValue::WeakAnyLinkage);
    if(control==8 || control==15) {
      leaf->setInitializer(nullptr);leaf->setLinkage(GlobalValue::ExternalLinkage);
    }
    if(control==9)leaf->setInitializer(ConstantExpr::getPtrToInt(object,word));
    auto *function=Function::Create(FunctionType::get(word,{},false),
                                    GlobalValue::ExternalLinkage,"witness_read",module);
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
    bool rootAvailable=control!=1 && control!=5 && control!=10 && control!=11 && control!=12;
    bool leafAvailable=control==0 || control==7 || control==9 || control==13 || control==14;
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
    if(control==0) {
      // A linker descriptor may acquire its own public debug type after
      // source retention. It cannot replace the original source witness.
      object->addDebugInfo(bindingDebug);objectDescriptions.clear();
      ebpfos::sourceGlobalDebug(*object,objectDescriptions);
      expect(objectDescriptions.size()==1 && objectDescriptions[0]==objectDebug);
      auto *saved=ebpfos::sourceGlobalMetadata(*object,"ebpfos.source.global.debug");
      object->setMetadata("ebpfos.source.global.debug",MDNode::get(context,{}));
      objectDescriptions.clear();ebpfos::sourceGlobalDebug(*object,objectDescriptions);
      expect(objectDescriptions.empty());
      object->setMetadata("ebpfos.source.global.debug",saved);
      object->eraseMetadata(LLVMContext::MD_dbg);
    }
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
    if(control>=13) {
      // A later opaque assembler use has no LLVM operand to follow. Restore
      // the evidence's storage/debug graph before continuing compilation.
      CallInst *opaque=nullptr;
      if(control==14)module.setModuleInlineAsm(".quad object");
      else {
        builder.SetInsertPoint(function->getEntryBlock().getTerminator());
        opaque=builder.CreateCall(InlineAsm::get(
            FunctionType::get(builder.getVoidTy(),false),"movq object(%rip), %rax",
            "~{rax},~{memory}",true));
      }
      auto emit=[&](StringRef phase) {
        if(argc!=2 || control!=13)return;
        std::error_code error;
        raw_fd_ostream output(std::string(argv[1])+"-late-"+phase.str()+".bc",error);
        expect(!error);WriteBitcodeToFile(module,output);
      };
      emit("before");
      unsigned restored=ebpfos::preserveInitializerWitnesses(module);
      emit("after");
      expect(restored==(control==15?3u:4u));
      expect(object->hasExternalLinkage());
      expect(control==15?leaf->isDeclaration():leaf->hasInternalLinkage());
      emitted.clear();object->getDebugInfo(emitted);
      expect(emitted.size()==1 && emitted[0]==objectDebug);
      emitted.clear();leaf->getDebugInfo(emitted);
      expect(emitted.size()==1 && emitted[0]==leafDebug);
      expect(ebpfos::preserveInitializerWitnesses(module)==0);
      expect(!verifyModule(module,&errs()));
      if(opaque)opaque->eraseFromParent();else module.setModuleInlineAsm("");
      expect(ebpfos::preserveInitializerWitnesses(module)==(control==15?3u:4u));
      expect(ebpfos::preserveInitializerWitnesses(module)==0);
      expect(!verifyModule(module,&errs()));
    }
  }
  {
    LLVMContext context;Module module("loader metadata",context);
    auto *value=ConstantDataArray::getString(context,"GPL");
    auto *license=new GlobalVariable(module,value->getType(),true,
        GlobalValue::ExternalLinkage,value,"component_license");
    license->setSection("license");
    auto *ordinary=new GlobalVariable(module,value->getType(),true,
        GlobalValue::ExternalLinkage,value,"ordinary_unused_data");
    expect(license->hasZeroLiveUses() && ordinary->hasZeroLiveUses());
    ebpfos::retainUnitInitializerWitnesses(module);
    expect(license->hasExternalLinkage() && !ebpfos::initializerWitnessInfo(*license));
    expect(ordinary->hasAvailableExternallyLinkage());
    expect(license->getInitializer()==value && license->getSection()=="license");
    expect(ebpfos::retainUnitInitializerWitnesses(module)==0);
    expect(!verifyModule(module,&errs()));
  }
  std::printf("INITIALIZER_WITNESS_CHECKS %u\n",checks);
}
