// SPDX-License-Identifier: GPL-2.0-only
// Actual recognizer controls: a matching low-product shape is insufficient.
#define EBPFOS_DIVIDE_TEST
#include "shape.cpp"
int main(int argc,char **argv){if(argc!=3)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *f=m->getFunction("cputime_adjust");DominatorTree dt(*f);LoopInfo li(dt);auto *loop=*li.begin();auto *head=loop->getHeader(),*enter=loop->getLoopPredecessor();StringRef mode=argv[2];
 if(mode=="bad-high"){PHINode *rem=nullptr;for(auto &p:head->phis())if(p.getName()=="div.rem.i")rem=&p;if(!rem)return 4;IRBuilder<> b(enter->getTerminator());rem->setIncomingValueForBlock(enter,b.CreateAdd(rem->getIncomingValueForBlock(enter),b.getInt64(1)));}
 else if(mode=="bad-low"){Value *low=nullptr;for(auto &i:*head)if(i.getOpcode()==Instruction::LShr&&isa<PHINode>(i.getOperand(1)))low=i.getOperand(0);if(!low)return 5;auto *merge=cast<BinaryOperator>(low);auto *shift=cast<Instruction>(merge->getOperand(0));if(shift->getOpcode()!=Instruction::Shl)return 6;IRBuilder<> b(shift);shift->setOperand(0,b.CreateAdd(shift->getOperand(0),b.getInt64(1)));}
 else if(mode!="valid")return 7;divide_fast(*f,true);return verifyModule(*m,&errs())?8:0;}
