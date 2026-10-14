// SPDX-License-Identifier: GPL-2.0-only
// The already measured local SSA load forwarding; allow the selected finite loop.
#include <map>
static bool needsIncoming(BasicBlock *start,Value *cell) {
 SmallVector<BasicBlock*,32> work{start};SmallPtrSet<BasicBlock*,32> seen;
 while(!work.empty()) {auto *bb=work.pop_back_val();if(!seen.insert(bb).second)continue;bool defined=false;
  for(auto &i:*bb){if(auto *l=dyn_cast<LoadInst>(&i);l && l->getPointerOperand()==cell)return true;if(auto *s=dyn_cast<StoreInst>(&i);s && s->getPointerOperand()==cell){defined=true;break;}}
  if(!defined)for(auto *next:successors(bb))work.push_back(next);
 }return false;
}
static void localSpillValues(Module &m,Function &f,unsigned slots,unsigned expectedLoops) {
 struct Cell {GetElementPtrInst *address;AllocaInst *local;SmallVector<Instruction*,16> uses;};std::map<unsigned,Cell> cells;SwitchInst *dispatch=nullptr;
 for(auto &bb:f)for(auto &i:bb){
  if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1));index && index->getZExtValue()>=6)cells[index->getZExtValue()]={g,nullptr,{}};
  if(auto *sw=dyn_cast<SwitchInst>(&i);sw && bb.getName()=="resume.dispatch")dispatch=sw;
 }
 if(!dispatch || cells.size()!=slots-6)report_fatal_error("Missing generated spill fields");
 SmallVector<std::pair<ConstantInt*,BasicBlock*>,8> entries;for(auto arm:dispatch->cases())entries.push_back({arm.getCaseValue(),arm.getCaseSuccessor()});
 std::map<unsigned,uint64_t> masks;for(auto &[slot,cell]:cells){
  for(auto *user:cell.address->users()){
   auto *i=dyn_cast<Instruction>(user);auto *l=dyn_cast_or_null<LoadInst>(i);auto *s=dyn_cast_or_null<StoreInst>(i);
   if(!i || !(l && l->getPointerOperand()==cell.address && l->getType()->isIntegerTy(64) && !l->isVolatile() && !l->isAtomic()) && !(s && s->getPointerOperand()==cell.address && s->getValueOperand()->getType()->isIntegerTy(64) && !s->isVolatile() && !s->isAtomic()))report_fatal_error("Generated cell escapes or has observable access semantics");
   cell.uses.push_back(i);
  }
  for(auto [phase,start]:entries){auto n=phase->getZExtValue();if(n>=64)report_fatal_error("Too many phases");if(needsIncoming(start,cell.address))masks[slot]|=uint64_t(1)<<n;}
  IRBuilder<> b(&*f.getEntryBlock().getFirstInsertionPt());cell.local=b.CreateAlloca(b.getInt64Ty(),nullptr,"step.value");
 }
 for(auto [phase,start]:entries){auto n=phase->getZExtValue();bool needed=false;for(auto [slot,mask]:masks)needed|=bool(mask&(uint64_t(1)<<n));if(!needed)continue;
  auto *reload=BasicBlock::Create(m.getContext(),"reload.phase."+Twine(n),&f,start);IRBuilder<> b(reload);
  for(auto &[slot,cell]:cells)if(masks[slot]&(uint64_t(1)<<n)){b.CreateStore(b.CreateLoad(b.getInt64Ty(),cell.address),cell.local);outs()<<"incoming_cell,"<<n<<","<<slot<<"\n";}
  b.CreateBr(start);for(auto arm:dispatch->cases())if(arm.getCaseValue()==phase)arm.setSuccessor(reload);
 }
 unsigned reads=0,writes=0;SmallVector<AllocaInst*,32> locals;
 for(auto &[slot,cell]:cells){locals.push_back(cell.local);for(auto *i:cell.uses){IRBuilder<> b(i);
  if(auto *load=dyn_cast<LoadInst>(i)){auto *value=b.CreateLoad(b.getInt64Ty(),cell.local);load->replaceAllUsesWith(value);load->eraseFromParent();reads++;}
  else {auto *store=cast<StoreInst>(i);b.CreateStore(store->getValueOperand(),cell.local);writes++;}
 }outs()<<"local_cell,"<<slot<<","<<masks[slot]<<"\n";}
 DominatorTree dom(f);PromoteMemToReg(locals,dom);clearDebug(f);describe(m,f,slots);
 if(verifyFunction(f,&errs()))report_fatal_error("Invalid local spill values");DominatorTree after(f);LoopInfo remaining(after);if(remaining.getLoopsInPreorder().size()!=expectedLoops)report_fatal_error("Unexpected source loop count after promotion");
 outs()<<"local_values,original_record_reads,"<<reads<<",retained_record_stores,"<<writes<<",record_words,"<<slots<<"\n";
}
