// SPDX-License-Identifier: GPL-2.0-only
#include "../sched-wide-product-carries/product.h"
#include "../sched-shared-scalar-decisions/decisions.h"
#include "../sched-correction-product-reuse/reuse.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/ADCE.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[2],error,c);if(!m){error.print(argv[0],errs());return 3;}
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;
 pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 outs()<<"function,shared_decisions,full_products,reused_products\n";
 for(auto &f:*m){if(f.isDeclaration())continue;unsigned shared=0,products=0,reused=0;
  if(StringRef(argv[1])=="helper")shared=scalar_decisions::run(f);
  else if(StringRef(argv[1])=="source"){
   SmallVector<full_product::Site,4> sites;for(auto &i:instructions(f)){full_product::Site s;if(full_product::recognize(i,s))sites.push_back(s);}
   for(auto &s:sites)full_product::rewrite(s);products=sites.size();
   if(products){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(ADCEPass());pm.run(f,fa);}
   reused=adjacent_products::run(f);
  }else return 4;
  if(shared||products||reused)outs()<<f.getName()<<','<<shared<<','<<products<<','<<reused<<'\n';
 }
 if(verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,output);
}
