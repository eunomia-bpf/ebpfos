// SPDX-License-Identifier: GPL-2.0-only
// Ordinary LLVM IR: resolve parallel pointer selections before calls;
// use an existing [0,2) call-result range to return its low bit.
#define main earlier_link_main
#include "../../native-abi/sched-typed-set-binding/link.cpp"
#undef main
static unsigned selections(Function &f){
 SmallVector<SelectInst*,4> group;Value *condition=nullptr;
 for(auto &bb:f)for(auto &i:bb)if(auto *s=dyn_cast<SelectInst>(&i))if(s->getType()->isPointerTy()){
  if(!condition)condition=s->getCondition();if(s->getCondition()!=condition)report_fatal_error("different pointer conditions");group.push_back(s);
 }
 if(group.size()!=2||group[0]->getParent()!=group[1]->getParent())report_fatal_error("expected one parallel pointer pair");
 auto *first=group.front();auto *head=first->getParent();
 for(auto *s:group)for(unsigned n:{1U,2U})if(auto *i=dyn_cast<Instruction>(s->getOperand(n)))if(i->getParent()==head&&!i->comesBefore(first))report_fatal_error("select input not available before split");
 auto *join=head->splitBasicBlock(first,"selected.pointers");auto *yes=BasicBlock::Create(f.getContext(),"select.true",&f,join);auto *no=BasicBlock::Create(f.getContext(),"select.false",&f,join);
 head->getTerminator()->eraseFromParent();IRBuilder<> before(head);condition=before.CreateFreeze(condition,"selection.condition");BranchInst::Create(yes,no,condition,head);BranchInst::Create(join,yes);BranchInst::Create(join,no);
 for(auto *s:group){auto *phi=PHINode::Create(s->getType(),2,s->getName()+".resolved",&join->front());phi->addIncoming(s->getTrueValue(),yes);phi->addIncoming(s->getFalseValue(),no);phi->setDebugLoc(s->getDebugLoc());s->replaceAllUsesWith(phi);s->eraseFromParent();}
 return group.size();
}
static unsigned boolean_result(Function &f){
 SmallVector<ICmpInst*,4> work;for(auto &bb:f)for(auto &i:bb)if(auto *cmp=dyn_cast<ICmpInst>(&i))if(cmp->getPredicate()==ICmpInst::ICMP_NE){
  auto *zero=dyn_cast<ConstantInt>(cmp->getOperand(1));auto *call=dyn_cast<CallInst>(cmp->getOperand(0));if(!zero||!zero->isZero()||!call)continue;
  auto *range=call->getMetadata(LLVMContext::MD_range);if(!range||range->getNumOperands()!=2)continue;auto *lo=mdconst::dyn_extract<ConstantInt>(range->getOperand(0)),*hi=mdconst::dyn_extract<ConstantInt>(range->getOperand(1));if(lo&&hi&&lo->isZero()&&hi->getZExtValue()==2)work.push_back(cmp);
 }
 if(work.size()!=1)report_fatal_error("expected one existing binary return range");
 for(auto *cmp:work){IRBuilder<> b(cmp);auto *bit=b.CreateTrunc(cmp->getOperand(0),b.getInt1Ty(),"binary.result");cmp->replaceAllUsesWith(bit);cmp->eraseFromParent();}return work.size();
}
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="select"&&mode!="boolean"&&mode!="combined")return 4;outs()<<"transformation,sites\n";
 if(mode=="select"||mode=="combined")outs()<<"parallel_pointer_selections,"<<selections(*m->getFunction("double_rq_lock"))<<'\n';
 if(mode=="boolean"||mode=="combined")outs()<<"existing_binary_return_range,"<<boolean_result(*m->getFunction("raw_spin_rq_trylock"))<<'\n';
 if(verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;}
