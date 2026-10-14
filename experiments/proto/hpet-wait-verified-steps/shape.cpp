// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "fixture.h"

static Function *outline(Module &m,Function &source) {
 clearDebug(source);source.setAttributes(AttributeList());unsigned number=0;for(auto &bb:source)bb.setName("read_hpet.bb."+Twine(number++));
 DominatorTree dom(source);LoopInfo loops(dom);if(loops.getLoopsInPreorder().size()!=1)report_fatal_error("Expected the one actual HPET wait loop");auto *loop=loops.getLoopsInPreorder()[0];auto *exit=loop->getUniqueExitBlock();if(!exit || exit->getTerminator()->getNumSuccessors()!=1)report_fatal_error("Wait loop must have one result exit");auto *final=exit->getSingleSuccessor();if(!isa<ReturnInst>(final->getTerminator()))report_fatal_error("Wait exit must join original return");
 SmallVector<BasicBlock*,8> blocks;for(auto &bb:source)if(loop->contains(&bb) || &bb==exit || &bb==final)blocks.push_back(&bb);
 SmallVector<Value*,8> live;SmallVector<AllocaInst*,4> locals;
 auto selected=[&](Instruction *i){return llvm::is_contained(blocks,i->getParent());};
 for(auto *bb:blocks)for(auto &i:*bb){if(isa<PHINode>(i) && bb==final)continue;if(auto *intr=dyn_cast<IntrinsicInst>(&i);intr && (intr->getIntrinsicID()==Intrinsic::lifetime_start || intr->getIntrinsicID()==Intrinsic::lifetime_end))continue;for(auto &operand:i.operands())if(auto *definition=dyn_cast<Instruction>(operand.get());definition && !selected(definition)){if(auto *a=dyn_cast<AllocaInst>(definition)){if(!llvm::is_contained(locals,a))locals.push_back(a);}else if(!llvm::is_contained(live,definition))live.push_back(definition);}}
 if(live.size()!=1 || !live[0]->getType()->isIntegerTy(64) || locals.size()!=1 || !locals[0]->getAllocatedType()->isIntegerTy(32))report_fatal_error("Actual region must carry old high value and one local i32 temporary");
 auto &c=m.getContext();auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{Type::getInt64Ty(c)},false),GlobalValue::ExternalLinkage,"hpet_wait_region",m);auto *entry=BasicBlock::Create(c,"outline.entry",f);IRBuilder<> b(entry);ValueToValueMapTy map;map[live[0]]=f->getArg(0);auto *local=b.CreateAlloca(b.getInt32Ty(),nullptr,"source.lock.local");local->setAlignment(locals[0]->getAlign());map[locals[0]]=local;
 for(auto *bb:blocks)map[bb]=CloneBasicBlock(bb,map,"",f);
 for(auto *bb:blocks)for(auto &i:*cast<BasicBlock>(map[bb])){
  if(auto *phi=dyn_cast<PHINode>(&i);phi && bb==final){auto *original=cast<PHINode>(&*std::next(bb->begin(),std::distance(cast<BasicBlock>(map[bb])->begin(),i.getIterator())));Value *incoming=original->getIncomingValueForBlock(exit);map[original]=map.lookup(incoming);}
 }
 // Final source PHIs are selected on the extracted exit; other parent arms
 // remain outside this region. Preserve the original zext/return instructions.
 SmallVector<Instruction*,8> erase;
 for(auto *bb:blocks)for(auto &i:*cast<BasicBlock>(map[bb])){if(isa<PHINode>(i) && bb==final){erase.push_back(&i);continue;}if(auto *intr=dyn_cast<IntrinsicInst>(&i);intr && (intr->getIntrinsicID()==Intrinsic::lifetime_start || intr->getIntrinsicID()==Intrinsic::lifetime_end)){erase.push_back(&i);continue;}RemapInstruction(&i,map,RF_IgnoreMissingLocals);}
 for(auto *i:erase)i->eraseFromParent();b.CreateBr(cast<BasicBlock>(map[loop->getHeader()]));clearDebug(*f);f->setCallingConv(CallingConv::C);
 outs()<<"outlined_live_in,";live[0]->print(outs());outs()<<"\n";for(auto *bb:blocks)outs()<<"outlined_block,"<<bb->getName()<<"\n";for(auto *latch:loop->getBlocks())if(loop->isLoopLatch(latch))outs()<<"original_cut,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
 return f;
}
static void edges(Module &m,Function &f,bool native) {
 DominatorTree dom(f);LoopInfo loops(dom);auto marker=m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(Type::getVoidTy(m.getContext()),{Type::getInt64Ty(m.getContext())},false));
 unsigned phase=0;for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,2> latches;loop->getLoopLatches(latches);for(auto *latch:latches){outs()<<"original_edge,"<<phase<<","<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";auto *split=SplitEdge(latch,loop->getHeader());split->setName("source.edge."+Twine(phase));IRBuilder<> b(split->getTerminator());b.CreateCall(marker,{b.getInt64(phase)});}}
}
static void pollPoint(Module &m,Function &f,bool original,bool native) {
 auto *hpet=m.getGlobalVariable("hpet",true);unsigned sites=0;SmallVector<LoadInst*,2> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getPointerOperand()==hpet && load->isVolatile() && load->getType()->isIntegerTy(64))loads.push_back(load);
 for(auto *load:loads){IRBuilder<> b(load);if(original){b.CreateCall(InlineAsm::get(FunctionType::get(b.getVoidTy(),false),".globl hpet_poll_site\nhpet_poll_site:\n","~{memory}",true));IRBuilder<> after(load->getNextNode());after.CreateCall(InlineAsm::get(FunctionType::get(after.getVoidTy(),false),".globl hpet_after_poll_site\nhpet_after_poll_site:\n","~{memory}",true));}else b.CreateCall(m.getOrInsertFunction(native?"native_before_poll":"probe_before_poll",FunctionType::get(b.getVoidTy(),false)),{});sites++;}if(sites!=1)report_fatal_error("Expected one source volatile 64-bit poll");
}
static void bindGlobal(Module &m,Function &f,bool native) {
 auto *hpet=m.getGlobalVariable("hpet",true);Value *address;
 if(native){auto *store=m.getGlobalVariable("native_store");if(!store){store=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(m.getContext()),sizeof(Store)),false,GlobalValue::ExternalLinkage,nullptr,"native_store");store->setAlignment(Align(64));}address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(m.getContext()),store,ConstantInt::get(Type::getInt64Ty(m.getContext()),__builtin_offsetof(Store,input)+HPET_OFFSET));}
 else address=ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(m.getContext()),ADDRESS_BASE+HPET_OFFSET),PointerType::getUnqual(m.getContext()));
 for(auto &bb:f)for(auto &i:bb)for(auto &op:i.operands())if(op.get()==hpet)op.set(address);
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto read=m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64},false));auto event=m.getOrInsertFunction(native?"native_event":"probe_event",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));SmallVector<Instruction*,8> memory;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i) || isa<StoreInst>(i))memory.push_back(&i);
 for(auto *i:memory){auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);bool global=load && load->getType()->isIntegerTy(64);IRBuilder<> b(i->getNextNode());if(global){if(!load->isVolatile())report_fatal_error("Poll must retain volatile width");if(native){b.CreateCall(event,{b.getInt64(HPET_OFFSET),b.getInt64(17),load});b.CreateCall(m.getOrInsertFunction("native_after_poll",FunctionType::get(b.getVoidTy(),{u64},false)),{load});}else{IRBuilder<> before(load);auto *value=before.CreateCall(read,{before.CreatePtrToInt(load->getPointerOperand(),u64)});before.CreateCall(m.getOrInsertFunction("probe_after_poll",FunctionType::get(before.getVoidTy(),{u64},false)),{value});load->replaceAllUsesWith(value);load->eraseFromParent();}}
  else {Value *value=load?static_cast<Value*>(load):store->getValueOperand();if(!value->getType()->isIntegerTy(32))report_fatal_error("Local lock field must stay i32");b.CreateCall(event,{b.getInt64(LOCAL_TAG),b.getInt64(load?9:264),b.CreateZExt(value,u64)});}}
}
static void liftLocal(Function &f) {
 SmallVector<AllocaInst*,4> locals;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))locals.push_back(a);if(locals.size()!=1)report_fatal_error("One source i32 temporary expected");auto *a=locals[0];SmallVector<Instruction*,4> uses;for(auto *u:a->users())uses.push_back(cast<Instruction>(u));for(auto *i:uses){IRBuilder<> b(i);auto *address=b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),3);i->replaceUsesOfWith(a,address);}a->eraseFromParent();
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}m->setModuleInlineAsm("");StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 4;
 if(mode=="scope") {auto *source=m->getFunction("read_hpet");if(!source)return 5;outline(*m,*source);source->eraseFromParent();for(auto &g:m->globals())if(g.hasInitializer() && g.use_empty() && !g.getName().starts_with("llvm.")){g.setLinkage(GlobalValue::InternalLinkage);g.setVisibility(GlobalValue::DefaultVisibility);}StripDebugInfo(*m);}
 else {auto *source=m->getFunction("hpet_wait_region");if(!source)return 5;clearDebug(*source);source->setAttributes(AttributeList());auto helper=[](StringRef n){return n=="probe_read" || n=="load64" || n=="store64" || n=="probe_before_poll" || n=="probe_event" || n=="probe_edge";};
  if(mode=="native"){ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("hpet_wait_traced");pollPoint(*m,*traced,false,true);bindGlobal(*m,*traced,true);edges(*m,*traced,true);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);pollPoint(*m,*source,true,true);bindGlobal(*m,*source,true);source->setName("hpet_wait_native");source->setLinkage(GlobalValue::ExternalLinkage);}
  else if(mode=="bpf"){if(q!=0 && q!=1 && q!=16)return 6;pollPoint(*m,*source,false,false);bindGlobal(*m,*source,false);edges(*m,*source,false);observe(*m,*source,false);auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"hpet_wait_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateLoad(b.getInt64Ty(),f->getArg(0));SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));liftLocal(*f);clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(n));n++;}}outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
   if(q)slots=cut(*m,*f);else{for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";}
   if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 7;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"hpet_wait_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");}
  else return 8;
  // No source global is emitted after binding the outlined field.
  for(auto &g:m->globals())if(g.hasInitializer() && g.use_empty() && !g.getName().starts_with("llvm.")){g.setLinkage(GlobalValue::InternalLinkage);g.setVisibility(GlobalValue::DefaultVisibility);}
 }
 if(verifyModule(*m,&errs()))return 9;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 10;WriteBitcodeToFile(*m,out);return 0;
}
