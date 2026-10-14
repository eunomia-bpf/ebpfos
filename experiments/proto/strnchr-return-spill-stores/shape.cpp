// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include <map>

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
 for(auto *load:loads) {
  auto *type=load->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected length read");
  IRBuilder<> b(load);auto *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(type->isPointerTy())});
  load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Compiler-private record cells cannot be changed by source accesses or
// callbacks in this fixture. Keep every original physical store, but use SSA
// values for reads within one entry. Each resume loads only incoming cells.
static bool needsIncoming(BasicBlock *start,Value *cell) {
 SmallVector<BasicBlock*,32> work{start};SmallPtrSet<BasicBlock*,32> seen;
 while(!work.empty()) {auto *bb=work.pop_back_val();if(!seen.insert(bb).second)continue;bool defined=false;
  for(auto &i:*bb){if(auto *l=dyn_cast<LoadInst>(&i);l && l->getPointerOperand()==cell)return true;if(auto *s=dyn_cast<StoreInst>(&i);s && s->getPointerOperand()==cell){defined=true;break;}}
  if(!defined)for(auto *next:successors(bb))work.push_back(next);
 }return false;
}
static void localSpillValues(Module &m,Function &f,unsigned slots) {
 struct Cell {GetElementPtrInst *address;AllocaInst *local;SmallVector<Instruction*,16> uses;};std::map<unsigned,Cell> cells;SwitchInst *dispatch=nullptr;
 for(auto &bb:f)for(auto &i:bb){
  if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1));index && index->getZExtValue()>=6)cells[index->getZExtValue()]={g,nullptr,{}};
  if(auto *sw=dyn_cast<SwitchInst>(&i);sw && bb.getName()=="resume.dispatch")dispatch=sw;
 }
 if(!dispatch || cells.size()!=slots-6)report_fatal_error("Missing generated spill fields");
 SmallVector<std::pair<ConstantInt*,BasicBlock*>,8> entries;for(auto arm:dispatch->cases())entries.push_back({arm.getCaseValue(),arm.getCaseSuccessor()});
 std::map<unsigned,uint64_t> masks;for(auto &[slot,cell]:cells){
  for(auto *user:cell.address->users()){
   auto *i=dyn_cast<Instruction>(user);auto *l=dyn_cast_or_null<LoadInst>(i);auto *s=dyn_cast_or_null<StoreInst>(i);
   if(!i || !(l && l->getPointerOperand()==cell.address && l->getType()->isIntegerTy(64) && !l->isVolatile() && !l->isAtomic()) && !(s && s->getPointerOperand()==cell.address && s->getValueOperand()->getType()->isIntegerTy(64) && !s->isVolatile() && !s->isAtomic()))report_fatal_error("Generated cell escapes or has observable access semantics");
   cell.uses.push_back(i);
  }
  for(auto [phase,start]:entries){auto n=phase->getZExtValue();if(n>=64)report_fatal_error("Too many phases");if(needsIncoming(start,cell.address))masks[slot]|=uint64_t(1)<<n;}
  IRBuilder<> b(&*f.getEntryBlock().getFirstInsertionPt());cell.local=b.CreateAlloca(b.getInt64Ty(),nullptr,"step.value");
 }
 for(auto [phase,start]:entries){auto n=phase->getZExtValue();bool needed=false;for(auto [slot,mask]:masks)needed|=bool(mask&(uint64_t(1)<<n));if(!needed)continue;
  auto *reload=BasicBlock::Create(m.getContext(),"reload.phase."+Twine(n),&f,start);IRBuilder<> b(reload);
  for(auto &[slot,cell]:cells)if(masks[slot]&(uint64_t(1)<<n)){b.CreateStore(b.CreateLoad(b.getInt64Ty(),cell.address),cell.local);outs()<<"incoming_cell,"<<n<<","<<slot<<"\n";}
  b.CreateBr(start);for(auto arm:dispatch->cases())if(arm.getCaseValue()==phase)arm.setSuccessor(reload);
 }
 unsigned reads=0,writes=0;SmallVector<AllocaInst*,32> locals;
 for(auto &[slot,cell]:cells){locals.push_back(cell.local);for(auto *i:cell.uses){IRBuilder<> b(i);
  if(auto *load=dyn_cast<LoadInst>(i)){auto *value=b.CreateLoad(b.getInt64Ty(),cell.local);load->replaceAllUsesWith(value);load->eraseFromParent();reads++;}
  else {auto *store=cast<StoreInst>(i);b.CreateStore(store->getValueOperand(),cell.local);writes++;}
 }outs()<<"local_cell,"<<slot<<","<<masks[slot]<<"\n";}
 DominatorTree dom(f);PromoteMemToReg(locals,dom);clearDebug(f);describe(m,f,slots);
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid local spill values");DominatorTree after(f);LoopInfo remaining(after);if(!remaining.empty())report_fatal_error("A source back edge reappeared");
 outs()<<"local_values,original_record_reads,"<<reads<<",retained_record_stores,"<<writes<<",record_words,"<<slots<<"\n";
}
// Cells written on every active publication path and never read from the
// record within this entry may commit their final SSA value at publication.
// The record must be private and disjoint from source/reader effects.
static bool definitelyWritten(BasicBlock *bb,Value *cell,SmallPtrSetImpl<BasicBlock*> &visiting) {
 if(!visiting.insert(bb).second)report_fatal_error("Store sinking needs an acyclic cut function");
 bool own=false;for(auto &i:*bb)if(auto *s=dyn_cast<StoreInst>(&i);s && s->getPointerOperand()==cell)own=true;
 bool value=own;if(!own) {
  value=!pred_empty(bb);for(auto *pred:predecessors(bb))if(!definitelyWritten(pred,cell,visiting))value=false;
 }
 visiting.erase(bb);return value;
}
static void publishSpillStores(Module &m,Function &f,unsigned slots) {
 SmallVector<StoreInst*,4> publications;
 for(auto &bb:f)if(isa<ReturnInst>(bb.getTerminator()))for(auto &i:bb)if(auto *s=dyn_cast<StoreInst>(&i))
  if(auto *g=dyn_cast<GetElementPtrInst>(s->getPointerOperand());g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
   if(auto *n=dyn_cast<ConstantInt>(g->getOperand(1));n && n->equalsInt(4))publications.push_back(s);
 if(publications.empty())report_fatal_error("No active publication boundaries");
 struct Candidate {unsigned word;GetElementPtrInst *cell;SmallVector<StoreInst*,8> stores;};SmallVector<Candidate,8> candidates;
 for(auto &bb:f)for(auto &i:bb)if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
  if(auto *n=dyn_cast<ConstantInt>(g->getOperand(1));n && n->getZExtValue()>=6) {
   Candidate candidate{unsigned(n->getZExtValue()),g,{}};bool ordinary=true;
   for(auto *user:g->users()) {
    auto *s=dyn_cast<StoreInst>(user);
    if(!s || s->getPointerOperand()!=g || s->isVolatile() || s->isAtomic() || !s->getValueOperand()->getType()->isIntegerTy(64)){ordinary=false;break;}
    candidate.stores.push_back(s);
   }
   // This narrow rule sinks predecessor stores only. A store inside a
   // publication block would require instruction-level order analysis.
   for(auto *store:candidate.stores)for(auto *boundary:publications)if(store->getParent()==boundary->getParent())ordinary=false;
   if(!ordinary || candidate.stores.size()<2)continue;
   for(auto *boundary:publications){SmallPtrSet<BasicBlock*,32> visiting;if(!definitelyWritten(boundary->getParent(),g,visiting))ordinary=false;}
   if(ordinary)candidates.push_back(candidate);
  }
 if(candidates.empty())report_fatal_error("No repeated spill store can sink");
 SmallVector<AllocaInst*,8> locals;
 for(auto &candidate:candidates) {
  IRBuilder<> b(&*f.getEntryBlock().getFirstInsertionPt());auto *local=b.CreateAlloca(b.getInt64Ty(),nullptr,"final.spill");locals.push_back(local);
  for(auto *store:candidate.stores){outs()<<"deferred_store,"<<candidate.word<<","<<store->getParent()->getName()<<"\n";b.SetInsertPoint(store);b.CreateStore(store->getValueOperand(),local);store->eraseFromParent();}
  for(auto *boundary:publications) {
   // Commit before result/phase publication, with all source computations
   // already complete. The result store is the other prefix write here.
   Instruction *point=boundary;
   for(auto &i:*boundary->getParent())if(auto *s=dyn_cast<StoreInst>(&i))if(auto *g=dyn_cast<GetElementPtrInst>(s->getPointerOperand());g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
    if(auto *n=dyn_cast<ConstantInt>(g->getOperand(1));n && n->getZExtValue()<6){point=s;break;}
   b.SetInsertPoint(point);b.CreateStore(b.CreateLoad(b.getInt64Ty(),local),candidate.cell);
   outs()<<"publication_store,"<<candidate.word<<","<<boundary->getParent()->getName()<<"\n";
  }
  outs()<<"publication_cell,"<<candidate.word<<","<<candidate.stores.size()<<","<<publications.size()<<"\n";
 }
 DominatorTree dom(f);PromoteMemToReg(locals,dom);clearDebug(f);describe(m,f,slots);
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid publication stores");
 DominatorTree after(f);LoopInfo loops(after);if(!loops.empty())report_fatal_error("A source back edge reappeared");
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("strnchr");
 if(!source || source->arg_size()!=3 || !source->getReturnType()->isPointerTy())return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("search_traced");observe(*m,*traced,true);
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("search_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"search_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1));
  map[source->getArg(2)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  returns.clear();for(auto &bb:*f)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);
  for(auto *loop:sourceLoops.getLoopsInPreorder()) {
   SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
  }
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(ordinal)).str());ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned slots=6;
  if(q){slots=cut(*m,*f);localSpillValues(*m,*f,slots);if(q==2)publishSpillStores(*m,*f,slots);}
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>128)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"search_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
