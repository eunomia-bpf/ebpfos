// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include <map>
#include <functional>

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
// Rebuild pure outer-loop setup expressions in their consumer blocks before
// generic SSA demotion. This stores the captured inputs across returns instead
// of separate copies of every derived address/index. No source read repeats.
static void rematerializeSetup(Function &f) {
 DominatorTree dom(f);LoopInfo loops(dom);BasicBlock *setup=nullptr;
 for(auto *loop:loops.getLoopsInPreorder())if(!loop->getParentLoop()){
  auto *pre=loop->getLoopPreheader();if(!pre || setup)report_fatal_error("Need one outer preheader");setup=pre;
 }
 if(!setup || !isa<BranchInst>(setup->getTerminator()) || !cast<BranchInst>(setup->getTerminator())->isUnconditional())report_fatal_error("Missing pure setup block");
 SmallVector<Instruction*,16> originals;for(auto &i:*setup)if(!i.isTerminator()){
  bool integerOp=isa<BinaryOperator>(i) && i.getType()->isIntegerTy();
  bool integerCast=isa<CastInst>(i) && i.getType()->isIntegerTy() && i.getOperand(0)->getType()->isIntegerTy();
  // In particular, do not duplicate freeze: its one chosen value must remain
  // shared. This rule handles deterministic integer expressions and GEP only.
  if(!(integerOp || integerCast || isa<GetElementPtrInst>(i)) || i.mayReadOrWriteMemory() || i.mayHaveSideEffects() || !isSafeToSpeculativelyExecute(&i))report_fatal_error("Setup is not a deterministic pure expression region");originals.push_back(&i);
 }
 if(originals.empty())report_fatal_error("No setup expressions");
 struct UseSite {Use *use;BasicBlock *block;};SmallVector<UseSite,16> uses;
 for(auto *i:originals)for(auto &use:i->uses()){
  auto *user=dyn_cast<Instruction>(use.getUser());if(!user)report_fatal_error("Setup value escapes");if(user->getParent()==setup)continue;
  BasicBlock *where=user->getParent();if(auto *phi=dyn_cast<PHINode>(user))where=phi->getIncomingBlock(use.getOperandNo());
  if(where==setup)continue;
  if(!dom.dominates(setup,where))report_fatal_error("Setup does not dominate consumer");uses.push_back({&use,where});
 }
 std::map<BasicBlock*,ValueToValueMapTy> copies;std::map<BasicBlock*,Instruction*> anchors;
 for(auto use:uses)anchors[use.block]=use.block->getFirstNonPHI();unsigned cloned=0;
 std::function<Value*(Value*,BasicBlock*)> rebuild=[&](Value *v,BasicBlock *where)->Value*{
  auto *i=dyn_cast<Instruction>(v);if(!i || i->getParent()!=setup)return v;
  auto &map=copies[where];if(auto found=map.find(v);found!=map.end())return found->second;
  auto *copy=i->clone();for(unsigned n=0;n<copy->getNumOperands();n++)copy->setOperand(n,rebuild(i->getOperand(n),where));
  copy->setName(i->getName()+".remat");copy->insertBefore(anchors.at(where));map[v]=copy;cloned++;
  outs()<<"rematerialized,"<<i->getName()<<","<<setup->getName()<<","<<where->getName()<<","<<copy->getName()<<"\n";return copy;
 };
 // Rebuild children first, then insert the parent before the fixed original
 // consumer instruction. The fixed anchor keeps every dependency earlier
 // than its use without depending on printed SSA names.
 for(auto use:uses)use.use->set(rebuild(use.use->get(),use.block));
 for(auto *i:llvm::reverse(originals)){if(!i->use_empty())report_fatal_error("A setup value remains used");outs()<<"removed_setup,"<<i->getName()<<"\n";i->eraseFromParent();}
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid rematerialized setup");
 outs()<<"rematerialization,setup,"<<setup->getName()<<",original_instructions,"<<originals.size()<<",cloned_instructions,"<<cloned<<",consumer_blocks,"<<copies.size()<<",source_reads_added,0\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("trace_pid_list_is_set");
 if(!source || source->arg_size()!=2 || !source->getReturnType()->isIntegerTy(1))return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event"){
  clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  auto *record=StructType::getTypeByName(c,"struct.trace_pid_list");
  if(!record)report_fatal_error("Missing PID list layout");
  auto *layout=m->getDataLayout().getStructLayout(record);
  outs()<<"list_bytes,"<<layout->getSizeInBytes()<<"\n";
  for(unsigned i=0;i<record->getNumElements();i++)outs()<<"list_field,"<<i<<","<<layout->getElementOffset(i)<<"\n";

  StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);
  SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native" || mode=="traced") {
  if(mode=="traced")observe(*m,*source,true);
  source->setName(mode=="native"?"pid_lookup_native":"pid_lookup_traced");
  source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=2)return 5;
  observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"pid_lookup_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  DominatorTree sourceDom(*f);LoopInfo sourceLoops(sourceDom);
  for(auto *loop:sourceLoops.getLoopsInPreorder()) {
   SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
   for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";
  }
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(ordinal)).str());ordinal++;}}
  if(q==2)rematerializeSetup(*f);
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(3),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(3),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>128)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"pid_lookup_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
