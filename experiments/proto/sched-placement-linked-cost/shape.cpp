// SPDX-License-Identifier: GPL-2.0-only
#define EBPFOS_DIVIDE_TEST
#include "../sched-cputime-body-cost/shape.cpp"
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/Scalar/GVN.h>
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="base"&&mode!="inline"&&mode!="divide"&&mode!="combined")return 4;
 auto *place=m->getFunction("place_entity"),*time=m->getFunction("cputime_adjust");if(!place||!time)return 5;
 if(mode=="inline"||mode=="combined"){SmallVector<CallBase*,4> sites;for(auto &bb:*place)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(call->getCalledFunction()&&call->getCalledFunction()->getName()=="avg_vruntime")sites.push_back(call);if(sites.size()!=1)return 6;InlineFunctionInfo info;if(!InlineFunction(*sites[0],info).isSuccess())return 7;
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(GVNPass());pm.addPass(SimplifyCFGPass());pm.run(*place,fa);}
 if(mode=="divide")divide_fast(*time,false);if(mode=="combined"){divide_fast(*time,true);outline_wide(*time);}
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);return 0;}
