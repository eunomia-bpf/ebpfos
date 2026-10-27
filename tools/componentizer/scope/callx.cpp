// SPDX-License-Identifier: GPL-2.0-only
#include "callx.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
int main(int argc,char **argv) {
  using namespace llvm;
  if(argc!=4){errs()<<"usage: scope-callx INPUT.bc OUTPUT.bc REPORT.json\n";return 2;}
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 3;}
  unsigned calls=ebpfos::scope::preserveCallx(*module);
  if(verifyModule(*module,&errs()))return 4;
  std::error_code ec;raw_fd_ostream output(argv[2],ec);if(ec)return 5;
  WriteBitcodeToFile(*module,output,true);output.close();if(output.has_error())return 5;
  json::Array functions;
  for(auto &function:*module)if(!function.isDeclaration())
    functions.push_back(json::Object{{"function",function.getName()},
      {"scope_recorded",function.getMetadata("ebpfos.verifier.scope")!=nullptr}});
  raw_fd_ostream report(argv[3],ec);if(ec)return 5;
  report<<json::Value(json::Object{{"mode","callx"},{"preserved_calls",calls},
      {"native_entries",0},{"target_enumeration",false},{"inserted_instructions",0},
      {"functions",std::move(functions)}})<<'\n';
  return 0;
}
