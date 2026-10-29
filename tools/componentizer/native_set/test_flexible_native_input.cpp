// SPDX-License-Identifier: GPL-2.0-only
// Keep original IR storage when present and the configured C declaration.
// Assembly-defined objects need only the declaration; storage stays native.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=5)return 2;
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),reader=parseIRFile(argv[2],error,context);
 if(!source||!reader)return 3;
 if(!reader->getGlobalVariable(argv[3],true))return 4;
 if(Linker::linkModules(*source,std::move(reader))||verifyModule(*source,&errs()))return 5;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 6;
 WriteBitcodeToFile(*source,output);return 0;
}
