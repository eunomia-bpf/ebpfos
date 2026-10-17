// SPDX-License-Identifier: GPL-2.0-only
// Compiler-private cells are observed only through the source's value widths.
#pragma once
static std::map<unsigned,unsigned> removeNormalization(Function &f,bool remove) {
 std::map<unsigned,std::vector<GetElementPtrInst*>> cells;
 std::map<Value*,unsigned> slots;
 for(auto &bb:f)for(auto &i:bb)if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
  if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1));index && index->getZExtValue()>=6) {
   unsigned slot=index->getZExtValue();cells[slot].push_back(g);slots[g]=slot;
  }
 std::map<unsigned,unsigned> bits;uint64_t byteMask=0;
 outs()<<"cell_observation,physical_slot,observed_bits,loads,stores\n";
 for(auto &[slot,addresses]:cells) {
  unsigned observed=0,loads=0,stores=0;bool ordinary=true;
  for(auto *address:addresses)for(auto *user:address->users()) {
   if(auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==address) {
    loads++;ordinary &= load->isSimple() && load->getType()->isIntegerTy(64);
    for(auto *use:load->users()) {
     auto *trunc=dyn_cast<TruncInst>(use);
     if(!trunc || trunc->getOperand(0)!=load)observed=64;
     else observed=std::max(observed,trunc->getType()->getIntegerBitWidth());
    }
   }else if(auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==address) {
    stores++;ordinary &= store->isSimple() && store->getValueOperand()->getType()->isIntegerTy(64);
   }else report_fatal_error("Observed cell address escapes");
  }
  bits[slot]=ordinary?observed:64;
  if(loads && bits[slot]==8) {
   if(slot>=64)report_fatal_error("Diagnostic byte mask exceeds 64 cells");byteMask|=uint64_t(1)<<slot;
  }
  outs()<<"cell_observation,"<<slot<<","<<bits[slot]<<","<<loads<<","<<stores<<"\n";
 }
 outs()<<"byte_cells_mask,"<<byteMask<<"\n";
 SmallVector<StoreInst*,8> candidates;
 for(auto &bb:f)for(auto &i:bb)if(auto *store=dyn_cast<StoreInst>(&i);store && slots.count(store->getPointerOperand()))
  if(auto *extend=dyn_cast<ZExtInst>(store->getValueOperand());extend && extend->getType()->isIntegerTy(64))
   if(auto *trunc=dyn_cast<TruncInst>(extend->getOperand(0)))
    if(auto *load=dyn_cast<LoadInst>(trunc->getOperand(0));load && slots.count(load->getPointerOperand()))candidates.push_back(store);
 unsigned removed=0;
 outs()<<"normalization_source,normalization_destination,observed_bits,stored_bits,eligible,removed\n";
 for(auto *store:candidates) {
  auto *extend=cast<ZExtInst>(store->getValueOperand());auto *trunc=cast<TruncInst>(extend->getOperand(0));auto *load=cast<LoadInst>(trunc->getOperand(0));
  unsigned from=slots.at(load->getPointerOperand()),to=slots.at(store->getPointerOperand()),width=trunc->getType()->getIntegerBitWidth();
  bool eligible=from==to && bits[to]<=width && load->isSimple() && store->isSimple() && load->getType()->isIntegerTy(64) && load->getParent()==store->getParent();
  if(eligible)for(auto *next=load->getNextNode();next!=store;next=next->getNextNode())if(next->mayWriteToMemory())eligible=false;
  bool erased=remove && eligible;
  outs()<<from<<","<<to<<","<<bits[to]<<","<<width<<","<<eligible<<","<<erased<<"\n";
  if(erased){store->eraseFromParent();RecursivelyDeleteTriviallyDeadInstructions(extend);removed++;}
 }
 outs()<<"normalization_summary,candidates,removed\nnormalization_summary,"<<candidates.size()<<","<<removed<<"\n";
 return bits;
}
