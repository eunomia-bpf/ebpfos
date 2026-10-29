// SPDX-License-Identifier: GPL-2.0-only
#include "typed_kernel_globals.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module || verifyModule(*module,&errs()))return 3;
 auto *object=module->getGlobalVariable("payload");if(!object)return 4;
 std::string before,after;raw_string_ostream first(before),last(after);
 module->print(first,nullptr);first.flush();
 bool accepted=ebpfos::native_set::flexibleKernelStorageUses(*object,std::strtoull(argv[2],nullptr,10));
 module->print(last,nullptr);last.flush();if(before!=after)return 5;
 outs()<<(accepted?"accepted":"refused")<<'\n';return 0;
}
