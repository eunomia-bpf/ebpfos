// SPDX-License-Identifier: GPL-2.0-only
#include "writable_source_record_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  for(Function &function:*module)if(!function.isDeclaration()) {
    bool input=ebpfos::incomingAddressCopyArgument(*function.getArg(1));
    bool writer=ebpfos::writableSourceRecordArgument(*function.getArg(0),
        ebpfos::scalarArgumentSource(*function.getArg(0)));
    outs()<<function.getName()<<" "<<input<<" "<<writer<<"\n";
  }
}
