// SPDX-License-Identifier: GPL-2.0-only
#include CONTEXT_HEADER
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 3;
 bool enabled=StringRef(argv[2])=="after";unsigned count=0;
 for(Function &function:*module) {
  if(function.isDeclaration())continue;
  if(function.arg_size()!=2)return 4;
  function.getArg(1)->addAttr(Attribute::get(context,"ebpfos.typed.object"));
  std::string before,after;raw_string_ostream first(before),last(after);
  module->print(first,nullptr);first.flush();
  bool actual=component_link::hasContextualArguments(function);
  module->print(last,nullptr);last.flush();
  bool expected=enabled&&function.getName().starts_with("yes_");
  if(actual!=expected||before!=after) {errs()<<function.getName()<<" expected="<<expected<<" actual="<<actual<<'\n';return 5;}
  outs()<<function.getName()<<'\t'<<actual<<'\n';++count;
 }
 outs()<<"controls="<<count<<'\n';
}
