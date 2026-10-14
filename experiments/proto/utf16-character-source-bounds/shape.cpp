// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/DebugInfo.h"
#include "fixture.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Analysis/OptimizationRemarkEmitter.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LCSSA.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Transforms/Scalar/SCCP.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Scalar/CorrelatedValuePropagation.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"

static void inlineClosure(Function &root) {
 unsigned calls=0;
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration() && (callee->getName()=="utf32_to_utf8" || callee->getName()=="character_complete"))selected=call;
  if(!selected)break;
  InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real helper cannot inline");calls++;
 }
 clearDebug(root);SmallVector<AllocaInst*,8> allocas;
 for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))allocas.push_back(a);
 DominatorTree dom(root);PromoteMemToReg(allocas,dom);
 for(auto &bb:root)for(auto &i:bb)if(isa<AllocaInst>(i))report_fatal_error("Source external store or unpromoted local remains");
 outs()<<"inlined_calls,"<<calls<<"\npromoted_locals,"<<allocas.size()<<"\n";
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses){
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();
  unsigned width=m.getDataLayout().getTypeStoreSize(type),kind=type->isPointerTy();
  if((width!=1 && width!=2 && width!=4 && width!=8) || (store && !type->isIntegerTy(8)))report_fatal_error("Unexpected UTF conversion access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(kind)});load->replaceAllUsesWith(kind?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else b.CreateCall(writer,{address,b.getInt64(width),b.CreateZExtOrTrunc(store->getValueOperand(),u64),b.getInt64(kind)});
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}

static Value *constantJoinedLoad(Value *pointer,Type *type,int64_t extra,const DataLayout &dl,SmallPtrSetImpl<Value*> &active){
 if(!active.insert(pointer).second)return nullptr;
 auto finish=[&](Value *value){active.erase(pointer);return value;};
 if(auto *g=dyn_cast<GEPOperator>(pointer)){APInt off(64,0);if(!g->accumulateConstantOffset(dl,off))return finish(nullptr);return finish(constantJoinedLoad(g->getPointerOperand(),type,extra+off.getSExtValue(),dl,active));}
 if(auto *constant=dyn_cast<Constant>(pointer)){
  int64_t offset=0;auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(constant,offset,dl));
  if(!global || !global->isConstant() || !global->hasInitializer() || offset+extra<0 || uint64_t(offset+extra)+dl.getTypeStoreSize(type)>dl.getTypeAllocSize(global->getValueType()))return finish(nullptr);
  auto *at=extra?ConstantExpr::getGetElementPtr(Type::getInt8Ty(type->getContext()),constant,ConstantInt::get(Type::getInt64Ty(type->getContext()),extra)):constant;
  auto *value=ConstantFoldLoadFromConstPtr(at,type,dl);return finish(value && !isa<UndefValue>(value) && !isa<PoisonValue>(value)?value:nullptr);
 }
 if(auto *phi=dyn_cast<PHINode>(pointer)){
  SmallVector<Value*,16> values;for(auto &incoming:phi->incoming_values()){auto *v=constantJoinedLoad(incoming,type,extra,dl,active);if(!v)return finish(nullptr);values.push_back(v);}
  auto *out=PHINode::Create(type,values.size(),"literal.value",phi->getParent()->getFirstNonPHI());for(unsigned i=0;i<values.size();i++)out->addIncoming(values[i],phi->getIncomingBlock(i));return finish(out);
 }
 return finish(nullptr);
}
static void foldJoinedLoads(Module &m,Function &f){SmallVector<LoadInst*,8> loads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i))loads.push_back(l);unsigned folded=0;for(auto *l:loads){if(l->isVolatile() || l->isAtomic() || !l->getType()->isIntegerTy())continue;SmallPtrSet<Value*,16> active;if(auto *v=constantJoinedLoad(l->getPointerOperand(),l->getType(),0,m.getDataLayout(),active)){l->replaceAllUsesWith(v);l->eraseFromParent();folded++;}}outs()<<"joined_literal_loads_folded,"<<folded<<"\n";}

static void clean(Function &f,FunctionAnalysisManager &fam){FunctionPassManager p;p.addPass(InstCombinePass());p.addPass(SCCPPass());p.addPass(CorrelatedValuePropagationPass());p.addPass(SimplifyCFGPass());p.addPass(InstCombinePass());p.run(f,fam);}
static void completeCharacter(Module &m,Function &source){
 auto *original=m.getFunction("utf32_to_utf8");if(!original)report_fatal_error("Missing original character helper");
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 for(unsigned stage=0;stage<2;stage++){
  FunctionPassManager canon;canon.addPass(LoopSimplifyPass());canon.addPass(LCSSAPass());canon.run(*original,fam);
  auto &li=fam.getResult<LoopAnalysis>(*original);auto &se=fam.getResult<ScalarEvolutionAnalysis>(*original);auto &dom=fam.getResult<DominatorTreeAnalysis>(*original);auto &ac=fam.getResult<AssumptionAnalysis>(*original);auto &tti=fam.getResult<TargetIRAnalysis>(*original);auto &ore=fam.getResult<OptimizationRemarkEmitterAnalysis>(*original);
  Loop *selected=nullptr;unsigned maximum=0;for(auto *loop:li.getLoopsInPreorder()){unsigned n=se.getSmallConstantMaxTripCount(loop);outs()<<"candidate_bound,"<<loop->getHeader()->getName()<<","<<n<<"\n";if(n && n<=8){selected=loop;maximum=n;break;}}
  if(!selected){original->print(errs());report_fatal_error("Source does not establish a small maximum trip count");}
  outs()<<"source_maximum,"<<selected->getHeader()->getName()<<","<<maximum<<"\n";formLCSSARecursively(*selected,dom,&li,&se);
  UnrollLoopOptions options{maximum,true,false,false,false,true};auto result=UnrollLoop(selected,options,&li,&se,&dom,&ac,&tti,&ore,true);outs()<<"unroll_result,"<<unsigned(result)<<"\n";
  if(result!=LoopUnrollResult::FullyUnrolled)report_fatal_error("Maximum source bound did not remove loop");fam.invalidate(*original,PreservedAnalyses::none());foldJoinedLoads(m,*original);clean(*original,fam);foldJoinedLoads(m,*original);clean(*original,fam);
 }
 if(!fam.getResult<LoopAnalysis>(*original).empty())report_fatal_error("Character helper still loops");
 observe(m,*original,false);
 auto &c=m.getContext();auto *helper=Function::Create(FunctionType::get(Type::getInt32Ty(c),{Type::getInt32Ty(c),Type::getInt64Ty(c),Type::getInt32Ty(c)},false),GlobalValue::ExternalLinkage,"character_complete",m);IRBuilder<> b(BasicBlock::Create(c,"arguments",helper));ValueToValueMapTy map;map[original->getArg(0)]=helper->getArg(0);map[original->getArg(1)]=b.CreateIntToPtr(helper->getArg(1),b.getPtrTy());map[original->getArg(2)]=helper->getArg(2);SmallVector<ReturnInst*,8> returns;CloneFunctionInto(helper,original,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&original->getEntryBlock()]));clearDebug(*helper);helper->setAttributes(AttributeList());helper->setMetadata("ebpfos.source.value-abi",nullptr);helper->setLinkage(GlobalValue::ExternalLinkage);helper->setVisibility(GlobalValue::DefaultVisibility);helper->setCallingConv(CallingConv::C);helper->addFnAttr(Attribute::NoInline);
 DIBuilder debug(m);auto *file=debug.createFile("utf16-character-source-bounds", ".");debug.createCompileUnit(dwarf::DW_LANG_C,file,"complete source character helper",false,"",0);auto *u64=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *i32=debug.createBasicType("int",32,dwarf::DW_ATE_signed);auto *sp=debug.createFunction(file,helper->getName(),helper->getName(),file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({i32,i32,u64,i32})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);helper->setSubprogram(sp);for(unsigned i=0;i<3;i++)debug.createParameterVariable(sp,("arg"+Twine(i)).str(),i+1,file,1,i==1?u64:i32,true);debug.finalize();for(auto &bb:*helper)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 SmallVector<CallInst*,4> calls;for(auto &bb:source)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==original)calls.push_back(call);if(calls.size()!=1)report_fatal_error("Expected one source character call");for(auto *call:calls){IRBuilder<> at(call);auto *r=at.CreateCall(helper,{call->getArgOperand(0),at.CreatePtrToInt(call->getArgOperand(1),at.getInt64Ty()),call->getArgOperand(2)});call->replaceAllUsesWith(r);call->eraseFromParent();}
 original->dropAllReferences();original->eraseFromParent();outs()<<"complete_character_loops,0\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 // Assembly emitted for other translation units is outside this selected leaf.
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("utf16s_to_utf8s");if(!source || source->arg_size()!=5 || !source->getReturnType()->isIntegerTy(32))return 4;
 StringRef mode(argv[2]);
 if(mode=="source") {
 DebugInfoFinder debug;debug.processModule(*m);
 auto layout=[&](StringRef name,unsigned bytes,std::initializer_list<std::pair<StringRef,unsigned>> fields) {
  DICompositeType *found=nullptr;
  for(auto *type:debug.types())if(auto *record=dyn_cast<DICompositeType>(type);record && record->getName()==name && record->getSizeInBits()==bytes*8 && !record->getElements().empty())found=record;
  if(!found)report_fatal_error("Missing complete fixture layout");
  for(auto [field,offset]:fields) {
   bool seen=false;for(auto *entry:found->getElements())if(auto *member=dyn_cast<DIDerivedType>(entry);member && member->getName()==field && member->getOffsetInBits()==offset*8)seen=true;
   if(!seen)report_fatal_error("Unexpected fixture field offset");
  }
  outs()<<"layout,"<<name<<","<<bytes<<"\n";
 };
 layout("utf8_table",32,{{"cmask",0},{"cval",4},{"shift",8},{"lmask",16},{"lval",24}});
 auto *table=m->getGlobalVariable("utf8_table",true);if(!table || m->getDataLayout().getTypeAllocSize(table->getValueType())!=224)report_fatal_error("Unexpected UTF8 table size");


 }
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="write_byte" && f.getName()!="event"){
  clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  StripDebugInfo(*m);
  SmallVector<Function*,64> unused;
  for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
  source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="native" || mode=="traced") {
  auto *table=m->getGlobalVariable("utf8_table",true);if(!table)report_fatal_error("Missing source table");
  table->setName("probe_utf8_table_native");table->setLinkage(GlobalValue::ExternalLinkage);table->setVisibility(GlobalValue::DefaultVisibility);
  if(mode=="traced")table->setInitializer(nullptr);

  source->setName(mode=="native"?"reference_native":"reference_traced");
  for(auto &body:*m)if(&body!=source && !body.isDeclaration())body.setLinkage(GlobalValue::InternalLinkage);
  if(mode=="traced"){inlineClosure(*source);observe(*m,*source,true);}
  source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q>3)return 5;
  auto *table=m->getGlobalVariable("utf8_table",true);if(!table)report_fatal_error("Missing source table");
  if(q>=2){completeCharacter(*m,*source);if(q==2){inlineClosure(*source);auto *h=m->getFunction("character_complete");if(h && h->use_empty())h->eraseFromParent();}observe(*m,*source,false);}
  else {table->replaceAllUsesWith(ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),0x100000040ULL),PointerType::getUnqual(c)));table->eraseFromParent();inlineClosure(*source);observe(*m,*source,false);}
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"reference_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<4;i++) {
   auto *word=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));
   map[source->getArg(i)]=(i==0 || i==3)?b.CreateIntToPtr(word,b.getPtrTy()):b.CreateTrunc(word,b.getInt32Ty());
  }
  // The fifth initial argument is staged in the private map's control[2].
  // It is captured once before the source body, then spilled by the shared cut.
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *control=b.CreateConstGEP2_32(storage->getValueType(),storage,0,2);
  auto *last=b.CreateConstGEP1_64(b.getInt64Ty(),control,2);
  map[source->getArg(4)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),last),b.getInt32Ty());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  for(auto &bb:*f){unsigned ordinal=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(ordinal));ordinal++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(5),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(5),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");
  source->dropAllReferences();
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source || (body.use_empty() && (body.getName()=="utf32_to_utf8"))))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=f;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"reference_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
