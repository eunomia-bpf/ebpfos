// SPDX-License-Identifier: GPL-2.0-only
// Inspect stored/observed values after actual constant callback lowering.
#include "../static_calls/pass.cpp"
#include "../plan/koperation_emitter.h"
#include "../idioms/frame_addresses.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/stock_helper_reads.h"
#include "llvm/IR/Constants.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include <cassert>
#include <fstream>
using namespace llvm;
static void checkLiteralHelperControls() {
  for(StringRef mode:{"select","phi","unknown","poison","freeze","default","null-call","assembly-write","assembly-read"}) {
    LLVMContext context;Module module("literal-helper",context);
    module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-pc-linux-gnu");
    IRBuilder<> builder(context);auto *pointer=builder.getPtrTy();auto *integer=builder.getInt64Ty();
    auto *type=FunctionType::get(integer,{pointer,integer},false);
    auto *helper=Function::Create(type,GlobalValue::ExternalLinkage,"selector_helper",module);
    auto *entry=BasicBlock::Create(context,"entry",helper);builder.SetInsertPoint(entry);
    auto *fallback=BasicBlock::Create(context,"fallback",helper);
    auto *branch=builder.CreateSwitch(builder.CreatePtrToInt(helper->getArg(0),integer),fallback,3);
    for(unsigned index=0;index<3;++index) {
      auto *block=BasicBlock::Create(context,"case",helper);branch->addCase(builder.getInt64(index),block);
      builder.SetInsertPoint(block);
      if(mode=="null-call" && index==0)
        builder.CreateCall(FunctionType::get(integer,{integer},false),helper->getArg(0),{helper->getArg(1)});
      if(mode=="assembly-write" || mode=="assembly-read") {
        auto *assembly=InlineAsm::get(FunctionType::get(builder.getVoidTy(),{pointer},false),
          mode=="assembly-write" ? "movq %rax, ($0)" : "movq ($0), %rax","r,~{rax},~{memory}",true);
        builder.CreateCall(assembly,{helper->getArg(0)});
      }
      builder.CreateRet(builder.CreateAdd(helper->getArg(1),builder.getInt64(index)));
    }
    builder.SetInsertPoint(fallback);
    builder.CreateRet(builder.CreateCall(FunctionType::get(integer,{integer},false),helper->getArg(0),{helper->getArg(1)}));
    auto *caller=Function::Create(FunctionType::get(integer,{builder.getInt1Ty(),pointer,integer},false),
      GlobalValue::ExternalLinkage,"caller",module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    auto *one=ConstantExpr::getIntToPtr(builder.getInt64(1),pointer);
    Value *left=ConstantPointerNull::get(pointer);
    if(mode=="unknown")left=caller->getArg(1);
    if(mode=="poison")left=PoisonValue::get(pointer);
    if(mode=="default")left=ConstantExpr::getIntToPtr(builder.getInt64(3),pointer);
    Value *value=builder.CreateSelect(caller->getArg(0),left,one);
    if(mode=="freeze")value=builder.CreateFreeze(value);
    if(mode=="phi") {
      auto *leftBlock=BasicBlock::Create(context,"left",caller),*rightBlock=BasicBlock::Create(context,"right",caller);
      auto *join=BasicBlock::Create(context,"join",caller);builder.CreateCondBr(caller->getArg(0),leftBlock,rightBlock);
      builder.SetInsertPoint(leftBlock);builder.CreateBr(join);builder.SetInsertPoint(rightBlock);builder.CreateBr(join);
      builder.SetInsertPoint(join);auto *phi=builder.CreatePHI(pointer,2);
      phi->addIncoming(left,leftBlock);phi->addIncoming(one,rightBlock);value=phi;
    }
    auto *call=builder.CreateCall(helper,{value,caller->getArg(2)});builder.CreateRet(call);
    assert(!verifyModule(module,&errs()));CallbackSpecialize specialization;
    bool accepted=mode=="select" || mode=="phi" || mode=="assembly-read";
    assert(specialization.inlineLiteralHelper(call,helper)==accepted);
    if(accepted) {
      specialization.foldLiteralSwitches(*caller);
      for(auto &instruction:instructions(caller))if(auto *invoke=dyn_cast<CallBase>(&instruction))
        assert(invoke->isInlineAsm() || function(invoke->getCalledOperand()));
    } else assert(call->getCalledFunction()==helper);
    assert(!verifyModule(module,&errs()));
  }
}
static void checkLiteralSwitchControls() {
  checkLiteralHelperControls();
  for(StringRef mode:{"pointer","integer","phi","shared","unknown","poison","freeze","cycle"}) {
    LLVMContext context;Module module("literal-switch",context);module.setDataLayout("e-p:64:64");
    IRBuilder<> builder(context);auto *integer=builder.getInt64Ty();
    auto *function=Function::Create(FunctionType::get(integer,{builder.getInt1Ty(),builder.getInt1Ty(),integer},false),
      GlobalValue::ExternalLinkage,"source_switch",module);
    auto *entry=BasicBlock::Create(context,"entry",function);builder.SetInsertPoint(entry);
    Value *value=nullptr;
    if(mode=="phi") {
      auto *left=BasicBlock::Create(context,"left",function),*right=BasicBlock::Create(context,"right",function);
      auto *join=BasicBlock::Create(context,"join",function);builder.CreateCondBr(function->getArg(0),left,right);
      builder.SetInsertPoint(left);builder.CreateBr(join);builder.SetInsertPoint(right);builder.CreateBr(join);
      builder.SetInsertPoint(join);auto *phi=builder.CreatePHI(integer,2);
      phi->addIncoming(builder.getInt64(0),left);phi->addIncoming(builder.getInt64(1),right);value=phi;
    } else if(mode=="cycle") {
      auto *loop=BasicBlock::Create(context,"loop",function),*back=BasicBlock::Create(context,"back",function);
      auto *exit=BasicBlock::Create(context,"dispatch",function);builder.CreateBr(loop);builder.SetInsertPoint(loop);
      auto *phi=builder.CreatePHI(integer,2);phi->addIncoming(builder.getInt64(0),entry);phi->addIncoming(phi,back);
      builder.CreateCondBr(function->getArg(0),exit,back);builder.SetInsertPoint(back);builder.CreateBr(loop);
      builder.SetInsertPoint(exit);value=phi;
    } else if(mode=="pointer") {
      auto *one=ConstantExpr::getIntToPtr(builder.getInt64(1),builder.getPtrTy());
      auto *two=ConstantExpr::getIntToPtr(builder.getInt64(2),builder.getPtrTy());
      value=builder.CreatePtrToInt(builder.CreateSelect(function->getArg(0),ConstantPointerNull::get(builder.getPtrTy()),
        builder.CreateSelect(function->getArg(1),one,two)),integer);
    } else {
      Value *left=builder.getInt64(0);
      if(mode=="unknown")left=function->getArg(2);
      if(mode=="poison")left=PoisonValue::get(integer);
      value=builder.CreateSelect(function->getArg(0),left,builder.getInt64(1));
      if(mode=="freeze")value=builder.CreateFreeze(value);
    }
    auto *dispatch=builder.GetInsertBlock(),*fallback=BasicBlock::Create(context,"fallback",function);
    auto *branch=builder.CreateSwitch(value,fallback,4);builder.SetInsertPoint(fallback);builder.CreateRet(builder.getInt64(-1));
    BasicBlock *shared=nullptr;PHINode *returns=nullptr;
    for(unsigned index=0;index<4;++index) {
      auto *target=mode=="shared" && shared ? shared : BasicBlock::Create(context,"case",function);
      branch->addCase(builder.getInt64(index),target);
      if(mode=="shared") {
        if(!shared){shared=target;builder.SetInsertPoint(shared);returns=builder.CreatePHI(integer,4);builder.CreateRet(returns);}
        returns->addIncoming(builder.getInt64(9),dispatch);
      } else {builder.SetInsertPoint(target);builder.CreateRet(builder.getInt64(index));}
    }
    assert(!verifyModule(module,&errs()));CallbackSpecialize specialization;specialization.foldLiteralSwitches(*function);
    bool known=mode=="pointer" || mode=="integer" || mode=="phi" || mode=="shared";
    assert(bool(specialization.literalCasesRemoved)==known);
    assert(!verifyModule(module,&errs()));
  }
}
static void checkPrivateCallbackControls(const char *path,const char *btf) {
  for(StringRef mode:{"direct","select","freeze","represented","unknown","open","external","contract","bundle","optnone","assembly","mutation"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *helper=module->getFunction("invoke"),*caller=module->getFunction("observe_relay");
    assert(helper && caller);CallInst *forward=nullptr;
    for(auto &instruction:instructions(caller))if(auto *call=dyn_cast<CallInst>(&instruction))
      if(function(call->getCalledOperand())==helper)forward=call;
    assert(forward);
    if(mode!="represented") {helper->setName("unrepresented_callback_helper");helper->setSubprogram(nullptr);}
    if(mode=="unknown") {caller->setName("unrepresented_callback_caller");caller->setSubprogram(nullptr);}
    if(mode=="external")helper->setLinkage(GlobalValue::ExternalLinkage);
    if(mode=="contract")helper->setMetadata("ebpfos.source.write.fields",MDNode::get(context,{}));
    if(mode=="optnone")caller->addFnAttr(Attribute::OptimizeNone);
    IRBuilder<> builder(forward);
    if(mode!="open" && mode!="unknown")forward->setArgOperand(0,module->getFunction("target"));
    if(mode=="select")forward->setArgOperand(0,builder.CreateSelect(
      builder.CreateICmpNE(caller->getArg(1),builder.getInt64(0)),module->getFunction("target"),
      ConstantPointerNull::get(builder.getPtrTy())));
    if(mode=="freeze")forward->setArgOperand(0,builder.CreateFreeze(module->getFunction("target")));
    if(mode=="bundle") {
      SmallVector<Value *> arguments;for(auto &argument:forward->args())arguments.push_back(argument);
      OperandBundleDef bundle("deopt",std::vector<Value *>{builder.getInt32(1)});
      auto *call=CallInst::Create(forward->getFunctionType(),forward->getCalledOperand(),arguments,{bundle},"",forward);
      call->setCallingConv(forward->getCallingConv());call->setAttributes(forward->getAttributes());
      call->setDebugLoc(forward->getDebugLoc());forward->replaceAllUsesWith(call);forward->eraseFromParent();
    }
    if(mode=="mutation") {
      helper->setMemoryEffects(MemoryEffects::unknown());forward->setMemoryEffects(MemoryEffects::unknown());
      IRBuilder<> body(&*helper->getEntryBlock().getFirstInsertionPt());
      body.CreateCall(module->getOrInsertFunction("unknown_callback_writer",FunctionType::get(body.getVoidTy(),{},false)),{});
    }
    if(mode=="assembly") {
      IRBuilder<> body(&*helper->getEntryBlock().getFirstInsertionPt());
      body.CreateCall(InlineAsm::get(FunctionType::get(body.getVoidTy(),{},false),"nop","~{memory}",true),{});
    }
    CallbackSpecialize specialization;specialization.inlineLocalRecords(*module,btf);
    bool expected=mode=="direct" || mode=="select" || mode=="freeze" || mode=="mutation";
    // The counter covers the module; other unprotected callers can inline.
    // Refusals below are checked on this actual caller, not the global count.
    if(expected)assert(specialization.privateCallbackInlined);
    bool open=false,dependency=false,writer=false;
    for(auto &instruction:instructions(caller))if(auto *call=dyn_cast<CallBase>(&instruction)) {
      open |= !call->isInlineAsm() && !function(call->getCalledOperand());
      dependency |= function(call->getCalledOperand())==helper;
      writer |= function(call->getCalledOperand())==module->getFunction("unknown_callback_writer");
    }
    assert(dependency==!expected);
    if(mode!="select")assert(!open);
    if(mode=="mutation")assert(writer);
    assert(!verifyModule(*module,&errs()));
  }
}
static void checkAbsentCallbackControls(const char *btf) {
  for(StringRef mode:{"direct","phi","read-assembly","open","unguarded","other-call","write-assembly","bad-assembly","contract","bundle","optnone","erased"}) {
    LLVMContext context;Module module("absent-callback",context);
    module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-pc-linux-gnu");
    DIBuilder debug(module);auto *file=debug.createFile("absent-control.c",".");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"compiler control",true,"",0);
    auto *word=debug.createBasicType("long",64,dwarf::DW_ATE_signed);
    auto *opaque=debug.createForwardDecl(dwarf::DW_TAG_structure_type,"unrepresented_absent_storage",file,file,1);
    auto *pointer=debug.createPointerType(opaque,64);
    auto *callback=debug.createPointerType(debug.createSubroutineType(debug.getOrCreateTypeArray({word,word})),64);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,mode=="erased" ? pointer : callback,word,pointer}));
    IRBuilder<> builder(context);auto *integer=builder.getInt64Ty();auto *address=builder.getPtrTy();
    auto *helper=Function::Create(FunctionType::get(integer,{address,integer,address},false),
      GlobalValue::ExternalLinkage,"unrepresented_absent_helper",module);
    helper->setSubprogram(debug.createFunction(file,helper->getName(),helper->getName(),file,1,signature,1,
      DINode::FlagZero,DISubprogram::SPFlagDefinition));
    auto *entry=BasicBlock::Create(context,"entry",helper),*loop=BasicBlock::Create(context,"loop",helper);
    auto *invoke=BasicBlock::Create(context,"invoke",helper),*exit=BasicBlock::Create(context,"exit",helper);
    builder.SetInsertPoint(entry);
    if(mode=="read-assembly" || mode=="write-assembly" || mode=="bad-assembly") {
      bool writes=mode=="write-assembly";
      auto *assembly=InlineAsm::get(FunctionType::get(builder.getVoidTy(),writes ? ArrayRef<Type *>{address} : ArrayRef<Type *>{},false),
        writes ? "movq $$1, $0" : mode=="bad-assembly" ? ".byte 0xff" : "nop",writes ? "=*m,~{memory}" : "~{memory}",true);
      auto *effect=builder.CreateCall(assembly,writes ? ArrayRef<Value *>{helper->getArg(2)} : ArrayRef<Value *>{});
      if(writes)effect->addParamAttr(0,Attribute::get(context,Attribute::ElementType,integer));
    }
    builder.CreateBr(loop);builder.SetInsertPoint(loop);Value *value=helper->getArg(0);
    if(mode=="phi") {
      auto *merge=builder.CreatePHI(address,2);merge->addIncoming(value,entry);merge->addIncoming(ConstantPointerNull::get(address),invoke);value=merge;
    }
    if(mode=="unguarded")builder.CreateBr(invoke);
    else builder.CreateCondBr(builder.CreateICmpEQ(value,ConstantPointerNull::get(address)),exit,invoke);
    builder.SetInsertPoint(invoke);builder.CreateCall(FunctionType::get(integer,{integer},false),value,{helper->getArg(1)});
    builder.CreateBr(mode=="phi" ? loop : exit);builder.SetInsertPoint(exit);
    if(mode=="other-call")builder.CreateCall(FunctionType::get(integer,{integer},false),helper->getArg(2),{helper->getArg(1)});
    builder.CreateRet(helper->getArg(1));
    auto *caller=Function::Create(FunctionType::get(integer,{address,integer,address},false),
      GlobalValue::ExternalLinkage,"absent_caller",module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    Value *actual=caller->getArg(0);if(mode!="open")actual=ConstantPointerNull::get(address);
    SmallVector<Value *> actuals{actual,caller->getArg(1),caller->getArg(2)};
    CallInst *call=nullptr;
    if(mode=="bundle") {
      OperandBundleDef bundle("deopt",std::vector<Value *>{builder.getInt32(1)});
      call=builder.CreateCall(helper,actuals,{bundle});
    } else call=builder.CreateCall(helper,actuals);
    builder.CreateRet(call);debug.finalize();
    if(mode=="contract")helper->setMetadata("ebpfos.source.write.fields",MDNode::get(context,{}));
    if(mode=="optnone"){caller->addFnAttr(Attribute::OptimizeNone);caller->addFnAttr(Attribute::NoInline);}
    assert(!verifyModule(module,&errs()));
    CallbackSpecialize pass;pass.inlineLocalRecords(module,btf);
    bool expected=mode=="direct" || mode=="phi" || mode=="read-assembly";
    assert(bool(pass.absentCallbackInlined)==expected);
    bool dependency=false,indirect=false;
    for(auto &operation:instructions(caller))if(auto *invoke=dyn_cast<CallBase>(&operation)) {
      dependency |= function(invoke->getCalledOperand())==helper;
      indirect |= !invoke->isInlineAsm() && !function(invoke->getCalledOperand());
    }
    assert(dependency==!expected && !indirect);
    assert(!verifyModule(module,&errs()));
    errs()<<"absent_callback_control "<<mode<<" inlined="<<expected<<"\n";
  }
}
static void checkPrivateSelectorControls(const char *btf) {
  for(bool known:{false,true}) {
    LLVMContext context;Module module("private-selector",context);
    module.setDataLayout("e-p:64:64");module.setTargetTriple("x86_64-pc-linux-gnu");
    IRBuilder<> builder(context);auto *integer=builder.getInt64Ty();auto *pointer=builder.getPtrTy();
    auto *helper=Function::Create(FunctionType::get(integer,{pointer,integer},false),
      GlobalValue::InternalLinkage,"private_selector",module);
    auto *entry=BasicBlock::Create(context,"entry",helper);builder.SetInsertPoint(entry);
    auto *fallback=BasicBlock::Create(context,"fallback",helper);
    auto *branch=builder.CreateSwitch(builder.CreatePtrToInt(helper->getArg(0),integer),fallback,2);
    for(unsigned index=0;index<2;++index) {
      auto *block=BasicBlock::Create(context,"case",helper);branch->addCase(builder.getInt64(index),block);
      builder.SetInsertPoint(block);builder.CreateRet(builder.CreateAdd(helper->getArg(1),builder.getInt64(index)));
    }
    builder.SetInsertPoint(fallback);
    builder.CreateRet(builder.CreateCall(FunctionType::get(integer,{integer},false),helper->getArg(0),{helper->getArg(1)}));
    auto *caller=Function::Create(FunctionType::get(integer,{builder.getInt1Ty(),pointer,integer},false),
      GlobalValue::ExternalLinkage,"selector_caller",module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",caller));
    Value *actual=caller->getArg(1);
    if(known)actual=builder.CreateSelect(caller->getArg(0),ConstantPointerNull::get(pointer),
      ConstantExpr::getIntToPtr(builder.getInt64(1),pointer));
    builder.CreateRet(builder.CreateCall(helper,{actual,caller->getArg(2)}));
    CallbackSpecialize pass;pass.inlineLocalRecords(module,btf);
    bool dependency=false,indirect=false;
    for(auto &instruction:instructions(caller))if(auto *call=dyn_cast<CallBase>(&instruction)) {
      dependency |= function(call->getCalledOperand())==helper;
      indirect |= !function(call->getCalledOperand());
    }
    assert(bool(pass.privateCallbackInlined+pass.literalHelpersInlined)==known && dependency==!known && !indirect);
    assert(!verifyModule(module,&errs()));
  }
}
static void checkLiteralRecordControls(const char *path,const char *btf) {
  for(StringRef mode:{"constant","open","external","assembly","contract","bundle","optnone","unknown-selector"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *caller=module->getFunction("local_carrier");assert(caller);
    CallInst *previous=nullptr;StoreInst *stored=nullptr;
    for(auto &operation:instructions(caller)) {
      if(auto *call=dyn_cast<CallInst>(&operation);
          call && function(call->getCalledOperand())==module->getFunction("local_middle"))previous=call;
      if(auto *store=dyn_cast<StoreInst>(&operation))stored=store;
    }
    assert(previous && stored);
    if(mode!="open")stored->setOperand(0,module->getFunction("target"));
    IRBuilder<> builder(context);auto *word=builder.getInt64Ty();auto *pointer=builder.getPtrTy();
    auto *helper=Function::Create(FunctionType::get(word,{pointer,word,pointer},false),
      mode=="external" ? GlobalValue::ExternalLinkage : GlobalValue::InternalLinkage,
      "literal_record_helper",*module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",helper));
    if(mode=="assembly")builder.CreateCall(InlineAsm::get(
      FunctionType::get(builder.getVoidTy(),{},false),"nop","~{memory}",true),{});
    auto *invoke=BasicBlock::Create(context,"invoke",helper),*fallback=BasicBlock::Create(context,"fallback",helper);
    builder.CreateCondBr(builder.CreateICmpEQ(helper->getArg(2),
      ConstantExpr::getIntToPtr(builder.getInt64(3),pointer)),invoke,fallback);
    builder.SetInsertPoint(invoke);auto *callback=builder.CreateLoad(pointer,helper->getArg(0));
    builder.CreateRet(builder.CreateCall(FunctionType::get(word,{word},false),callback,{helper->getArg(1)}));
    builder.SetInsertPoint(fallback);builder.CreateRet(helper->getArg(1));
    if(mode=="contract")helper->setMetadata("ebpfos.source.write.fields",MDNode::get(context,{}));
    if(mode=="optnone"){caller->addFnAttr(Attribute::OptimizeNone);caller->addFnAttr(Attribute::NoInline);}
    builder.SetInsertPoint(previous);
    Value *selector=mode=="unknown-selector" ? static_cast<Value *>(caller->getArg(0)) :
      ConstantExpr::getIntToPtr(builder.getInt64(3),pointer);
    SmallVector<Value *> actuals{previous->getArgOperand(0),previous->getArgOperand(1),selector};
    CallInst *call=nullptr;
    if(mode=="bundle") {
      OperandBundleDef bundle("deopt",std::vector<Value *>{builder.getInt32(1)});
      call=builder.CreateCall(helper,actuals,{bundle});
    } else call=builder.CreateCall(helper,actuals);
    previous->replaceAllUsesWith(call);previous->eraseFromParent();
    assert(!verifyModule(*module,&errs()));
    CallbackSpecialize pass;pass.inlineLocalRecords(*module,btf);
    bool expected=mode=="constant" || mode=="unknown-selector",dependency=false,direct=false,indirect=false;
    for(auto &operation:instructions(caller))if(auto *invoke=dyn_cast<CallBase>(&operation)) {
      dependency |= function(invoke->getCalledOperand())==helper;
      direct |= function(invoke->getCalledOperand())==module->getFunction("target");
      indirect |= !invoke->isInlineAsm() && !function(invoke->getCalledOperand());
    }
    assert(dependency==!expected && direct==expected && !indirect);
    assert(!verifyModule(*module,&errs()));
    errs()<<"literal_record_control "<<mode<<" inlined="<<expected<<"\n";
  }
}
static void checkLocalRecordControls(const char *path,const char *btf) {
  checkLiteralRecordControls(path,btf);
  for(StringRef mode:{"control","constant","mismatch","caller-optnone","contract","bundle","external","unmaterialized","assembly","mutation"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *carrier=module->getFunction("local_carrier");
    auto *middle=module->getFunction("local_middle");assert(carrier && middle);
    CallInst *forward=nullptr;StoreInst *store=nullptr;
    for(auto &instruction:instructions(carrier)) {
      if(auto *call=dyn_cast<CallInst>(&instruction);call && function(call->getCalledOperand())==middle)forward=call;
      if(auto *write=dyn_cast<StoreInst>(&instruction))store=write;
    }
    assert(forward && store);
    if(mode=="constant")store->setOperand(0,module->getFunction("target"));
    if(mode=="mismatch")store->setOperand(0,module->getFunction("nominal_other"));
    if(mode=="caller-optnone")carrier->addFnAttr(Attribute::OptimizeNone);
    if(mode=="contract")middle->setMetadata("ebpfos.source.write.fields",MDNode::get(context,{}));
    if(mode=="external")middle->setLinkage(GlobalValue::ExternalLinkage);
    if(mode=="unmaterialized") { middle->deleteBody(); middle->setLinkage(GlobalValue::InternalLinkage); middle->setIsMaterializable(true); }
    if(mode=="bundle") {
      SmallVector<Value *> arguments;for(auto &argument:forward->args())arguments.push_back(argument);
      OperandBundleDef bundle("deopt",std::vector<Value *>{ConstantInt::get(Type::getInt32Ty(context),1)});
      auto *call=CallInst::Create(forward->getFunctionType(),forward->getCalledOperand(),arguments,{bundle},"",forward);
      call->setCallingConv(forward->getCallingConv());call->setAttributes(forward->getAttributes());
      call->setDebugLoc(forward->getDebugLoc());forward->replaceAllUsesWith(call);forward->eraseFromParent();
    }
    if(mode=="assembly") {
      IRBuilder<> builder(&*middle->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),{},false),
        "nop","~{memory}",true),{});
    }
    if(mode=="mutation") {
      middle->setMemoryEffects(MemoryEffects::unknown());middle->removeParamAttr(0,Attribute::ReadOnly);
      middle->removeParamAttr(0,Attribute::NoCapture);
      forward->setMemoryEffects(MemoryEffects::unknown());forward->removeParamAttr(0,Attribute::ReadOnly);
      forward->removeParamAttr(0,Attribute::NoCapture);
      IRBuilder<> builder(&*middle->getEntryBlock().getFirstInsertionPt());
      builder.CreateCall(module->getOrInsertFunction("unknown_local_writer",
        FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false)),{middle->getArg(0)});
    }
    CallbackSpecialize specialization;specialization.inlineLocalRecords(*module,btf);
    bool exposed=mode=="constant";
    assert(bool(specialization.localRecordInlined)==exposed);
    if(mode=="control") {
      unsigned calls=0;
      for(auto &instruction:instructions(carrier)) {
        if(auto *call=dyn_cast<CallBase>(&instruction))calls+=call->getCalledOperand()==carrier->getArg(0);
      }
      assert(!calls);
      bool dependency=false;
      for(auto &instruction:instructions(carrier))if(auto *call=dyn_cast<CallBase>(&instruction))
        dependency |= function(call->getCalledOperand())==middle;
      assert(dependency);
      specialization.run(*module,btf);
      auto *known=module->getFunction("local_known"),*open=module->getFunction("local_open");
      bool targetCalled=false,openPreserved=false;
      for(auto &instruction:instructions(known))if(auto *call=dyn_cast<CallBase>(&instruction))
        if(auto *callee=function(call->getCalledOperand());callee && callee!=carrier)
          for(auto &operation:instructions(callee))if(auto *invoke=dyn_cast<CallBase>(&operation))
            targetCalled |= function(invoke->getCalledOperand())==module->getFunction("target");
      for(auto &instruction:instructions(open))if(auto *call=dyn_cast<CallBase>(&instruction))
        openPreserved |= function(call->getCalledOperand())==carrier;
      assert(targetCalled && openPreserved);
    } else if(mode=="assembly") {
      bool dependency=false,assembly=false;
      for(auto &instruction:instructions(carrier))if(auto *call=dyn_cast<CallBase>(&instruction)) {
        dependency |= function(call->getCalledOperand())==middle;
        assembly |= call->isInlineAsm();
      }
      assert(dependency && !assembly);
    } else if(mode=="mutation") {
      bool writer=false,dependency=false;
      for(auto &instruction:instructions(middle))if(auto *call=dyn_cast<CallBase>(&instruction))
        writer |= function(call->getCalledOperand())==module->getFunction("unknown_local_writer");
      for(auto &instruction:instructions(carrier))if(auto *call=dyn_cast<CallBase>(&instruction))
        dependency |= function(call->getCalledOperand())==middle;
      assert(writer && dependency);
    } else if(mode=="unmaterialized") {
      specialization.run(*module,btf);
      for(auto &function:*module)if(function.hasFnAttribute("ebpfos.generated"))assert(!function.empty());
    }
    assert(!verifyModule(*module,&errs()));
  }
}
static void checkImmutableLoadControls(const char *path,const char *btf) {
  for(StringRef mode:{"direct","getter-context","mutable","external-init","volatile","atomic",
      "offset","partial","partition","partition-parent","wrong-target"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);assert(module);
    auto *object=module->getNamedGlobal("add_operations");auto *ops=module->getFunction("ops_caller");
    assert(object && ops);
    if(mode=="mutable")object->setConstant(false);
    if(mode=="external-init")object->setExternallyInitialized(true);
    if(mode=="wrong-target")object->setInitializer(ConstantStruct::get(
      cast<StructType>(object->getValueType()),{ops}));
    auto *control=Function::Create(FunctionType::get(Type::getInt64Ty(context),{Type::getInt64Ty(context)},false),
      GlobalValue::ExternalLinkage,"immutable_load_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",control));
    auto *actual=builder.CreateCall(ops,{object,control->getArg(0)});
    Analysis::CallContext frame{actual,nullptr},outer{actual,nullptr};
    if(mode=="partition") {frame.sourceRoot=ops->getArg(0);frame.sourceObject=object;}
    if(mode=="partition-parent") {outer.sourceObject=object;frame.parent=&outer;}
    bool contextual=mode=="getter-context" || mode.starts_with("partition");
    Value *address=object;
    if(mode=="offset")address=builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(4));
    LoadInst *load=nullptr;
    if(contextual) {
      for(auto &operation:instructions(ops))if(auto *candidate=dyn_cast<LoadInst>(&operation)) {
        if(candidate->getType()->isPointerTy()){load=candidate;break;}
      }
      assert(load);
    } else load=builder.CreateLoad(mode=="partial" ? static_cast<Type *>(builder.getInt32Ty()) : builder.getPtrTy(),address);
    if(mode=="volatile")load->setVolatile(true);
    if(mode=="atomic") {load->setAtomic(AtomicOrdering::Acquire);load->setAlignment(Align(8));}
    CallInst *invoke=nullptr;
    if(mode!="partial" && !contextual)invoke=builder.CreateCall(module->getFunction("target_add")->getFunctionType(),load,{control->getArg(0)});
    Value *result=contextual ? actual : invoke;
    builder.CreateRet(result ? result : builder.getInt64(0));
    auto *writer=Function::Create(FunctionType::get(builder.getVoidTy(),false),GlobalValue::ExternalLinkage,
                                  "unavailable_writer",*module);
    builder.SetInsertPoint(&*control->getEntryBlock().begin());builder.CreateCall(writer);
    assert(!verifyModule(*module,&errs()));
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    auto *callContext=mode=="getter-context" || mode.starts_with("partition") ? &frame : nullptr;
    bool accepted=mode=="direct" || mode=="getter-context" || mode=="wrong-target";
    assert(effects.opaqueWrites && effects.immutableLoad(load,callContext)==accepted);
    if(accepted) {
      auto values=effects.sourceFlow(load,nullptr,callContext);
      if(mode=="wrong-target")assert(values.unknown.count("btf_prototype_mismatch"));
      else assert(values.unknown.empty() && !values.null && values.targets==std::set<Function *>{module->getFunction("target_add")});
    }
    if(mode=="direct") {
      auto found=llvm::find_if(effects.sites,[&](const auto &site){return site.call==invoke;});
      assert(found!=effects.sites.end() && found->closed && found->values.targets.size()==1);
      for(auto field:found->fields)assert(effects.fields.at(field).unknown.count("unattributed_memory_writes"));
    }
    outs()<<json::Value(json::Object{{"kind","immutable_load_control"},{"mode",mode},{"accepted",accepted},{"pass",true}})<<'\n';
  }
}
static void checkLoweredMemoryControls(const char *path,const char *btf) {
  for(StringRef mode:{"data-write","data-read","callback-write","callback-read",
      "partial","overrun","unknown","missing","malformed","extra-pointer",
      "erased-data","bundle","unknown-index"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *counter=module->getNamedGlobal("private_counter");
    auto *ops=module->getNamedGlobal("mutable_operations");assert(counter && ops);
    auto *control=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {PointerType::getUnqual(context),Type::getInt64Ty(context)},false),
      GlobalValue::ExternalLinkage,"footprint_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",control));
    Value *address=counter;
    if(mode.starts_with("callback") || mode=="partial")address=ops;
    if(mode=="partial" || mode=="overrun")
      address=builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(mode=="partial" ? 4 : 8));
    if(mode=="unknown")address=control->getArg(0);
    if(mode=="unknown-index")address=builder.CreateGEP(builder.getInt64Ty(),counter,control->getArg(1));
    Value *delta=builder.getInt64(1);
    if(mode=="erased-data")delta=builder.CreatePtrToInt(module->getFunction("target_add"),builder.getInt64Ty());
    bool writes=!mode.ends_with("read");
    auto *value=koperation_data::emitKoperation(builder,1234,0,{address,delta},64,true,mode=="partial" ? 4 : 8,writes);
    auto *call=cast<CallInst>(cast<ExtractValueInst>(value)->getAggregateOperand());
    if(mode=="missing")call->setMetadata("ebpfos.koperation.memory",nullptr);
    if(mode=="malformed")call->setMetadata("ebpfos.koperation.memory",MDNode::get(context,{}));
    if(mode=="extra-pointer" || mode=="bundle") {
      SmallVector<Value *> arguments;for(auto &argument:call->args())arguments.push_back(argument);
      auto *assembly=cast<InlineAsm>(call->getCalledOperand());
      SmallVector<OperandBundleDef,1> bundles;
      if(mode=="bundle")bundles.emplace_back("deopt",std::vector<Value *>{builder.getInt32(0)});
      if(mode=="extra-pointer") {
        arguments.push_back(control->getArg(0));
        SmallVector<Type *> types;for(auto *argument:arguments)types.push_back(argument->getType());
        assembly=InlineAsm::get(FunctionType::get(call->getType(),types,false),
          assembly->getAsmString(),"={r0},={r1},={r2},1,2,r,~{memory}",true);
      }
      auto *replacement=CallInst::Create(assembly->getFunctionType(),assembly,arguments,bundles,"",call);
      replacement->copyMetadata(*call);call->replaceAllUsesWith(replacement);call->eraseFromParent();call=replacement;
    }
    builder.CreateRetVoid();assert(!verifyModule(*module,&errs()));
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    bool scoped=mode=="callback-write" || mode=="partial";
    bool unknown=mode=="overrun" || mode=="unknown" || mode=="missing" ||
      mode=="malformed" || mode=="extra-pointer" || mode=="erased-data" ||
      mode=="bundle" || mode=="unknown-index";
    bool ownUnknown=false;
    for(auto &row:effects.unattributedWrites)if(auto *object=row.getAsObject())
      ownUnknown |= object->getString("function")=="footprint_control";
    if(ownUnknown!=unknown) {
      errs()<<"lowered memory control: "<<mode<<" expected "<<unknown<<" actual "<<ownUnknown<<'\n';
      for(auto &row:effects.unattributedWrites)errs()<<row<<'\n';
    }
    assert(ownUnknown==unknown);
    if(!unknown && !scoped)assert(!effects.opaqueWrites);
    bool ownScope=false;
    for(auto &row:effects.scopedWrites)if(auto *object=row.getAsObject())
      ownScope |= object->getString("function")=="footprint_control";
    assert(ownScope==scoped);
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","lowered_memory_control"},{"mode",mode},
      {"unknown_writes",unknown},{"scoped_callback_write",scoped},{"pass",true}})<<'\n';
  }
}
static void checkReadOnlyKoperationControls(const char *path,const char *btf) {
  for(StringRef mode:{"return","frame","missing","malformed","extra-pointer",
      "bundle","ordinary","invalid-id","source-token","source-missing",
      "source-malformed","source-neighbor","source-durable","source-bad-attribute"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *control=Function::Create(FunctionType::get(Type::getVoidTy(context),false),
      GlobalValue::ExternalLinkage,"snapshot_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",control));CallInst *call=nullptr;
    if(mode=="return" || mode=="frame") {
      auto id=mode=="return" ? Intrinsic::returnaddress : Intrinsic::frameaddress;
      auto *intrinsic=id==Intrinsic::frameaddress ?
        Intrinsic::getDeclaration(module.get(),id,{PointerType::getUnqual(context)}) :
        Intrinsic::getDeclaration(module.get(),id);
      builder.CreateCall(intrinsic,builder.getInt32(0));builder.CreateRetVoid();
      module->getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(context,{
        MDString::get(context,mode=="return" ? "return_address0" : "frame_address0"),
        ConstantAsMetadata::get(builder.getInt32(1234))}));
      assert(x86_effects::lowerFrameAddresses(*module)==1);
      for(auto &instruction:instructions(control))if(auto *candidate=dyn_cast<CallInst>(&instruction))
        if(ebpfos::koperationFunction(*candidate))call=candidate;
    } else {
      SmallVector<Value *,1> arguments;
      if(mode=="extra-pointer" || mode.starts_with("source-"))
        arguments.push_back(module->getNamedGlobal("mutable_operations"));
      auto *value=koperation_data::emitKoperation(builder,mode=="invalid-id" ? 0 : 1234,0,arguments,64);
      call=arguments.empty() ? cast<CallInst>(value) :
        cast<CallInst>(cast<ExtractValueInst>(value)->getAggregateOperand());
      if(mode.starts_with("source-"))ebpfos::describeSourceMemoryFreeKoperation(*call);
      else ebpfos::describeReadOnlyKoperation(*call);
      if(mode=="source-missing" || mode=="source-durable") {
        call->setMetadata("ebpfos.koperation.source-memory-free",nullptr);
        if(mode=="source-missing")call->removeFnAttr("ebpfos.koperation.source-memory-free");
      }
      if(mode=="source-bad-attribute")call->addFnAttr(
        Attribute::get(context,"ebpfos.koperation.source-memory-free","2"));
      if(mode=="source-malformed")call->setMetadata("ebpfos.koperation.source-memory-free",
        MDNode::get(context,ConstantAsMetadata::get(builder.getInt32(0))));
      if(mode=="source-neighbor")builder.CreateStore(module->getFunction("target_add"),
        ConstantExpr::getIntToPtr(builder.getInt64(4096),builder.getPtrTy()));
      if(mode=="missing")call->setMetadata("ebpfos.koperation.readonly",nullptr);
      if(mode=="malformed")call->setMetadata("ebpfos.koperation.readonly",
        MDNode::get(context,ConstantAsMetadata::get(builder.getInt32(0))));
      if(mode=="ordinary") {
        auto *assembly=InlineAsm::get(call->getFunctionType(),"movq %rax, (%rbx)","={rax},~{memory}",true);
        call->setCalledOperand(assembly);call->setMetadata("ebpfos.koperation.func",nullptr);
        call->removeFnAttr("ebpfos.koperation.func");
      }
      if(mode=="bundle") {
        SmallVector<OperandBundleDef,1> bundles;
        bundles.emplace_back("deopt",std::vector<Value *>{builder.getInt32(0)});
        auto *replacement=CallInst::Create(call->getFunctionType(),call->getCalledOperand(),{},bundles,"",call);
        replacement->copyMetadata(*call);call->replaceAllUsesWith(replacement);call->eraseFromParent();call=replacement;
      }
      builder.CreateRetVoid();
    }
    assert(call && !verifyModule(*module,&errs()));
    bool memoryFree=mode=="source-token" || mode=="source-neighbor" || mode=="source-durable";
    bool readonly=mode=="return" || mode=="frame";
    assert(ebpfos::sourceMemoryFreeKoperation(*call)==memoryFree);
    assert(ebpfos::readOnlyKoperation(*call)==readonly);
    auto attributes=call->getAttributes();auto memory=call->getMemoryEffects();auto *instruction=call->getCalledOperand();
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    bool ownUnknown=false;
    for(auto &row:effects.unattributedWrites)if(auto *object=row.getAsObject())
      ownUnknown |= object->getString("function")=="snapshot_control";
    assert(ownUnknown==((!readonly && !memoryFree) || mode=="source-neighbor"));
    if(memoryFree)assert(!effects.callEffects(call).reads && !effects.callEffects(call).writes);
    unsigned newlyClosed=0;
    if(mode=="source-token") {
      auto *fact=call->getMetadata("ebpfos.koperation.source-memory-free");
      call->setMetadata("ebpfos.koperation.source-memory-free",nullptr);
      call->removeFnAttr("ebpfos.koperation.source-memory-free");
      Analysis baseline(*module,btf,false);IndirectAnalysis prior(baseline);prior.discover();
      bool priorOwn=false;
      for(auto &row:prior.unattributedWrites)if(auto *object=row.getAsObject())
        priorOwn |= object->getString("function")=="snapshot_control";
      assert(priorOwn);
      for(auto &[field,row]:effects.fields)if(row.unknown.empty() && !row.targets.empty()) {
        assert(prior.fields.at(field).unknown.count("unattributed_memory_writes"));
        ++newlyClosed;
      }
      call->setMetadata("ebpfos.koperation.source-memory-free",fact);
      call->addFnAttr(Attribute::get(context,"ebpfos.koperation.source-memory-free","1"));
    }
    if(readonly)assert(effects.callEffects(call).reads && !effects.callEffects(call).writes);
    assert(call->getAttributes()==attributes && call->getMemoryEffects()==memory &&
      call->getCalledOperand()==instruction && call->mayReadFromMemory() && call->mayWriteToMemory());
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","readonly_koperation_control"},{"mode",mode},
      {"unknown_writes",ownUnknown},{"newly_closed_fields",newlyClosed},{"pass",true}})<<'\n';
  }
}
static void checkKoperationLookupControls() {
  for(StringRef mode:{"none","unrelated","missing-memory","malformed-function",
      "memory-read","memory-write","readonly","extract"}) {
    LLVMContext context;Module module("instruction-fact-lookup",context);
    module.setDataLayout("e-p:64:64");IRBuilder<> builder(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),
      {builder.getPtrTy()},false),GlobalValue::ExternalLinkage,"lookup",module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",owner));
    bool readonly=mode=="readonly",extract=mode=="extract";
    SmallVector<Type *,1> types;SmallVector<Value *,1> arguments;
    if(!readonly){types.push_back(builder.getPtrTy());arguments.push_back(owner->getArg(0));}
    Type *result=extract ? static_cast<Type *>(StructType::get(builder.getInt64Ty(),builder.getPtrTy())) :
      static_cast<Type *>(builder.getInt64Ty());
    auto *assembly=InlineAsm::get(FunctionType::get(result,types,false),"",
      extract ? "=r,=r,r,~{memory}" : readonly ? "=r,~{memory}" : "=r,r,~{memory}",true);
    auto *call=builder.CreateCall(assembly,arguments);ExtractValueInst *value=nullptr,*wrong=nullptr;
    if(extract) {
      value=cast<ExtractValueInst>(builder.CreateExtractValue(call,0));
      wrong=cast<ExtractValueInst>(builder.CreateExtractValue(call,1));
    }
    if(mode!="none")call->setMetadata("source.view",MDNode::get(context,{}));
    bool function=mode!="none" && mode!="unrelated" && mode!="malformed-function";
    if(function)ebpfos::describeKoperation(*call,1234);
    if(mode=="malformed-function")call->setMetadata("ebpfos.koperation.func",
      MDNode::get(context,ConstantAsMetadata::get(builder.getInt64(1234))));
    bool memory=mode.starts_with("memory-") || extract;
    if(memory)ebpfos::describeKoperationMemory(*call,0,8,mode=="memory-write");
    if(readonly)ebpfos::describeReadOnlyKoperation(*call);
    builder.CreateRetVoid();assert(!verifyModule(module,&errs()));
    auto attributes=call->getAttributes();auto effects=call->getMemoryEffects();
    SmallVector<StringRef,64> before,after;context.getMDKindNames(before);
    assert(ebpfos::koperationFunction(*call)==(function ? 1234U : 0U));
    assert(ebpfos::readOnlyKoperation(*call)==readonly);
    if(!readonly) {
      auto access=ebpfos::koperationMemoryAccess(*call,call->getArgOperandUse(0));
      assert(bool(access)==memory);
      if(access)assert(access->bytes==8 && access->writes==(mode=="memory-write"));
    }
    if(extract)assert(ebpfos::koperationFunction(*value)==1234 && !ebpfos::koperationFunction(*wrong));
    context.getMDKindNames(after);assert(before==after);
    assert(call->getAttributes()==attributes && call->getMemoryEffects()==effects &&
      call->getCalledOperand()==assembly && !verifyModule(module,&errs()));
    outs()<<json::Value(json::Object{{"kind","koperation_lookup_control"},{"mode",mode},
      {"metadata_kinds_before",before.size()},{"metadata_kinds_after",after.size()},
      {"function",function},{"memory",memory},{"readonly",readonly},{"pass",true}})<<'\n';
  }
}
static void checkEffectCacheControls(const char *path,const char *btf) {
  for(StringRef mode:{"protected-body","protected-store","protected-declaration",
      "source-token","ordinary-write"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);module->setTargetTriple("x86_64-pc-linux-gnu");
    // Module assembly keeps the private-storage pre-scan conservative. The
    // instruction scan must work without that pre-scan filling the MC cache.
    module->setModuleInlineAsm(".text\n");
    IRBuilder<> builder(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"effect_cache_control",*module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",owner));
    CallBase *call=nullptr;
    if(mode.starts_with("protected-")) {
      auto *callee=Function::Create(FunctionType::get(builder.getVoidTy(),false),
        GlobalValue::InternalLinkage,"effect_cache_target",*module);
      if(mode=="protected-declaration")callee->setLinkage(GlobalValue::ExternalLinkage);
      else {
        auto *entry=builder.GetInsertBlock();
        builder.SetInsertPoint(BasicBlock::Create(context,"entry",callee));
        if(mode=="protected-store")builder.CreateStore(module->getFunction("target_add"),
          module->getNamedGlobal("mutable_operations"));
        builder.CreateRetVoid();builder.SetInsertPoint(entry);
      }
      auto *normal=BasicBlock::Create(context,"normal",owner);
      auto *fault=BasicBlock::Create(context,"fault",owner);
      auto *type=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
      auto *assembly=InlineAsm::get(type,"callq $0; jmp ${1:l}","i,!i,~{memory}",true);
      call=builder.CreateCallBr(type,assembly,normal,{fault},{callee});
      call->setMetadata("ebpfos.asm.protected-call",MDNode::get(context,{
        ValueAsMetadata::get(callee),ConstantAsMetadata::get(builder.getInt32(1234))}));
      builder.SetInsertPoint(normal);builder.CreateRetVoid();
      builder.SetInsertPoint(fault);builder.CreateRetVoid();
    } else if(mode=="source-token") {
      auto *value=koperation_data::emitSourceMemoryFreeKoperation(builder,1234,0,
        {ConstantPointerNull::get(builder.getPtrTy())},64);
      call=cast<CallInst>(cast<ExtractValueInst>(value)->getAggregateOperand());
      builder.CreateRetVoid();
    } else {
      auto *type=FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
      call=builder.CreateCall(type,InlineAsm::get(type,"movq $$0, ($0)","r,~{memory}",true),
        {module->getNamedGlobal("mutable_operations")});
      builder.CreateRetVoid();
    }
    assert(call && ebpfos::assemblyMemoryEffectsEligible(*call) && !verifyModule(*module,&errs()));
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    bool bypassed=mode=="source-token";
    assert(effects.assemblyEffects.count(call)==!bypassed);
    auto memory=effects.callEffects(call);
    if(bypassed || mode=="protected-body" || mode=="protected-store")assert(!memory.writes);
    if(mode=="protected-store") {
      bool retained=false;
      for(auto &[field,row]:effects.fields)for(auto &producer:row.sources)
        retained|=producer.instruction && producer.instruction->getFunction()->getName()=="effect_cache_target";
      assert(retained);
    }
    if(mode=="protected-declaration")assert(memory.writes && effects.opaqueWrites);
    if(mode=="ordinary-write")assert(effects.assemblyWrites==1);
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","effect_cache_control"},{"mode",mode},
      {"decoded_cache_present",!bypassed},{"source_writes",memory.writes},{"pass",true}})<<'\n';
  }
}
static void checkCpuSelectionControls(const char *path,const char *btf) {
  {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);IRBuilder<> builder(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::ExternalLinkage,"expired_cpu_source_control",*module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",owner));
    auto *destination=module->getNamedGlobal("mutable_operations");assert(destination);
    auto *value=koperation_data::emitKoperation(builder,1234,0,{destination},64);
    auto *call=cast<CallInst>(cast<ExtractValueInst>(value)->getAggregateOperand());
    auto *source=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::PrivateLinkage,
      builder.getInt64(0),"expired_cpu_source");
    call->setMetadata("ebpfos.koperation.percpu-source",MDNode::get(context,{
      ValueAsMetadata::get(source),ConstantAsMetadata::get(builder.getInt64(0))}));
    builder.CreateRetVoid();source->eraseFromParent();
    assert(!call->getMetadata("ebpfos.koperation.percpu-source")->getOperand(0));
    Analysis analysis(*module,btf,false);IndirectAnalysis effects(analysis,&analysis.btf);
    ebpfos::PerCpuStoreFootprint span{destination,nullptr,8,{}};
    effects.recoverCpuSource(*call,span);
    assert(span.first==destination && !span.second && span.bytes==8 && !span.address);
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","cpu_source_lifetime_control"},
      {"expired",true},{"actual_footprint_retained",true},{"pass",true}})<<'\n';
  }
  for(StringRef mode:{"record","scalar","data-store","callback-store","callback-load","wrong-layout",
      "missing-tag","malformed-tag","wrong-helper","bundle","argument","wrong-section","extra-input"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *symbol=module->getNamedGlobal(mode=="scalar" ? "cpu_scalar" : "cpu_methods");
    assert(symbol);symbol->setInitializer(nullptr);symbol->setLinkage(GlobalValue::ExternalLinkage);
    symbol->setSection(mode=="wrong-section" ? ".data" : ".ksyms");
    if(mode!="missing-tag")symbol->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,
      mode=="malformed-tag" ? ArrayRef<Metadata *>{} : ArrayRef<Metadata *>{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),123)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),456))}));
    if(mode=="wrong-layout") {
      auto *bad=new GlobalVariable(*module,Type::getInt64Ty(context),false,GlobalValue::ExternalLinkage,
        nullptr,"changed_layout");bad->setSection(".ksyms");bad->copyMetadata(symbol,0);
      symbol->setName("original_cpu_methods");bad->setName("cpu_methods");symbol=bad;
    }
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"cpu_selection_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    SmallVector<Value *,2> arguments{mode=="argument" ? owner->getArg(0) : static_cast<Value *>(symbol)};
    if(mode=="extra-input")arguments.push_back(owner->getArg(0));
    SmallVector<Type *,2> parameters(arguments.size(),builder.getPtrTy());
    auto *number=ConstantExpr::getIntToPtr(builder.getInt64(mode=="wrong-helper" ? 153 : 154),builder.getPtrTy());
    SmallVector<OperandBundleDef,1> bundles;
    if(mode=="bundle")bundles.emplace_back("deopt",std::vector<Value *>{builder.getInt32(0)});
    auto *call=builder.CreateCall(FunctionType::get(builder.getPtrTy(),parameters,false),number,arguments,bundles);
    StoreInst *store=nullptr;CallInst *callback=nullptr;
    if(mode=="data-store")store=builder.CreateStore(builder.getInt64(7),call);
    if(mode=="callback-store")store=builder.CreateStore(module->getFunction("target_xor"),
      builder.CreateGEP(builder.getInt8Ty(),call,builder.getInt64(8)));
    if(mode=="callback-load")callback=builder.CreateCall(module->getFunction("target_add")->getFunctionType(),
      builder.CreateLoad(builder.getPtrTy(),builder.CreateGEP(builder.getInt8Ty(),call,builder.getInt64(8))),
      {builder.getInt64(0)});
    builder.CreateRetVoid();assert(!verifyModule(*module,&errs()));
    bool selected=mode=="record" || mode=="scalar" || mode=="data-store" ||
      mode=="callback-store" || mode=="callback-load" || mode=="wrong-layout";
    assert(bool(ebpfos::cpuSelectionSource(*call))==selected);
    Analysis source(*module,btf,false);
    // A symbol metadata ID belongs to the descriptor image. Only the actual
    // source VAR/physical layout supplies the source object identity.
    unsigned native=source.objectType(symbol);assert(native);
    assert(source.objectType(call)==(selected && mode!="wrong-layout" ? native : 0));
    auto attributes=call->getAttributes();auto originalEffects=call->getMemoryEffects();
    SmallVector<StringRef,64> before,after;context.getMDKindNames(before);
    IndirectAnalysis effects(source);effects.discover();auto memory=effects.callEffects(call);
    assert(memory.reads==!selected && memory.writes==!selected);
    bool found=false;for(auto &site:effects.sites)found |= site.call==call;
    assert(found==!selected);
    bool writer=false;for(auto &row:effects.unattributedWrites)if(auto *object=row.getAsObject())
      writer |= object->getString("function")=="cpu_selection_control" &&
        object->getInteger("instruction")==int64_t(source.positions[call]);
    assert(writer==!selected);
    if(callback) {
      bool retained=false;for(auto &site:effects.sites)if(site.call==callback)
        retained=!site.closed && site.unknown.count("unmapped_object_initializer");
      assert(retained);
      auto field=*effects.sites.back().fields.begin();
      assert(!effects.effects.at({field,module->getNamedGlobal("cpu_methods_known")}).unknown.count("unmapped_object_initializer"));
    }
    if(mode=="callback-store") {
      auto field=source.addressField(store->getPointerOperand());
      auto *record=source.btf.type(field.first);assert(record);
      bool recorded=false;for(unsigned index=0;index<btf_vlen(record);++index)
        if(btf_member_bit_offset(record,index)/8==unsigned(field.second))
          recorded=effects.info({field.first,index}).targets.count(module->getFunction("target_xor"));
      assert(recorded);
    }
    context.getMDKindNames(after);assert(before==after);
    assert(call->getAttributes()==attributes && call->getMemoryEffects()==originalEffects);
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","cpu_selection_control"},{"mode",mode},
      {"selected",selected},{"source_type",source.objectType(call)},{"unresolved_call",found},
      {"unknown_writer",writer},{"pass",true}})<<'\n';
  }
}
static void checkStockHelperReadControls(const char *path,const char *btf,const char *output) {
  for(StringRef mode:{"matched","missing","bad-name","bad-width","wrong-id",
      "argument","return-width","writes","bundle"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);IRBuilder<> builder(context);
    auto *owner=Function::Create(FunctionType::get(builder.getVoidTy(),false),
      GlobalValue::ExternalLinkage,("stock_helper_"+mode).str(),*module);
    builder.SetInsertPoint(BasicBlock::Create(context,"entry",owner));
    SmallVector<Value *,1> inputs;SmallVector<Type *,1> types;
    if(mode=="argument"){inputs.push_back(builder.getInt64(0));types.push_back(builder.getInt64Ty());}
    auto *type=FunctionType::get(mode=="return-width" ? builder.getInt32Ty() : builder.getInt64Ty(),types,false);
    auto *target=ConstantExpr::getIntToPtr(builder.getInt64(mode=="wrong-id" ? 7 : 8),builder.getPtrTy());
    SmallVector<OperandBundleDef,1> bundles;
    if(mode=="bundle")bundles.emplace_back("deopt",ArrayRef<Value *>{});
    auto *call=builder.CreateCall(type,target,inputs,bundles);
    if(mode!="writes")call->setMemoryEffects(MemoryEffects::readOnly());
    if(mode!="missing")call->setMetadata("ebpfos.stock.scalar.read",MDNode::get(context,{
      MDString::get(context,mode=="bad-name" ? "unmatched_helper" : "bpf_get_smp_processor_id"),
      ConstantAsMetadata::get(builder.getInt32(mode=="bad-width" ? 64 : 32))}));
    builder.CreateRetVoid();assert(!verifyModule(*module,&errs()));
    auto attributes=call->getAttributes();auto memory=call->getMemoryEffects();
    bool expected=mode=="matched";assert(ebpfos::stockScalarHelperRead(*call)==expected);
    std::string before;raw_string_ostream beforeIR(before);module->print(beforeIR,nullptr);
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    bool recorded=false;for(auto &site:effects.sites)recorded|=site.call==call;
    assert(recorded==!expected);
    if(expected)assert(!effects.callEffects(call).reads && !effects.callEffects(call).writes);
    assert(call->getAttributes()==attributes && call->getMemoryEffects()==memory);
    std::string after;raw_string_ostream afterIR(after);module->print(afterIR,nullptr);
    assert(before==after);
    auto file=(Twine(output)+"/stock-helper-"+mode+".bc").str();
    std::error_code error;raw_fd_ostream stream(file,error);assert(!error);
    WriteBitcodeToFile(*module,stream);
    outs()<<json::Value(json::Object{{"kind","stock_helper_control"},{"mode",mode},
      {"indirect",recorded},{"pass",true}})<<'\n';
  }
}
static void checkCpuAssemblyDomainControls(const char *path,const char *btf) {
  for(StringRef mode:{"original","data","scalar","callback","overlap","overrun","load","scalar-load",
      "narrow-load","no-source-init","erased","wrong-layout","missing-tag","not-percpu",
      "metadata-only","unknown-address","mixed-domain","wrong-segment"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);assert(module);
    auto *symbol=module->getNamedGlobal(mode=="scalar" ? "cpu_scalar" :
      mode=="not-percpu" ? "cpu_methods_known" : "cpu_methods");assert(symbol);
    if(mode=="wrong-layout" || mode=="metadata-only") {
      if(mode=="wrong-layout")symbol->setName("original_cpu_methods");
      symbol=new GlobalVariable(*module,Type::getInt64Ty(context),false,GlobalValue::InternalLinkage,
        ConstantInt::get(Type::getInt64Ty(context),0),mode=="wrong-layout" ? "cpu_methods" : "unmapped_cpu_storage");
      symbol->setSection(".data..percpu");
    }
    if(mode=="erased") {
      auto *record=cast<StructType>(symbol->getValueType());auto *old=symbol->getInitializer();
      SmallVector<Constant *,4> values;
      for(unsigned index=0;index<record->getNumElements();++index)values.push_back(old->getAggregateElement(index));
      values[0]=ConstantExpr::getPtrToInt(module->getFunction("target_add"),record->getElementType(0));
      symbol->setInitializer(ConstantStruct::get(record,values));
    }
    if(mode!="original") {
      ebpfos::retainCpuInitializer(*symbol);symbol->setInitializer(nullptr);
      symbol->setLinkage(GlobalValue::ExternalLinkage);symbol->setSection(".ksyms");
      if(mode!="missing-tag")symbol->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),123)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),456))}));
      if(mode=="no-source-init")symbol->setMetadata("ebpfos.percpu.initializer",nullptr);
    }
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),
      {Type::getInt1Ty(context),PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,
      "cpu_assembly_domain_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    int64_t offset=mode=="callback" ? 8 : mode=="overlap" ? 7 : mode=="overrun" ? 28 :
      (mode=="load" || mode=="narrow-load") ? 16 : 0;
    Value *address=builder.CreateGEP(builder.getInt8Ty(),symbol,builder.getInt64(offset));
    if(mode=="unknown-address")address=owner->getArg(1);
    if(mode=="mixed-domain")address=builder.CreateSelect(owner->getArg(0),address,owner->getArg(1));
    bool load=mode=="load" || mode=="scalar-load" || mode=="narrow-load";
    auto *word=builder.getIntNTy(mode=="narrow-load" ? 32 : 64);
    auto *signature=FunctionType::get(load ? word : builder.getVoidTy(),
      load ? ArrayRef<Type *>{builder.getPtrTy()} : ArrayRef<Type *>{builder.getPtrTy(),word},false);
    std::string assembly=(Twine(mode=="narrow-load" ? "movl " : "movq ")+
      (load ? "%gs:$1, $0" : mode=="wrong-segment" ? "$1, %fs:$0" : "$1, %gs:$0")).str();
    auto *operation=InlineAsm::get(signature,assembly,
      load ? "=r,*m,~{dirflag},~{fpsr},~{flags}" : "=*m,r,~{dirflag},~{fpsr},~{flags}",true);
    SmallVector<Value *,2> inputs{address};if(!load)inputs.push_back(builder.getInt64(1));
    auto *call=builder.CreateCall(operation,inputs);
    call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
    Value *result=call;
    if(load && mode!="narrow-load")result=builder.CreateIntToPtr(call,builder.getPtrTy());
    builder.CreateRetVoid();assert(!verifyModule(*module,&errs()));
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    auto original=call->getCalledOperand();auto attributes=call->getAttributes();auto memory=effects.callEffects(call);
    bool domain=mode!="wrong-layout" && mode!="missing-tag" && mode!="not-percpu" && mode!="no-source-init" &&
      mode!="metadata-only" && mode!="unknown-address" && mode!="mixed-domain";
    assert(source.perCpuAddress(address)==domain);
    bool data=mode=="original" || mode=="data" || mode=="scalar" || mode=="load" ||
      mode=="scalar-load" || mode=="narrow-load";
    assert(memory.reads==(load && !data) && memory.writes==(!load && !data));
    auto *pointer=source.btf.type(source.btf.strip(source.addressType(address)));
    unsigned expected=mode=="load" && pointer && btf_is_ptr(pointer) ? source.btf.strip(pointer->type) : 0;
    assert(source.objectType(result)==expected);
    bool writer=false,scoped=false;
    for(auto &row:effects.unattributedWrites)if(auto *object=row.getAsObject())
      writer |= object->getString("function")==owner->getName();
    for(auto &row:effects.scopedWrites)if(auto *object=row.getAsObject())
      scoped |= object->getString("function")==owner->getName();
    bool narrowed=mode=="callback" || mode=="overlap" || mode=="erased";
    assert(writer==(memory.writes && !narrowed));
    assert(scoped==narrowed);
    assert(call->getCalledOperand()==original && call->getAttributes()==attributes && !verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","cpu_assembly_domain_control"},{"mode",mode},{"domain",domain},
      {"callback_reads",memory.reads},{"callback_writes",memory.writes},{"source_type",source.objectType(result)},
      {"unknown_writer",writer},{"scoped_writer",scoped},{"pass",true}})<<'\n';
  }
}
static void checkCpuInitializerControls(const char *path,const char *btf) {
  for(StringRef mode:{"retained","stored","mixed","erased","missing","wrong-type","extra-operand","external"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(path,diagnostic,context);
    assert(module);auto *symbol=module->getNamedGlobal("cpu_methods");assert(symbol);
    if(mode!="mixed") {
      auto *other=module->getNamedGlobal("cpu_methods_known");assert(other && other->use_empty());other->eraseFromParent();
    }
    if(mode=="erased") {
      auto *record=cast<ConstantStruct>(symbol->getInitializer());SmallVector<Constant *,8> values;
      for(auto &operand:record->operands())values.push_back(cast<Constant>(operand));
      values[0]=ConstantExpr::getPtrToInt(module->getFunction("target_add"),Type::getInt64Ty(context));
      symbol->setInitializer(ConstantStruct::get(cast<StructType>(record->getType()),values));
    }
    auto *original=symbol->getInitializer();
    symbol->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),123)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),456))}));
    if(mode=="missing")symbol->setInitializer(nullptr);
    if(mode=="external")symbol->setExternallyInitialized(true);
    x86_effects::exposeCpuSymbol(*symbol);
    if(mode=="wrong-type")symbol->setMetadata("ebpfos.percpu.initializer",MDNode::get(context,
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),0))));
    if(mode=="extra-operand")symbol->setMetadata("ebpfos.percpu.initializer",MDNode::get(context,{
      ConstantAsMetadata::get(original),ConstantAsMetadata::get(original)}));
    auto *retained=ebpfos::cpuSelectionInitializer(*symbol);
    bool known=mode=="retained" || mode=="stored" || mode=="mixed" || mode=="erased";
    assert(bool(retained)==known && (!known || retained==original));
    x86_effects::exposeCpuSymbol(*symbol);
    assert(ebpfos::cpuSelectionInitializer(*symbol)==retained && !symbol->hasInitializer());
    auto *owner=Function::Create(FunctionType::get(Type::getInt64Ty(context),{},false),
      GlobalValue::ExternalLinkage,"cpu_initializer_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(154),builder.getPtrTy());
    auto *selected=builder.CreateCall(FunctionType::get(builder.getPtrTy(),{builder.getPtrTy()},false),helper,{symbol});
    auto *slot=builder.CreateGEP(builder.getInt8Ty(),selected,builder.getInt64(8));
    if(mode=="stored")builder.CreateStore(module->getFunction("target_add"),slot);
    auto *callback=builder.CreateCall(module->getFunction("target_xor")->getFunctionType(),
      builder.CreateLoad(builder.getPtrTy(),slot),{builder.getInt64(3)});
    builder.CreateRet(callback);assert(!verifyModule(*module,&errs()));
    Analysis source(*module,btf,false);IndirectAnalysis effects(source);effects.discover();
    if(mode=="erased")assert(!effects.nonCodeAccess(selected,builder.getInt64Ty(),callback));
    bool found=false;
    for(auto &site:effects.sites)if(site.call==callback) {
      found=true;assert(site.closed==known);
      assert(bool(site.unknown.count("unmapped_object_initializer"))==!known);
      assert(site.values.targets.count(module->getFunction("target_xor"))==known);
      assert(site.values.targets.count(module->getFunction("target_add"))==(mode=="stored" || mode=="mixed"));
      assert(!site.values.targets.count(module->getFunction("target")));
    }
    assert(found);SmallVector<StringRef,64> before,after;context.getMDKindNames(before);
    assert(ebpfos::cpuSelectionInitializer(*symbol)==retained);context.getMDKindNames(after);assert(before==after);
    SmallVector<char,0> bytes;raw_svector_ostream encoded(bytes);WriteBitcodeToFile(*module,encoded);
    LLVMContext decodedContext;auto decoded=parseBitcodeFile(MemoryBufferRef(StringRef(bytes.data(),bytes.size()),
      "cpu-initializer"),decodedContext);assert(decoded);
    auto *decodedSymbol=(*decoded)->getNamedGlobal("cpu_methods");assert(decodedSymbol);
    auto *decodedValue=ebpfos::cpuSelectionInitializer(*decodedSymbol);assert(bool(decodedValue)==known);
    if(known)assert(decodedValue->getAggregateElement(1U)==(*decoded)->getFunction("target_xor"));
    assert(!verifyModule(**decoded,&errs()));
    const char *previous=std::getenv("EBPFOS_STATIC_CALL_BTF");std::string saved=previous ? previous : "";
    setenv("EBPFOS_STATIC_CALL_BTF",btf,1);ModuleAnalysisManager manager;
    IndirectLower lowering;lowering.run(*module,manager);
    if(previous)setenv("EBPFOS_STATIC_CALL_BTF",saved.c_str(),1);else unsetenv("EBPFOS_STATIC_CALL_BTF");
    unsigned indirect=0,direct=0;
    for(auto &instruction:instructions(owner))if(auto *call=dyn_cast<CallBase>(&instruction)) {
      if(ebpfos::cpuSelectionSource(*call))continue;
      indirect += !call->isInlineAsm() && !function(call->getCalledOperand());
      direct += function(call->getCalledOperand())==module->getFunction("target_xor");
    }
    bool bound=mode=="retained" || mode=="erased";
    assert(direct==bound && indirect==!bound);
    // Source records cannot create or encode storage for an exposed symbol.
    assert(!symbol->hasInitializer() && ebpfos::cpuSelectionInitializer(*symbol)==retained);
    assert(!verifyModule(*module,&errs()));
    outs()<<json::Value(json::Object{{"kind","cpu_initializer_control"},{"mode",mode},
      {"closed",known},{"targets",known ? (mode=="stored" || mode=="mixed" ? 2 : 1) : 0},{"pass",true}})<<'\n';
  }
  // A compiler-only constant must preserve both its address-taking fact and
  // function liveness; metadata alone supplies neither LLVM use.
  for(bool retained:{false,true}) {
  LLVMContext context;Module module("retained-liveness",context);module.setDataLayout("e-p:64:64");
  IRBuilder<> builder(context);auto *target=Function::Create(FunctionType::get(builder.getInt64Ty(),{},false),
    GlobalValue::InternalLinkage,"retained_target",module);
  builder.SetInsertPoint(BasicBlock::Create(context,"entry",target));builder.CreateRet(builder.getInt64(0));
  auto *symbol=new GlobalVariable(module,builder.getPtrTy(),false,GlobalValue::InternalLinkage,target,"cpu_slot");
  symbol->setSection(".data..percpu");assert(target->hasAddressTaken());
  if(retained)x86_effects::exposeCpuSymbol(*symbol);
  else {
    symbol->setMetadata("ebpfos.percpu.initializer",MDNode::get(context,ConstantAsMetadata::get(target)));
    symbol->setInitializer(nullptr);symbol->setLinkage(GlobalValue::ExternalLinkage);symbol->setSection(".ksyms");
  }
  assert(target->hasAddressTaken()==retained);assert(!verifyModule(module,&errs()));
  ModuleAnalysisManager analyses;PassBuilder passes;passes.registerModuleAnalyses(analyses);
  GlobalDCEPass().run(module,analyses);assert(bool(module.getFunction("retained_target"))==retained);
  assert(!verifyModule(module,&errs()));
  outs()<<json::Value(json::Object{{"kind","cpu_initializer_control"},{"mode",retained ? "liveness" : "metadata-only"},
    {"address_taken",retained},{"survives_dce",retained},{"pass",true}})<<'\n';
  }
}
static void checkNativeCallbackBoundaries(const char *input,const char *btf) {
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(input,diagnostic,context);assert(module);
  std::string path=std::string(input)+".native.def";
  {
    std::ofstream output(path);
    output<<"NATIVE_FUNCTION(native_callback, native_callback, 0)\n"
          <<"NATIVE_ALIAS(store_and_invoke, native_callback)\n"
          <<"NATIVE_FUNCTION(private_saved_and_invoke, private_saved_and_invoke, 0)\n";
  }
  auto *saved=std::getenv("EBPFOS_NATIVE_SET");
  std::string previous=saved?saved:"";
  setenv("EBPFOS_NATIVE_SET",path.c_str(),1);
  auto restore=make_scope_exit([&]{
    if(saved)setenv("EBPFOS_NATIVE_SET",previous.c_str(),1);else unsetenv("EBPFOS_NATIVE_SET");
    std::remove(path.c_str());
  });
  auto count=[&](StringRef name){unsigned n=0;
    for(auto &f:*module)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallBase>(&i))
      if(auto *callee=function(call->getCalledOperand());callee && callee->getName()==name)++n;
    return n;
  };
  auto first=count("store_and_invoke"),second=count("private_saved_and_invoke");
  assert(first && second);
  CallbackSpecialize specialization;specialization.run(*module,btf);
  assert(count("store_and_invoke")==first && count("private_saved_and_invoke")==second);
  for(auto &[key,clone]:specialization.clones) {
    auto name=std::get<0>(key)->getName();
    assert(name!="store_and_invoke" && name!="private_saved_and_invoke");
  }
  assert(!verifyModule(*module,&errs()));
  outs()<<"Declared native callback interfaces: alias and exact source calls retained before checked imports: pass\n";
}
int main(int argc,char **argv) {
  if(argc!=8)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  auto *target=module->getFunction("target");auto *saved=module->getNamedGlobal("saved");
  if(!target || !saved)return 2;
  auto source=parseIRFile(argv[2],diagnostic,context);if(!source)return 2;
  checkNativeCallbackBoundaries(argv[2],argv[3]);
  checkLocalRecordControls(argv[2],argv[3]);
  checkPrivateCallbackControls(argv[2],argv[3]);
  checkPrivateSelectorControls(argv[3]);
  checkAbsentCallbackControls(argv[3]);
  checkLiteralSwitchControls();
  checkLoweredMemoryControls(argv[6],argv[7]);
  checkImmutableLoadControls(argv[6],argv[7]);
  checkReadOnlyKoperationControls(argv[6],argv[7]);
  checkKoperationLookupControls();
  checkEffectCacheControls(argv[6],argv[7]);
  checkCpuSelectionControls(argv[6],argv[7]);
  if(auto *output=std::getenv("EBPFOS_STOCK_HELPER_CONTROLS"))
    checkStockHelperReadControls(argv[6],argv[7],output);
  checkCpuInitializerControls(argv[6],argv[7]);
  checkCpuAssemblyDomainControls(argv[6],argv[7]);
  auto *flow=source->getFunction("singleton_flow");if(!flow)return 2;
  unsigned sourceLoads=0;
  for(auto &instruction:instructions(flow))if(auto *call=dyn_cast<CallBase>(&instruction))
    if(auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
      sourceLoads+=callee->getName()=="store_and_invoke" && call->arg_size()==2 &&
        isa<LoadInst>(call->getArgOperand(0));
  auto *privateSource=source->getFunction("private_saved_and_invoke");if(!privateSource)return 2;
  Flow originalInputs;
  {
    Analysis before(*source,argv[3],false);
    if(!before.closedInputs(privateSource))return 1;
    originalInputs=before.flow(privateSource->getArg(0));
    if(!originalInputs.unknown.empty() || originalInputs.targets.size()!=2)return 1;
  }
  CallbackSpecialize specialization;specialization.run(*source,argv[3]);
  Analysis after(*source,argv[3],false);
  auto &restored=after.flow(privateSource->getArg(0));
  if(!after.callers[privateSource].empty() || after.effectCallers[privateSource].size()!=2 ||
     !after.closedInputs(privateSource) || restored.targets!=originalInputs.targets ||
     restored.unknown!=originalInputs.unknown || restored.null!=originalInputs.null)return 1;
  auto *open=source->getFunction("optional_invoke");
  if(!open || after.closedInputs(open) || !after.flow(open->getArg(0)).unknown.count("parameter_flow"))return 1;
  // Physical calls and source effects are separate. The reduced call's x
  // maps to the original second argument, while fn comes from its bound value.
  for(auto *call:after.effectCallers[privateSource]) {
    if(!isa<Function>(after.actualArgument(call,privateSource->getArg(0))) ||
       after.actualArgument(call,privateSource->getArg(1))!=call->getArgOperand(0))return 1;
  }
  outs()<<"Redirected private registration inputs retained; public inputs stay open; reduced actual positions preserved: pass\n";
  auto arrays=parseIRFile(argv[4],diagnostic,context);if(!arrays)return 2;
  auto *array=arrays->getNamedGlobal("array_caller.ops");if(!array)return 2;
  // A compiler-generated automatic array may lack a native VAR symbol.
  // Remove the symbol match, keeping its actual/formal BTF contract intact.
  array->setName("optimized_callback_array_without_var");
  auto *erased=arrays->getNamedGlobal("array_erased.ops");if(!erased)return 2;
  erased->setName("erased_callback_array_without_var");
  auto *mutableArray=arrays->getNamedGlobal("mutable_array");if(!mutableArray)return 2;
  mutableArray->setName("mutable_callback_array_without_var");
  {
    Analysis before(*arrays,argv[5],false);
    auto table=before.callbackTables.find(array);
    if(table==before.callbackTables.end() || table->second.variable || !table->second.readonly ||
       !table->second.values.unknown.empty() || table->second.values.targets.size()!=2 ||
       before.callbackTables.count(erased) || before.callbackTables.count(mutableArray))return 1;
  }
  // Conflicting native receiver contracts cannot type an optimized object.
  auto *arrayCaller=arrays->getFunction("array_caller");
  auto *incompatible=arrays->getFunction("incompatible_array");if(!incompatible)return 2;
  IRBuilder<> builder(&*arrayCaller->getEntryBlock().getFirstInsertionPt());
  auto *conflict=builder.CreateCall(incompatible,{array,builder.getInt32(0),
    ConstantPointerNull::get(PointerType::get(context,0))});
  {
    Analysis before(*arrays,argv[5],false);if(before.callbackTables.count(array))return 1;
  }
  conflict->eraseFromParent();
  setenv("EBPFOS_STATIC_CALL_BTF",argv[5],1);ModuleAnalysisManager manager;
  IndirectLower lower;lower.run(*arrays,manager);if(verifyModule(*arrays,&errs()))return 1;
  Function *arrayClone=nullptr;
  for(auto &i:instructions(arrayCaller))if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=function(call->getCalledOperand());callee && callee->hasFnAttribute("ebpfos.specialization.source"))
      arrayClone=callee;
  if(!arrayClone || arrayClone->arg_size()!=2 || !arrayClone->getMetadata("ebpfos.specialization.inputs") ||
     !arrayClone->getMetadata("ebpfos.specialization.objects"))return 1;
  unsigned arrayLoads=0,identityComparisons=0;Function *dispatch=nullptr;
  for(auto &i:instructions(arrayClone)) {
    if(auto *call=dyn_cast<CallBase>(&i)) {
      auto *callee=function(call->getCalledOperand());if(!callee && !call->isInlineAsm())return 1;
      if(callee && callee->getName().starts_with("__ebpfos_dispatch"))dispatch=callee;
    }
    arrayLoads+=isa<LoadInst>(i);
    if(auto *compare=dyn_cast<ICmpInst>(&i))for(auto &operand:compare->operands())
      if(auto *expression=dyn_cast<ConstantExpr>(operand);expression && expression->getOpcode()==Instruction::IntToPtr)
        ++identityComparisons;
  }
  std::set<std::string> arrayTargets;
  if(dispatch)for(auto &i:instructions(dispatch))if(auto *call=dyn_cast<CallBase>(&i))
    if(auto *callee=function(call->getCalledOperand());callee && !callee->isIntrinsic())arrayTargets.insert(callee->getName().str());
  if(!arrayLoads || !identityComparisons || arrayTargets!=std::set<std::string>{"target","other"})return 1;
  outs()<<"Immutable array without BTF VAR: native element contract, both dispatch targets, source loads/comparisons and owners retained; mutable/erased inputs refused: pass\n";
  unsigned stores=0,nullStores=0,observations=0;
  for(auto &function:*module)for(auto &instruction:instructions(function)) {
    if(auto *store=dyn_cast<StoreInst>(&instruction)) {
      stores+=store->getValueOperand()->stripPointerCastsAndAliases()==target &&
        store->getPointerOperand()->stripPointerCastsAndAliases()==saved;
      nullStores+=isa<ConstantPointerNull>(store->getValueOperand()) &&
        store->getPointerOperand()->stripPointerCastsAndAliases()==saved;
    }
    if(auto *cast=dyn_cast<PtrToIntInst>(&instruction))
      observations+=cast->getOperand(0)->stripPointerCastsAndAliases()==target;
    for(auto &operand:instruction.operands())if(auto *expression=dyn_cast<ConstantExpr>(operand))
      observations+=expression->getOpcode()==Instruction::PtrToInt &&
        expression->getOperand(0)->stripPointerCastsAndAliases()==target;
  }
  outs()<<json::Value(json::Object{{"code_pointer_stores",stores},{"null_pointer_stores",nullStores},
    {"code_address_observations",observations},{"source_loaded_callback",sourceLoads},
    {"local_record_controls",10},{"literal_record_fallback_controls",8},{"private_callback_controls",12},{"private_selector_controls",2},{"literal_switch_controls",8},
    {"lowered_memory_controls",13},{"readonly_koperation_controls",14},{"koperation_lookup_controls",8}})<<'\n';
  return stores && nullStores && observations && sourceLoads ? 0 : 1;
}
