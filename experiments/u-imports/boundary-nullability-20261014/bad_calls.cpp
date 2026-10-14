// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Constants.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=7)return 1;LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  auto *caller=module->getFunction(argv[2]),*callee=module->getFunction(argv[3]);if(!caller||!callee)return 3;
  unsigned argument=std::stoul(argv[4]);uint64_t bits=std::stoull(argv[5]);unsigned count=0;
  for(Instruction &instruction:instructions(caller))if(auto *call=dyn_cast<CallInst>(&instruction))
    if(call->getCalledFunction()==callee) {
      if(argument>=call->arg_size() || !call->getArgOperand(argument)->getType()->isPointerTy())return 4;
      call->setArgOperand(argument,ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(context),bits),call->getArgOperand(argument)->getType()));++count;
    }
  if(count!=1)return 5;
  std::error_code failure;raw_fd_ostream output(argv[6],failure);if(failure)return 6;
  WriteBitcodeToFile(*module,output);
}
