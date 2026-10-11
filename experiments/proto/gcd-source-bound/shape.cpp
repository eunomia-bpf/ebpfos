// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic only: freeze one source branch, outline scalar shift-count slices,
// and unfold a loop using a manually established source bound.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/LoopUtils.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
static unsigned outline(Module &m,Function &f) {
 SmallVector<Instruction*,8> shifts;
 for(auto &bb:f)for(auto &i:bb)if(i.getOpcode()==Instruction::LShr && !isa<Constant>(i.getOperand(1)))shifts.push_back(&i);
 unsigned number=0;
 for(auto *shift:shifts) {
  SmallPtrSet<Instruction*,32> nodes;SmallPtrSet<Value*,8> roots;
  std::function<void(Value*)> visit=[&](Value *v) {
   if(isa<Constant>(v))return;
   auto *i=dyn_cast<Instruction>(v);
   if(i && i->getParent()==shift->getParent() &&
     (i->getOpcode()==Instruction::And || i->getOpcode()==Instruction::LShr || i->getOpcode()==Instruction::Add || isa<SelectInst>(i) || isa<ICmpInst>(i))) {
    if(nodes.insert(i).second)for(auto &o:i->operands())visit(o.get());
   }else roots.insert(v);
  };
  visit(shift->getOperand(1));if(nodes.size()<10 || roots.size()!=1)continue;
  auto *input=*roots.begin();auto *type=FunctionType::get(shift->getOperand(1)->getType(),{input->getType()},false);
  auto *helper=Function::Create(type,GlobalValue::ExternalLinkage,"shift_count_"+Twine(number++),m);helper->addFnAttr(Attribute::NoInline);helper->getArg(0)->setName("word");
  DIBuilder di(m);auto *file=di.createFile("gcd-source-bound", ".");di.createCompileUnit(dwarf::DW_LANG_C,file,"scalar slice prototype",false,"",0);
  auto *u64=di.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *sp=di.createFunction(file,helper->getName(),helper->getName(),file,1,di.createSubroutineType(di.getOrCreateTypeArray({u64,u64})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  di.createParameterVariable(sp,"word",1,file,1,u64,true);helper->setSubprogram(sp);di.finalize();
  auto *entry=BasicBlock::Create(m.getContext(),"entry",helper);ValueToValueMapTy map;map[input]=helper->getArg(0);SmallVector<Instruction*,64> ordered;
  for(auto &i:*shift->getParent())if(nodes.contains(&i))ordered.push_back(&i);
  for(auto *i:ordered) {auto *copy=i->clone();copy->insertInto(entry,entry->end());map[i]=copy;RemapInstruction(copy,map,RF_IgnoreMissingLocals|RF_NoModuleLevelChanges);copy->setDebugLoc(DILocation::get(m.getContext(),1,1,sp));}
  IRBuilder<> hb(entry);hb.SetCurrentDebugLocation(DILocation::get(m.getContext(),1,1,sp));hb.CreateRet(MapValue(shift->getOperand(1),map,RF_IgnoreMissingLocals));
  auto *count=shift->getOperand(1);IRBuilder<> b(shift);b.SetCurrentDebugLocation(shift->getDebugLoc());count->replaceAllUsesWith(b.CreateCall(helper,{input}));
  for(auto *i:reverse(ordered))if(i->use_empty())i->eraseFromParent();
 }
 return number;
}
static void unfold(Function &f,unsigned bound) {
 DominatorTree dt(f);LoopInfo li(dt);if(std::distance(li.begin(),li.end())!=1)report_fatal_error("Expected one fast loop");
 auto *loop=*li.begin();formLCSSARecursively(*loop,dt,&li,nullptr);auto *header=loop->getHeader(),*latch=loop->getLoopLatch(),*outside=loop->getLoopPredecessor();
 if(!latch||!outside||!loop->getSubLoops().empty())report_fatal_error("Unsupported loop");
 auto *branch=cast<BranchInst>(latch->getTerminator());unsigned back=branch->getSuccessor(0)==header?0:1;auto *exit=branch->getSuccessor(1-back);
 SmallVector<BasicBlock*,8> blocks(loop->blocks());std::vector<std::unique_ptr<ValueToValueMapTy>> maps;
 for(unsigned i=0;i<bound;i++)maps.push_back(std::make_unique<ValueToValueMapTy>());
 for(auto *bb:blocks){(*maps[0])[bb]=bb;for(auto &i:*bb)(*maps[0])[&i]=&i;}
 for(unsigned i=1;i<bound;i++) {
  for(auto *bb:blocks)(*maps[i])[bb]=CloneBasicBlock(bb,*maps[i],".visit"+Twine(i),&f);
  for(auto *bb:blocks)for(auto &inst:*cast<BasicBlock>((*maps[i])[bb]))RemapInstruction(&inst,*maps[i],RF_IgnoreMissingLocals|RF_NoModuleLevelChanges);
 }
 for(auto *bb:blocks)for(auto *succ:successors(bb))if(!loop->contains(succ))for(auto &phi:succ->phis()) {
  Value *v=phi.getIncomingValueForBlock(bb);for(unsigned i=1;i<bound;i++)phi.addIncoming(MapValue(v,*maps[i],RF_IgnoreMissingLocals),cast<BasicBlock>((*maps[i])[bb]));
 }
 for(auto &phi:header->phis()) {
  Value *carried=phi.getIncomingValueForBlock(latch);
  for(unsigned i=1;i<bound;i++) {
   auto *copy=cast<PHINode>((*maps[i])[&phi]);copy->removeIncomingValue(outside,false);
   int j=copy->getBasicBlockIndex(cast<BasicBlock>((*maps[i])[latch]));copy->setIncomingBlock(j,cast<BasicBlock>((*maps[i-1])[latch]));copy->setIncomingValue(j,MapValue(carried,*maps[i-1],RF_IgnoreMissingLocals));
  }
  phi.removeIncomingValue(latch,false);
 }
 for(unsigned i=0;i<bound;i++) {
  auto *br=cast<BranchInst>(cast<BasicBlock>((*maps[i])[latch])->getTerminator());
  if(i+1<bound)br->setSuccessor(back,cast<BasicBlock>((*maps[i+1])[header]));
  else {auto *newbranch=BranchInst::Create(exit,br);newbranch->setDebugLoc(br->getDebugLoc());br->eraseFromParent();}
 }
}
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 3;}
 auto *f=m->getFunction("gcd");if(!f)return 4;unsigned shape=0;StringRef(argv[2]).getAsInteger(10,shape);bool native=StringRef(argv[3])=="native";unsigned bound=0;StringRef(argv[4]).getAsInteger(10,bound);
 if(shape) {
  auto *key=m->getGlobalVariable("efficient_ffs_key");if(!key)return 5;SmallVector<LoadInst*,2> loads;
  for(auto &bb:*f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->getPointerOperand()==key)loads.push_back(load);
  if(loads.size()!=1)return 6;
  auto *test=dyn_cast<ICmpInst>(*loads[0]->user_begin());if(!test || test->getPredicate()!=ICmpInst::ICMP_SGT || !isa<ConstantInt>(test->getOperand(1)) || !cast<ConstantInt>(test->getOperand(1))->isZero())return 7;
  test->replaceAllUsesWith(ConstantInt::getTrue(c));test->eraseFromParent();loads[0]->eraseFromParent();
  // Fold only that conditional and its unreachable alternative, not source arithmetic.
  for(auto &bb:*f)ConstantFoldTerminator(&bb,true);removeUnreachableBlocks(*f);
 }
 unsigned helpers=(shape==3||shape==4)?outline(*m,*f):0;
 if(shape==2||shape==4||shape==5)unfold(*f,bound);
 DominatorTree dt(*f);LoopInfo li(dt);
 outs()<<"shape,bound,helpers,loops,blocks\n"<<shape<<','<<bound<<','<<helpers<<','<<li.getLoopsInPreorder().size()<<','<<f->size()<<'\n';
 if(native) {
  f->setName("saved_gcd_"+Twine(shape));
  for(auto &g:m->globals())g.setName("native_"+Twine(shape)+"_"+g.getName());
  for(auto &fn:*m)if(!fn.isDeclaration() && &fn!=f)fn.setName("native_"+Twine(shape)+"_"+fn.getName());
 }
 if(verifyModule(*m,&errs()))return 9;
 std::error_code ec;raw_fd_ostream o(argv[5],ec);if(ec)return 10;WriteBitcodeToFile(*m,o);
}
