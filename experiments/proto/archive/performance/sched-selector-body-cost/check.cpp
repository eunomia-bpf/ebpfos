// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_shape_main
#include "shape.cpp"
#undef main
static SmallVector<Plan,2> all(Module &m){SmallVector<Plan,2> out;for(auto &f:m)if(!f.isDeclaration()){auto ps=find(f);out.append(ps.begin(),ps.end());}return out;}
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;auto ps=all(*m);if(ps.size()!=1)return 4;auto p=ps[0];outs()<<"control,matched\nvalid,1\n";
 auto *test=cast<ICmpInst>(p.decision->getCondition());test->setPredicate(ICmpInst::ICMP_NE);if(!all(*m).empty())return 5;test->setPredicate(ICmpInst::ICMP_EQ);outs()<<"inverted_exit_test,0\n";
 auto *news=m->getFunction("bpf_iter_num_new");news->setName("not_an_iterator");if(!all(*m).empty())return 6;news->setName("bpf_iter_num_new");outs()<<"different_construction,0\n";
 auto *fence=new FenceInst(c,AtomicOrdering::SequentiallyConsistent,SyncScope::System,p.body->getTerminator());if(!all(*m).empty())return 7;fence->eraseFromParent();outs()<<"source_memory_order_effect,0\n";
 if(all(*m).size()!=1)return 8;outs()<<"restored,1\n";return 0;
}
