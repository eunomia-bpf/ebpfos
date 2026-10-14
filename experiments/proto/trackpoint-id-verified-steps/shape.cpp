// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InlineAsm.h"
#include "fixture.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include <map>
#include <set>

#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
static bool frameOffset(Value *v,Function &f,int64_t &offset) {
 return v->getType()->isPointerTy() && GetPointerBaseWithConstantOffset(v,offset,f.getParent()->getDataLayout())==f.getArg(0);
}
static void rematerializeFrame(Function &f) {
 SmallVector<std::pair<Instruction*,int64_t>,32> values;
 for(auto &bb:f)for(auto &i:bb){int64_t offset=0;if(frameOffset(&i,f,offset))values.push_back({&i,offset});}
 for(auto [i,offset]:values) {
  SmallVector<Use*,16> uses;for(auto &use:i->uses())uses.push_back(&use);
  for(auto *use:uses) {
   auto *user=cast<Instruction>(use->getUser());Instruction *point=user;
   if(auto *phi=dyn_cast<PHINode>(user))point=phi->getIncomingBlock(use->getOperandNo())->getTerminator();
   IRBuilder<> b(point);use->set(b.CreateGEP(b.getInt8Ty(),f.getArg(0),b.getInt64(offset)));
  }
  if(i->use_empty())i->eraseFromParent();
 }
}
static unsigned frameCut(Module &m,Function &f,bool split) {
 clearDebug(f);auto &c=m.getContext();DominatorTree dom(f);LoopInfo loops(dom);
 TargetLibraryInfoImpl library(Triple(m.getTargetTriple()));TargetLibraryInfo tli(library);AssumptionCache assumptions(f);ScalarEvolution evolution(f,tli,assumptions,dom,loops);
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> edges;SmallVector<BasicBlock*,4> headers;
 SmallVector<Loop*,4> cuts;unsigned bounded=0;
 for(auto *loop:loops.getLoopsInPreorder()) {
  unsigned maximum=evolution.getSmallConstantMaxTripCount(loop);
  if(maximum && maximum<=64){bounded++;outs()<<"retained_bound,"<<loop->getHeader()->getName()<<","<<maximum<<"\n";continue;}
  outs()<<"selected_cut,"<<headers.size()+1<<","<<loop->getHeader()->getName()<<"\n";cuts.push_back(loop);
  headers.push_back(loop->getHeader());SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 auto *oldEntry=&f.getEntryBlock();auto *anchor=oldEntry->getTerminator();
 SmallVector<AllocaInst*,8> locals;SmallVector<Instruction*,16> lifetimes;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *a=dyn_cast<AllocaInst>(&i))locals.push_back(a);
  if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))lifetimes.push_back(&i);
 }
 for(auto *i:lifetimes)i->eraseFromParent();
 unsigned localSlots=0;IRBuilder<> reserve(anchor);
 for(auto *a:locals) {
  if(!isa<ConstantInt>(a->getArraySize()) || !cast<ConstantInt>(a->getArraySize())->isOne())report_fatal_error("Dynamic local allocation unsupported");
  unsigned bytes=m.getDataLayout().getTypeAllocSize(a->getAllocatedType());
  if(a->getAlign().value()>8)report_fatal_error("Local alignment exceeds scalar record alignment");
  auto *area=reserve.CreateGEP(reserve.getInt8Ty(),f.getArg(0),reserve.getInt64((6+localSlots)*8));
  a->replaceAllUsesWith(area);localSlots+=(bytes+7)/8;a->eraseFromParent();
 }
 rematerializeFrame(f);
 SmallVector<Instruction*,64> values;SmallVector<PHINode*,16> phis;
 // A dominating definition is not necessarily live at a resume point.
 // Preserve only uses reachable from that header, treating PHI uses on
 // their incoming edges. In particular, do not spill an earlier bounded
 // comparison's countdown merely because its block dominates this loop.
 std::map<BasicBlock*,std::set<BasicBlock*>> reachable;
 for(auto *loop:cuts){auto *header=loop->getHeader();SmallVector<BasicBlock*,32> todo;todo.push_back(header);auto &seen=reachable[header];while(!todo.empty()){auto *bb=todo.pop_back_val();if(!seen.insert(bb).second)continue;auto *term=bb->getTerminator();for(unsigned n=0;n<term->getNumSuccessors();n++)todo.push_back(term->getSuccessor(n));}}
 auto crossesResume=[&](Instruction &i){for(auto *loop:cuts)if(!loop->contains(i.getParent()) && dom.dominates(i.getParent(),loop->getHeader()))for(auto &use:i.uses())if(auto *user=dyn_cast<Instruction>(use.getUser())){auto *point=user->getParent();if(auto *phi=dyn_cast<PHINode>(user))point=phi->getIncomingBlock(use.getOperandNo());if(reachable[loop->getHeader()].count(point))return true;}return false;};
 if(split) {
  for(auto &bb:f)for(auto &i:bb) {
   if(auto *phi=dyn_cast<PHINode>(&i)){for(auto *header:headers)if(phi->getParent()==header)phis.push_back(phi);}
   else if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
    if(!crossesResume(i))continue;
    int64_t offset=0;if(frameOffset(&i,f,offset))continue;
    bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
    if(cross)values.push_back(&i);
   }
  }
  for(auto *i:values)DemoteRegToStack(*i,false,anchor);for(auto *phi:phis)DemotePHIToStack(phi,anchor);
  values.clear();
  for(auto &bb:f)for(auto &i:bb)if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
   if(!crossesResume(i))continue;
   int64_t offset=0;if(frameOffset(&i,f,offset))continue;
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
   if(cross)values.push_back(&i);
  }
  for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 }
 SmallVector<AllocaInst*,64> spills;for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))spills.push_back(a);
 unsigned slots=6+localSlots+spills.size();if(slots>128)report_fatal_error("Fixture record capacity exceeded");
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,oldEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,oldEntry),*nullState=BasicBlock::Create(c,"null.state",&f);
 IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 guard.CreateCondBr(guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(guard.getPtrTy())),nullState,dispatchBlock);
 IRBuilder<> b(dispatchBlock);SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),i));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> users;for(auto *user:a->users())users.push_back(cast<Instruction>(user));
  for(auto *use:users) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {Value *v=at.CreateLoad(at.getInt64Ty(),fields[6+localSlots+n]);if(type->isPointerTy())v=at.CreateIntToPtr(v,type);else if(type!=at.getInt64Ty())v=at.CreateTrunc(v,type);load->replaceAllUsesWith(v);load->eraseFromParent();}
   else if(auto *store=dyn_cast<StoreInst>(use)) {Value *v=store->getValueOperand();if(type->isPointerTy())v=at.CreatePtrToInt(v,at.getInt64Ty());else if(type!=at.getInt64Ty())v=at.CreateZExt(v,at.getInt64Ty());at.CreateStore(v,fields[6+localSlots+n]);store->eraseFromParent();}
   else report_fatal_error("Unexpected spill use");
  }a->eraseFromParent();
 }
 auto *complete=BasicBlock::Create(c,"already.complete",&f);IRBuilder<> done(complete);done.CreateRet(done.getInt64(1));
 auto *invalid=BasicBlock::Create(c,"invalid.phase",&f);IRBuilder<> bad(invalid);bad.CreateRet(bad.getInt64(2));
 auto *dispatch=b.CreateSwitch(b.CreateLoad(b.getInt64Ty(),fields[4]),invalid,headers.size()+2);
 dispatch->addCase(b.getInt64(0),oldEntry);dispatch->addCase(b.getInt64(split?headers.size()+1:1),complete);
 if(split)for(unsigned n=0;n<headers.size();n++)dispatch->addCase(b.getInt64(n+1),headers[n]);
 if(split)for(auto [latch,header]:edges) {
  auto *pending=BasicBlock::Create(c,"pending",&f);IRBuilder<> at(pending);unsigned phase=1;while(headers[phase-1]!=header)phase++;
  at.CreateStore(at.getInt64(phase),fields[4]);at.CreateRet(at.getInt64(0));
  auto *term=latch->getTerminator();for(unsigned n=0;n<term->getNumSuccessors();n++)if(term->getSuccessor(n)==header)term->setSuccessor(n,pending);
 }
 SmallVector<ReturnInst*,8> returns;
 for(auto &bb:f)if(&bb!=complete && &bb!=invalid && &bb!=nullState && !bb.getName().starts_with("pending"))if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
 for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),fields[5]);at.CreateStore(at.getInt64(split?headers.size()+1:1),fields[4]);ret->setOperand(0,at.getInt64(1));}
 rematerializeFrame(f);f.setMetadata("ebpfos.source.value-abi",nullptr);f.setAttributes(AttributeList());f.addFnAttr(Attribute::NoInline);describe(m,f,slots);
 DominatorTree after(f);LoopInfo remaining(after);if(split && remaining.getLoopsInPreorder().size()!=bounded)report_fatal_error("Unexpected loop count after cutting");
 outs()<<"slots,bytes,source_loops,remaining_loops,local_slots,spills\n"<<slots<<","<<slots*8<<","<<loops.getLoopsInPreorder().size()<<","<<remaining.getLoopsInPreorder().size()<<","<<localSlots<<","<<spills.size()<<"\n";
 return slots;
}
static void inlineClosure(Function &root) {
 unsigned calls=0;
 for(;;){CallBase *selected=nullptr;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *f=call->getCalledFunction();f && !f->isDeclaration())selected=call;
 if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Cannot inline actual trace-event length");calls++;}
 clearDebug(root);
 SmallVector<Instruction*,16> dead;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))dead.push_back(call);
 for(auto *i:dead)i->eraseFromParent();
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.run(root,fam);
 SmallVector<AllocaInst*,16> promotable;for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))promotable.push_back(a);DominatorTree dom(root);PromoteMemToReg(promotable,dom);
 outs()<<"actual_inlined_calls,"<<calls<<"\n";
}
static void edges(Module &m,Function &f,bool native) {
 DominatorTree dom(f);LoopInfo loops(dom);auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);auto marker=m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(Type::getVoidTy(c),{u64},false));
 SmallVector<std::tuple<BasicBlock*,BasicBlock*,unsigned>,64> cuts;unsigned phase=0;
 for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)cuts.push_back({latch,loop->getHeader(),phase});}
 for(auto [latch,header,n]:cuts){outs()<<"original_edge,"<<n<<","<<latch->getName()<<","<<header->getName()<<"\n";auto *split=SplitEdge(latch,header);split->setName(("source.edge."+Twine(n)).str());IRBuilder<> b(split->getTerminator());b.CreateCall(marker,{b.getInt64(n)});}
 if(phase>64)report_fatal_error("Fixture phase counters too small");outs()<<"source_phases,"<<phase<<"\n";
}

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))access.push_back(&i);
 for(auto *i:access) {
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=2 && width!=4 && width!=8)report_fatal_error("Unexpected trace-event length access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy()),b.getInt64(load->isVolatile())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}

static std::map<GlobalVariable*,unsigned> constantPlan(Module &m) {
 SmallVector<GlobalVariable*,16> globals;SmallVector<Value*,64> todo;SmallPtrSet<Value*,32> seen;todo.push_back(m.getFunction("trackpoint_is_dt_capable"));
 while(!todo.empty()){Value *v=todo.pop_back_val();if(!seen.insert(v).second)continue;if(auto *g=dyn_cast<GlobalVariable>(v)){if(!g->hasInitializer() || !g->isConstant())report_fatal_error("Expected immutable source data");globals.push_back(g);todo.push_back(g->getInitializer());}else if(auto *f=dyn_cast<Function>(v)){for(auto &bb:*f)for(auto &i:bb)for(auto &op:i.operands())if(isa<Constant>(op.get()))todo.push_back(op.get());}else if(auto *constant=dyn_cast<Constant>(v))for(auto &op:constant->operands())todo.push_back(op.get());}
 llvm::sort(globals,[](auto *a,auto *b){return a->getName()<b->getName();});std::map<GlobalVariable*,unsigned> plan;unsigned off=CONSTANT_BASE;
 for(auto *g:globals){off=(off+7)&~7u;plan[g]=off;off+=m.getDataLayout().getTypeAllocSize(g->getValueType());}if(off>INPUT_WORDS*4)report_fatal_error("Constant fixture extent exceeded");return plan;
}
static void constantCells(Module &m,raw_ostream &out) {
 auto plan=constantPlan(m);out<<"// Generated by the prototype C++ reader of actual LLVM constants.\nstruct ConstantCell {unsigned off,width;U64 value;bool pointer;};\nstatic const ConstantCell constant_cells[]={\n";
 for(auto [g,off]:plan){auto *init=g->getInitializer();
  if(auto *data=dyn_cast<ConstantDataArray>(init)){if(!data->getElementType()->isIntegerTy(8))report_fatal_error("Expected byte constant");for(unsigned i=0;i<data->getNumElements();i++)out<<"{"<<off+i<<",1,"<<data->getElementAsInteger(i)<<",false},\n";}
  else if(auto *array=dyn_cast<ConstantArray>(init)){for(unsigned i=0;i<array->getNumOperands();i++){auto *v=cast<Constant>(array->getOperand(i));if(!v->getType()->isPointerTy())report_fatal_error("Expected pointer table");int64_t disp=0;auto *base=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(v,disp,m.getDataLayout()));if(!base || !plan.count(base))report_fatal_error("Unclosed source constant pointer");out<<"{"<<off+8*i<<",8,"<<plan.at(base)+disp<<",true},\n";}}
  else report_fatal_error("Unsupported source constant initializer");
 }out<<"};\n";
}
static void expandConstants(Instruction &instruction) {
 if(auto *phi=dyn_cast<PHINode>(&instruction)){for(unsigned i=0;i<phi->getNumIncomingValues();i++)if(auto *expr=dyn_cast<ConstantExpr>(phi->getIncomingValue(i))){auto *value=expr->getAsInstruction();value->insertBefore(phi->getIncomingBlock(i)->getTerminator());expandConstants(*value);phi->setIncomingValue(i,value);}return;}
 for(unsigned i=0;i<instruction.getNumOperands();i++)if(auto *expr=dyn_cast<ConstantExpr>(instruction.getOperand(i))){auto *value=expr->getAsInstruction();value->insertBefore(&instruction);expandConstants(*value);instruction.setOperand(i,value);}
}
static void relocate(Module &m,Function &f,bool native) {
 auto *old=&f.getEntryBlock();auto *entry=BasicBlock::Create(m.getContext(),"fixture.constants",&f,old);IRBuilder<> b(entry);auto *anchor=b.CreateBr(old);b.SetInsertPoint(anchor);auto region=m.getOrInsertFunction("native_region",FunctionType::get(b.getPtrTy(),{b.getInt64Ty()},false));
 SmallVector<Instruction*,128> all;for(auto &bb:f)for(auto &i:bb)all.push_back(&i);for(auto *i:all)expandConstants(*i);
 for(auto [g,off]:constantPlan(m)){Value *address=native?static_cast<Value*>(b.CreateCall(region,{b.getInt64(off)})):static_cast<Value*>(ConstantExpr::getIntToPtr(b.getInt64(ADDRESS_BASE+off),b.getPtrTy()));unsigned used=0;for(auto &bb:f)for(auto &i:bb)for(auto &op:i.operands())if(op.get()==g){op.set(address);used++;}outs()<<"constant_region,"<<g->getName()<<","<<off<<","<<m.getDataLayout().getTypeAllocSize(g->getValueType())<<","<<used<<"\n";}
}

int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");auto *source=m->getFunction("trackpoint_is_dt_capable");if(!source || source->arg_size()!=1 || !source->getReturnType()->isIntegerTy(1))return 4;
 auto helper=[](StringRef n){return n=="probe_read" || n=="probe_write" || n=="byte_read" || n=="byte_write" || n=="probe_edge" || n=="event";};
 for(auto &f:*m)if(!f.isDeclaration() && !helper(f.getName())){clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="constants"){std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;constantCells(*m,out);return 0;}
 if(mode=="source") {
  source->print(outs());for(auto [g,off]:constantPlan(*m)){outs()<<"SOURCE_GLOBAL,"<<off<<",";g->print(outs());outs()<<"\n";}
  StripDebugInfo(*m);SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("trackpoint_id_traced");inlineClosure(*traced);relocate(*m,*traced,true);edges(*m,*traced,true);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("trackpoint_id_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
  for(StringRef name:{"strlen","strncmp"})if(auto *fn=m->getFunction(name)){fn->setName("trackpoint_id_linux_"+name);fn->setLinkage(GlobalValue::InternalLinkage);fn->setMetadata("ebpfos.source.value-abi",nullptr);}
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;inlineClosure(*source);relocate(*m,*source,false);edges(*m,*source,false);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"trackpoint_id_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),0)),b.getPtrTy());
  SmallVector<ReturnInst*,4> oldReturns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,oldReturns);SmallVector<ReturnInst*,4> returns;for(auto *r:oldReturns){IRBuilder<> at(r);auto *value=at.CreateZExt(r->getReturnValue(),at.getInt64Ty());returns.push_back(at.CreateRet(value));r->eraseFromParent();}b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(n)).str());n++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
  if(q)slots=frameCut(*m,*f,true);else {for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(1),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(1),done);describe(*m,*f,6);DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";}
  if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);
  SmallVector<Function*,8> erase;for(auto &body:*m)if(!body.isDeclaration() && &body!=f && !helper(body.getName()))erase.push_back(&body);for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"trackpoint_id_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
