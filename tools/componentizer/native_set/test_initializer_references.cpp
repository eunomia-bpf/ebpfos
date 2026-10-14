// SPDX-License-Identifier: GPL-2.0-only
#include "initializer_references.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main() {
 unsigned checks=0;
 for(unsigned control=0;control<12;++control) {
  LLVMContext c;Module m("initializer-emission",c);m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  IRBuilder<> b(c);auto*type=FunctionType::get(b.getVoidTy(),false);
  auto*f=Function::Create(type,GlobalValue::ExternalLinkage,"native",m);
  auto*storage=StructType::get(c,ArrayRef<Type *>{b.getPtrTy()});
  auto*g=new GlobalVariable(m,storage,true,GlobalValue::ExternalLinkage,
     ConstantStruct::get(storage,{f}),"descriptor");
  auto*owner=Function::Create(type,GlobalValue::ExternalLinkage,"owner",m);
  b.SetInsertPoint(BasicBlock::Create(c,"entry",owner));
  if(control==1)b.CreateLoad(b.getPtrTy(),g);
  if(control==2)appendToCompilerUsed(m,{g});
  if(control==3)m.appendModuleInlineAsm(".quad descriptor\n");
  if(control==4)b.CreateCall(InlineAsm::get(type,"nop","",true));
  if(control==5)g->setLinkage(GlobalValue::LinkOnceODRLinkage);
  Constant *evidence=nullptr;
  if(control>=8) {
   evidence=ConstantStruct::get(storage,{g});
   m.getOrInsertNamedMetadata("source.evidence")->addOperand(MDNode::get(c,ConstantAsMetadata::get(evidence)));
   if(g->use_empty() || !g->hasZeroLiveUses())return 1;
   if(control==9)b.CreateLoad(b.getPtrTy(),g);
   if(control==10)m.appendModuleInlineAsm(".quad descriptor\n");
  }
  b.CreateRetVoid();
  if(control==6 || control==11)g->setLinkage(GlobalValue::AvailableExternallyLinkage);
  else if(control!=7)ebpfos::retainUnitInitializerWitnesses(m);
  bool witness=bool(ebpfos::initializerWitnessInfo(*g));
  bool absent=ebpfos::native_set::nativeDataInitializer(*f)==nullptr;
  if(control==0 || control==8) {
   if(!witness || !g->hasAvailableExternallyLinkage() || !absent)return 1;
   b.SetInsertPoint(owner->getEntryBlock().getTerminator());b.CreateLoad(b.getPtrTy(),g);
   ebpfos::preserveInitializerWitnesses(m);
   if(!g->hasExternalLinkage() || !ebpfos::native_set::nativeDataInitializer(*f))return 1;
  }else if(absent)return 1;
  if(evidence && mdconst::dyn_extract<Constant>(m.getNamedMetadata("source.evidence")->getOperand(0)->getOperand(0))!=evidence)return 1;
  if(verifyModule(m,&errs()))return 1;
  ++checks;
 }
 outs()<<checks<<" unit initializer controls: unused witnesses skip; live/retained/assembly/weak/unmarked definitions remain obligations; live witnesses restore: pass\n";
}
