// SPDX-License-Identifier: GPL-2.0-only
#include "typed_kernel_globals.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module) {diagnostic.print(argv[0],errs());return 3;}
  ImageTypes types(argv[2],module->getDataLayout());
  auto rows=ebpfos::native_set::importTypedKernelGlobals(*module,types,argv[2],
      [&](Type *value,unsigned id){return matchesStorage(types,value,id);});
  if(verifyModule(*module,&errs()))return 4;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 5;
  WriteBitcodeToFile(*module,output);outs()<<json::Value(std::move(rows))<<'\n';
}
