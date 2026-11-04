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
  // Preparation keeps the read graph when extraction removes its body.
  ebpfos::markReadGraphContracts(*module);
  module->getFunction("read_flags")->deleteBody();
  auto *copy=module->getFunction("copy_call");
  outs()<<"extracted_copy "<<ebpfos::incomingAddressCopyArgument(*copy->getArg(1))
        <<" "<<ebpfos::writableSourceRecordArgument(*copy->getArg(0),
             ebpfos::scalarArgumentSource(*copy->getArg(0)))<<"\n";
  // A stale declaration profile cannot override a present mutating body.
  module->getFunction("write_flags")->addParamAttr(1,
      Attribute::get(context,"ebpfos.read.graph","read"));
  copy=module->getFunction("write_call");
  outs()<<"changed_call "<<ebpfos::incomingAddressCopyArgument(*copy->getArg(1))
        <<" "<<ebpfos::writableSourceRecordArgument(*copy->getArg(0),
             ebpfos::scalarArgumentSource(*copy->getArg(0)))<<"\n";
}
