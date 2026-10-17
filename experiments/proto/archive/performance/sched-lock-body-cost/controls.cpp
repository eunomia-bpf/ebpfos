// SPDX-License-Identifier: GPL-2.0-only
// Negative controls: the low bit is not Boolean truth for unrestricted values.
#define main previous_link_main
#include "../../native-abi/sched-typed-set-binding/link.cpp"
#undef main
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *f=m->getFunction("raw_spin_rq_trylock");unsigned count=0;for(auto &bb:*f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i))if(call->getMetadata(LLVMContext::MD_range)){
 if(StringRef(argv[2])=="unknown")call->setMetadata(LLVMContext::MD_range,nullptr);else if(StringRef(argv[2])=="three")call->setMetadata(LLVMContext::MD_range,MDNode::get(c,{ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),0)),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),3))}));else return 4;count++;}
 if(count!=1||verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;}
