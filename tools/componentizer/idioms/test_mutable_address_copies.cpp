// SPDX-License-Identifier: GPL-2.0-only
#include "writable_source_record_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  for(Function &f:*module)if(!f.isDeclaration()) {
    outs()<<f.getName();
    for(Argument &a:f.args())if(a.getType()->isPointerTy())
      outs()<<" "<<ebpfos::mutableAddressCopy(a)<<":"<<
          ebpfos::writableSourceRecordArgument(a,ebpfos::scalarArgumentSource(a));
    outs()<<"\n";
  }
}
