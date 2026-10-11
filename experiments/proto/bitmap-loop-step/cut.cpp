// SPDX-License-Identifier: GPL-2.0-only
// Cut one single-block loop at its backedge; carry its two scalar PHIs.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;

static DISubprogram *describe(Module &m,Function &f,DIType *tail) {
 DIBuilder di(m);auto *file=di.createFile("bitmap-loop-step", ".");
 di.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM loop-cut prototype",false,"",0);
 auto *u32=di.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *u64=di.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto *type=di.createSubroutineType(di.getOrCreateTypeArray({u64,u32,tail,u32,u32}));
 auto *sp=di.createFunction(file,f.getName(),f.getName(),file,1,type,1,
                            DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 const char *names[]={"bits","scalar_tail","word_index","sum"};
 DIType *types[]={u32,tail,u32,u32};
 for(unsigned i=0;i<4;i++) {
  f.getArg(i)->setName(names[i]);di.createParameterVariable(sp,names[i],i+1,file,1,types[i],true);
 }
 f.setSubprogram(sp);di.finalize();return sp;
}
static void cleanDebug(Function &f) {
 // Its new four-argument ABI has its own retained debug/BTF description.
 // Original instruction locations are retained in the saved input, not reused
 // as stale source formal arguments on the newly described step.
 SmallVector<Instruction*,32> erase;
 for(auto &bb:f)for(auto &i:bb) {
  if(isa<DbgInfoIntrinsic>(i))erase.push_back(&i);
  else i.setDebugLoc(DebugLoc());
 }
 for(auto *i:erase)i->eraseFromParent();
}
static Value *encode(IRBuilder<> &b,Value *index,Value *sum,bool done) {
 auto *low=b.CreateZExt(sum,b.getInt64Ty());
 if(done)return b.CreateOr(low,b.getInt64(1ULL<<63));
 return b.CreateOr(low,b.CreateShl(index,b.getInt64(32)));
}
static Function *cut(Module &m,Function &source,DIType *tail) {
 auto &c=m.getContext();auto *u32=Type::getInt32Ty(c);auto *u64=Type::getInt64Ty(c);
 auto *type=FunctionType::get(u64,{u32,source.getArg(1)->getType(),u32,u32},false);
 auto *f=Function::Create(type,GlobalValue::ExternalLinkage,"bitmap_step",m);
 ValueToValueMapTy map;map[source.getArg(0)]=f->getArg(0);map[source.getArg(1)]=f->getArg(1);
 SmallVector<ReturnInst*,4> returns;
 CloneFunctionInto(f,&source,map,CloneFunctionChangeType::LocalChangesOnly,returns);
 cleanDebug(*f);describe(m,*f,tail);
 DominatorTree dom(*f);LoopInfo loops(dom);
 if(loops.getLoopsInPreorder().size()!=1 || (*loops.begin())->getNumBlocks()!=1)report_fatal_error("Expected one single-block loop");
 auto *loop=*loops.begin();auto *header=loop->getHeader();auto *pre=loop->getLoopPreheader();
 auto *branch=dyn_cast<BranchInst>(header->getTerminator());
 if(!pre || !branch || !branch->isConditional())report_fatal_error("Unsupported loop entry/latch");
 unsigned back=branch->getSuccessor(0)==header?0:branch->getSuccessor(1)==header?1:2;
 if(back==2)report_fatal_error("Expected a header backedge");
 PHINode *index=nullptr,*sum=nullptr;
 for(auto &phi:header->phis()) {
  if(phi.getType()==u64 && !index)index=&phi;
  else if(phi.getType()==u32 && !sum)sum=&phi;
  else report_fatal_error("Unsupported loop PHI");
 }
 if(!index || !sum || index->getNumIncomingValues()!=2 || sum->getNumIncomingValues()!=2)
  report_fatal_error("Expected index and accumulator PHIs");
 auto *advance=dyn_cast<BinaryOperator>(index->getIncomingValueForBlock(header));
 auto *total=sum->getIncomingValueForBlock(header);
 if(!advance || advance->getOpcode()!=Instruction::Add || advance->getOperand(0)!=index ||
    !isa<ConstantInt>(advance->getOperand(1)) || !cast<ConstantInt>(advance->getOperand(1))->isOne())
  report_fatal_error("Expected unit index advance");
 IRBuilder<> entry(pre->getTerminator());auto *resume=entry.CreateZExt(f->getArg(2),u64,"resume.index");
 index->replaceAllUsesWith(resume);index->eraseFromParent();
 sum->replaceAllUsesWith(f->getArg(3));sum->eraseFromParent();
 // uint32 -> uint64 + 1 remains within signed/unsigned 64-bit arithmetic.
 auto *pending=BasicBlock::Create(c,"pending",f);IRBuilder<> b(pending);
 b.CreateRet(encode(b,advance,total,false));branch->setSuccessor(back,pending);
 // Every original completion keeps its exact i32 source result.
 for(auto *ret:returns) {
  IRBuilder<> at(ret);at.CreateRet(encode(at,nullptr,ret->getReturnValue(),true));ret->eraseFromParent();
 }
 f->addFnAttr(Attribute::NoInline);
 for(auto &bb:*f)for(auto &i:bb) {
  i.setDebugLoc(DILocation::get(c,1,1,f->getSubprogram()));
  i.setMetadata(LLVMContext::MD_loop,nullptr);
 }
 // Removing the backedge leaves both source exits, including last-word masking.
 DominatorTree after(*f);LoopInfo remaining(after);
 if(!remaining.empty())report_fatal_error("Cut retained a loop");
 return f;
}
static Function *group(Module &m,Function &step,DIType *tail,unsigned quantum) {
 auto &c=m.getContext();auto *f=Function::Create(step.getFunctionType(),GlobalValue::ExternalLinkage,
   "bitmap_group_"+Twine(quantum),m);f->addFnAttr(Attribute::NoInline);describe(m,*f,tail);
 auto *bb=BasicBlock::Create(c,"entry",f);IRBuilder<> b(bb);
 b.SetCurrentDebugLocation(DILocation::get(c,1,1,f->getSubprogram()));
 Value *index=f->getArg(2),*sum=f->getArg(3);
 for(unsigned i=0;i<quantum;i++) {
  auto *result=b.CreateCall(&step,{f->getArg(0),f->getArg(1),index,sum});
  if(i+1==quantum){b.CreateRet(result);break;}
  auto *done=BasicBlock::Create(c,"complete",f);auto *next=BasicBlock::Create(c,"next",f);
  b.CreateCondBr(b.CreateICmpNE(b.CreateAnd(result,b.getInt64(1ULL<<63)),b.getInt64(0)),done,next);
  b.SetInsertPoint(done);b.CreateRet(result);b.SetInsertPoint(next);
  index=b.CreateTrunc(b.CreateLShr(result,b.getInt64(32)),b.getInt32Ty());
  sum=b.CreateTrunc(result,b.getInt32Ty());
 }
 return f;
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext c;SMDiagnostic diagnostic;auto m=parseIRFile(argv[1],diagnostic,c);
 if(!m){diagnostic.print(argv[0],errs());return 3;}
 auto *source=m->getFunction("__bitmap_weight");if(!source || source->arg_size()!=2)return 4;
 StringRef mode(argv[2]);unsigned quantum=0;
 if(StringRef(argv[3]).getAsInteger(10,quantum) || (quantum!=0 && quantum!=1 && quantum!=4 && quantum!=16))return 5;
 auto *tail=cast<DIType>(source->getSubprogram()->getType()->getTypeArray()[2]);
 Function *selected=source;
 if(quantum) {
  auto *step=cut(*m,*source,tail);selected=quantum==1?step:group(*m,*step,tail,quantum);
  if(auto *entry=m->getFunction("__wk_load_test")) {
   SmallVector<CallInst*,2> calls;
   for(auto &bb:*entry)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==source)calls.push_back(call);
   if(calls.size()!=1)return 6;
   // The step's independent check receives unconstrained scalar arguments.
   // These loads also keep the entry from specializing its resume operands.
   auto *idx=new GlobalVariable(*m,Type::getInt32Ty(c),false,GlobalValue::ExternalLinkage,
                               ConstantInt::get(Type::getInt32Ty(c),0),"resume_index");
   auto *sum=new GlobalVariable(*m,Type::getInt32Ty(c),false,GlobalValue::ExternalLinkage,
                               ConstantInt::get(Type::getInt32Ty(c),0),"resume_sum");
   auto *old=calls[0];IRBuilder<> b(old);b.SetCurrentDebugLocation(old->getDebugLoc());auto *i=b.CreateLoad(b.getInt32Ty(),idx);i->setVolatile(true);
   auto *s=b.CreateLoad(b.getInt32Ty(),sum);s->setVolatile(true);
   auto *value=b.CreateCall(selected,{old->getArgOperand(0),old->getArgOperand(1),i,s});
   old->replaceAllUsesWith(b.CreateTrunc(value,b.getInt32Ty()));old->eraseFromParent();
  }
  if(!source->use_empty())return 7;source->eraseFromParent();
 }
 if(mode=="native") {
  std::string prefix=quantum?"saved_bitmap_"+std::to_string(quantum):"saved_bitmap_original";
  for(auto &f:*m)if(!f.isDeclaration())f.setName(&f==selected?prefix:prefix+"_"+f.getName().str());
 } else if(mode!="bpf")return 8;
 if(verifyModule(*m,&errs()))return 9;
 outs()<<"quantum,source_loops,step_loops,scalar_state_bytes\n"<<quantum<<",1,"<<(quantum?0:1)<<","<<(quantum?8:0)<<"\n";
 std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 10;WriteBitcodeToFile(*m,out);
}
