// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "fixture.h"
static unsigned inlineClosure(Function &root) {
 unsigned count=0;
 for(;;){CallBase *selected=nullptr;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration())selected=call;
  if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real helper cannot inline");count++;}
 clearDebug(root);outs()<<"real_helpers_inlined,"<<count<<"\n";return count;
}
static void edges(Function &f) {
 DominatorTree dom(f);LoopInfo loops(dom);unsigned phase=0;
 for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)outs()<<"source_edge,"<<phase<<","<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";}
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));SmallVector<LoadInst*,16> reads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i))reads.push_back(l);
 for(auto *l:reads){auto *t=l->getType();unsigned width=m.getDataLayout().getTypeStoreSize(t);if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected source access");IRBuilder<> b(l);auto *v=b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(width),b.getInt64(t->isPointerTy())});l->replaceAllUsesWith(t->isPointerTy()?b.CreateIntToPtr(v,t):b.CreateTruncOrBitCast(v,t));l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("kernfs_name_hash");if(!source || source->arg_size()!=2 || !source->getReturnType()->isIntegerTy(32))return 4;
 auto *ns=StructType::getTypeByName(c,"struct.ns_common");if(!ns)return 4;
 auto *layout=m->getDataLayout().getStructLayout(ns);outs()<<"namespace_bytes,"<<layout->getSizeInBytes()<<",ns_id,"<<layout->getElementOffset(5)<<"\n";
 if(layout->getSizeInBytes()>NAMESPACE_BYTES || layout->getElementOffset(5)!=NS_ID)report_fatal_error("Configured namespace layout mismatch");
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read"){clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
 auto *cmp=m->getFunction("strlen");if(!cmp || cmp->isDeclaration())return 4;cmp->setName("linux_name_hash_strlen");StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("name_hash_traced");inlineClosure(*traced);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("name_hash_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);cmp->setLinkage(GlobalValue::InternalLinkage);cmp->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;inlineClosure(*source);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"name_hash_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<2;i++)map[source->getArg(i)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i+1)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto *r:returns){IRBuilder<> at(r);r->setOperand(0,at.CreateZExt(r->getReturnValue(),at.getInt64Ty()));}
  unsigned slots=6;
  if(q){edges(*f);for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(n)).str());n++;}}outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";slots=cut(*m,*f);}else {auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));r->setOperand(0,at.getInt64(1));}describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";}
  if(slots>FRAME_WORDS)report_fatal_error("Fixture frame too small");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);source->dropAllReferences();source->eraseFromParent();cmp->removeDeadConstantUsers();if(!cmp->use_empty())report_fatal_error("Source helper remains");cmp->eraseFromParent();auto *selected=q==16?group(*m,*f,q,slots):f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"name_hash_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
