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
static void nativeEdges(Module &m,Function &f) {
 DominatorTree dom(f);LoopInfo loops(dom);unsigned phase=0;
 auto count=m.getOrInsertFunction("native_edge",FunctionType::get(Type::getVoidTy(m.getContext()),{Type::getInt64Ty(m.getContext())},false));
 for(auto *loop:loops.getLoopsInPreorder()) {
  phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches) {
   auto *header=loop->getHeader(),*edge=BasicBlock::Create(m.getContext(),"count.edge",&f);IRBuilder<> b(edge);b.CreateCall(count,{b.getInt64(phase)});b.CreateBr(header);
   auto *term=latch->getTerminator();for(unsigned i=0;i<term->getNumSuccessors();i++)if(term->getSuccessor(i)==header)term->setSuccessor(i,edge);
   header->replacePhiUsesWith(latch,edge);outs()<<"native_source_edge,"<<phase<<","<<latch->getName()<<","<<header->getName()<<"\n";
  }
 }
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));SmallVector<LoadInst*,16> reads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i))reads.push_back(l);
 for(auto *l:reads){auto *t=l->getType();unsigned width=m.getDataLayout().getTypeStoreSize(t);if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected source access");IRBuilder<> b(l);auto *v=b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(width),b.getInt64(t->isPointerTy())});l->replaceAllUsesWith(t->isPointerTy()?b.CreateIntToPtr(v,t):b.CreateTruncOrBitCast(v,t));l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Outline an acyclic, single-entry region after saved-value demotion.
// Its only live inputs/outputs are cells in the existing record. Each original
// outgoing destination gets one scalar selector; no source edge is discarded.
static void outlineRegion(Module &m,Function &f,ArrayRef<BasicBlock*> region,unsigned slots) {
 SmallPtrSet<BasicBlock*,16> members(region.begin(),region.end());
 auto *first=region.front();
 for(auto *bb:region) {
  for(auto *pred:predecessors(bb))if(!members.contains(pred) && bb!=first)report_fatal_error("Region has another entry");
  if(isa<ReturnInst>(bb->getTerminator()) || !bb->phis().empty())report_fatal_error("Region requires demoted values and edge exits");
  for(auto &i:*bb)for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && !members.contains(use->getParent()))report_fatal_error("Region has an unspilled live-out");
 }
 DominatorTree dom(f);LoopInfo loops(dom);if(!loops.empty())report_fatal_error("Region outlining requires the prior loop cuts");
 auto &c=m.getContext();auto *helper=Function::Create(f.getFunctionType(),GlobalValue::ExternalLinkage,"glob_class_span",m);
 IRBuilder<> b(BasicBlock::Create(c,"guard",helper));auto *bad=BasicBlock::Create(c,"null.record",helper),*entry=BasicBlock::Create(c,"fields",helper);
 b.CreateCondBr(b.CreateICmpEQ(helper->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,entry);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(0));b.SetInsertPoint(entry);
 ValueToValueMapTy map;map[f.getArg(0)]=helper->getArg(0);
 // All cross-block scalars were already demoted by cut(). Rematerialize only
 // constant record-cell addresses; no loads or source operations move here.
 for(auto *bb:region)for(auto &i:*bb)for(auto &operand:i.operands()) {
  auto *def=dyn_cast<Instruction>(operand.get());if(!def || members.contains(def->getParent()) || map.count(def))continue;
  auto *gep=dyn_cast<GetElementPtrInst>(def);
  if(!gep || gep->getPointerOperand()!=f.getArg(0) || !gep->hasAllConstantIndices())report_fatal_error("Region has an external non-cell value");
  auto *copy=cast<GetElementPtrInst>(gep->clone());copy->setOperand(0,helper->getArg(0));b.Insert(copy,"cell");map[def]=copy;
 }
 for(auto *bb:region)map[bb]=CloneBasicBlock(bb,map,".outlined",helper);
 SmallVector<BasicBlock*,4> exits;
 for(auto *bb:region)for(auto *next:successors(bb))if(!members.contains(next) && !llvm::is_contained(exits,next))exits.push_back(next);
 for(unsigned n=0;n<exits.size();n++) {
  auto *ret=BasicBlock::Create(c,"exit."+Twine(n+1),helper);IRBuilder<> at(ret);at.CreateRet(at.getInt64(n+1));map[exits[n]]=ret;
  outs()<<"region_exit,"<<n+1<<","<<exits[n]->getName()<<"\n";
 }
 for(auto *bb:region)for(auto &i:*cast<BasicBlock>(map[bb]))RemapInstruction(&i,map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);
 b.CreateBr(cast<BasicBlock>(map[first]));clearDebug(*helper);helper->setCallingConv(CallingConv::C);helper->addFnAttr(Attribute::NoInline);describe(m,*helper,slots);
 auto *call=BasicBlock::Create(c,"class.span.call",&f,first);b.SetInsertPoint(call);auto *selector=b.CreateCall(helper,{f.getArg(0)},"class.exit");selector->setDebugLoc(DILocation::get(c,1,1,f.getSubprogram()));
 auto *invalid=BasicBlock::Create(c,"class.invalid.exit",&f);IRBuilder<> reject(invalid);reject.CreateRet(reject.getInt64(2));auto *dispatch=b.CreateSwitch(selector,invalid,exits.size());
 for(unsigned n=0;n<exits.size();n++)dispatch->addCase(b.getInt64(n+1),exits[n]);
 SmallVector<BasicBlock*,4> callers;for(auto *pred:predecessors(first))if(!members.contains(pred))callers.push_back(pred);
 for(auto *pred:callers) {
  outs()<<"region_entry,"<<pred->getName()<<","<<first->getName()<<"\n";
  auto *term=pred->getTerminator();for(unsigned n=0;n<term->getNumSuccessors();n++)if(term->getSuccessor(n)==first)term->setSuccessor(n,call);
 }
 unsigned instructions=0;for(auto *bb:region){outs()<<"region_block,"<<bb->getName()<<","<<bb->size()<<"\n";instructions+=bb->size();}
 for(auto *bb:region)bb->dropAllReferences();for(auto *bb:region)bb->eraseFromParent();
 outs()<<"region_summary,blocks,instructions,exits,record_words\nregion_summary,"<<region.size()<<","<<instructions<<","<<exits.size()<<","<<slots<<"\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("glob_match_str");if(!source || source->arg_size()!=3 || !source->getReturnType()->isIntegerTy(1))return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read"){clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("glob_lookup_traced");inlineClosure(*traced);nativeEdges(*m,*traced);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("glob_lookup_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;inlineClosure(*source);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"glob_lookup_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<3;i++)map[source->getArg(i)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i+1)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto *r:returns){IRBuilder<> at(r);r->setOperand(0,at.CreateZExt(r->getReturnValue(),at.getInt64Ty()));}
  unsigned slots=6;
  if(q){edges(*f);for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(n)).str());n++;}}outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";slots=cut(*m,*f);}else {auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));r->setOperand(0,at.getInt64(1));}describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,3,3,0,0\n";}
  if(q==2) {SmallVector<BasicBlock*,8> region;for(auto &bb:*f)for(unsigned n=9;n<=13;n++)if(bb.getName()==("glob_match_str.bb."+Twine(n)).str())region.push_back(&bb);if(region.size()!=5)report_fatal_error("Class region selection changed");outlineRegion(*m,*f,region,slots);}
  if(slots>FRAME_WORDS)report_fatal_error("Fixture frame too small");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);source->dropAllReferences();source->eraseFromParent();auto *selected=f;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"glob_lookup_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
