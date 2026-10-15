// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_shape_main
#include "shape.cpp"
#undef main
static SmallVector<Candidate,2> all(Module &m){SmallVector<Candidate,2> out;for(auto &f:m)if(!f.isDeclaration()){auto cs=find(f);out.append(cs.begin(),cs.end());}return out;}
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;auto cs=all(*m);if(cs.size()!=1)return 4;auto x=cs[0];outs()<<"control,matched\nvalid,1\n";
 auto *old=x.second->getOperand(0);x.second->setOperand(0,ConstantInt::get(old->getType(),7));if(!all(*m).empty())return 5;outs()<<"different_numerator,0\n";x.second->setOperand(0,old);
 int zero=0;while(zero<2&&x.result->getIncomingValue(zero)!=ConstantInt::get(x.result->getType(),0))zero++;if(zero==2)return 6;
 old=x.result->getIncomingValue(zero);x.result->setIncomingValue(zero,ConstantInt::get(old->getType(),1));if(!all(*m).empty())return 7;outs()<<"nonzero_join_value,0\n";x.result->setIncomingValue(zero,old);
 auto *branch=cast<BranchInst>(x.first->getParent()->getSinglePredecessor()->getTerminator());auto *test=cast<ICmpInst>(branch->getCondition());test->setPredicate(ICmpInst::ICMP_NE);if(!all(*m).empty())return 8;outs()<<"inverted_zero_branch,0\n";test->setPredicate(ICmpInst::ICMP_EQ);
 if(all(*m).size()!=1)return 9;outs()<<"restored,1\n";return 0;
}
