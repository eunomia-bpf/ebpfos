// SPDX-License-Identifier: GPL-2.0-only
#include "product.h"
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
 if(argc!=3)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;
 pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 unsigned count=0;outs()<<"function,full_product_sites\n";
 for(auto &f:*m){if(f.isDeclaration())continue;SmallVector<full_product::Site,4> sites;
  for(auto &i:instructions(f)){full_product::Site s;if(full_product::recognize(i,s))sites.push_back(s);}
  if(sites.empty())continue;
  for(auto &s:sites)full_product::rewrite(s);count+=sites.size();outs()<<f.getName()<<','<<sites.size()<<'\n';
  FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(ADCEPass());pm.run(f,fa);
 }
 if(!count)return 4;if(verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);
}
