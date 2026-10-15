// SPDX-License-Identifier: GPL-2.0-only
#include "checked_dispatch.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes source(argv[2],module->getDataLayout());
  auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(*module,source);
  if(verifyModule(*module,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"callable",accepted},{"refused",refused}}));
}
