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
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static void describe(Module &m,Function &f,unsigned slots,DIType *cursorType) {
 DIBuilder d(m);auto *file=d.createFile("xarray-compiled-steps", ".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM saved-function backedge cut",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 SmallVector<Metadata*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(d.createMemberType(file,("slot"+Twine(i)).str(),file,1,64,64,i*64,DINode::FlagZero,u64));
 auto *state=d.createStructType(file,"__proto_xarray_state",file,1,slots*64,64,DINode::FlagZero,nullptr,d.getOrCreateArray(fields));
 auto *pointer=d.createPointerType(state,64);
 auto *type=d.createSubroutineType(d.getOrCreateTypeArray({u64,cursorType,pointer}));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f.setSubprogram(sp);f.getArg(0)->setName("cursor");f.getArg(1)->setName("state");
 d.createParameterVariable(sp,"cursor",1,file,1,cursorType,true);
 d.createParameterVariable(sp,"state",2,file,1,pointer,true);
 d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void clearDebug(Function &f) {
 SmallVector<Instruction*,32> remove;
 for(auto &bb:f)for(auto &i:bb) {if(isa<DbgInfoIntrinsic>(i))remove.push_back(&i);else {i.setDebugLoc({});i.setMetadata(LLVMContext::MD_loop,nullptr);}}
 for(auto *i:remove)i->eraseFromParent();f.setSubprogram(nullptr);
}
static unsigned cut(Module &m,Function &f,DIType *cursorType,bool remat) {
 SmallVector<Instruction*,8> addresses;
 for(auto &bb:f)for(auto &i:bb)if(auto *gep=dyn_cast<GetElementPtrInst>(&i);gep && gep->getPointerOperand()==f.getArg(0) && gep->hasAllConstantIndices())addresses.push_back(gep);
 auto excluded=[&](Instruction *i){return remat && llvm::is_contained(addresses,i);};
 clearDebug(f);auto &c=m.getContext();DominatorTree dom(f);LoopInfo loops(dom);
 if(loops.getLoopsInPreorder().size()!=1)report_fatal_error("Expected the saved marked-walk loop");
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
  else if(!excluded(&i) && !i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
   if(cross)values.push_back(&i);
  }
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 for(auto *phi:phis)DemotePHIToStack(phi,anchor);
 // Demoting a PHI inserts a load at its header. A nested header can resume
 // without traversing that outer header, so spill its cross-block users too.
 values.clear();
 for(auto &bb:f)for(auto &i:bb)if(!excluded(&i) && !i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
  bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
  if(cross)values.push_back(&i);
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 SmallVector<AllocaInst*,64> spills;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))spills.push_back(a);
 unsigned slots=4+spills.size(); // max, mark, phase, answer, then full-width spills
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,originalEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,originalEntry);
 auto *nullState=BasicBlock::Create(c,"null.state",&f);IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 guard.CreateCondBr(guard.CreateOr(guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(PointerType::getUnqual(c))),guard.CreateICmpEQ(f.getArg(1),ConstantPointerNull::get(PointerType::getUnqual(c)))),nullState,dispatchBlock);
 IRBuilder<> b(dispatchBlock);
 // Only pure constant cursor addresses are rebuilt from its current typed argument.
 if(remat)for(auto *address:addresses)address->moveBefore(*dispatchBlock,dispatchBlock->end());
 SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(1),i,"state.slot"));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();
  if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> uses;for(auto *user:a->users())uses.push_back(cast<Instruction>(user));
  for(auto *use:uses) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {
    Value *value=at.CreateLoad(at.getInt64Ty(),fields[4+n]);
    if(type->isPointerTy())value=at.CreateIntToPtr(value,type);
    else if(type!=at.getInt64Ty())value=at.CreateTrunc(value,type);
    load->replaceAllUsesWith(value);load->eraseFromParent();
   } else if(auto *store=dyn_cast<StoreInst>(use)) {
    Value *value=store->getValueOperand();
    if(type->isPointerTy())value=at.CreatePtrToInt(value,at.getInt64Ty());
    else if(type!=at.getInt64Ty())value=at.CreateZExt(value,at.getInt64Ty());
    at.CreateStore(value,fields[4+n]);store->eraseFromParent();
   } else report_fatal_error("Unexpected spill user");
  }
  a->eraseFromParent();
 }
 auto *complete=BasicBlock::Create(c,"already.complete",&f);IRBuilder<> done(complete);done.CreateRet(done.getInt64(1));
 auto *invalid=BasicBlock::Create(c,"invalid.phase",&f);IRBuilder<> bad(invalid);bad.CreateRet(bad.getInt64(2));
 auto *phase=b.CreateLoad(b.getInt64Ty(),fields[2]);auto *dispatch=b.CreateSwitch(phase,invalid,headers.size()+2);
 dispatch->addCase(b.getInt64(0),originalEntry);dispatch->addCase(b.getInt64(headers.size()+1),complete);
 for(unsigned n=0;n<headers.size();n++)dispatch->addCase(b.getInt64(n+1),headers[n]);
 for(auto [latch,header]:edges) {
  auto *pending=BasicBlock::Create(c,"pending",&f);IRBuilder<> at(pending);
  unsigned phase=1;while(headers[phase-1]!=header)++phase;
  at.CreateStore(at.getInt64(phase),fields[2]);at.CreateRet(at.getInt64(0));
  auto *term=latch->getTerminator();for(unsigned i=0;i<term->getNumSuccessors();i++)if(term->getSuccessor(i)==header)term->setSuccessor(i,pending);
 }
 SmallVector<ReturnInst*,8> returns;
 for(auto &bb:f)if(&bb!=complete && &bb!=invalid && &bb!=nullState && !bb.getName().starts_with("pending"))if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
 for(auto *ret:returns) {IRBuilder<> at(ret);at.CreateStore(at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()),fields[3]);at.CreateStore(at.getInt64(headers.size()+1),fields[2]);ret->setOperand(0,at.getInt64(1));}
 // The source's readonly tail is now a writable continuation record.
 f.setMetadata("ebpfos.source.value-abi",nullptr);f.removeFnAttr("ebpfos.scalar-tail");
 f.removeFnAttr(Attribute::Memory);f.getArg(0)->removeAttr(Attribute::ReadOnly);f.getArg(0)->removeAttr(Attribute::NoCapture);
 f.addFnAttr(Attribute::NoInline);describe(m,f,slots,cursorType);
 DominatorTree after(f);LoopInfo remaining(after);if(!remaining.empty())report_fatal_error("A backedge remains");
 outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n"<<slots<<","<<slots*8<<",1,0,"<<edges.size()<<","<<spills.size()<<"\n";
 return slots;
}
static Function *group(Module &m,Function &step,unsigned quantum,unsigned slots,DIType *cursorType) {
 auto *f=Function::Create(step.getFunctionType(),GlobalValue::ExternalLinkage,"xarray_group_"+Twine(quantum),m);
 auto *bb=BasicBlock::Create(m.getContext(),"entry",f);IRBuilder<> b(bb);
 for(unsigned i=0;i<quantum;i++) {
  auto *status=b.CreateCall(&step,{f->getArg(0),f->getArg(1)});
  if(i+1==quantum){b.CreateRet(status);break;}
  auto *done=BasicBlock::Create(m.getContext(),"complete",f);auto *next=BasicBlock::Create(m.getContext(),"next",f);
  b.CreateCondBr(b.CreateICmpNE(status,b.getInt64(0)),done,next);b.SetInsertPoint(done);b.CreateRet(status);b.SetInsertPoint(next);
 }
 f->addFnAttr(Attribute::NoInline);describe(m,*f,slots,cursorType);return f;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);
 if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("xas_find_marked");if(!source || source->arg_size()!=3)return 4;
 StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 auto *cursorType=cast<DIType>(source->getSubprogram()->getType()->getTypeArray()[1]);
 auto *selected=source;unsigned slots=0;
 if(quantum) {
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c),PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"xarray_step",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);
  ValueToValueMapTy map;map[source->getArg(0)]=step->getArg(0);
  for(unsigned n=1;n<3;n++) {auto *value=args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(1),n-1));map[source->getArg(n)]=args.CreateTruncOrBitCast(value,source->getArg(n)->getType());}
  SmallVector<ReturnInst*,8> returns;
  CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);
  args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));
  slots=cut(*m,*step,cursorType,mode!="bpf-naive");selected=quantum>1?group(*m,*step,quantum,slots,cursorType):step;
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
  auto storeHook=m->getOrInsertFunction("proto_store",FunctionType::get(Type::getVoidTy(c),{PointerType::getUnqual(c),Type::getInt64Ty(c),Type::getInt64Ty(c)},false));
  // Observe actual source cursor accesses, excluding generated record spills.
  for(auto &f:*m)if(!f.isDeclaration()) {
   SmallVector<Instruction*,16> accesses;
   for(auto &bb:f)for(auto &i:bb)if(i.getMetadata("ebpfos.btf.access")&&(isa<LoadInst>(i)||isa<StoreInst>(i)))accesses.push_back(&i);
   for(auto *i:accesses) {
    Value *value,*pointer;bool write=isa<StoreInst>(i);
    if(auto *load=dyn_cast<LoadInst>(i)){value=load;pointer=load->getPointerOperand();}else{auto *store=cast<StoreInst>(i);value=store->getValueOperand();pointer=store->getPointerOperand();}
    IRBuilder<> at(write?i:i->getNextNode());at.SetCurrentDebugLocation(i->getDebugLoc());
    unsigned width=value->getType()->isPointerTy()?64:value->getType()->getIntegerBitWidth();
    value=value->getType()->isPointerTy()?at.CreatePtrToInt(value,at.getInt64Ty()):at.CreateZExtOrBitCast(value,at.getInt64Ty());
    at.CreateCall(write?storeHook:after,{pointer,value,at.getInt64(width)});
   }
  }
  if(quantum){if(!source->use_empty())return 12;source->eraseFromParent();}
  std::string prefix=quantum?"saved_xarray_"+std::to_string(quantum):"saved_xarray_original";
  for(auto &f:*m)if(!f.isDeclaration())f.setName(&f==selected?prefix:prefix+"_"+f.getName().str());
 } else if(mode=="bpf" || mode=="bpf-naive") {
  if(quantum) {
   auto *entry=m->getFunction("__wk_load_test");if(!entry)return 6;
   SmallVector<CallInst*,4> calls;for(auto &bb:*entry)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==source)calls.push_back(call);
   if(calls.size()!=1)return 7;
   auto *type=ArrayType::get(Type::getInt64Ty(c),slots);
   auto *state=new GlobalVariable(*m,type,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(type),"continuation");
   auto *old=calls[0];IRBuilder<> b(old);b.SetCurrentDebugLocation(old->getDebugLoc());
   for(unsigned i=1;i<3;i++) {auto *value=b.CreateZExtOrBitCast(old->getArgOperand(i),b.getInt64Ty());b.CreateStore(value,b.CreateConstGEP1_64(b.getInt64Ty(),state,i-1));}
   auto *value=b.CreateCall(selected,{old->getArgOperand(0),state});old->replaceAllUsesWith(b.CreateIntToPtr(value,old->getType()));old->eraseFromParent();
   if(!source->use_empty())return 13;source->eraseFromParent();
  }
 } else return 8;
 std::error_code layoutError;raw_fd_ostream layout(std::string(argv[4])+".layout.csv",layoutError);if(layoutError)return 14;
 layout<<"type,field,offset,size\n";
 for(auto [name,fields]:{std::pair<const char*,std::vector<unsigned>>{"struct.xa_state",{0,1,4,6}}, {"struct.xarray",{1,2}}, {"struct.xa_node",{0,1,4,7,8}}}) {
  auto *type=StructType::getTypeByName(c,name);if(!type)return 15;auto *record=m->getDataLayout().getStructLayout(type);
  for(auto field:fields)layout<<name<<","<<field<<","<<record->getElementOffset(field)<<","<<record->getSizeInBytes()<<"\n";
 }
 if(verifyModule(*m,&errs()))return 9;
 std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 10;WriteBitcodeToFile(*m,out);
}
