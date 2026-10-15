// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic lock round trip; no original queue mutator is executed.
#include "tools/componentizer/btf_debug_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==3);LLVMContext c;Module m("embedded-lock-control",c);
 m.setTargetTriple("bpf");m.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 m.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 ebpfos::ImageTypes image(argv[1],m.getDataLayout());DIBuilder d(m);
 auto *file=d.createFile("embedded-lock-control.c","/");
 auto *unit=d.createCompileUnit(dwarf::DW_LANG_C11,file,"lock source control",true,"",0);
 ebpfos::DebugTypes descriptions(image,d,file,true);
 auto ids=image.image.find(BTF_KIND_STRUCT,"wait_queue_head");assert(ids.size()==1);
 auto *head=descriptions.get(ids[0]);assert(descriptions.supported);
 auto *word=d.createBasicType("word",64,dwarf::DW_ATE_unsigned);
 auto *array=ArrayType::get(Type::getInt64Ty(c),9);
 auto *record=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,ConstantAggregateZero::get(array),"storage_record");record->setAlignment(Align(8));
 auto *description=d.createArrayType(576,64,word,d.getOrCreateArray({d.getOrCreateSubrange(0,9)}));
 record->addDebugInfo(d.createGlobalVariableExpression(unit,"storage_record","storage_record",file,1,description,false));
 auto native=[&](StringRef name,FunctionType *type) {
  auto ids=image.image.find(BTF_KIND_FUNC,name);assert(ids.size()==1);unsigned id=ids[0],proto=image.image.type(id)->type;
  auto *f=Function::Create(type,GlobalValue::ExternalLinkage,name,m);f->setSection(".ksyms");
  auto *sig=cast<DISubroutineType>(descriptions.get(proto));assert(descriptions.supported);
  f->setSubprogram(d.createFunction(file,name,name,file,1,sig,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  f->setMetadata("ebpfos.native.entry",MDNode::get(c,{MDString::get(c,name),MDString::get(c,name),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),id)),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),proto))}));
  return f;
 };
 auto *ptr=PointerType::getUnqual(c);auto *i64=Type::getInt64Ty(c);
 auto *acquire=native("_raw_spin_lock_irqsave",FunctionType::get(i64,{ptr},false));
 auto *release=native("_raw_spin_unlock_irqrestore",FunctionType::get(Type::getVoidTy(c),{ptr,i64},false));
 auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{ptr},false),GlobalValue::ExternalLinkage,"lock_control",m);
 auto *hp=d.createPointerType(head,64);
 auto *scope=d.createFunction(file,"lock_control","lock_control",file,1,d.createSubroutineType(d.getOrCreateTypeArray({nullptr,hp})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f->setSubprogram(scope);scope->replaceUnit(unit);d.createParameterVariable(scope,"head",1,file,1,hp,true);
 IRBuilder<> b(BasicBlock::Create(c,"entry",f));b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
 auto cell=[&](unsigned n){return b.CreateConstGEP2_64(array,record,0,n);};
 auto *n=b.CreateLoad(i64,cell(8));n->setVolatile(true);
 auto *input=b.CreateMul(n,b.getInt64(0x9e3779b97f4a7c15ULL));
 auto *flags=b.CreateCall(acquire,{f->getArg(0)});flags->setMetadata("ebpfos.native.entry",acquire->getMetadata("ebpfos.native.entry"));
 auto *held=b.CreateLoad(b.getInt32Ty(),f->getArg(0));held->setVolatile(true);held->setAlignment(Align(4));
 auto *next=b.CreateLoad(ptr,b.CreateGEP(b.getInt8Ty(),f->getArg(0),b.getInt64(8)));next->setVolatile(true);next->setAlignment(Align(8));
 auto *locked=b.CreateZExt(b.CreateAnd(b.CreateICmpNE(held,b.getInt32(0)),b.CreateICmpNE(next,ConstantPointerNull::get(ptr))),i64);
 auto *unlock=b.CreateCall(release,{f->getArg(0),flags});unlock->setMetadata("ebpfos.native.entry",release->getMetadata("ebpfos.native.entry"));
 auto *cpu=b.CreateCall(FunctionType::get(i64,{},false),ConstantExpr::getIntToPtr(b.getInt64(8),ptr),{});
 auto *count=b.CreateAdd(n,b.getInt64(1));
 auto *result=b.CreateXor(b.CreateXor(input,count),b.CreateXor(b.CreateShl(locked,32),b.CreateShl(cpu,48)));
 for(auto pair:{std::pair<unsigned,Value *>{1,input},{2,locked},{3,count},{4,cpu},{5,cpu},{6,result},{8,count}})b.CreateStore(pair.second,cell(pair.first));
 b.CreateRetVoid();d.finalize();assert(!verifyModule(m,&errs()));
 std::error_code error;raw_fd_ostream out(argv[2],error);assert(!error);WriteBitcodeToFile(m,out);
}
