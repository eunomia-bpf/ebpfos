// SPDX-License-Identifier: GPL-2.0-only
// Interference includes ordinary execution and return-to-resume transitions.
#pragma once
#include <set>
#include <numeric>

static unsigned shareSpills(Module &m,Function &f,unsigned oldSlots,bool phaseOnly) {
 std::map<unsigned,GetElementPtrInst*> cells;Value *phaseCell=nullptr;SwitchInst *dispatch=nullptr;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
   if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1))) {
    auto slot=unsigned(index->getZExtValue());if(slot==4)phaseCell=g;if(slot>=6)cells[slot]=g;
   }
  if(auto *s=dyn_cast<SwitchInst>(&i);s && bb.getName()=="resume.dispatch")dispatch=s;
 }
 if(!dispatch || !phaseCell || cells.size()!=oldSlots-6)report_fatal_error("Missing generated record cells");
 std::vector<unsigned> slots;std::vector<GetElementPtrInst*> pointers;std::map<Value*,unsigned> ids;
 for(auto [slot,cell]:cells) {
  ids[cell]=slots.size();slots.push_back(slot);pointers.push_back(cell);
  for(auto *user:cell->users()) {
   if(auto *l=dyn_cast<LoadInst>(user);l && l->getPointerOperand()==cell)continue;
   if(auto *s=dyn_cast<StoreInst>(user);s && s->getPointerOperand()==cell)continue;
   report_fatal_error("Shared cell address escapes");
  }
 }
 unsigned count=slots.size();std::map<unsigned,BasicBlock*> entries;
 for(auto item:dispatch->cases())if(!isa<ReturnInst>(item.getCaseSuccessor()->getTerminator()) || item.getCaseSuccessor()->size()>1)
  entries[unsigned(item.getCaseValue()->getZExtValue())]=item.getCaseSuccessor();
 std::map<BasicBlock*,std::vector<BasicBlock*>> edges;std::map<BasicBlock*,unsigned> blockIds;
 for(auto &bb:f) {
  blockIds[&bb]=blockIds.size();for(auto *next:successors(&bb))edges[&bb].push_back(next);
  if(auto *ret=dyn_cast<ReturnInst>(bb.getTerminator()))if(auto *value=dyn_cast<ConstantInt>(ret->getReturnValue());value && value->isZero()) {
   unsigned target=0;for(auto &i:bb)if(auto *store=dyn_cast<StoreInst>(&i);store && store->getPointerOperand()==phaseCell)
    if(auto *phase=dyn_cast<ConstantInt>(store->getValueOperand()))target=unsigned(phase->getZExtValue());
   if(!target || !entries.count(target))report_fatal_error("Pending return has no resume target");edges[&bb].push_back(entries.at(target));
  }
 }
 using Live=std::set<unsigned>;std::map<BasicBlock*,Live> incoming,outgoing;
 bool changed=true;while(changed) {
  changed=false;for(auto &bb:f) {
   Live live;for(auto *next:edges[&bb])live.insert(incoming[next].begin(),incoming[next].end());outgoing[&bb]=live;
   for(auto &i:reverse(bb)) {
    if(auto *store=dyn_cast<StoreInst>(&i);store && ids.count(store->getPointerOperand()))live.erase(ids.at(store->getPointerOperand()));
    if(auto *load=dyn_cast<LoadInst>(&i);load && ids.count(load->getPointerOperand()))live.insert(ids.at(load->getPointerOperand()));
   }
   if(live!=incoming[&bb]){incoming[&bb]=std::move(live);changed=true;}
  }
 }
 std::vector<std::vector<bool>> graph(count,std::vector<bool>(count));std::map<std::pair<unsigned,unsigned>,std::string> witnesses;
 auto connect=[&](unsigned a,unsigned b,std::string why){if(a==b)return;graph[a][b]=graph[b][a]=true;if(a>b)std::swap(a,b);witnesses.emplace(std::make_pair(a,b),std::move(why));};
 for(auto [phase,entry]:entries)for(auto a:incoming[entry])for(auto b:incoming[entry])connect(a,b,"entry_"+std::to_string(phase));
 for(auto &bb:f) {
  Live live=outgoing[&bb];for(auto &i:reverse(bb)) {
   if(auto *store=dyn_cast<StoreInst>(&i);store && ids.count(store->getPointerOperand())) {
    auto defined=ids.at(store->getPointerOperand());for(auto other:live)connect(defined,other,"block_"+std::to_string(blockIds[&bb])+"_store_"+std::to_string(slots[defined]));live.erase(defined);
   }
   if(auto *load=dyn_cast<LoadInst>(&i);load && ids.count(load->getPointerOperand()))live.insert(ids.at(load->getPointerOperand()));
  }
 }
 std::vector<uint64_t> direct(count),future(count);
 for(unsigned id=0;id<count;id++)for(auto [phase,header]:entries) {
  if(needsIncoming(header,pointers[id]))direct[id]|=uint64_t(1)<<phase;
  if(incoming[header].count(id))future[id]|=uint64_t(1)<<phase;
 }
 auto color=[&](bool naive) {
  std::vector<unsigned> order(count);std::iota(order.begin(),order.end(),0);
  if(!naive)std::stable_sort(order.begin(),order.end(),[&](unsigned a,unsigned b){return std::count(graph[a].begin(),graph[a].end(),true)>std::count(graph[b].begin(),graph[b].end(),true);});
  std::vector<unsigned> colors(count,count);
  for(auto a:order) {
   std::set<unsigned> forbidden;for(unsigned b=0;b<count;b++)if(colors[b]!=count && (naive?bool(direct[a]&direct[b]):graph[a][b]))forbidden.insert(colors[b]);
   unsigned selected=0;while(forbidden.count(selected))selected++;colors[a]=selected;
  }return colors;
 };
 auto naive=color(true),selected=phaseOnly?naive:color(false);unsigned used=*std::max_element(selected.begin(),selected.end())+1;
 outs()<<"shared_cell,direct_phases,future_phases,color,new_slot\n";
 for(unsigned a=0;a<count;a++)outs()<<slots[a]<<","<<direct[a]<<","<<future[a]<<","<<selected[a]<<","<<6+selected[a]<<"\n";
 outs()<<"graph_left,graph_right,interferes,phase_only_same,selected_same,witness\n";
 for(unsigned a=0;a<count;a++)for(unsigned b=a+1;b<count;b++) {
  if(!phaseOnly && graph[a][b] && selected[a]==selected[b])report_fatal_error("Interfering cells share a color");
  outs()<<slots[a]<<","<<slots[b]<<","<<graph[a][b]<<","<<(naive[a]==naive[b])<<","<<(selected[a]==selected[b])<<","<<(graph[a][b]?witnesses.at({a,b}):"")<<"\n";
 }
 for(unsigned a=0;a<count;a++)pointers[a]->setOperand(1,ConstantInt::get(Type::getInt64Ty(m.getContext()),6+selected[a]));
 clearDebug(f);describe(m,f,6+used);outs()<<"sharing_layout,previous_slots,previous_bytes,colors,new_slots,new_bytes\nsharing_layout,"<<oldSlots<<","<<oldSlots*8<<","<<used<<","<<6+used<<","<<(6+used)*8<<"\n";
 return 6+used;
}
