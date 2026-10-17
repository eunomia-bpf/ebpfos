// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic reader and scalar observer for the source CPU-index matcher.
#include "percpu_instance_expression.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
 using namespace llvm;
 if(argc!=2 && argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *offsets=module->getGlobalVariable("__per_cpu_offset",true);unsigned count=0;
 for(auto &function:*module)for(auto &instruction:instructions(function)) {
  auto *address=dyn_cast<IntToPtrInst>(&instruction);if(!address)continue;
  auto source=ebpfos::cpuInstanceExpression(*address,offsets);if(!source)continue;
  outs()<<function.getName()<<'\t'<<(isa<LoadInst>(source->offset)?"load":"join")
        <<'\t'<<(source->cpu?"same":"choice")<<'\n';++count;
  if(argc==3) {
   // Only these test fixtures return a scalar index. This observer does not
   // rewrite or execute Linux bodies, create a pointer or grant authority.
   if(!function.getReturnType()->isIntegerTy(32))return 4;
   auto *index=ebpfos::materializeCpuInstanceIndex(*source,offsets,address);
   for(auto &block:function)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) {
    IRBuilder<> builder(ret);ret->setOperand(0,builder.CreateZExtOrTrunc(index,builder.getInt32Ty()));
   }
  }
 }
 if(verifyModule(*module,&errs()))return 5;
 if(argc==3){std::error_code ec;raw_fd_ostream out(argv[2],ec,sys::fs::OF_None);if(ec)return 6;WriteBitcodeToFile(*module,out);}
 errs()<<"matched="<<count<<'\n';return 0;
}
