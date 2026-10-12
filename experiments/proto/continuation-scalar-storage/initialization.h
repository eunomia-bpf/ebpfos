// SPDX-License-Identifier: GPL-2.0-only
// Definite byte assignment on the compiler's source-resume graph.
#include "llvm/ADT/BitVector.h"
#include <deque>
#include <map>
struct FrameSummary {BitVector needed,complete;};
static DenseMap<Function*,FrameSummary> initSummaries;
static bool MinimalInitialization=false;
static bool recordOffset(Value *pointer,Value *base,const DataLayout &layout,int64_t &offset){
 auto *actual=GetPointerBaseWithConstantOffset(pointer,offset,layout);if(actual==base)return true;
 if(getUnderlyingObject(pointer)==base)report_fatal_error("Dynamic record address outside initialization prototype");return false;
}
static FrameSummary analyzeInitialization(Module &m,Function &f,unsigned slots){
 const unsigned bytes=slots*8;FrameSummary summary={BitVector(bytes),BitVector(bytes,true)};
 using Node=std::pair<BasicBlock*,unsigned>;std::map<Node,BitVector> incoming;std::deque<Node> queue;
 auto offer=[&](Node node,const BitVector &bits){auto found=incoming.find(node);if(found==incoming.end()){incoming.emplace(node,bits);queue.push_back(node);}else{auto merged=found->second;merged&=bits;if(merged!=found->second){found->second=merged;queue.push_back(node);}}};
 offer({&f.getEntryBlock(),0},BitVector(bytes));unsigned visits=0,completions=0;
 auto range=[&](BitVector &bits,int64_t offset,unsigned size,bool write){if(offset<0 || uint64_t(offset)+size>bytes)report_fatal_error("Record access outside analyzed extent");for(unsigned n=offset;n<offset+size;n++)if(write)bits.set(n);else if(!bits[n])summary.needed.set(n);};
 while(!queue.empty()){
  auto node=queue.front();queue.pop_front();auto *bb=node.first;unsigned phase=node.second;auto bits=incoming.at(node);visits++;
  for(auto &i:*bb){
   int64_t offset=0;
   if(auto *load=dyn_cast<LoadInst>(&i);load && recordOffset(load->getPointerOperand(),f.getArg(0),m.getDataLayout(),offset))range(bits,offset,m.getDataLayout().getTypeStoreSize(load->getType()),false);
   if(auto *store=dyn_cast<StoreInst>(&i);store && recordOffset(store->getPointerOperand(),f.getArg(0),m.getDataLayout(),offset))range(bits,offset,m.getDataLayout().getTypeStoreSize(store->getValueOperand()->getType()),true);
   if(auto *call=dyn_cast<CallBase>(&i)){
    auto *callee=call->getCalledFunction();if(!callee)report_fatal_error("Indirect call outside initialization prototype");
    auto found=initSummaries.find(callee);
    for(unsigned arg=0;arg<call->arg_size();arg++){
     auto *value=call->getArgOperand(arg);if(!value->getType()->isPointerTy() || !recordOffset(value,f.getArg(0),m.getDataLayout(),offset))continue;
     if(found!=initSummaries.end()){
      if(arg==0){for(int n=found->second.needed.find_first();n>=0;n=found->second.needed.find_next(n))range(bits,offset+n,1,false);}
      else if(arg==1)range(bits,offset,8,false); // conservative output read
      else report_fatal_error("Unsupported child pointer argument");
     }else{
      // Ordinary observers may only compare or directly read their argument.
      auto *parameter=callee->getArg(arg);for(auto &block:*callee)for(auto &op:block){
       int64_t displacement=0;if(auto *load=dyn_cast<LoadInst>(&op);load && recordOffset(load->getPointerOperand(),parameter,m.getDataLayout(),displacement))range(bits,offset+displacement,m.getDataLayout().getTypeStoreSize(load->getType()),false);
      }
      SmallVector<Value*,8> pending={parameter};SmallPtrSet<Value*,16> seen;
      while(!pending.empty()){auto *p=pending.pop_back_val();if(!seen.insert(p).second)continue;for(auto *user:p->users()){
       if(isa<ICmpInst>(user) || isa<LoadInst>(user))continue;if(isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)){pending.push_back(user);continue;}
       report_fatal_error("Unsupported record-pointer observer use");
      }}
     }
    }
   }
  }
  auto *term=bb->getTerminator();
  if(auto *ret=dyn_cast<ReturnInst>(term)){
   auto *status=dyn_cast<ConstantInt>(ret->getReturnValue());if(!status)report_fatal_error("Nonconstant step status");
   if(status->equalsInt(1)){summary.complete&=bits;completions++;}
   if(status->equalsInt(0)){
    ConstantInt *resume=nullptr;for(auto &i:*bb)if(auto *store=dyn_cast<StoreInst>(&i)){int64_t offset=0;if(recordOffset(store->getPointerOperand(),f.getArg(0),m.getDataLayout(),offset) && offset==32)resume=dyn_cast<ConstantInt>(store->getValueOperand());}
    if(!resume)report_fatal_error("Pending return without a known resume point");offer({&f.getEntryBlock(),unsigned(resume->getZExtValue())},bits);
   }
   continue;
  }
  if(auto *sw=dyn_cast<SwitchInst>(term);sw && bb->getName()=="resume.dispatch"){
   BasicBlock *target=nullptr;for(auto c:sw->cases())if(c.getCaseValue()->getZExtValue()==phase)target=c.getCaseSuccessor();if(!target)report_fatal_error("Unknown resume phase");offer({target,phase},bits);continue;
  }
  for(unsigned edge=0;edge<term->getNumSuccessors();edge++){
   auto after=bits;if(edge==0)if(auto *md=term->getMetadata("prototype.child.complete")){
    auto *callee=m.getFunction(cast<MDString>(md->getOperand(0))->getString());auto found=initSummaries.find(callee);if(found==initSummaries.end())report_fatal_error("Missing completion summary");unsigned offset=mdconst::extract<ConstantInt>(md->getOperand(1))->getZExtValue();
    for(int n=found->second.complete.find_first();n>=0;n=found->second.complete.find_next(n))range(after,offset+n,1,true);
   }
   offer({term->getSuccessor(edge),phase},after);
  }
 }
 if(!completions)report_fatal_error("No analyzed source completion");
 outs()<<"initialization_summary,"<<f.getName()<<","<<bytes<<","<<summary.needed.count()<<","<<summary.complete.count()<<","<<incoming.size()<<","<<visits<<"\n";
 for(unsigned word=0;word<slots;word++){unsigned needs=0,writes=0;for(unsigned n=word*8;n<(word+1)*8;n++){needs+=summary.needed[n];writes+=summary.complete[n];}outs()<<"initialization_field,"<<f.getName()<<","<<word<<","<<needs<<","<<writes<<"\n";}
 return summary;
}
