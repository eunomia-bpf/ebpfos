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
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
struct StoredField {unsigned offset,bits,sourceBits;bool pointer;};
static DenseMap<Function*,SmallVector<std::pair<unsigned,bool>,32>> carriedWidths;
static DenseMap<Function*,SmallVector<StoredField,64>> storedLayouts;
static void describe(Module &m,Function &f,unsigned slots) {
 DIBuilder d(m);auto *file=d.createFile("integer-parser-verified-steps", ".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM saved-function backedge cut",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 SmallVector<Metadata*,64> fields;
 if(storedLayouts.count(&f)){
  unsigned n=0;for(auto field:storedLayouts.lookup(&f)){auto *type=d.createBasicType(("unsigned "+Twine(field.bits)+" bit scalar").str(),field.bits,dwarf::DW_ATE_unsigned);fields.push_back(d.createMemberType(file,("slot"+Twine(n++)).str(),file,1,field.bits,field.bits,field.offset*8,DINode::FlagZero,type));}
 }else for(unsigned i=0;i<slots;i++)fields.push_back(d.createMemberType(file,("slot"+Twine(i)).str(),file,1,64,64,i*64,DINode::FlagZero,u64));
 auto *state=d.createStructType(file,"parser_state",file,1,slots*64,64,DINode::FlagZero,nullptr,d.getOrCreateArray(fields));
 auto *pointer=d.createPointerType(state,64);
 unsigned outputBits=f.hasFnAttribute("prototype.output.bits")?std::stoul(f.getFnAttribute("prototype.output.bits").getValueAsString().str()):64;
 auto *outType=d.createBasicType("source output",outputBits,dwarf::DW_ATE_unsigned);
 auto *outputField=d.createMemberType(file,"value",file,1,outputBits,outputBits,0,DINode::FlagZero,outType);
 auto *output=d.createStructType(file,"parser_output",file,1,outputBits,outputBits,DINode::FlagZero,nullptr,d.getOrCreateArray({outputField}));auto *outPointer=d.createPointerType(output,64);
 SmallVector<Metadata*,4> args={u64,pointer};if(f.arg_size()==2)args.push_back(outPointer);
 auto *type=d.createSubroutineType(d.getOrCreateTypeArray(args));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f.setSubprogram(sp);f.getArg(0)->setName("state");
 d.createParameterVariable(sp,"state",1,file,1,pointer,true);if(f.arg_size()==2)d.createParameterVariable(sp,"output",2,file,1,outPointer,true);
 d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void clearDebug(Function &f) {
 SmallVector<Instruction*,32> remove;
 for(auto &bb:f)for(auto &i:bb) {if(isa<DbgInfoIntrinsic>(i))remove.push_back(&i);else {i.setDebugLoc({});i.setMetadata(LLVMContext::MD_loop,nullptr);}}
 for(auto *i:remove)i->eraseFromParent();f.setSubprogram(nullptr);
}
static unsigned cut(Module &m,Function &f,unsigned argumentWords=0,ArrayRef<std::pair<BasicBlock*,BasicBlock*>> returnsToCut={}) {
 clearDebug(f);auto &c=m.getContext();DominatorTree dom(f);LoopInfo loops(dom);
 unsigned loopCount=loops.getLoopsInPreorder().size();
 if(!loopCount)report_fatal_error("No source loop to cut");
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> edges;SmallVector<BasicBlock*,4> headers;
 for(auto *loop:loops.getLoopsInPreorder()) {
  headers.push_back(loop->getHeader());SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 for(auto edge:returnsToCut){edges.push_back(edge);if(!is_contained(headers,edge.second))headers.push_back(edge.second);}
 SmallPtrSet<Instruction*,32> recordAddresses;
 for(auto &bb:f)for(auto &i:bb)if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->hasAllConstantIndices() && getUnderlyingObject(g)==f.getArg(0))recordAddresses.insert(g);
 // Demote all values used outside their defining block, including exit values.
 // Edge stores for PHIs must execute before a pending return, not on resumption.
 auto *originalEntry=&f.getEntryBlock();auto *anchor=originalEntry->getTerminator();
 SmallVector<Instruction*,64> values;SmallVector<PHINode*,16> phis;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *phi=dyn_cast<PHINode>(&i))phis.push_back(phi);
  else if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i) && !recordAddresses.count(&i)) {
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
   if(cross)values.push_back(&i);
  }
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 for(auto *phi:phis)DemotePHIToStack(phi,anchor);
 // Demoting a PHI inserts a load at its header. A nested header can resume
 // without traversing that outer header, so spill its cross-block users too.
 values.clear();
 for(auto &bb:f)for(auto &i:bb)if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i) && !recordAddresses.count(&i)) {
  bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
  if(cross)values.push_back(&i);
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 SmallVector<AllocaInst*,64> spills;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))spills.push_back(a);
 unsigned slots=6+argumentWords+spills.size(); // a, b, phase, answer, then full-width SSA slots
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,originalEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,originalEntry);
 auto *nullState=BasicBlock::Create(c,"null.state",&f);IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 auto *missing=guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(PointerType::getUnqual(c)));
 if(f.arg_size()==2)missing=guard.CreateOr(missing,guard.CreateICmpEQ(f.getArg(1),ConstantPointerNull::get(PointerType::getUnqual(c))));
 guard.CreateCondBr(missing,nullState,dispatchBlock);
 IRBuilder<> b(dispatchBlock);
 // Record addresses are pure constant expressions of the current record base.
 // Rebuild their dominance at the dispatcher instead of carrying integer addresses.
 SmallPtrSet<Instruction*,32> moved;
 std::function<void(Instruction*)> hoist=[&](Instruction *i){if(!moved.insert(i).second)return;for(auto &operand:i->operands())if(auto *dependency=dyn_cast<Instruction>(operand.get());dependency && recordAddresses.count(dependency))hoist(dependency);i->moveBefore(*dispatchBlock,dispatchBlock->end());};
 for(auto *i:recordAddresses)hoist(i);
 outs()<<"record_addresses,"<<recordAddresses.size()<<"\n";
 SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),i,"state.slot"));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();
  carriedWidths[&f].push_back({type->isPointerTy()?64:type->getIntegerBitWidth(),type->isPointerTy()});
  if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> uses;for(auto *user:a->users())uses.push_back(cast<Instruction>(user));
  for(auto *use:uses) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {
    Value *value=at.CreateLoad(at.getInt64Ty(),fields[6+argumentWords+n]);
    if(type->isPointerTy())value=at.CreateIntToPtr(value,type);
    else if(type!=at.getInt64Ty())value=at.CreateTrunc(value,type);
    load->replaceAllUsesWith(value);load->eraseFromParent();
   } else if(auto *store=dyn_cast<StoreInst>(use)) {
    Value *value=store->getValueOperand();
    if(type->isPointerTy())value=at.CreatePtrToInt(value,at.getInt64Ty());
    else if(type!=at.getInt64Ty())value=at.CreateZExt(value,at.getInt64Ty());
    at.CreateStore(value,fields[6+argumentWords+n]);store->eraseFromParent();
   } else report_fatal_error("Unexpected spill user");
  }
  a->eraseFromParent();
 }
 auto *complete=BasicBlock::Create(c,"already.complete",&f);IRBuilder<> done(complete);done.CreateRet(done.getInt64(1));
 auto *invalid=BasicBlock::Create(c,"invalid.phase",&f);IRBuilder<> bad(invalid);bad.CreateRet(bad.getInt64(2));
 auto *phase=b.CreateLoad(b.getInt64Ty(),fields[4]);auto *dispatch=b.CreateSwitch(phase,invalid,headers.size()+2);
 dispatch->addCase(b.getInt64(0),originalEntry);dispatch->addCase(b.getInt64(headers.size()+1),complete);
 for(unsigned n=0;n<headers.size();n++)dispatch->addCase(b.getInt64(n+1),headers[n]);
 for(auto [latch,header]:edges) {
  auto *pending=BasicBlock::Create(c,"pending",&f);IRBuilder<> at(pending);
  unsigned phase=1;while(headers[phase-1]!=header)++phase;
  at.CreateStore(at.getInt64(phase),fields[4]);at.CreateRet(at.getInt64(0));
  auto *term=latch->getTerminator();for(unsigned i=0;i<term->getNumSuccessors();i++)if(term->getSuccessor(i)==header)term->setSuccessor(i,pending);
 }
 SmallVector<ReturnInst*,8> returns;
 for(auto &bb:f)if(&bb!=complete && &bb!=invalid && &bb!=nullState && !bb.getName().starts_with("pending"))if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))returns.push_back(ret);
 for(auto *ret:returns) {IRBuilder<> at(ret);at.CreateStore(at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()),fields[5]);at.CreateStore(at.getInt64(headers.size()+1),fields[4]);ret->setOperand(0,at.getInt64(1));}
 // The source's readonly tail is now a writable continuation record.
 f.setMetadata("ebpfos.source.value-abi",nullptr);f.removeFnAttr("ebpfos.scalar-tail");
 f.removeFnAttr(Attribute::Memory);f.getArg(0)->removeAttr(Attribute::ReadOnly);f.getArg(0)->removeAttr(Attribute::NoCapture);
 f.addFnAttr(Attribute::NoInline);describe(m,f,slots);
 DominatorTree after(f);LoopInfo remaining(after);if(!remaining.empty())report_fatal_error("A backedge remains");
 outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n"<<slots<<","<<slots*8<<","<<loopCount<<",0,"<<edges.size()<<","<<spills.size()<<"\n";
 for(unsigned i=0;i<headers.size();i++)outs()<<"phase,"<<i+1<<","<<headers[i]->getName()<<"\n";
 return slots;
}
static Function *group(Module &m,Function &step,unsigned quantum,unsigned slots,StringRef name="") {
 auto *f=Function::Create(step.getFunctionType(),GlobalValue::ExternalLinkage,name.empty()?("parser_group_"+Twine(quantum)).str():name.str(),m);
 auto *bb=BasicBlock::Create(m.getContext(),"entry",f);IRBuilder<> b(bb);
 for(unsigned i=0;i<quantum;i++) {
  SmallVector<Value*,4> args;for(auto &arg:f->args())args.push_back(&arg);auto *status=b.CreateCall(&step,args);
  if(i+1==quantum){b.CreateRet(status);break;}
  auto *done=BasicBlock::Create(m.getContext(),"complete",f);auto *next=BasicBlock::Create(m.getContext(),"next",f);
  b.CreateCondBr(b.CreateICmpNE(status,b.getInt64(0)),done,next);b.SetInsertPoint(done);b.CreateRet(status);b.SetInsertPoint(next);
 }
 f->addFnAttr(Attribute::NoInline);if(step.hasFnAttribute("prototype.output.bits"))f->addFnAttr("prototype.output.bits",step.getFnAttribute("prototype.output.bits").getValueAsString());describe(m,*f,slots);return f;
}

static void scalarDebug(Module &m,Function &f,bool entry) {
 DIBuilder d(m);auto *file=d.createFile("integer-parser-verified-steps", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"prototype entry/read transport",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);auto *result=d.createBasicType(entry?"unsigned int":"unsigned char",entry?32:8,dwarf::DW_ATE_unsigned);
 DIType *argument=entry?static_cast<DIType*>(d.createPointerType(nullptr,64)):static_cast<DIType*>(u64);
 auto flags=DISubprogram::SPFlagDefinition;if(!entry)flags|=DISubprogram::SPFlagLocalToUnit;
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray({result,argument})),1,DINode::FlagPrototyped,flags);
 f.setSubprogram(sp);f.getArg(0)->setName(entry?"ctx":"address");d.createParameterVariable(sp,entry?"ctx":"address",1,file,1,argument,true);d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void lowerReads(Module &m,Function &f,GlobalVariable &storage,unsigned slots) {
 auto &c=m.getContext();auto *helper=Function::Create(FunctionType::get(Type::getInt8Ty(c),{Type::getInt64Ty(c)},false),GlobalValue::InternalLinkage,"parser_read_byte",m);
 auto *entry=BasicBlock::Create(c,"read",helper);IRBuilder<> b(entry);auto *byte=b.CreateAlloca(b.getInt8Ty());b.CreateStore(b.getInt8(0),byte);
 auto *proto=FunctionType::get(b.getInt64Ty(),{b.getPtrTy(),b.getInt32Ty(),b.getPtrTy()},false);
 auto *status=b.CreateCall(proto,ConstantExpr::getIntToPtr(b.getInt64(113),b.getPtrTy()),{byte,b.getInt32(1),b.CreateIntToPtr(helper->getArg(0),b.getPtrTy())});
 auto *bad=BasicBlock::Create(c,"read.error",helper),*done=BasicBlock::Create(c,"done",helper);
 b.CreateCondBr(b.CreateICmpNE(status,b.getInt64(0)),bad,done);b.SetInsertPoint(bad);
 b.CreateAtomicRMW(AtomicRMWInst::Add,b.CreateConstGEP1_64(b.getInt64Ty(),&storage,slots+512),b.getInt64(1),MaybeAlign(8),AtomicOrdering::SequentiallyConsistent);b.CreateBr(done);
 b.SetInsertPoint(done);b.CreateRet(b.CreateLoad(b.getInt8Ty(),byte));helper->addFnAttr(Attribute::AlwaysInline);scalarDebug(m,*helper,false);
 SmallVector<LoadInst*,8> reads;for(auto &bb:f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i);l && l->getType()->isIntegerTy(8))reads.push_back(l);
 for(auto *l:reads) {IRBuilder<> at(l);auto *value=at.CreateCall(helper,{at.CreatePtrToInt(l->getPointerOperand(),at.getInt64Ty())});l->replaceAllUsesWith(value);l->eraseFromParent();}
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("_parse_integer_limit");if(!source || source->arg_size()!=4)return 4;
 clearDebug(*source);StringRef mode(argv[2]);unsigned quantum;if(StringRef(argv[3]).getAsInteger(10,quantum))return 5;
 if(mode=="native") {
  source->setName("parser_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setMetadata("ebpfos.source.value-abi",nullptr);
 } else if(mode=="bpf") {
  auto *step=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,quantum?"parser_step":"parser_original",*m);
  auto *capture=BasicBlock::Create(c,"capture.arguments",step);IRBuilder<> args(capture);ValueToValueMapTy map;
  map[source->getArg(0)]=args.CreateIntToPtr(args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),1)),args.getPtrTy());
  map[source->getArg(1)]=args.CreateTrunc(args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),2)),args.getInt32Ty());
  map[source->getArg(2)]=step->getArg(0);
  map[source->getArg(3)]=args.CreateLoad(args.getInt64Ty(),args.CreateConstGEP1_64(args.getInt64Ty(),step->getArg(0),3));
  SmallVector<ReturnInst*,8> returns;CloneFunctionInto(step,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);args.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));step->setAttributes(AttributeList());clearDebug(*step);
  unsigned slots=6;
  if(quantum)slots=cut(*m,*step);
  else {
   auto *first=&step->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",step,first);IRBuilder<> b(guard);auto *bad=BasicBlock::Create(c,"null.record",step);
   b.CreateCondBr(b.CreateICmpEQ(step->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()),at.CreateConstGEP1_64(at.getInt64Ty(),step->getArg(0),5));ret->setOperand(0,at.getInt64(1));}
   step->setMetadata("ebpfos.source.value-abi",nullptr);step->removeFnAttr(Attribute::Memory);describe(*m,*step,slots);
   outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  auto *array=ArrayType::get(Type::getInt64Ty(c),slots+512+1);
  auto *storage=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"parser_storage");
  lowerReads(*m,*step,*storage,slots);
  auto *selected=quantum>1?group(*m,*step,quantum,slots):step;
  if(!source->use_empty())return 8;source->eraseFromParent();
  auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"parser_entry",*m);entry->setSection("tc");
  auto *start=BasicBlock::Create(c,"entry",entry);IRBuilder<> b(start);auto *record=b.CreateConstGEP1_64(b.getInt64Ty(),storage,0);
  auto *input=b.CreateConstGEP1_64(b.getInt64Ty(),storage,slots);b.CreateStore(b.CreatePtrToInt(input,b.getInt64Ty()),b.CreateConstGEP1_64(b.getInt64Ty(),record,1));
  b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{record}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"parser_license");lic->setSection("license");
 } else return 9;
 if(verifyModule(*m,&errs()))return 10;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 11;WriteBitcodeToFile(*m,out);return 0;
}
