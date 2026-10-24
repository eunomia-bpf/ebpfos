// SPDX-License-Identifier: GPL-2.0-only
#include LOOP_HEADER
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static bool write(Module &module, const char *path) {
  std::error_code error;
  raw_fd_ostream output(path,error);
  if(error || verifyModule(module,&errs()))return false;
  WriteBitcodeToFile(module,output);return true;
}
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  LoopAnalysisManager loops;FunctionAnalysisManager functions;
  CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
  PassBuilder builder;
  builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,calls,modules);
  ebpfos::FiniteMemoryLoopIterators().run(*module,modules);
  for(Function &function:*module)if(!function.isDeclaration()) {
    unsigned count=0;
    for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction))
        if(auto *callee=call->getCalledFunction();callee && callee->getName()=="bpf_iter_num_new")++count;
    outs()<<function.getName()<<'\t'<<count<<'\n';
  }
  if(!write(*module,argv[2]))return 4;
  // Native diagnostic adapter for the target's identity intrinsic only.
  // Keep the actual target IR separately; no product instruction is changed.
  SmallVector<IntrinsicInst *,8> identities;
  for(Function &function:*module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<IntrinsicInst>(&instruction);
        call && call->getIntrinsicID()==Intrinsic::bpf_passthrough)identities.push_back(call);
  for(auto *call:identities) {
    call->replaceAllUsesWith(call->getArgOperand(1));call->eraseFromParent();
  }
  return write(*module,argv[3])?0:5;
}
