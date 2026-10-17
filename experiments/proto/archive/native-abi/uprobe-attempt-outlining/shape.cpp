// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InlineAsm.h"
#include "fixture.h"
#include <functional>

#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/Analysis/ValueTracking.h"
static void nativeAtomics(Module &m,Function &f,bool traced) {
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);unsigned sites=0;
 auto before=m.getOrInsertFunction("native_before_cas",FunctionType::get(Type::getVoidTy(c),{u64,u64,u64},false));
 auto after=m.getOrInsertFunction("native_after_cas",FunctionType::get(Type::getVoidTy(c),{u64,u64,u64,u64,u64},false));
 SmallVector<CallInst*,4> calls;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && isa<InlineAsm>(call->getCalledOperand()) && call->getType()->isStructTy())calls.push_back(call);
 for(auto *call:calls){auto *assembly=cast<InlineAsm>(call->getCalledOperand());if(!call->getType()->isStructTy() || call->arg_size()!=4)report_fatal_error("Unexpected original reference exchange ABI");
  if(traced){IRBuilder<> at(call);at.CreateCall(before,{at.CreatePtrToInt(call->getArgOperand(0),u64),at.CreateZExt(call->getArgOperand(3),u64),at.CreateZExt(call->getArgOperand(1),u64)});IRBuilder<> end(call->getNextNode());end.CreateCall(after,{end.CreatePtrToInt(call->getArgOperand(0),u64),end.CreateZExt(call->getArgOperand(3),u64),end.CreateZExt(call->getArgOperand(1),u64),end.CreateZExt(end.CreateExtractValue(call,1),u64),end.CreateZExt(end.CreateExtractValue(call,0),u64)});}
  else {std::string label="refcount_cas_site_"+std::to_string(sites);std::string body=".globl "+label+"\n"+label+":\n"+assembly->getAsmString();call->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),body,assembly->getConstraintString(),assembly->hasSideEffects(),assembly->isAlignStack(),assembly->getDialect()));}
  sites++;
 }if(sites!=1)report_fatal_error("Expected the one source scalar compare exchange");outs()<<"native_cas_sites,"<<sites<<"\n";
}
static void bindAtomic(Module &m,Function &f) {
 auto *u64=Type::getInt64Ty(m.getContext());auto helper=m.getOrInsertFunction("probe_cas",FunctionType::get(u64,{u64,u64,u64},false));SmallVector<AtomicCmpXchgInst*,4> atomics;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AtomicCmpXchgInst>(&i))atomics.push_back(a);
 for(auto *a:atomics){if(a->getSuccessOrdering()!=AtomicOrdering::SequentiallyConsistent || a->getFailureOrdering()!=AtomicOrdering::SequentiallyConsistent || !a->getCompareOperand()->getType()->isIntegerTy(32))report_fatal_error("Unexpected lowered reference exchange");IRBuilder<> at(a);auto *old64=at.CreateCall(helper,{at.CreatePtrToInt(a->getPointerOperand(),u64),at.CreateZExt(a->getCompareOperand(),u64),at.CreateZExt(a->getNewValOperand(),u64)});auto *old=at.CreateTrunc(old64,a->getCompareOperand()->getType());Value *pair=at.CreateInsertValue(PoisonValue::get(a->getType()),old,0);pair=at.CreateInsertValue(pair,at.CreateICmpEQ(old,a->getCompareOperand()),1);a->replaceAllUsesWith(pair);a->eraseFromParent();}if(atomics.size()!=1)report_fatal_error("Existing MC lowering must supply one 32-bit cmpxchg site");outs()<<"checked_private_cas_sites,"<<atomics.size()<<"\n";
}
static void edges(Module &m,Function &f,bool native) {
 DominatorTree dom(f);LoopInfo loops(dom);auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);auto marker=m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(Type::getVoidTy(c),{u64},false));
 SmallVector<std::tuple<BasicBlock*,BasicBlock*,unsigned>,64> cuts;unsigned phase=0;
 for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)cuts.push_back({latch,loop->getHeader(),phase});}
 for(auto [latch,header,n]:cuts){outs()<<"original_edge,"<<n<<","<<latch->getName()<<","<<header->getName()<<"\n";auto *split=SplitEdge(latch,header);split->setName(("source.edge."+Twine(n)).str());IRBuilder<> b(split->getTerminator());b.CreateCall(marker,{b.getInt64(n)});}
 if(phase>64)report_fatal_error("Fixture phase counters too small");outs()<<"source_phases,"<<phase<<"\n";
}

static void accesses(Module &m,Function &f,bool native){auto *u64=Type::getInt64Ty(m.getContext());SmallVector<Instruction*,4> sites;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))sites.push_back(&i);unsigned reads=0,writes=0;for(auto *i:sites){auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();if(!type->isIntegerTy(32) || !(l?l->isVolatile():s->isVolatile()))report_fatal_error("Expected source volatile i32 access");IRBuilder<> b(i);auto *addr=b.CreatePtrToInt(l?l->getPointerOperand():s->getPointerOperand(),u64);if(native){b.SetInsertPoint(i->getNextNode());b.CreateCall(m.getOrInsertFunction("native_event",FunctionType::get(b.getVoidTy(),{u64,u64,u64},false)),{addr,b.getInt64(l?9:264),b.CreateZExt(l?static_cast<Value*>(l):s->getValueOperand(),u64)});}else if(l){auto *v=b.CreateCall(m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64,u64,u64,u64},false)),{addr,b.getInt64(4),b.getInt64(0),b.getInt64(1)});l->replaceAllUsesWith(b.CreateTrunc(v,type));l->eraseFromParent();}else{b.CreateCall(m.getOrInsertFunction("probe_write",FunctionType::get(b.getVoidTy(),{u64,u64,u64,u64},false)),{addr,b.getInt64(4),b.CreateZExt(s->getValueOperand(),u64),b.getInt64(0)});s->eraseFromParent();}if(l)reads++;else writes++;}if(reads!=1 || writes!=1)report_fatal_error("Unexpected refcount access count");}
static void simplifyTuples(Function &f){SmallVector<ExtractValueInst*,8> extracts;for(auto &bb:f)for(auto &i:bb)if(auto *e=dyn_cast<ExtractValueInst>(&i))extracts.push_back(e);for(auto *e:extracts)if(auto *v=FindInsertedValue(e->getAggregateOperand(),e->getIndices())){e->replaceAllUsesWith(v);e->eraseFromParent();}for(auto &bb:f)SimplifyInstructionsInBlock(&bb);}

// Extract only the pure desired-value DAG and the one observed-word call.
// The volatile initial read, failed-observation test and saturation stay put.
static Function *outlineAttempt(Module &m, Function &source) {
 CallInst *attempt=nullptr; PHINode *expected=nullptr;
 for(auto &bb:source)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction() && call->getCalledFunction()->getName()=="probe_cas"){
  if(attempt)report_fatal_error("Multiple attempts");attempt=call;
  expected=dyn_cast<PHINode>(&bb.front());
 }
 if(!attempt || !expected || !expected->getType()->isIntegerTy(32))report_fatal_error("Missing expected-word PHI");
 auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);
 auto *helper=Function::Create(FunctionType::get(u64,{u64,expected->getType()},false),GlobalValue::ExternalLinkage,"uprobe_attempt",m);
 IRBuilder<> b(BasicBlock::Create(c,"attempt",helper));ValueToValueMapTy map;
 map[attempt->getArgOperand(0)]=helper->getArg(0);map[expected]=helper->getArg(1);
 std::function<Value*(Value*)> clone=[&](Value *value)->Value*{
  if(auto it=map.find(value);it!=map.end())return it->second;
  if(isa<Constant>(value))return value;
  auto *i=dyn_cast<Instruction>(value);
  if(!i || !(isa<BinaryOperator>(i) || isa<CastInst>(i)) || i->getParent()!=attempt->getParent())report_fatal_error("Attempt has a non-scalar dependency");
  auto *copy=i->clone();for(unsigned n=0;n<i->getNumOperands();n++)copy->setOperand(n,clone(i->getOperand(n)));
  b.Insert(copy);map[i]=copy;return copy;
 };
 auto *copy=cast<CallInst>(attempt->clone());for(unsigned n=0;n<attempt->arg_size();n++)copy->setArgOperand(n,clone(attempt->getArgOperand(n)));b.Insert(copy);b.CreateRet(copy);
 IRBuilder<> at(attempt);auto *replacement=at.CreateCall(helper,{attempt->getArgOperand(0),expected});attempt->replaceAllUsesWith(replacement);attempt->eraseFromParent();
 for(auto &bb:source)SimplifyInstructionsInBlock(&bb);
 helper->addFnAttr(Attribute::NoInline);
 DIBuilder d(m);auto *file=d.createFile("uprobe-attempt-outlining", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"single source exchange attempt",false,"",0);
 auto *d64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *d32=d.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *sp=d.createFunction(file,helper->getName(),helper->getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({d64,d64,d32})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);helper->setSubprogram(sp);
 d.createParameterVariable(sp,"count_address",1,file,1,d64,true);d.createParameterVariable(sp,"expected",2,file,1,d32,true);d.finalize();for(auto &bb:*helper)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 outs()<<"outlined_attempt,parameters,i64_count_address;i32_expected,result,i64_observed_word\n";return helper;
}

int main(int argc,char **argv){if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}auto *source=m->getFunction("try_get_uprobe");if(!source || source->arg_size()!=1 || !source->getReturnType()->isPointerTy())return 4;auto *ut=StructType::getTypeByName(c,"struct.uprobe");if(!ut || m->getDataLayout().getStructLayout(ut)->getElementOffset(1)!=REFCOUNT_OFFSET)report_fatal_error("Uprobe ref offset changed");
 clearDebug(*source);source->setAttributes(AttributeList());source->setMetadata("ebpfos.source.value-abi",nullptr);source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);m->setModuleInlineAsm("");unsigned n=0;for(auto &bb:*source)bb.setName("uprobe.bb."+Twine(n++));StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="scope"){StripDebugInfo(*m);}
 else if(mode=="native"){ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("uprobe_traced");nativeAtomics(*m,*clone,true);accesses(*m,*clone,true);edges(*m,*clone,true);nativeAtomics(*m,*source,false);source->setName("uprobe_native");}
 else if(mode=="bpf"){if(q!=0 && q!=1 && q!=2 && q!=16)return 5;bindAtomic(*m,*source);simplifyTuples(*source);edges(*m,*source,false);accesses(*m,*source,false);if(q==2 || q==16)outlineAttempt(*m,*source);auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"refcount_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);for(auto *&r:returns){IRBuilder<> at(r);auto *replacement=at.CreateRet(at.CreatePtrToInt(r->getReturnValue(),at.getInt64Ty()));r->eraseFromParent();r=replacement;}for(auto &bb:*f){unsigned j=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(j));j++;}}outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
 if(q)slots=cut(*m,*f);else{for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));describe(*m,*f,slots);}
 if(slots>FRAME_WORDS)report_fatal_error("Frame too small");source->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"refcount_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{m->getGlobalVariable("storage")}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");}else return 6;
 for(auto &g:m->globals())if(g.use_empty() && g.hasInitializer())g.setLinkage(GlobalValue::InternalLinkage);if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;}
