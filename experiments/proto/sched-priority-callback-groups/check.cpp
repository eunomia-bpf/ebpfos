// SPDX-License-Identifier: GPL-2.0-only
// Refuse source changes that would make grouping change observable behavior.
#define main compiler_main
#include "shape.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;
 CallInst *call=nullptr;for(auto &f:*m)for(auto &i:instructions(f))if(auto *candidate=dyn_cast<CallInst>(&i))if(leaf(candidate,8))call=candidate;
 if(!call)return 4;auto *cb=leaf(call,8);unsigned passed=0;
 auto need=[&](bool v,StringRef name){outs()<<name<<','<<v<<'\n';if(!v)exit(5);passed++;};
 need(leaf(call,1)&&leaf(call,2)&&leaf(call,4)&&leaf(call,8),"original_divisible_allowance");
 auto *count=call->getArgOperand(0);for(uint64_t n:{0ULL,8388609ULL,8388607ULL}){call->setArgOperand(0,ConstantInt::get(count->getType(),n));need(!leaf(call,2),n==0?"zero_count_refused":n==8388609?"invalid_helper_count_refused":"nondivisible_count_refused");}call->setArgOperand(0,count);
 auto *flags=call->getArgOperand(3);call->setArgOperand(3,ConstantInt::get(flags->getType(),1));need(!leaf(call,2),"flags_refused");call->setArgOperand(3,flags);
 auto *used=BinaryOperator::CreateAdd(call,ConstantInt::get(call->getType(),1),"used",call->getNextNode());need(!leaf(call,2),"helper_result_used_refused");used->eraseFromParent();
 auto *index=BinaryOperator::CreateAdd(cb->getArg(0),ConstantInt::get(cb->getArg(0)->getType(),1),"index.used",cb->getEntryBlock().getTerminator());need(!leaf(call,2),"callback_index_used_refused");index->eraseFromParent();
 auto *shared=new GlobalVariable(*m,cb->getType(),true,GlobalValue::InternalLinkage,cb,"another.callback.use");need(!leaf(call,2),"shared_callback_refused");shared->eraseFromParent();
 auto *nested=cast<CallInst>(call->clone());nested->setArgOperand(1,m->getFunction("cpupri_find.bounded.group2"));nested->insertBefore(cb->getEntryBlock().getTerminator());need(cb->hasOneUse()&&!leaf(call,2),"nested_driver_refused");nested->eraseFromParent();
 IRBuilder<> b(call);auto *dynamic=cast<Instruction>(b.CreatePtrToInt(call->getArgOperand(2),count->getType()));call->setArgOperand(0,dynamic);need(!leaf(call,2),"dynamic_count_refused");call->setArgOperand(0,count);dynamic->eraseFromParent();
 need(leaf(call,8)==cb,"original_restored");if(verifyModule(*m,&errs()))return 6;outs()<<"total,"<<passed<<'\n';return 0;
}
