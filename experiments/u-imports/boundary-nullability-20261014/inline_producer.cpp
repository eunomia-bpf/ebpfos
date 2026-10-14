// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 1;LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  auto *producer=module->getFunction("pointer_record");if(!producer)return 3;
  while(!producer->use_empty()) {
    auto *call=dyn_cast<CallBase>(*producer->user_begin());if(!call)return 4;
    InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())return 5;
  }
  producer->eraseFromParent();std::error_code failure;raw_fd_ostream output(argv[2],failure);
  if(failure)return 6;WriteBitcodeToFile(*module,output);
}
