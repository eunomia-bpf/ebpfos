// SPDX-License-Identifier: GPL-2.0-only
// Fixed native effects retain every actual caller storage domain. Host only.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  auto *callbacks=module->getNamedGlobal("mutable_operations");if(!callbacks)return 2;
  auto *word=Type::getInt64Ty(context);
  auto *pointer=PointerType::get(context,0);
  auto *signature=FunctionType::get(Type::getVoidTy(context),{pointer,pointer},false);
  auto *operation=Function::Create(signature,GlobalValue::ExternalLinkage,"scalar_native",*module);
  operation->setSection(".ksyms");
  operation->setMetadata("ebpfos.native.entry",MDTuple::get(context,{
    MDString::get(context,"scalar_native"),MDString::get(context,"scalar_native"),
    ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),1)),
    ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),2))}));
  auto access=[&](unsigned argument,int64_t offset,unsigned bytes,bool reads,bool writes) {
    return MDTuple::get(context,{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),argument)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),offset,true)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),bytes)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt1Ty(context),reads)),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt1Ty(context),writes))});
  };
  operation->setMetadata("ebpfos.native.scalar-memory",MDTuple::get(context,{
    access(0,0,8,true,false),access(1,0,4,false,true)}));
  auto data=[&](StringRef name) {
    return new GlobalVariable(*module,word,false,GlobalValue::InternalLinkage,
      ConstantInt::get(word,0),name);
  };
  auto *input=data("scalar_input"),*output=data("scalar_output"),*mixed=data("mixed_output");
  auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),{},false),
    GlobalValue::InternalLinkage,"scalar_effect_controls",*module);
  IRBuilder<> build(BasicBlock::Create(context,"entry",owner));
  auto *local=build.CreateAlloca(build.getInt32Ty());
  auto *shortLocal=build.CreateAlloca(build.getInt16Ty());
  auto *plain=build.CreateCall(operation,{input,output});
  auto *privateSlot=build.CreateCall(operation,{input,local});
  auto *shortSlot=build.CreateCall(operation,{input,shortLocal});
  auto *codeWrite=build.CreateCall(operation,{input,callbacks});
  auto *codeRead=build.CreateCall(operation,{callbacks,output});
  auto *overlay=build.CreateCall(operation,{input,mixed});
  auto *mixedView=GetElementPtrInst::Create(word,mixed,{build.getInt64(0)},"mixed.source",overlay);
  build.CreateRetVoid();
  Analysis source(*module,argv[2],false);
  unsigned record=source.objectType(callbacks);if(!record)return 2;
  int integer=btf__add_int(source.btf.data,"native_scalar_word",8,0);if(integer<0)return 2;
  for(auto *global:{input,output,mixed})source.sourceStorage[global]={unsigned(integer),0};
  source.effectSourceViews[mixed].push_back({mixed,0,record,{mixedView}});
  IndirectAnalysis effects(source);
  auto check=[&](CallInst *call,bool reads,bool writes) {
    auto attributes=call->getAttributes(),calleeAttributes=operation->getAttributes();
    auto memory=call->getMemoryEffects();auto result=effects.callEffects(call);
    if(result.reads!=reads || result.writes!=writes || attributes!=call->getAttributes() ||
       memory!=call->getMemoryEffects() || calleeAttributes!=operation->getAttributes()) {
      errs()<<*call<<" expected reads/writes "<<reads<<"/"<<writes
            <<" got "<<result.reads<<"/"<<result.writes<<"\n";return false;
    }
    return true;
  };
  if(!check(plain,false,false) || !check(privateSlot,false,false) ||
     !check(shortSlot,false,true) || !check(codeWrite,false,true) ||
     !check(codeRead,true,false) || !check(overlay,false,true))return 1;
  auto good=operation->getMetadata("ebpfos.native.scalar-memory");
  for(auto *bad:{access(2,0,4,false,true),access(1,0,3,false,true),access(1,0,4,false,false)}) {
    operation->setMetadata("ebpfos.native.scalar-memory",MDTuple::get(context,{bad}));
    if(ebpfos::nativeScalarMemory(*plain))return 1;
  }
  operation->setMetadata("ebpfos.native.scalar-memory",good);
  operation->setSection("");if(ebpfos::nativeScalarMemory(*plain))return 1;
  operation->setSection(".ksyms");plain->setCallingConv(CallingConv::Fast);
  if(ebpfos::nativeScalarMemory(*plain))return 1;
  plain->setCallingConv(CallingConv::C);
  if(verifyModule(*module,&errs()))return 1;
  outs()<<"Fixed scalar effects: data/private slots stay data; short/callback/overlay writes and callback reads stay open; malformed/ABI markers refuse; LLVM effects unchanged: 11 controls pass\n";
}
