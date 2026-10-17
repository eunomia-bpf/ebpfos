// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_shape_main
#include "shape.cpp"
#undef main
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto calls=find(*m);if(calls.empty())return 4;auto count=calls.size();auto *call=calls[0];auto *f=call->getFunction();outs()<<"control,matched\noriginal,"<<count<<'\n';
 auto attr=f->getFnAttribute("ebpfos.scalar-tail");f->removeFnAttr("ebpfos.scalar-tail");if(find(*m).size()>=count)return 5;outs()<<"no_packet_description,"<<find(*m).size()<<'\n';f->addFnAttr(attr);
 auto *old=call->getArgOperand(0);IRBuilder<> b(call);auto *outside=cast<Instruction>(b.CreateGEP(b.getInt8Ty(),f->getArg(f->arg_size()-1),b.getInt64(8)));call->setArgOperand(0,outside);if(find(*m).size()!=count-1)return 6;outs()<<"past_one_word,"<<find(*m).size()<<'\n';call->setArgOperand(0,old);outside->eraseFromParent();
 LoadInst *load=nullptr;for(auto &i:instructions(call->getCalledFunction()))if(auto *l=dyn_cast<LoadInst>(&i))load=l;if(!load)return 7;load->setVolatile(true);if(find(*m).size()>=count)return 8;outs()<<"volatile_reader,"<<find(*m).size()<<'\n';load->setVolatile(false);if(find(*m).size()!=count)return 9;outs()<<"restored,"<<count<<'\n';return 0;
}
