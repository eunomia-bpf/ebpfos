// SPDX-License-Identifier: GPL-2.0-only
#define main earlier_link_main
#include "../../native-abi/sched-typed-set-binding/link.cpp"
#undef main
#include <llvm/Analysis/ScalarEvolution.h>
#include <llvm/Analysis/LoopInfo.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/Utils/UnrollLoop.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/GVN.h>
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;StringRef mode=argv[2];if(mode!="base"&&mode!="unroll4"&&mode!="full"&&mode!="combined")return 4;
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 if(mode!="base"){auto *f=m->getFunction("init_rt_rq");if(!f)return 5;auto &li=fa.getResult<LoopAnalysis>(*f);auto &se=fa.getResult<ScalarEvolutionAnalysis>(*f);auto &dt=fa.getResult<DominatorTreeAnalysis>(*f);auto &ac=fa.getResult<AssumptionAnalysis>(*f);auto &tti=fa.getResult<TargetIRAnalysis>(*f);if(std::distance(li.begin(),li.end())!=1)return 6;auto *loop=*li.begin();if(se.getSmallConstantTripCount(loop)!=100)return 7;UnrollLoopOptions opts{};opts.Count=mode=="full"?100:4;opts.Force=true;opts.Runtime=false;opts.AllowExpensiveTripCount=false;opts.UnrollRemainder=false;if(UnrollLoop(loop,opts,&li,&se,&dt,&ac,&tti,nullptr,true)==LoopUnrollResult::Unmodified)return 8;fa.invalidate(*f,PreservedAnalyses::none());FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 if(mode=="combined"){auto *f=m->getFunction("init_dl_rq");if(!f)return 9;SmallVector<CallBase*,4> sites;for(auto &bb:*f)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(call->getCalledFunction()&&call->getCalledFunction()->getName()=="init_dl_rq_bw_ratio")sites.push_back(call);if(sites.size()!=1)return 10;InlineFunctionInfo info;if(!InlineFunction(*sites[0],info).isSuccess())return 11;FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(GVNPass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);outs()<<f->getName()<<"\n";}
 if(verifyModule(*m,&errs()))return 12;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 13;WriteBitcodeToFile(*m,out);return 0;}
