// SPDX-License-Identifier: GPL-2.0-only
// Controls on measured native calls, using the actual image's BTF contracts.
#include "cpu_storage_calls.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==2);unsigned controls=0;
 for(StringRef mode:{"valid","repeat","loaded","null","scalar","map","variable-offset",
     "negative-offset","formal","select","overflow-offset","other-helper","missing-root","missing-native","wrong-native",
     "noreturn","musttail","koperation-metadata","koperation-attribute","collision","same-attributes","different-attributes"}) {
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);assert(module);
  CallInst *site=nullptr;
  for(Function &f:*module)for(Instruction &i:instructions(f))if(auto *c=dyn_cast<CallInst>(&i))
   if(c->getCalledFunction() && c->getCalledFunction()->getName()=="mlock_folio_batch")site=c;
  assert(site);IRBuilder<> b(site);Value *original=site->getArgOperand(0);
  Value *base=original;while(auto *gep=dyn_cast<GEPOperator>(base))base=gep->getPointerOperand();
  auto *producer=cast<CallInst>(base);auto *root=cast<GlobalVariable>(producer->getArgOperand(0));
  if(mode=="loaded")site->setArgOperand(0,b.CreateLoad(b.getPtrTy(),original));
  if(mode=="null")site->setArgOperand(0,ConstantPointerNull::get(b.getPtrTy()));
  if(mode=="scalar")site->setArgOperand(0,ConstantExpr::getIntToPtr(b.getInt64(19),b.getPtrTy()));
  if(mode=="map")site->setArgOperand(0,new GlobalVariable(*module,b.getInt64Ty(),false,GlobalValue::InternalLinkage,b.getInt64(0),"map"));
  if(mode=="variable-offset")site->setArgOperand(0,b.CreateGEP(b.getInt8Ty(),base,b.CreateLoad(b.getInt64Ty(),original)));
  if(mode=="negative-offset")site->setArgOperand(0,b.CreateGEP(b.getInt8Ty(),base,b.getInt64(-1)));
  if(mode=="formal") {auto *f=Function::Create(FunctionType::get(b.getVoidTy(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"formal",*module);site->setArgOperand(0,f->getArg(0));}
  if(mode=="select")site->setArgOperand(0,b.CreateSelect(b.CreateICmpNE(b.CreateLoad(b.getInt8Ty(),original),b.getInt8(0)),original,base));
  if(mode=="overflow-offset")site->setArgOperand(0,b.CreateGEP(b.getInt8Ty(),b.CreateGEP(b.getInt8Ty(),base,b.getInt64(INT64_MAX)),b.getInt64(1)));
  if(mode=="other-helper")producer->setCalledOperand(ConstantExpr::getIntToPtr(b.getInt64(153),b.getPtrTy()));
  if(mode=="missing-root")root->setMetadata("ebpfos.percpu.area.root",nullptr);
  if(mode=="missing-native")site->setMetadata("ebpfos.native.entry",nullptr);
  if(mode=="wrong-native")site->setMetadata("ebpfos.native.entry",MDNode::get(context,{}));
  if(mode=="noreturn")site->addFnAttr(Attribute::NoReturn);
  if(mode=="musttail")site->setTailCallKind(CallInst::TCK_MustTail);
  if(mode=="koperation-metadata")site->setMetadata("ebpfos.koperation.func",MDNode::get(context,ConstantAsMetadata::get(b.getInt32(1))));
  if(mode=="koperation-attribute")site->addFnAttr(Attribute::get(context,"ebpfos.koperation.func","1"));
  if(mode=="collision")Function::Create(site->getFunctionType(),GlobalValue::ExternalLinkage,"__ebpfos_cpu_native_mlock_folio_batch",*module);
  CallInst *other=nullptr;
  bool paired=mode=="same-attributes" || mode=="different-attributes";
  if(paired) {
   other=cast<CallInst>(site->clone());other->insertBefore(site);
   if(mode=="different-attributes")other->addParamAttr(0,Attribute::getWithAlignment(context,Align(16)));
   assert(!verifyModule(*module,&errs()));
  }
  auto siteAttributes=site->getAttributes().removeFnAttribute(context,"ebpfos.native.call");
  auto otherAttributes=other ? other->getAttributes().removeFnAttribute(context,"ebpfos.native.call"):AttributeList{};
  std::string incoming;raw_string_ostream incomingStream(incoming);module->print(incomingStream,nullptr);
  unsigned count=ebpfos::native_set::outlineCpuStorageCalls(*module);
  bool valid=mode=="valid" || mode=="repeat" || paired;assert(count==(paired ? 2u:unsigned(valid)));
  if(valid) {
   assert(!verifyModule(*module,&errs()));
   auto *forward=site->getCalledFunction();assert(forward->getName().starts_with("__ebpfos_cpu_native_"));
   assert(forward->getSubprogram() && forward->hasFnAttribute(Attribute::NoInline));
   assert(!site->getMetadata("ebpfos.native.entry"));
   auto &inner=cast<CallInst>(forward->getEntryBlock().front());
   assert(inner.getArgOperand(0)==forward->getArg(0));
   assert(inner.getCalledFunction()->getName()=="mlock_folio_batch");
   assert(inner.getMetadata("ebpfos.native.entry"));
   assert(site->getAttributes()==siteAttributes);
   assert(inner.getAttributes().removeFnAttribute(context,"ebpfos.native.call")==siteAttributes);
   assert(!site->getFnAttr("ebpfos.native.call").isValid() && inner.getFnAttr("ebpfos.native.call").isValid());
   if(other) {
    auto *target=other->getCalledFunction();auto &call=cast<CallInst>(target->getEntryBlock().front());
    assert(other->getAttributes()==otherAttributes);
    assert(call.getAttributes().removeFnAttribute(context,"ebpfos.native.call")==otherAttributes);
    assert((target==forward)==(mode=="same-attributes"));
   }
   std::string once;raw_string_ostream onceStream(once);module->print(onceStream,nullptr);
   assert(ebpfos::native_set::outlineCpuStorageCalls(*module)==0);
   std::string twice;raw_string_ostream twiceStream(twice);module->print(twiceStream,nullptr);assert(once==twice);
  } else assert(site->getArgOperand(0)==original || mode=="loaded" || mode=="null" || mode=="scalar" || mode=="map" || mode=="variable-offset" || mode=="negative-offset" || mode=="formal" || mode=="select" || mode=="overflow-offset");
  if(!valid) {std::string unchanged;raw_string_ostream stream(unchanged);module->print(stream,nullptr);assert(incoming==unchanged);}
  outs()<<mode<<","<<count<<"\n";outs().flush();++controls;
 }
 outs()<<"CONTROLS "<<controls<<'\n';
}
