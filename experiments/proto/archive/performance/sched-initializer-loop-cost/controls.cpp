// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_control_link_main
#include "../../native-abi/sched-typed-set-binding/link.cpp"
#undef main
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/IR/Dominators.h>
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *f=m->getFunction("init_rt_rq");if(!f)return 4;StringRef mode=argv[2];DominatorTree dt(*f);LoopInfo li(dt);if(std::distance(li.begin(),li.end())!=1)return 5;auto *loop=*li.begin();ICmpInst *bound=nullptr;for(auto &i:*loop->getLoopLatch())if(auto *cmp=dyn_cast<ICmpInst>(&i))if(cmp->getPredicate()==ICmpInst::ICMP_ULT)if(auto *n=dyn_cast<ConstantInt>(cmp->getOperand(1)))if(n->getZExtValue()==99)bound=cmp;if(!bound)return 6;
 if(mode=="99")bound->setOperand(1,ConstantInt::get(bound->getOperand(1)->getType(),98));else if(mode=="unknown"){auto *g=new GlobalVariable(*m,Type::getInt64Ty(c),false,GlobalValue::ExternalLinkage,nullptr,"prototype_loop_bound");IRBuilder<> b(loop->getLoopPreheader()->getTerminator());auto *load=b.CreateLoad(g->getValueType(),g);load->setVolatile(true);bound->setOperand(1,load);f->removeFnAttr(Attribute::Memory);}else return 7;
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);return 0;}
