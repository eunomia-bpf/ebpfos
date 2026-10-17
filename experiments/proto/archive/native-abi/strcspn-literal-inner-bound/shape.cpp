// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/Operator.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/LoopPassManager.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LCSSA.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SCCP.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "fixture.h"
#include <fstream>
#include <algorithm>

// Record the source argument behind each byte load, including cyclic cursors.
static void roots(Value *v,SmallPtrSetImpl<Value*> &seen,SmallPtrSetImpl<Argument*> &args) {
 if(!seen.insert(v).second)return;
 if(auto *a=dyn_cast<Argument>(v)){args.insert(a);return;}
 if(auto *g=dyn_cast<GEPOperator>(v)){roots(g->getPointerOperand(),seen,args);return;}
 if(auto *phi=dyn_cast<PHINode>(v)){for(auto &incoming:phi->incoming_values())roots(incoming,seen,args);return;}
 if(auto *cast=dyn_cast<CastInst>(v)){roots(cast->getOperand(0),seen,args);return;}
 report_fatal_error("Unknown byte-load origin");
}
static void tagLoads(Function &f) {
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)) {
  if(!l->getType()->isIntegerTy(8))report_fatal_error("Unexpected source load width");
  SmallPtrSet<Value*,16> seen;SmallPtrSet<Argument*,2> args;roots(l->getPointerOperand(),seen,args);
  if(args.size()!=1)report_fatal_error("Ambiguous byte-load origin");auto role=(*args.begin())->getArgNo();
  l->setMetadata("proto.strcspn.role",MDNode::get(f.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(f.getContext()),role))));
 }
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64},false));SmallVector<LoadInst*,8> loads;
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))loads.push_back(l);

 for(auto *l:loads){auto *tag=l->getMetadata("proto.strcspn.role");if(!tag)report_fatal_error("Lost byte-load origin");auto role=cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue();IRBuilder<> b(l);auto *value=b.CreateTrunc(b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),u64),b.getInt64(role)}),b.getInt8Ty());l->replaceAllUsesWith(value);l->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static std::vector<GlobalVariable*> literals(Module &m){
 std::vector<GlobalVariable*> out;
 for(auto &g:m.globals())if(g.isConstant() && g.hasInitializer())if(auto *data=dyn_cast<ConstantDataSequential>(g.getInitializer());data && data->isCString()){
  auto bytes=data->getAsString();if(bytes.size()<=REJECT_BYTES && bytes.size()>1)out.push_back(&g);
 }
 std::sort(out.begin(),out.end(),[](auto *a,auto *b){return cast<ConstantDataSequential>(a->getInitializer())->getAsString()<cast<ConstantDataSequential>(b->getInitializer())->getAsString();});
 if(out.size()!=2)report_fatal_error("Expected two actual direct-call literals");return out;
}
static void specialize(Module &m,Function &f,GlobalVariable &literal){
 auto bytes=cast<ConstantDataSequential>(literal.getInitializer())->getAsString();
 f.getArg(1)->replaceAllUsesWith(&literal);
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;
 pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager canon;canon.addPass(LoopSimplifyPass());canon.addPass(LCSSAPass());canon.run(f,fam);
 auto &li=fam.getResult<LoopAnalysis>(f);auto &dom=fam.getResult<DominatorTreeAnalysis>(f);auto &se=fam.getResult<ScalarEvolutionAnalysis>(f);auto &ac=fam.getResult<AssumptionAnalysis>(f);
 Loop *selected=nullptr;
 for(auto *loop:li.getLoopsInPreorder())if(loop->getSubLoops().empty()){
  bool rejectRead=false;for(auto *bb:loop->blocks())for(auto &i:*bb)if(auto *l=dyn_cast<LoadInst>(&i)){
   auto *tag=l->getMetadata("proto.strcspn.role");if(tag && cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue()==1)rejectRead=true;
  }
  if(rejectRead){if(selected)report_fatal_error("Ambiguous inner reject scan");selected=loop;}
 }
 if(!selected || !canPeel(selected))report_fatal_error("No peelable inner reject scan");
 outs()<<"literal_bound,"<<literal.getName()<<","<<bytes.size()<<","<<selected->getHeader()->getName()<<"\n";
 ValueToValueMapTy map;if(!peelLoop(selected,bytes.size(),&li,&se,dom,&ac,true,map))report_fatal_error("Literal peel failed");fam.invalidate(f,PreservedAnalyses::none());
 FunctionPassManager cleanup;cleanup.addPass(InstCombinePass());cleanup.addPass(SCCPPass());cleanup.addPass(SimplifyCFGPass());cleanup.run(f,fam);
 auto &after=fam.getResult<LoopAnalysis>(f);if(after.getLoopsInPreorder().size()!=1)report_fatal_error("Literal residual inner loop did not fold");
 for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)){
  auto *tag=l->getMetadata("proto.strcspn.role");if(!tag || cast<ConstantInt>(cast<ConstantAsMetadata>(tag->getOperand(0))->getValue())->getZExtValue()!=0)report_fatal_error("A reject load survived folding");
 }
 outs()<<"after_literal_peel,loops,1,reject_loads,0\n";
}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("strcspn");if(!source || source->arg_size()!=2 || !source->getReturnType()->isIntegerTy(64))return 4;
 clearDebug(*source);source->setAttributes(AttributeList());source->setMetadata("ebpfos.source.value-abi",nullptr);unsigned ordinal=0;for(auto &bb:*source)bb.setName("strcspn.bb."+Twine(ordinal++));tagLoads(*source);
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 auto constants=literals(*m);
 if(mode=="layout"){
  LiteralData data{};data.magic=LITERAL_MAGIC;data.count=constants.size();
  for(unsigned i=0;i<constants.size();i++){auto bytes=cast<ConstantDataSequential>(constants[i]->getInitializer())->getAsString();data.literals[i].size=bytes.size();memcpy(data.literals[i].bytes,bytes.data(),bytes.size());outs()<<"literal,"<<i<<","<<constants[i]->getName()<<","<<bytes.size()<<"\n";}
  std::ofstream out(argv[4],std::ios::binary);out.write((char *)&data,sizeof(data));return out?0:6;
 }else if(mode=="native"){
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("strcspn_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);clone->setCallingConv(CallingConv::C);observe(*m,*clone,true);
  source->setName("strcspn_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);
 }else if(mode=="bpf"){
  if(q>3)return 5;if(q>=2)specialize(*m,*source,*constants[q-2]);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"strcspn_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++)map[source->getArg(n)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),n+1)),b.getPtrTy());SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);f->setMetadata("ebpfos.source.value-abi",nullptr);clearDebug(*f);
  for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(n));n++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  DominatorTree dom(*f);LoopInfo loops(dom);unsigned terminal=loops.getLoopsInPreorder().size()+1;
  for(auto *loop:loops.getLoopsInPreorder()){SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";}
  unsigned slots=6;if(q)slots=cut(*m,*f);else{
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(terminal),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *sw=b.CreateSwitch(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4)),bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(terminal),done);describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,2,2,0,0\n";
  }
  if(slots>FRAME_WORDS)report_fatal_error("Fixture record exhausted");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);f->addFnAttr(Attribute::NoInline);source->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"strcspn_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 for(auto *g:constants)if(g->use_empty())g->eraseFromParent();
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
