// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/LoopPassManager.h"
#include "llvm/Transforms/Scalar/LoopSimplifyCFG.h"
#include "llvm/Transforms/Utils/LoopSimplify.h"
#include "llvm/Transforms/Utils/LCSSA.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SCCP.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include <fstream>
#include <map>
#include "fixture.h"

static void inlineClosure(Function &root) {
 unsigned calls=0;
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration() && callee->getName()=="linux_constant_strcmp")selected=call;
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
 SmallVector<LoadInst*,16> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
 for(auto *load:loads) {
  auto *type=load->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=4 && width!=8)report_fatal_error("Unexpected table access");
  IRBuilder<> b(load);auto *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(width),b.getInt64(type->isPointerTy())});
  load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));load->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}

struct LiteralLayout {
 LiteralData data{};std::vector<GlobalVariable*> tables,globals;
 std::map<GlobalVariable*,unsigned> offsets;
 std::vector<unsigned> sizes;
};
static LiteralLayout literals(Module &m) {
 LiteralLayout out;out.data.magic=LITERAL_MAGIC;out.data.count=3;unsigned tableOffset=64,stringOffset=1024;
 auto add=[&](GlobalVariable *g,unsigned offset,unsigned size){out.offsets[g]=offset;out.globals.push_back(g);out.sizes.push_back(size);outs()<<"needed_global,"<<g->getName()<<"\n";};
 auto string=[&](Constant *pointer)->std::pair<unsigned,unsigned>{
  int64_t delta=0;auto *g=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(pointer,delta,m.getDataLayout()));
  if(!g || !g->isConstant() || !g->hasInitializer() || delta<0)report_fatal_error("Literal name lacks immutable source storage");
  auto *bytes=dyn_cast<ConstantDataSequential>(g->getInitializer());
  if(!bytes || !bytes->isString())report_fatal_error("Literal name is not an initialized byte array");
  StringRef raw=bytes->getAsString();if(unsigned(delta)>=raw.size())report_fatal_error("Literal offset outside allocation");
  size_t end=raw.find('\0',delta);if(end==StringRef::npos)report_fatal_error("No source NUL in literal allocation");
  if(!out.offsets.count(g)){if(stringOffset+raw.size()>=QUERY_OFFSET)report_fatal_error("Literal fixture exhausted");add(g,stringOffset,raw.size());memcpy(out.data.image+stringOffset,raw.data(),raw.size());stringOffset+=raw.size();}
  return {out.offsets[g]+unsigned(delta),unsigned(end-delta+1)};
 };
 unsigned ordinal=0;
 for(StringRef name:{"bool_names","common_set_sb_flag","common_clear_sb_flag"}){
  auto *g=m.getGlobalVariable(name,true);
  if(!g || !g->isConstant() || !g->hasInitializer())report_fatal_error("Selected table lacks immutable source initializer");
  auto *array=dyn_cast<ArrayType>(g->getValueType());auto *row=array?dyn_cast<StructType>(array->getElementType()):nullptr;
  if(!row || row->getNumElements()!=2 || !row->getElementType(0)->isPointerTy() || !row->getElementType(1)->isIntegerTy(32))report_fatal_error("Unsupported table row type");
  auto *layout=m.getDataLayout().getStructLayout(row);if(layout->getSizeInBytes()!=16 || layout->getElementOffset(1)!=8)report_fatal_error("Unsupported row layout");
  add(g,tableOffset,array->getNumElements()*16);out.tables.push_back(g);unsigned rows=0,maximum=0;bool terminated=false;
  for(unsigned i=0;i<array->getNumElements();i++){
   auto *record=g->getInitializer()->getAggregateElement(i);if(!record)report_fatal_error("Missing initialized row");
   auto *pointer=record->getAggregateElement(0u);auto *value=dyn_cast<ConstantInt>(record->getAggregateElement(1u));if(!pointer || !value)report_fatal_error("Unsupported source row fields");
   if(pointer->isNullValue()){terminated=true;break;}
   auto [offset,bytes]=string(pointer);U64 encoded=ADDRESS_BASE+offset;U32 bits=value->getZExtValue();memcpy(out.data.image+tableOffset+i*16,&encoded,8);memcpy(out.data.image+tableOffset+i*16+8,&bits,4);maximum=std::max(maximum,bytes);rows++;
  }
  if(!terminated)report_fatal_error("No initialized table sentinel");
  out.data.tables[ordinal++]={tableOffset,rows,maximum};outs()<<"literal_table,"<<name<<","<<tableOffset<<","<<rows<<","<<maximum<<"\n";tableOffset+=array->getNumElements()*16;
 }
 return out;
}
static void clean(Function &f,FunctionAnalysisManager &fam) {
 FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SCCPPass());passes.addPass(SimplifyCFGPass());passes.run(f,fam);
}
static void peelLiterals(Function &f,unsigned rows,unsigned nameBytes) {
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager canon;canon.addPass(LoopSimplifyPass());canon.addPass(LCSSAPass());canon.run(f,fam);
 auto peel=[&](Loop *loop,unsigned count){auto &li=fam.getResult<LoopAnalysis>(f);auto &se=fam.getResult<ScalarEvolutionAnalysis>(f);auto &dom=fam.getResult<DominatorTreeAnalysis>(f);auto &ac=fam.getResult<AssumptionAnalysis>(f);if(!canPeel(loop)){errs()<<"cannot_peel,"<<loop->getHeader()->getName()<<",preheader,"<<bool(loop->getLoopPreheader())<<",latch,"<<bool(loop->getLoopLatch())<<",dedicated_exits,"<<loop->hasDedicatedExits()<<"\n";f.print(errs());report_fatal_error("Selected source loop cannot peel");}outs()<<"peel,"<<loop->getHeader()->getName()<<","<<count<<"\n";ValueToValueMapTy map;if(!peelLoop(loop,count,&li,&se,dom,&ac,true,map))report_fatal_error("Source peel failed");fam.invalidate(f,PreservedAnalyses::none());clean(f,fam);};
 auto &initial=fam.getResult<LoopAnalysis>(f);if(initial.getTopLevelLoops().size()!=1)report_fatal_error("Expected table loop enclosing comparison");peel(initial.getTopLevelLoops()[0],rows+1);
 inlineClosure(f);clean(f,fam);
 unsigned comparisons=0;
 for(;;){canon.run(f,fam);auto &li=fam.getResult<LoopAnalysis>(f);if(li.empty())break;auto *loop=li.getLoopsInPreorder().back();if(!loop->getSubLoops().empty() || comparisons>=rows)report_fatal_error("Unexpected residual table loop");peel(loop,nameBytes);comparisons++;}
 outs()<<"peeled_comparison_loops,"<<comparisons<<",remaining_loops,0\n";
}
// Identify only a pointer recurrence whose sole non-cyclic base is the query.
static bool queryPointer(Value *v,Argument *query,SmallPtrSetImpl<Value*> &seen,bool &found){
 if(v==query){found=true;return true;}if(!seen.insert(v).second)return true;
 if(auto *g=dyn_cast<GetElementPtrInst>(v))return queryPointer(g->getPointerOperand(),query,seen,found);
 if(auto *phi=dyn_cast<PHINode>(v)){for(auto &in:phi->incoming_values())if(!queryPointer(in,query,seen,found))return false;return true;}
 if(auto *cast=dyn_cast<BitCastInst>(v))return queryPointer(cast->getOperand(0),query,seen,found);
 return false;
}
static void queryReads(Module &m,Function &f){
 SmallVector<LoadInst*,8> loads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i)){SmallPtrSet<Value*,16> seen;bool found=false;if(queryPointer(l->getPointerOperand(),f.getArg(0),seen,found)&&found)loads.push_back(l);}
 if(loads.size()!=1 || !loads[0]->getType()->isIntegerTy(8))report_fatal_error("Expected actual comparison's one query-byte read");
 auto *l=loads[0];IRBuilder<> b(l);auto reader=m.getOrInsertFunction("probe_read",FunctionType::get(b.getInt64Ty(),{b.getInt64Ty(),b.getInt64Ty(),b.getInt64Ty()},false));auto *v=b.CreateCall(reader,{b.CreatePtrToInt(l->getPointerOperand(),b.getInt64Ty()),b.getInt64(1),b.getInt64(0)});l->replaceAllUsesWith(b.CreateTrunc(v,l->getType()));l->eraseFromParent();f.setAttributes(AttributeList());
}
// Fold an ordinary load through finite constant pointer joins. Keep each
// incoming value on its original predecessor, rather than choosing one row.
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
// Keep each actual strcmp region as a scalar-argument verification unit.
static void scalarComparisonDebug(Module &m,Function &f) {
 DIBuilder d(m);auto *file=d.createFile("constant-table-outlined-comparisons", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"source comparison outlining",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *i32=d.createBasicType("int",32,dwarf::DW_ATE_signed);
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({i32,u64})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);f.getArg(0)->setName("query_address");d.createParameterVariable(sp,"query_address",1,file,1,u64,true);d.finalize();for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void outlineComparisons(Module &m,Function &f,unsigned rows,bool predicate) {
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager canon;canon.addPass(LoopSimplifyPass());canon.addPass(LCSSAPass());canon.run(f,fam);
 auto &li=fam.getResult<LoopAnalysis>(f);if(li.getTopLevelLoops().size()!=1)report_fatal_error("Expected source row loop");auto *loop=li.getTopLevelLoops()[0];auto &se=fam.getResult<ScalarEvolutionAnalysis>(f);auto &dom=fam.getResult<DominatorTreeAnalysis>(f);auto &ac=fam.getResult<AssumptionAnalysis>(f);ValueToValueMapTy peeled;
 if(!canPeel(loop) || !peelLoop(loop,rows+1,&li,&se,dom,&ac,true,peeled))report_fatal_error("Cannot peel source row loop");outs()<<"outlined_table_peel,"<<rows+1<<"\n";fam.invalidate(f,PreservedAnalyses::none());clean(f,fam);
 if(!fam.getResult<LoopAnalysis>(f).empty())report_fatal_error("Constant row sentinel did not eliminate residual loop");
 SmallVector<CallInst*,16> calls;for(auto &bb:f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction() && call->getCalledFunction()->getName()=="linux_constant_strcmp")calls.push_back(call);
 if(calls.size()!=rows)report_fatal_error("Unexpected number of original comparisons");
 unsigned ordinal=0;
 for(auto *call:calls){
  auto *cmp=call->getCalledFunction();auto *key=dyn_cast<Constant>(call->getArgOperand(1));int64_t delta=0;auto *global=key?dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(key,delta,m.getDataLayout())):nullptr;
  auto *bytes=global && global->isConstant() && global->hasInitializer()?dyn_cast<ConstantDataSequential>(global->getInitializer()):nullptr;
  if(!bytes || !bytes->isString() || delta<0 || unsigned(delta)>=bytes->getNumElements())report_fatal_error("Comparison lacks literal argument");StringRef text=bytes->getAsString();size_t end=text.find('\0',delta);if(end==StringRef::npos)report_fatal_error("Comparison literal lacks NUL");unsigned count=end-delta+1;
  auto *helper=Function::Create(FunctionType::get(Type::getInt32Ty(m.getContext()),{Type::getInt64Ty(m.getContext())},false),GlobalValue::ExternalLinkage,"constant_compare_"+Twine(ordinal),m);IRBuilder<> b(BasicBlock::Create(m.getContext(),"capture.query",helper));ValueToValueMapTy map;map[cmp->getArg(0)]=b.CreateIntToPtr(helper->getArg(0),b.getPtrTy());map[cmp->getArg(1)]=key;SmallVector<ReturnInst*,8> returns;CloneFunctionInto(helper,cmp,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&cmp->getEntryBlock()]));clearDebug(*helper);helper->setAttributes(AttributeList());helper->setMetadata("ebpfos.source.value-abi",nullptr);
  canon.run(*helper,fam);auto &hl=fam.getResult<LoopAnalysis>(*helper);if(hl.getLoopsInPreorder().size()!=1)report_fatal_error("Expected one actual comparison loop");auto *inner=hl.getLoopsInPreorder()[0];auto &hs=fam.getResult<ScalarEvolutionAnalysis>(*helper);auto &hd=fam.getResult<DominatorTreeAnalysis>(*helper);auto &ha=fam.getResult<AssumptionAnalysis>(*helper);ValueToValueMapTy hmap;
  if(!canPeel(inner) || !peelLoop(inner,count,&hl,&hs,hd,&ha,true,hmap))report_fatal_error("Cannot peel literal comparison");fam.invalidate(*helper,PreservedAnalyses::none());clean(*helper,fam);
  if(!fam.getResult<LoopAnalysis>(*helper).empty())report_fatal_error("Literal NUL did not eliminate comparison loop");for(auto &bb:*helper)for(auto &i:bb)if(isa<LoadInst>(i))report_fatal_error("Literal byte read did not fold");
  if(predicate){
   SmallVector<ReturnInst*,8> exits;for(auto &bb:*helper)if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))exits.push_back(ret);
   for(auto *ret:exits){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(at.CreateICmpEQ(ret->getReturnValue(),at.getInt32(0)),at.getInt32Ty()));}
   clean(*helper,fam);
  }
  helper->setLinkage(GlobalValue::ExternalLinkage);helper->setVisibility(GlobalValue::DefaultVisibility);helper->setCallingConv(CallingConv::C);helper->addFnAttr(Attribute::NoInline);scalarComparisonDebug(m,*helper);
  IRBuilder<> at(call);auto *replacement=at.CreateCall(helper,{at.CreatePtrToInt(call->getArgOperand(0),at.getInt64Ty())});if(predicate){
   if(!call->hasOneUse())report_fatal_error("Ordering result has other uses");auto *use=dyn_cast<ICmpInst>(*call->user_begin());
   if(!use || !use->isEquality() || use->getOperand(0)!=call || !isa<ConstantInt>(use->getOperand(1)) || !cast<ConstantInt>(use->getOperand(1))->isZero())report_fatal_error("Only equality-to-zero users may project the result");
   IRBuilder<> test(use);auto *value=test.CreateICmp(use->getPredicate()==ICmpInst::ICMP_EQ?ICmpInst::ICMP_NE:ICmpInst::ICMP_EQ,replacement,test.getInt32(0));use->replaceAllUsesWith(value);use->eraseFromParent();
  }else call->replaceAllUsesWith(replacement);call->eraseFromParent();outs()<<"outlined_comparison,"<<helper->getName()<<","<<global->getName()<<","<<delta<<","<<count<<"\n";ordinal++;
 }
 clean(f,fam);outs()<<"outlined_comparisons,"<<ordinal<<",remaining_loops,0\n";
}
static void nativeExports(Module &m,const LiteralLayout &layout){auto &c=m.getContext();IRBuilder<> b(c);auto *table=Function::Create(FunctionType::get(b.getPtrTy(),{b.getInt32Ty()},false),GlobalValue::ExternalLinkage,"native_table",m);auto *entry=BasicBlock::Create(c,"entry",table);auto *bad=BasicBlock::Create(c,"bad",table);b.SetInsertPoint(entry);auto *sw=b.CreateSwitch(table->getArg(0),bad,3);for(unsigned i=0;i<3;i++){auto *bb=BasicBlock::Create(c,"table",table);sw->addCase(b.getInt32(i),bb);b.SetInsertPoint(bb);b.CreateRet(layout.tables[i]);}b.SetInsertPoint(bad);b.CreateRet(ConstantPointerNull::get(b.getPtrTy()));
 auto *offset=Function::Create(FunctionType::get(b.getInt64Ty(),{b.getInt64Ty()},false),GlobalValue::ExternalLinkage,"native_offset",m);auto *current=BasicBlock::Create(c,"entry",offset);
 for(unsigned i=0;i<layout.globals.size();i++){b.SetInsertPoint(current);auto *delta=b.CreateSub(offset->getArg(0),b.CreatePtrToInt(layout.globals[i],b.getInt64Ty()));auto *yes=BasicBlock::Create(c,"in.global",offset),*no=BasicBlock::Create(c,"next",offset);b.CreateCondBr(b.CreateICmpULT(delta,b.getInt64(layout.sizes[i])),yes,no);b.SetInsertPoint(yes);b.CreateRet(b.CreateAdd(delta,b.getInt64(layout.offsets.at(layout.globals[i]))));current=no;}b.SetInsertPoint(current);b.CreateRet(b.getInt64(~0ULL));
}
int main(int argc,char **argv){
 if(argc<5)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}auto layout=literals(*m);StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 4;
 if(mode=="globals"){std::ofstream out(argv[4],std::ios::binary);out.write((char *)&layout.data,sizeof(layout.data));return !out;}
 auto *source=m->getFunction("lookup_constant");if(!source || source->arg_size()!=3)return 5;
 if(auto *cmp=m->getFunction("strcmp"))cmp->setName("linux_constant_strcmp");
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event"){clearDebug(f);f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);unsigned n=0;for(auto &bb:f)bb.setName(f.getName()+".bb."+Twine(n++));}
 if(mode=="native"){ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("constant_lookup_traced");inlineClosure(*traced);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);source->setName("constant_lookup_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);nativeExports(*m,layout);}
 else if(mode=="bpf"){
  if(q>4)return 6;unsigned table=0;if(q>=2 && (argc!=6 || StringRef(argv[5]).getAsInteger(10,table) || table>2))return 7;
  if(q>=2){auto *cmp=m->getFunction("linux_constant_strcmp");if(!cmp)report_fatal_error("Missing actual comparison");queryReads(*m,*cmp);for(auto &bb:*source)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i);call && call->getCalledFunction()==cmp)call->setAttributes(AttributeList());source->getArg(0)->replaceAllUsesWith(layout.tables[table]);if(q==2)peelLiterals(*source,layout.data.tables[table].rows,layout.data.tables[table].maximum_bytes);else outlineComparisons(*m,*source,layout.data.tables[table].rows,q==4);foldJoinedLoads(*m,*source);for(auto &bb:*source)for(auto &i:bb)if(isa<LoadInst>(i))report_fatal_error("Literal memory read did not fold");}
  else {inlineClosure(*source);observe(*m,*source,false);}
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"constant_lookup_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  for(unsigned i=0;i<3;i++){auto *word=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));map[source->getArg(i)]=i<2?b.CreateIntToPtr(word,b.getPtrTy()):b.CreateTrunc(word,b.getInt32Ty());}
  SmallVector<ReturnInst*,16> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto *r:returns){IRBuilder<> at(r);r->setOperand(0,at.CreateZExt(r->getReturnValue(),at.getInt64Ty()));}
  for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName(bb.getName()+".v"+Twine(n));n++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
  if(q==1)slots=cut(*m,*f);
  else {for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(3),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *sw=b.CreateSwitch(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4)),bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(3),done);describe(*m,*f,6);DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";}
  if(slots>FRAME_WORDS)report_fatal_error("Record exceeds fixture");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);f->addFnAttr(Attribute::NoInline);source->dropAllReferences();source->eraseFromParent();if(auto *cmp=m->getFunction("linux_constant_strcmp");cmp && cmp->use_empty())cmp->eraseFromParent();auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"constant_lookup_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{m->getGlobalVariable("storage")}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 8;
 m->setModuleInlineAsm("");if(verifyModule(*m,&errs()))return 9;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 10;WriteBitcodeToFile(*m,out);return 0;
}
