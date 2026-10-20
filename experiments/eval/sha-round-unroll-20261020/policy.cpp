// SPDX-License-Identifier: GPL-2.0-only
// Component-local LLVM policy, applied before the unchanged compiler pipeline.
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Scalar/LoopUnrollPass.h"
#include <string>
using namespace llvm;
int main(int argc,char **argv) {
 bool onlySelected=argc==5 && std::string(argv[4])=="only-selected";
 if((argc!=4 && !onlySelected) || (std::string(argv[3])!="2" && std::string(argv[3])!="4"))return 2;
 unsigned count=std::string(argv[3])=="2"?2:4;
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager cgscc;ModuleAnalysisManager modules;PassBuilder passes;
 passes.registerModuleAnalyses(modules);passes.registerCGSCCAnalyses(cgscc);passes.registerFunctionAnalyses(functions);passes.registerLoopAnalyses(loops);passes.crossRegisterProxies(loops,functions,cgscc,modules);
 unsigned selected=0;outs()<<"function,loop,trip_count,unroll_count\n";
 for(auto &function:*module)if(!function.isDeclaration()) {
  auto &info=functions.getResult<LoopAnalysis>(function);auto &evolution=functions.getResult<ScalarEvolutionAnalysis>(function);
  for(auto *loop:info.getLoopsInPreorder()) {
   if(!loop->isInnermost() || evolution.getSmallConstantTripCount(loop)!=8)continue;
   SmallVector<Metadata *,8> metadata{nullptr};
   if(auto *old=loop->getLoopID())for(unsigned i=1;i<old->getNumOperands();++i) {
    auto *node=dyn_cast_or_null<MDNode>(old->getOperand(i));
    auto *key=node && node->getNumOperands()?dyn_cast_or_null<MDString>(node->getOperand(0)):nullptr;
    if(key && key->getString().starts_with("llvm.loop.unroll."))continue;
    metadata.push_back(old->getOperand(i));
   }
   metadata.push_back(MDNode::get(context,{MDString::get(context,"llvm.loop.unroll.count"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),count))}));
   metadata.push_back(MDNode::get(context,MDString::get(context,"llvm.loop.unroll.runtime.disable")));
   auto *id=MDNode::getDistinct(context,metadata);id->replaceOperandWith(0,id);loop->setLoopID(id);
   outs()<<function.getName()<<','<<loop->getHeader()->getName()<<",8,"<<count<<'\n';++selected;
  }
 }
 if(!selected){errs()<<"no innermost eight-iteration source loop\n";return 4;}
 if(onlySelected) {
  FunctionPassManager pipeline;pipeline.addPass(LoopUnrollPass(LoopUnrollOptions(2,true).setPartial(true).setPeeling(false).setRuntime(false)));
  ModulePassManager top;top.addPass(createModuleToFunctionPassAdaptor(std::move(pipeline)));top.run(*module,modules);
 }
 std::error_code error;raw_fd_ostream out(argv[2],error,sys::fs::OF_None);if(error)return 5;WriteBitcodeToFile(*module,out);return 0;
}
