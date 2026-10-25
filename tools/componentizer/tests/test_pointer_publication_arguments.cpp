// SPDX-License-Identifier: GPL-2.0-only
// Actual source parameter, matching native layout and real checked descriptor.
#include "../btf_type_pass.cpp"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cstdio>
int main(int argc,char **argv) {
  if(argc!=3)return 1;
  LLVMContext context;SMDiagnostic diagnostic;
  auto original=parseIRFile(argv[1],diagnostic,context);
  if(!original)return 2;
  for(unsigned form=0;form<9;++form) {
    auto module=CloneModule(*original);auto *function=module->getFunction("try_release_thread_stack_to_cache");
    if(!function)return 3;
    PtrToIntInst *bits=nullptr;
    for(Instruction &instruction:instructions(function))if(auto *cast=dyn_cast<PtrToIntInst>(&instruction))
      if(cast->getPointerOperand()==function->getArg(0))bits=cast;
    if(!bits)return 4;
    SmallVector<CallInst *,4> calls;
    for(User *user:bits->users())if(auto *call=dyn_cast<CallInst>(user))calls.push_back(call);
    if(calls.size()!=2)return 5;
    if(form==1)calls.front()->setMetadata("ebpfos.koperation.percpu-cmpxchg",nullptr);
    if(form==2) {
      auto *call=calls.front();auto *record=call->getMetadata("ebpfos.koperation.percpu-cmpxchg");
      call->setMetadata("ebpfos.koperation.percpu-cmpxchg",MDNode::get(context,{
          record->getOperand(0),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),81964))}));
    }
    if(form==3) {
      calls.front()->setMetadata("ebpfos.koperation.func",nullptr);
      calls.front()->removeFnAttr("ebpfos.koperation.func");
    }
    if(form==4 || form==5) {
      IRBuilder<> builder(calls.front());
      Value *value=form==4 ? builder.CreateAdd(bits,builder.getInt64(1)):
          builder.CreateZExt(builder.CreateTrunc(bits,builder.getInt32Ty()),builder.getInt64Ty());
      calls.front()->setArgOperand(1,value);
    }
    if(form==6) {
      IRBuilder<> builder(calls.front());
      auto *unknown=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
          GlobalValue::ExternalLinkage,"unknown_address_consumer",*module);
      builder.CreateCall(unknown,{bits});
    }
    if(form==7) {
      // Publishing a loaded next pointer cannot impose the stored value's
      // requirement on its parent argument instead.
      IRBuilder<> builder(bits);bits->setOperand(0,builder.CreateLoad(builder.getPtrTy(),function->getArg(0)));
    }
    if(form==8)for(auto *call:calls) {
      // The expected word is compared, never published from this argument.
      call->setArgOperand(1,ConstantInt::get(Type::getInt64Ty(context),0));
      call->setArgOperand(2,bits);
    }
    ImageTypes types(argv[2],module->getDataLayout());
    auto changed=typedObjectParameters(*module,types);
    if(changed!=unsigned(form==0)) {errs()<<"bad form "<<form<<" changes "<<changed<<'\n';return 6;}
    if(form==0) {
      bool trusted=false,nullable=false;
      for(DINode *node:function->getSubprogram()->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
        if(variable->getArg()==1)for(Metadata *metadata:variable->getAnnotations()->operands()) {
          auto *pair=cast<MDTuple>(metadata);auto name=cast<MDString>(pair->getOperand(1))->getString();
          trusted|=name=="arg:trusted";nullable|=name=="arg:nullable";
          if(name=="arg:untrusted")return 7;
        }
      if(!trusted || !nullable || typedObjectParameters(*module,types))return 8;
    }
    if(verifyModule(*module,&errs()))return 9;
  }
  std::puts("POINTER_PUBLICATION_ARGUMENTS cases=9");
}
