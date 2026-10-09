// SPDX-License-Identifier: GPL-2.0-only
#include "optional_record_writers.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 1;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  unsigned accepted=0,rejected=0;
  for(Function &function:*module) {
    if(function.isDeclaration())continue;
    bool expected=function.getName().starts_with("yes_");
    bool actual=ebpfos::optionalRecordWriter(*function.getArg(0),
        ebpfos::scalarArgumentSource(*function.getArg(0)));
    if(expected!=actual) {errs()<<function.getName()<<" expected="<<expected<<" actual="<<actual<<'\n';return 3;}
    expected ? ++accepted : ++rejected;
  }
  outs()<<accepted<<" optional writers / "<<rejected<<" exclusions passed\n";
}
