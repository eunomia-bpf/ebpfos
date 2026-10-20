// SPDX-License-Identifier: GPL-2.0-only
// Set only the execution fixture's program section after ordinary linking.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *entry=module->getFunction(argv[2]);
 if(!entry || entry->isDeclaration() || entry->arg_size()!=1 ||
    !entry->getReturnType()->isIntegerTy(32) || !entry->getArg(0)->getType()->isPointerTy())return 4;
 entry->setSection("syscall");
 if(verifyModule(*module,&errs()))return 5;
 std::error_code ec;raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);if(ec)return 6;
 WriteBitcodeToFile(*module,output);return 0;
}
