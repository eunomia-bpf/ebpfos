// SPDX-License-Identifier: GPL-2.0-only
// Fixture only: retain one real source declaration under a different LLVM
// spelling, and link a reader against it. The production binder must recover
// the actual native allocation; the test creates no replacement storage.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=5)return 2;
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),reader=parseIRFile(argv[2],error,context);
 if(!source||!reader)return 3;
 auto *global=source->getGlobalVariable(argv[3],true);
 auto *type=global?dyn_cast<ArrayType>(global->getValueType()):nullptr;
 auto *declaration=reader->getGlobalVariable("source_local_table",true);
 if(!type||!declaration||declaration->getValueType()!=type||!type->getElementType()->isIntegerTy(8)||
     !global->isConstant()||!global->hasDefinitiveInitializer())return 4;
 global->setName("source_local_table");global->setLinkage(GlobalValue::ExternalLinkage);
 global->setVisibility(GlobalValue::DefaultVisibility);
 if(Linker::linkModules(*source,std::move(reader))||verifyModule(*source,&errs()))return 5;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 6;
 WriteBitcodeToFile(*source,output);return 0;
}
