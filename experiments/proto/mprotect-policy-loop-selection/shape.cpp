// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SCCP.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "fixture.h"

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,16> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i)) {
  // The adapter's typed record accesses are not source tree/comparator reads.
  if((!native && load->getParent()->getName()=="capture") || (!native && getUnderlyingObject(load->getPointerOperand())==f.getArg(0)) || isa<AllocaInst>(getUnderlyingObject(load->getPointerOperand())))continue;
  loads.push_back(load);
 }
 for(auto *load:loads) {
  auto *type=load->getType();bool pointer=type->isPointerTy();unsigned kind=load->getMetadata("proto.vmemmap")?3:unsigned(pointer);unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=8 && !(width==4 && type->isIntegerTy(32)))report_fatal_error("Unexpected source read width");
  IRBuilder<> b(load);Value *value;
  if(!native && kind==3) {
   // The global's map address is a verifier pointer, not a scalar read
   // argument. Load its scalar value normally, then log that value.
   auto *direct=b.CreateLoad(type,load->getPointerOperand());direct->setAlignment(load->getAlign());direct->setVolatile(load->isVolatile());
   auto logger=m.getOrInsertFunction("probe_vmemmap",FunctionType::get(u64,{u64},false));value=b.CreateCall(logger,{direct});
  } else value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(kind)});
  if(pointer)value=b.CreateIntToPtr(value,type);else if(type!=u64)value=b.CreateTrunc(value,type);load->replaceAllUsesWith(value);load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("mprotect_folio_pte_batch");if(!source || source->arg_size()!=5 || !source->getReturnType()->isIntegerTy(32))return 4;
 auto *vmemmap=m->getGlobalVariable("vmemmap_base");if(!vmemmap)return 4;
 for(auto &bb:*source)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getPointerOperand()==vmemmap)
  load->setMetadata("proto.vmemmap",MDNode::get(c,{}));
 source->removeFnAttr("fentry-call");
 unsigned block=0;for(auto &bb:*source)bb.setName((source->getName()+".bb."+Twine(block++)).str());
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("lookup_traced");
  traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);clearDebug(*traced);observe(*m,*traced,true);
  source->setName("lookup_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);
  source->setCallingConv(CallingConv::C);clearDebug(*source);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"lookup_step":"lookup_original",*m);
  if(q>2)return 5;
  bool split=q>0;
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 4;
  auto *capture=BasicBlock::Create(c,"capture",f);IRBuilder<> b(capture);ValueToValueMapTy map;
  auto control=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,512+1024+n);};
  map[vmemmap]=control(5);
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getPtrTy());
  map[source->getArg(1)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2)),b.getPtrTy());
  map[source->getArg(2)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),3));
  Value *maximum=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),control(4)),b.getInt32Ty());
  map[source->getArg(3)]=maximum;
  map[source->getArg(4)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),control(7)),b.getInt32Ty());
  SmallVector<ReturnInst*,16> returns;
  if(q==2){
   unsigned used=0;
   for(auto *user:source->getArg(4)->users()){
    auto *mask=dyn_cast<BinaryOperator>(user);if(!mask || mask->getOpcode()!=Instruction::And)report_fatal_error("Policy has non-mask use");
    auto *literal=dyn_cast<ConstantInt>(mask->getOperand(0)==source->getArg(4)?mask->getOperand(1):mask->getOperand(0));if(!literal || literal->getZExtValue()>255)report_fatal_error("Policy mask is not small");used|=literal->getZExtValue();
   }
   if(used!=5)report_fatal_error("Selected source policy bits changed");outs()<<"used_policy_mask,"<<used<<"\n";
   auto *selector=b.CreateAnd(map[source->getArg(4)],b.getInt32(used));SmallVector<std::pair<unsigned,BasicBlock*>,4> choices;
   for(unsigned value=0;value<=used;value++)if((value&used)==value){
    ValueToValueMapTy version;version[vmemmap]=map[vmemmap];for(auto &arg:source->args())version[&arg]=&arg==source->getArg(4)?b.getInt32(value):map[&arg];
    SmallVector<ReturnInst*,4> exits;CloneFunctionInto(f,source,version,CloneFunctionChangeType::LocalChangesOnly,exits);returns.append(exits.begin(),exits.end());
    for(auto &bb:*source)cast<BasicBlock>(version[&bb])->setName(bb.getName()+".policy."+Twine(value));choices.push_back({value,cast<BasicBlock>(version[&source->getEntryBlock()])});outs()<<"policy_version,"<<value<<"\n";
   }
   auto *dispatch=b.CreateSwitch(selector,choices[0].second,choices.size()-1);for(unsigned i=1;i<choices.size();i++)dispatch->addCase(b.getInt32(choices[i].first),choices[i].second);
  }else{CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));}
  clearDebug(*f);
  // The diagnostic record carries the complete returned address as bits.
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  // Preserve READ_ONCE's volatile scratch store in private diagnostic storage.
  // Lifetime intrinsics are allocation hints, not source memory operations.
  SmallVector<Instruction*,4> lifetime;SmallVector<AllocaInst*,2> scratch;
  for(auto &bb:*f)for(auto &i:bb){if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))lifetime.push_back(call);if(auto *a=dyn_cast<AllocaInst>(&i))scratch.push_back(a);}
  for(auto *i:lifetime)i->eraseFromParent();
  IRBuilder<> scratchAddress(&*f->getEntryBlock().getFirstInsertionPt());
  for(auto *a:scratch){if(!a->getAllocatedType()->isIntegerTy(64))return 4;a->replaceAllUsesWith(scratchAddress.CreateConstGEP1_64(scratchAddress.getInt64Ty(),storage,512+1024+6));a->eraseFromParent();}
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());
  if(q==2){LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);FunctionPassManager clean;clean.addPass(InstCombinePass());clean.addPass(SCCPPass());clean.addPass(SimplifyCFGPass());clean.run(*f,fam);}
  observe(*m,*f,false);for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(ordinal));ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
  if(split)slots=cut(*m,*f);
  else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first);IRBuilder<> at(guard);
   auto *bad=BasicBlock::Create(c,"invalid.record",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"already.complete",f);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,dispatch);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));at.SetInsertPoint(done);at.CreateRet(at.getInt64(1));at.SetInsertPoint(dispatch);auto *phase=at.CreateLoad(at.getInt64Ty(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));auto *sw=at.CreateSwitch(phase,bad,2);sw->addCase(at.getInt64(0),first);sw->addCase(at.getInt64(2),done);
   for(auto *ret:returns){IRBuilder<> out(ret);out.CreateStore(ret->getReturnValue(),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),5));out.CreateStore(out.getInt64(2),out.CreateConstGEP1_64(out.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,out.getInt64(1));}
   describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  // Kernel source cloning also copies hidden visibility; keep an actual
  // independently verified record interface for the primitive.
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);
  if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");auto *selected=f;source->eraseFromParent();if(!vmemmap->use_empty())report_fatal_error("Source global binding remains after cloning");vmemmap->eraseFromParent();
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"lookup_entry",*m);entry->setSection("syscall");
  auto *start=BasicBlock::Create(c,"entry",entry),*setup=BasicBlock::Create(c,"setup",entry),*execute=BasicBlock::Create(c,"execute",entry);b.SetInsertPoint(start);
  auto field=[&](unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),storage,n);};
  b.CreateStore(b.CreatePtrToInt(field(512),b.getInt64Ty()),field(0));
  // One setup entry exposes this private map allocation to its controller,
  // which constructs real pointer fields before any source execution.
  b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),field(4)),b.getInt64(88)),setup,execute);
  b.SetInsertPoint(setup);b.CreateRet(b.getInt32(3));b.SetInsertPoint(execute);b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{field(0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 } else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
