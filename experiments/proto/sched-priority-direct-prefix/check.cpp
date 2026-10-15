// SPDX-License-Identifier: GPL-2.0-only
// Private-state and continuation premises, distinct from runtime comparisons.
#define main prefix_compiler_main
#include "shape.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;CallInst *call=nullptr;uint64_t bytes=0;
 for(auto &f:*m)for(auto &i:instructions(f))if(auto *p=dyn_cast<CallInst>(&i))if(candidate(p,128,bytes))call=p;
 if(!call)return 4;auto *cb=candidate(call,128,bytes);auto *slot=origin(call,bytes);unsigned passed=0;auto need=[&](bool value,StringRef label){outs()<<label<<','<<value<<'\n';if(!value)exit(5);passed++;};auto match=[&](){uint64_t n=0;return candidate(call,128,n)!=nullptr;};
 need(cb&&bytes==72&&slot,"private_initialized_72_byte_record");need(match(),"subword_private_updates_preserved");
 auto *count=call->getArgOperand(0);call->setArgOperand(0,ConstantInt::get(count->getType(),128));need(!match(),"no_remainder_refused");call->setArgOperand(0,count);
 auto *flags=call->getArgOperand(3);call->setArgOperand(3,ConstantInt::get(flags->getType(),1));need(!match(),"helper_flags_refused");call->setArgOperand(3,flags);
 auto *used=BinaryOperator::CreateAdd(call,ConstantInt::get(call->getType(),1),"used",call->getNextNode());need(!match(),"helper_result_use_refused");used->eraseFromParent();
 auto *index=BinaryOperator::CreateAdd(cb->getArg(0),ConstantInt::get(cb->getArg(0)->getType(),1),"index.used",cb->getEntryBlock().getTerminator());need(!match(),"helper_ordinal_use_refused");index->eraseFromParent();
 LoadInst *load=nullptr;for(auto &i:instructions(cb))if(auto *p=dyn_cast<LoadInst>(&i)){int64_t offset=0;if(GetPointerBaseWithConstantOffset(p->getPointerOperand(),offset,m->getDataLayout())==cb->getArg(1)&&p->getType()->isIntegerTy(64))load=p;}if(!load)return 6;
 load->setVolatile(true);need(!match(),"volatile_private_state_refused");load->setVolatile(false);load->setOrdering(AtomicOrdering::Monotonic);need(!match(),"atomic_private_state_refused");load->setOrdering(AtomicOrdering::NotAtomic);
 auto *sink=Function::Create(FunctionType::get(Type::getVoidTy(c),{cb->getArg(1)->getType()},false),GlobalValue::ExternalLinkage,"external.state.user",m.get());IRBuilder<> b(cb->getEntryBlock().getTerminator());auto *capture=b.CreateCall(sink,{cb->getArg(1)});need(!match(),"callback_state_escape_refused");capture->eraseFromParent();b.SetInsertPoint(call->getFunction()->getEntryBlock().getTerminator());capture=b.CreateCall(sink,{call->getFunction()->getArg(1)});need(!match(),"parent_driver_state_escape_refused");capture->eraseFromParent();b.SetInsertPoint(slot->getParent()->getTerminator());capture=b.CreateCall(sink,{slot});need(!match(),"root_state_escape_refused");capture->eraseFromParent();sink->eraseFromParent();
 CallInst *outer=nullptr;StoreInst *init=nullptr;for(auto &i:instructions(slot->getFunction())){if(auto *p=dyn_cast<CallInst>(&i))if(helper(p))outer=p;if(auto *p=dyn_cast<StoreInst>(&i))if(p->getPointerOperand()==slot)init=p;}if(!outer||!init)return 7;auto *next=init->getNextNode();init->moveAfter(outer);need(!match(),"word_not_initialized_before_driver_refused");init->moveBefore(next);
 auto *other=Function::Create(cast<Function>(outer->getArgOperand(1))->getFunctionType(),GlobalValue::InternalLinkage,"other.state.driver",m.get());b.SetInsertPoint(BasicBlock::Create(c,"entry",other));b.CreateRet(ConstantInt::get(other->getReturnType(),0));auto *second=cast<CallInst>(outer->clone());second->setArgOperand(1,other);second->insertBefore(outer);need(!match(),"unexamined_second_state_driver_refused");second->eraseFromParent();other->eraseFromParent();
 auto *global=new GlobalVariable(*m,slot->getAllocatedType(),false,GlobalValue::InternalLinkage,Constant::getNullValue(slot->getAllocatedType()),"shared.loop.state");auto *context=outer->getArgOperand(2);outer->setArgOperand(2,global);need(!match(),"shared_state_origin_refused");outer->setArgOperand(2,context);global->eraseFromParent();
 b.SetInsertPoint(load->getNextNode());auto *variable=b.CreateGEP(b.getInt8Ty(),cb->getArg(1),load);auto *extra=b.CreateLoad(b.getInt8Ty(),variable);need(!match(),"variable_state_offset_refused");extra->eraseFromParent();cast<Instruction>(variable)->eraseFromParent();
 need(match(),"original_restored");if(verifyModule(*m,&errs()))return 8;outs()<<"total,"<<passed<<'\n';return 0;
}
