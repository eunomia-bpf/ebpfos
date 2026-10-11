// SPDX-License-Identifier: GPL-2.0-only
// Spill cross-block SSA values, then cut the saved function's loop backedges.
#include "llvm/IRReader/IRReader.h"
#include <vector>
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static void describe(Module &m,Function &f,unsigned slots) {
 DIBuilder d(m);auto *file=d.createFile("pgdat-inlined-steps", ".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM saved-function backedge cut",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 SmallVector<Metadata*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(d.createMemberType(file,("slot"+Twine(i)).str(),file,1,64,64,i*64,DINode::FlagZero,u64));
 auto *state=d.createStructType(file,"__proto_pgdat_state",file,1,slots*64,64,DINode::FlagZero,nullptr,d.getOrCreateArray(fields));
 auto *pointer=d.createPointerType(state,64);
 auto *type=d.createSubroutineType(d.getOrCreateTypeArray({u64,pointer}));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f.setSubprogram(sp);f.getArg(0)->setName("state");
 d.createParameterVariable(sp,"state",1,file,1,pointer,true);
 d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void clearDebug(Function &f) {
 SmallVector<Instruction*,32> remove;
 for(auto &bb:f)for(auto &i:bb) {if(isa<DbgInfoIntrinsic>(i))remove.push_back(&i);else {i.setDebugLoc({});i.setMetadata(LLVMContext::MD_loop,nullptr);}}
 for(auto *i:remove)i->eraseFromParent();f.setSubprogram(nullptr);
}
static unsigned cut(Module &m,Function &f,Instruction *recordTail) {
 auto &c=m.getContext();DominatorTree beforeDom(f);LoopInfo beforeLoops(beforeDom);
 std::vector<std::string> origins;
 for(auto *loop:beforeLoops.getLoopsInPreorder()){auto loc=loop->getHeader()->getTerminator()->getDebugLoc();origins.push_back(loc?loc->getScope()->getSubprogram()->getName().str():"unknown");}
 clearDebug(f);DominatorTree dom(f);LoopInfo loops(dom);
 unsigned loopCount=loops.getLoopsInPreorder().size();if(loopCount!=2 && loopCount!=4)report_fatal_error("Expected two caller loops or four combined loops");
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> edges;SmallVector<BasicBlock*,4> headers;
 for(auto *loop:loops.getLoopsInPreorder()) {
  headers.push_back(loop->getHeader());SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 // Demote all values used outside their defining block, including exit values.
 // Edge stores for PHIs must execute before a pending return, not on resumption.
 auto *originalEntry=&f.getEntryBlock();auto *anchor=originalEntry->getTerminator();
 SmallVector<Instruction*,64> values;SmallVector<PHINode*,16> phis;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *phi=dyn_cast<PHINode>(&i))phis.push_back(phi);
  else if(&i!=recordTail && !i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
   if(cross)values.push_back(&i);
  }
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 for(auto *phi:phis)DemotePHIToStack(phi,anchor);
 // Demoting a PHI inserts a load at its header. A nested header can resume
 // without traversing that outer header, so spill its cross-block users too.
 values.clear();
 for(auto &bb:f)for(auto &i:bb)if(&i!=recordTail && !i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
  bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
  if(cross)values.push_back(&i);
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 SmallVector<AllocaInst*,64> spills;SmallVector<AllocaInst*,4> localArrays;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))if(a->getAllocatedType()->isArrayTy())localArrays.push_back(a);else spills.push_back(a);
 unsigned slots=5+spills.size(); // order, class, zone address, phase, answer and spills
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,originalEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,originalEntry);
 auto *nullState=BasicBlock::Create(c,"null.state",&f);IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 guard.CreateCondBr(guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(PointerType::getUnqual(c))),nullState,dispatchBlock);
 IRBuilder<> b(dispatchBlock);
 // This address names the current record, not a captured kernel object.
 // Rebuild it from the checked record pointer so its bounds survive BPF.
 recordTail->moveBefore(*dispatchBlock,dispatchBlock->end());
 for(auto *array:localArrays)array->moveBefore(*entry,entry->begin());
 SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),i,"state.slot"));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();
  if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> uses;for(auto *user:a->users())uses.push_back(cast<Instruction>(user));
  for(auto *use:uses) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {
    Value *value=at.CreateLoad(at.getInt64Ty(),fields[5+n]);
    if(type->isPointerTy())value=at.CreateIntToPtr(value,type);
    else if(type!=at.getInt64Ty())value=at.CreateTrunc(value,type);
    load->replaceAllUsesWith(value);load->eraseFromParent();
   } else if(auto *store=dyn_cast<StoreInst>(use)) {
    Value *value=store->getValueOperand();
    if(type->isPointerTy())value=at.CreatePtrToInt(value,at.getInt64Ty());
    else if(type!=at.getInt64Ty())value=at.CreateZExt(value,at.getInt64Ty());
    at.CreateStore(value,fields[5+n]);store->eraseFromParent();
   } else report_fatal_error("Unexpected spill user");
  }
  a->eraseFromParent();
 }
 auto *complete=BasicBlock::Create(c,"already.complete",&f);IRBuilder<> done(complete);done.CreateRet(done.getInt64(1));
 auto *invalid=BasicBlock::Create(c,"invalid.phase",&f);IRBuilder<> bad(invalid);bad.CreateRet(bad.getInt64(2));
 auto *phase=b.CreateLoad(b.getInt64Ty(),fields[3]);auto *dispatch=b.CreateSwitch(phase,invalid,headers.size()+2);
 dispatch->addCase(b.getInt64(0),originalEntry);dispatch->addCase(b.getInt64(headers.size()+1),complete);
 for(unsigned n=0;n<headers.size();n++)dispatch->addCase(b.getInt64(n+1),headers[n]);
 for(auto [latch,header]:edges) {
  auto *pending=BasicBlock::Create(c,"pending",&f);IRBuilder<> at(pending);
  unsigned phase=1;while(headers[phase-1]!=header)++phase;
  at.CreateStore(at.getInt64(phase),fields[3]);at.CreateRet(at.getInt64(0));
  auto *term=latch->getTerminator();for(unsigned i=0;i<term->getNumSuccessors();i++)if(term->getSuccessor(i)==header)term->setSuccessor(i,pending);
 }
 SmallVector<ReturnInst*,8> returns;
 for(auto &bb:f)if(&bb!=complete && &bb!=invalid && &bb!=nullState && !bb.getName().starts_with("pending"))if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
 for(auto *ret:returns) {IRBuilder<> at(ret);at.CreateStore(at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()),fields[4]);at.CreateStore(at.getInt64(headers.size()+1),fields[3]);ret->setOperand(0,at.getInt64(1));}
 // The source's readonly tail is now a writable continuation record.
 f.setMetadata("ebpfos.source.value-abi",nullptr);f.removeFnAttr("ebpfos.scalar-tail");
 f.removeFnAttr(Attribute::Memory);f.getArg(0)->removeAttr(Attribute::ReadOnly);f.getArg(0)->removeAttr(Attribute::NoCapture);
 f.addFnAttr(Attribute::NoInline);describe(m,f,slots);
 DominatorTree after(f);LoopInfo remaining(after);if(!remaining.empty())report_fatal_error("A backedge remains");
 outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n"<<slots<<","<<slots*8<<","<<loopCount<<",0,"<<edges.size()<<","<<spills.size()<<"\n";
 for(unsigned i=0;i<origins.size();i++)outs()<<"phase,"<<i+1<<","<<origins[i]<<"\n";
 return slots;
}
static Function *group(Module &m,Function &step,unsigned quantum,unsigned slots) {
 auto *f=Function::Create(step.getFunctionType(),GlobalValue::ExternalLinkage,"pgdat_group_"+Twine(quantum),m);
 auto *bb=BasicBlock::Create(m.getContext(),"entry",f);IRBuilder<> b(bb);
 for(unsigned i=0;i<quantum;i++) {
  auto *status=b.CreateCall(&step,{f->getArg(0)});
  if(i+1==quantum){b.CreateRet(status);break;}
  auto *done=BasicBlock::Create(m.getContext(),"complete",f);auto *next=BasicBlock::Create(m.getContext(),"next",f);
  b.CreateCondBr(b.CreateICmpNE(status,b.getInt64(0)),done,next);b.SetInsertPoint(done);b.CreateRet(status);b.SetInsertPoint(next);
 }
 f->addFnAttr(Attribute::NoInline);describe(m,*f,slots);return f;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);
 if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("pgdat_balanced");if(!source || source->arg_size()!=3)return 4;
 StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 auto *selected=source;unsigned slots=0;
 if(quantum) {
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"pgdat_step",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);
  ValueToValueMapTy map;
  for(unsigned n=0;n<2;n++) {auto *value=args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),n));map[source->getArg(n)]=args.CreateTruncOrBitCast(value,source->getArg(n)->getType());}
  auto *recordTail=cast<Instruction>(args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),2));map[source->getArg(2)]=recordTail;
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);
  step->setCallingConv(CallingConv::C);args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  if(mode!="caller-only") {
   SmallVector<CallInst*,4> calls;for(auto &bb:*step)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call&&call->getCalledFunction()&&call->getCalledFunction()->getName()=="__zone_watermark_ok")calls.push_back(call);
   if(calls.size()!=1)report_fatal_error("Expected one original allocation call");
   InlineFunctionInfo info;if(!InlineFunction(*calls[0],info).isSuccess())report_fatal_error("Inlining the actual allocation body failed");
   // Remove the compiler-created scalar argument array after inlining.
   LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cgam;ModuleAnalysisManager mam;
   PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cgam);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cgam,mam);
   SROAPass sroa(SROAOptions::ModifyCFG);sroa.run(*step,fam);
  }
  slots=cut(*m,*step,recordTail);selected=quantum>1?group(*m,*step,quantum,slots):step;
 }
 if(mode=="native") {
  // The native-only observation hook logs addresses and may stage mutation.
  // Remove source purity/capture promises for that instrumented diagnostic.
  for(auto &f:*m)if(!f.isDeclaration()) {
   f.removeFnAttr(Attribute::Memory);f.removeFnAttr(Attribute::NoFree);f.removeFnAttr(Attribute::NoSync);
   for(auto &arg:f.args()){arg.removeAttr(Attribute::ReadOnly);arg.removeAttr(Attribute::NoCapture);}
  }
  auto before=m->getOrInsertFunction("proto_before_read",FunctionType::get(Type::getVoidTy(c),{PointerType::getUnqual(c),Type::getInt64Ty(c)},false));
  auto after=m->getOrInsertFunction("proto_read",FunctionType::get(Type::getVoidTy(c),{PointerType::getUnqual(c),Type::getInt64Ty(c),Type::getInt64Ty(c)},false));
  for(auto &read:*m)if(read.getName().starts_with("__ebpfos_read_")) {
   SmallVector<LoadInst*,4> loads;SmallVector<ReturnInst*,4> returns;
   for(auto &bb:read)for(auto &i:bb){if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);if(auto *ret=dyn_cast<ReturnInst>(&i))returns.push_back(ret);}
   if(loads.size()!=1)report_fatal_error("Expected one inherited memory read");
   auto *load=loads[0];unsigned width=load->getType()->getIntegerBitWidth();IRBuilder<> pre(load);pre.SetCurrentDebugLocation(load->getDebugLoc());pre.CreateCall(before,{read.getArg(0),pre.getInt64(width)});
   for(auto *ret:returns){IRBuilder<> post(ret);post.SetCurrentDebugLocation(ret->getDebugLoc());post.CreateCall(after,{read.getArg(0),ret->getReturnValue(),post.getInt64(width)});}
  }
  // Shared private native globals retain the source reads across variants.
  for(auto &global:m->globals())if(global.hasInitializer()){global.setInitializer(nullptr);global.setLinkage(GlobalValue::ExternalLinkage);}
  for(auto &f:*m)if(!f.isDeclaration()) {
   SmallVector<LoadInst*,16> globals;
   for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && isa<GlobalVariable>(getUnderlyingObject(load->getPointerOperand())))globals.push_back(load);
   for(auto *load:globals){IRBuilder<> at(load->getNextNode());at.SetCurrentDebugLocation(load->getDebugLoc());auto *value=at.CreateZExtOrBitCast(load,at.getInt64Ty());at.CreateCall(after,{load->getPointerOperand(),value,at.getInt64(load->getType()->getIntegerBitWidth())});}
  }
  source->setCallingConv(CallingConv::C);
  if(quantum){if(!source->use_empty())return 12;source->eraseFromParent();}
  std::string prefix=quantum?"saved_pgdat_"+std::to_string(quantum):"saved_pgdat_original";
  for(auto &f:*m)if(!f.isDeclaration())f.setName(&f==selected?prefix:prefix+"_"+f.getName().str());
 } else if(mode=="bpf" || mode=="caller-only") {
  if(quantum) {
   auto *entry=m->getFunction("__wk_load_test");if(!entry)return 6;
   SmallVector<CallInst*,4> calls;for(auto &bb:*entry)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==source)calls.push_back(call);
   if(calls.size()!=1)return 7;
   auto *state=new GlobalVariable(*m,ArrayType::get(Type::getInt64Ty(c),slots),false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(ArrayType::get(Type::getInt64Ty(c),slots)),"continuation");
   auto *old=calls[0];IRBuilder<> b(old);b.SetCurrentDebugLocation(old->getDebugLoc());
   for(unsigned i=0;i<2;i++) {auto *value=b.CreateZExtOrBitCast(old->getArgOperand(i),b.getInt64Ty());b.CreateStore(value,b.CreateConstGEP1_64(b.getInt64Ty(),state,i));}
   auto *zone=b.CreateLoad(b.getInt64Ty(),old->getArgOperand(2));b.CreateStore(zone,b.CreateConstGEP1_64(b.getInt64Ty(),state,2));
   auto *value=b.CreateCall(selected,{state});old->replaceAllUsesWith(b.CreateTrunc(value,old->getType()));old->eraseFromParent();
   if(!source->use_empty())return 13;source->eraseFromParent();
   auto *callee=m->getFunction("__zone_watermark_ok");if(callee&&callee->use_empty())callee->eraseFromParent();
  }
 } else return 8;
 std::error_code layoutError;raw_fd_ostream layout(std::string(argv[4])+".layout.csv",layoutError);if(layoutError)return 14;
 layout<<"type,field,offset,size\n";
 for(auto [name,fields]:{std::pair<const char*,std::vector<unsigned>>{"struct.zone",{1,3,4,7,12,19,25,29}}, {"struct.free_area",{0,1}}, {"struct.list_head",{0,1}}}) {
  auto *type=StructType::getTypeByName(c,name);if(!type)return 15;auto *record=m->getDataLayout().getStructLayout(type);
  for(auto field:fields)layout<<name<<","<<field<<","<<record->getElementOffset(field)<<","<<record->getSizeInBytes()<<"\n";
 }
 if(verifyModule(*m,&errs()))return 9;
 std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 10;WriteBitcodeToFile(*m,out);
}
