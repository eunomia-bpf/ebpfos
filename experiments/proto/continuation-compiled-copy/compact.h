// SPDX-License-Identifier: GPL-2.0-only
// Keep record cells only if a fresh/resumed path reads before overwriting.
#pragma once
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include <map>

static bool needsIncoming(BasicBlock *start,Value *cell) {
 SmallVector<BasicBlock*,32> work{start};SmallPtrSet<BasicBlock*,32> seen;
 while(!work.empty()) {
  auto *bb=work.pop_back_val();if(!seen.insert(bb).second)continue;bool defined=false;
  for(auto &i:*bb) {
   if(auto *l=dyn_cast<LoadInst>(&i);l && l->getPointerOperand()==cell)return true;
   if(auto *s=dyn_cast<StoreInst>(&i);s && s->getPointerOperand()==cell){defined=true;break;}
  }
  if(!defined)for(auto *next:successors(bb))work.push_back(next);
 }
 return false;
}
static unsigned compactSpills(Module &m,Function &f,unsigned oldSlots) {
 std::map<unsigned,GetElementPtrInst*> cells;SwitchInst *dispatch=nullptr;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
   if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1));index && index->getZExtValue()>=6)cells[index->getZExtValue()]=g;
  if(auto *s=dyn_cast<SwitchInst>(&i);s && bb.getName()=="resume.dispatch")dispatch=s;
 }
 if(!dispatch || cells.size()!=oldSlots-6)report_fatal_error("Cannot identify compiler spill cells");
 SmallVector<std::pair<unsigned,BasicBlock*>,8> entries;
 for(auto item:dispatch->cases())if(!isa<ReturnInst>(item.getCaseSuccessor()->getTerminator()) || item.getCaseSuccessor()->size()>1)
  entries.push_back({unsigned(item.getCaseValue()->getZExtValue()),item.getCaseSuccessor()});
 // Completed phase's block is a single return, and has no spill uses.
 unsigned next=6;SmallVector<AllocaInst*,32> locals;outs()<<"old_slot,needed_phases,new_slot,storage\n";
 for(auto [slot,cell]:cells) {
  uint64_t mask=0;for(auto [phase,header]:entries)if(needsIncoming(header,cell))mask|=uint64_t(1)<<phase;
  if(mask) {
   cell->setOperand(1,ConstantInt::get(Type::getInt64Ty(m.getContext()),next));outs()<<slot<<","<<mask<<","<<next<<",record\n";next++;
  }else {
   // These cells never escape and are always written before any entry reads.
   for(auto *user:cell->users()) {
    if(auto *l=dyn_cast<LoadInst>(user);l && l->getPointerOperand()==cell)continue;
    if(auto *s=dyn_cast<StoreInst>(user);s && s->getPointerOperand()==cell)continue;
    report_fatal_error("Compiler spill cell escapes");
   }
   IRBuilder<> b(&*f.getEntryBlock().getFirstInsertionPt());auto *local=b.CreateAlloca(b.getInt64Ty(),nullptr,"local.spill");cell->replaceAllUsesWith(local);cell->eraseFromParent();locals.push_back(local);outs()<<slot<<",0,,register\n";
  }
 }
 DominatorTree dom(f);PromoteMemToReg(locals,dom);clearDebug(f);describe(m,f,next);
 DominatorTree after(f);LoopInfo loops(after);if(!loops.empty())report_fatal_error("Compaction introduced a loop");
 outs()<<"record_layout,old_slots,old_bytes,new_slots,new_bytes,promoted_cells\nrecord_layout,"<<oldSlots<<","<<oldSlots*8<<","<<next<<","<<next*8<<","<<locals.size()<<"\n";
 return next;
}
