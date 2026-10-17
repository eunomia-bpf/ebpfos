// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#define cut old_cut
#include "../integer-parser-verified-steps/shape.cpp"
#undef cut
#undef main
#include "../../../../../tools/componentizer/idioms/prefix_local_storage.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "fixture.h"
#include "cut.h"
static void close(Module &m,Function &root) {
 SmallPtrSet<GlobalValue*,32> keep;SmallPtrSet<Constant*,32> seen;SmallVector<GlobalValue*,128> queue;
 auto visit=[&](auto &&self,Value *v)->void {
  if(auto *g=dyn_cast<GlobalValue>(v)){if(keep.insert(g).second)queue.push_back(g);return;}
  if(auto *x=dyn_cast<Constant>(v);x && seen.insert(x).second)for(auto &op:x->operands())self(self,op.get());
 };visit(visit,&root);
 for(unsigned i=0;i<queue.size();i++) {
  auto *g=queue[i];if(auto *v=dyn_cast<GlobalVariable>(g);v && v->hasInitializer())visit(visit,v->getInitializer());
  if(auto *f=dyn_cast<Function>(g))for(auto &bb:*f)for(auto &ins:bb)if(!isa<DbgInfoIntrinsic>(ins))for(auto &op:ins.operands())visit(visit,op.get());
 }
 SmallVector<GlobalValue*,128> erase;for(auto &g:m.global_values())if(!keep.contains(&g))erase.push_back(&g);
 for(auto *g:erase)g->dropAllReferences();for(auto *g:erase)g->eraseFromParent();
 outs()<<"closed_functions,"<<m.size()<<"\nclosed_globals,"<<m.global_size()<<"\n";
}
static void globals(Module &m,bool native) {
 auto &c=m.getContext();GlobalVariable *input=nullptr;
 if(native){input=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),INPUT_BYTES),false,GlobalValue::ExternalLinkage,nullptr,"native_input");input->setAlignment(Align(8));}
 for(auto pair:{std::pair<const char*,unsigned>{"acpi_gbl_lowest_stack_pointer",0},{"acpi_gbl_nesting_level",8},{"acpi_gbl_deepest_nesting",12},{"acpi_gbl_short_op_index",SHORT_OFFSET},{"acpi_gbl_long_op_index",LONG_OFFSET},{"acpi_gbl_aml_op_info",INFO_OFFSET}}) {
  if(native && pair.second>=SHORT_OFFSET)continue;
  auto *g=m.getGlobalVariable(pair.first);if(!g)report_fatal_error("Missing source global");
  Constant *pointer=native?ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),pair.second)):ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),ADDRESS_BASE+pair.second),PointerType::getUnqual(c));
  g->replaceAllUsesWith(pointer);g->eraseFromParent();
 }
}
static void observe(Module &m,Function &f,bool native){auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i)||isa<MemSetInst>(i))accesses.push_back(&i);for(auto *i:accesses){IRBuilder<> b(i);
 auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);Value *pointer=l?l->getPointerOperand():s->getPointerOperand();auto *addr=b.CreatePtrToInt(pointer,u64);unsigned flags=width*2+(type->isPointerTy()?512:0)+(s?256:0);
 bool stackStore=s && isa<AllocaInst>(s->getValueOperand());
 if(native){b.SetInsertPoint(i->getNextNode());Value *v=l?static_cast<Value*>(l):s->getValueOperand();v=stackStore?static_cast<Value*>(b.getInt64(OPAQUE_STACK)):type->isPointerTy()?b.CreatePtrToInt(v,u64):b.CreateZExtOrTrunc(v,u64);b.CreateCall(m.getOrInsertFunction("native_event",FunctionType::get(b.getVoidTy(),{u64,u64,u64},false)),{addr,b.getInt64(flags),v});}
 else if(stackStore){auto *storage=m.getGlobalVariable("storage");b.CreateStore(s->getValueOperand(),b.CreateConstGEP1_64(b.getInt8Ty(),storage,128*8));b.CreateCall(m.getOrInsertFunction("probe_stack_event",FunctionType::get(b.getVoidTy(),false)));s->eraseFromParent();}
 else if(l){auto *v=b.CreateCall(m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64,u64},false)),{addr,b.getInt64(flags)});l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(v,type):b.CreateTruncOrBitCast(v,type));l->eraseFromParent();}
 else{auto *v=s->getValueOperand();b.CreateCall(m.getOrInsertFunction("probe_write",FunctionType::get(b.getVoidTy(),{u64,u64,u64},false)),{addr,b.getInt64(flags),type->isPointerTy()?b.CreatePtrToInt(v,u64):b.CreateZExtOrTrunc(v,u64)});s->eraseFromParent();}}}
static void edges(Module &m,Function &f,bool native){DominatorTree dom(f);LoopInfo loops(dom);SmallVector<std::tuple<BasicBlock*,BasicBlock*,unsigned>,4> pending;unsigned phase=0;for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *l:latches)pending.push_back({l,loop->getHeader(),phase});}for(auto [l,h,n]:pending){outs()<<"source_edge,"<<n<<","<<l->getName()<<","<<h->getName()<<"\n";auto *split=SplitEdge(l,h);split->setName("source.edge."+Twine(n));IRBuilder<> b(split->getTerminator());b.CreateCall(m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(b.getVoidTy(),{b.getInt64Ty()},false)),{b.getInt64(n)});}}
// Replace repeated step calls with one local, verifier-bounded dispatch loop.
static void boundedEntries(Module &m,Function &f,unsigned budget){BasicBlock *dispatch=nullptr,*pending=nullptr;for(auto &bb:f){if(bb.getName()=="resume.dispatch")dispatch=&bb;if(bb.getName()=="pending")pending=&bb;}if(!dispatch || !pending || !isa<ReturnInst>(pending->getTerminator()))report_fatal_error("Expected one returning cut");auto *entry=dispatch->getSinglePredecessor();if(!entry)report_fatal_error("Expected one initial dispatch edge");auto *counter=PHINode::Create(Type::getInt32Ty(m.getContext()),2,"local.steps",&dispatch->front());counter->addIncoming(ConstantInt::get(counter->getType(),0),entry);auto *ret=pending->getTerminator();IRBuilder<> b(ret);auto *next=b.CreateAdd(counter,b.getInt32(1),"next.local.steps");auto *done=BasicBlock::Create(m.getContext(),"budget.pending",&f);b.CreateCondBr(b.CreateICmpULT(next,b.getInt32(budget)),dispatch,done);ret->eraseFromParent();counter->addIncoming(next,pending);b.SetInsertPoint(done);b.CreateRet(b.getInt64(0));for(auto &bb:f)for(auto &i:bb)if(!i.getDebugLoc())i.setDebugLoc(DILocation::get(m.getContext(),1,1,f.getSubprogram()));DominatorTree dom(f);LoopInfo loops(dom);if(loops.getLoopsInPreorder().size()!=1)report_fatal_error("Expected one generated bounded loop");outs()<<"local_step_budget,"<<budget<<",counter,i32_SSA_not_saved,generated_loops,1\n";}
int main(int argc,char **argv){if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;auto *source=m->getFunction("acpi_ps_get_arg");if(!source || source->arg_size()!=2)return 4;StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;clearDebug(*source);source->setAttributes(AttributeList());source->setMetadata("ebpfos.source.value-abi",nullptr);source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);m->setModuleInlineAsm("");unsigned n=0;for(auto &bb:*source)bb.setName("argument.bb."+Twine(n++));
 if(mode=="scope"){StripDebugInfo(*m);close(*m,*source);}
 else if(mode=="native"){globals(*m,true);ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("argument_traced");observe(*m,*clone,true);edges(*m,*clone,true);source->setName("argument_native");}
 else if(mode=="bpf"){globals(*m,false);observe(*m,*source,false);edges(*m,*source,false);auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"argument_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);for(auto *&r:returns){IRBuilder<> at(r);auto *replacement=at.CreateRet(at.CreatePtrToInt(r->getReturnValue(),at.getInt64Ty()));r->eraseFromParent();r=replacement;}SmallVector<AllocaInst*,2> locals;for(auto &bb:*f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))locals.push_back(a);for(auto *a:locals)a->moveBefore(f->getEntryBlock().getTerminator());for(auto &bb:*f){unsigned j=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(j));j++;}}outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
 if(q){slots=cut(*m,*f);if(q==17 || q==65)boundedEntries(*m,*f,q-1);}else{for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);for(auto *a:locals)a->moveBefore(guard->getTerminator());at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));describe(*m,*f,slots);}
 if(slots>128)report_fatal_error("Frame too small");source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"argument_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{m->getGlobalVariable("storage")}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");}else return 6;
 for(auto &g:m->globals())if(g.use_empty() && g.hasInitializer())g.setLinkage(GlobalValue::InternalLinkage);if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;}
