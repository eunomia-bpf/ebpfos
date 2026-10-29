// SPDX-License-Identifier: GPL-2.0-only
#include "constant_local_initializers.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 unsigned count=ebpfos::native_set::foldConstantCopies(*module);
 if(verifyModule(*module,&errs()))return 4;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 5;
 WriteBitcodeToFile(*module,out);outs()<<count<<'\n';return 0;
}
