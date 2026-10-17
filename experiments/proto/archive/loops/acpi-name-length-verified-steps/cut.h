// SPDX-License-Identifier: GPL-2.0-only
// Existing conservative cut with the landed prefix-object predicate.
static unsigned cut(Module &m,Function &f) {
 clearDebug(f);auto &c=m.getContext();DominatorTree dom(f);LoopInfo loops(dom);
 unsigned loopCount=loops.getLoopsInPreorder().size();
 if(!loopCount)report_fatal_error("No source loop to cut");
 SmallVector<std::pair<BasicBlock*,BasicBlock*>,4> edges;SmallVector<BasicBlock*,4> headers;
 for(auto *loop:loops.getLoopsInPreorder()) {
  headers.push_back(loop->getHeader());SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 // Reuse the landed source-object classification; do not demote its address.
 SmallPtrSet<BasicBlock*,32> resumed;SmallVector<BasicBlock*,16> reachable(headers.begin(),headers.end());
 for(unsigned i=0;i<reachable.size();i++)if(resumed.insert(reachable[i]).second)for(auto *next:successors(reachable[i]))reachable.push_back(next);
 SmallPtrSet<AllocaInst*,8> sourceObjects;SmallPtrSet<IntrinsicInst*,8> lifetimes;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i)){
  if(!ebpfos::returning_steps::prefixLocal(*a,headers,resumed,dom,lifetimes))report_fatal_error("Source object is reachable after resume or not fully ended");
  sourceObjects.insert(a);
 }
 outs()<<"source_objects,"<<sourceObjects.size()<<"\n";
 // Demote all values used outside their defining block, including exit values.
 // Edge stores for PHIs must execute before a pending return, not on resumption.
 auto *originalEntry=&f.getEntryBlock();auto *anchor=originalEntry->getTerminator();
 SmallVector<Instruction*,64> values;SmallVector<PHINode*,16> phis;
 for(auto &bb:f)for(auto &i:bb) {
  if(auto *phi=dyn_cast<PHINode>(&i))phis.push_back(phi);
  else if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
   bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && (use->getParent()!=&bb || isa<PHINode>(use)))cross=true;
   if(cross)values.push_back(&i);
  }
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 for(auto *phi:phis)DemotePHIToStack(phi,anchor);
 // Demoting a PHI inserts a load at its header. A nested header can resume
 // without traversing that outer header, so spill its cross-block users too.
 values.clear();
 for(auto &bb:f)for(auto &i:bb)if(!i.getType()->isVoidTy() && !isa<AllocaInst>(i)) {
  bool cross=false;for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);use && use->getParent()!=&bb)cross=true;
  if(cross)values.push_back(&i);
 }
 for(auto *i:values)DemoteRegToStack(*i,false,anchor);
 SmallVector<AllocaInst*,64> spills;
 for(auto &bb:f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i);a && !sourceObjects.contains(a))spills.push_back(a);
 unsigned slots=6+spills.size(); // a, b, phase, answer, then full-width SSA slots
 auto *entry=BasicBlock::Create(c,"resume.guard",&f,originalEntry);IRBuilder<> guard(entry);
 auto *dispatchBlock=BasicBlock::Create(c,"resume.dispatch",&f,originalEntry);
 auto *nullState=BasicBlock::Create(c,"null.state",&f);IRBuilder<> nullReturn(nullState);nullReturn.CreateRet(nullReturn.getInt64(2));
 guard.CreateCondBr(guard.CreateICmpEQ(f.getArg(0),ConstantPointerNull::get(PointerType::getUnqual(c))),nullState,dispatchBlock);
 for(auto *a:sourceObjects)a->moveBefore(entry->getTerminator());
 IRBuilder<> b(dispatchBlock);
 SmallVector<Value*,64> fields;
 for(unsigned i=0;i<slots;i++)fields.push_back(b.CreateConstGEP1_64(b.getInt64Ty(),f.getArg(0),i,"state.slot"));
 for(unsigned n=0;n<spills.size();n++) {
  auto *a=spills[n];auto *type=a->getAllocatedType();outs()<<"saved_word,"<<6+n<<","<<a->getName()<<",";type->print(outs());outs()<<"\n";
  if(!type->isPointerTy() && (!type->isIntegerTy() || type->getIntegerBitWidth()>64))report_fatal_error("Unsupported carried value");
  SmallVector<Instruction*,16> uses;for(auto *user:a->users())uses.push_back(cast<Instruction>(user));
  for(auto *use:uses) {
   IRBuilder<> at(use);
   if(auto *load=dyn_cast<LoadInst>(use)) {
    Value *value=at.CreateLoad(at.getInt64Ty(),fields[6+n]);
    if(type->isPointerTy())value=at.CreateIntToPtr(value,type);
    else if(type!=at.getInt64Ty())value=at.CreateTrunc(value,type);
    load->replaceAllUsesWith(value);load->eraseFromParent();
   } else if(auto *store=dyn_cast<StoreInst>(use)) {
    Value *value=store->getValueOperand();
    if(type->isPointerTy())value=at.CreatePtrToInt(value,at.getInt64Ty());
    else if(type!=at.getInt64Ty())value=at.CreateZExt(value,at.getInt64Ty());
    at.CreateStore(value,fields[6+n]);store->eraseFromParent();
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
