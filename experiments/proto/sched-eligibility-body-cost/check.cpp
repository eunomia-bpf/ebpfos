// SPDX-License-Identifier: GPL-2.0-only
#define main shape_main
#include "shape.cpp"
#undef main
// These are recognizer controls, not execution or semantic proofs by sampling.
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;
 Product p{};for(auto &f:*m)if(!f.isDeclaration())for(auto &i:instructions(f))if(auto *cmp=dyn_cast<ICmpInst>(&i)){Product candidate;if(recognize(*cmp,candidate)){if(p.compare)return 4;p=candidate;}}
 if(!p.compare)return 5;outs()<<"control,accepted\nvalid,1\n";
 auto *cmp=p.compare;auto predicate=cmp->getPredicate();cmp->setPredicate(ICmpInst::ICMP_ULE);Product q;
 if(recognize(*cmp,q))return 6;outs()<<"unsigned_comparison,0\n";cmp->setPredicate(predicate);
 auto *concat=cast<BinaryOperator>(cmp->getOperand(0));Value *old=concat->getOperand(0);concat->setOperand(0,ConstantInt::get(c,APInt(128,0)));
 if(recognize(*cmp,q))return 7;outs()<<"missing_low_product,0\n";concat->setOperand(0,old);
 Value *hi=nullptr,*lo=nullptr;if(!match(cmp->getOperand(0),m_c_Or(m_ZExt(m_Value(lo)),m_Shl(m_ZExt(m_Value(hi)),m_SpecificInt(64)))))return 8;
 auto *high=cast<BinaryOperator>(hi);old=high->getOperand(1);high->setOperand(1,ConstantInt::get(high->getType(),1));
 if(recognize(*cmp,q))return 9;outs()<<"incorrect_high_correction,0\n";high->setOperand(1,old);
 if(!recognize(*cmp,q))return 10;outs()<<"restored,1\n";return 0;
}
