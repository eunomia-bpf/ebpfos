// SPDX-License-Identifier: GPL-2.0-only
#include "native_symbol_relocations.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"
int main(int argc,char **argv) {
  if(argc!=4 && (argc!=5 || StringRef(argv[4])!="--require-bound"))return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module) {diagnostic.print(argv[0],errs());return 3;}
  ImageTypes types(argv[2],module->getDataLayout());
  if(!types.image.data) {errs()<<types.image.error<<'\n';return 3;}
  auto rows=ebpfos::native_set::importTypedKernelGlobals(*module,types,argv[2],
      [&](Type *value,unsigned id){return x86_effects::matchesStorage(types,value,id);});
  // Keep the historical flag as a driver-compatible request for production
  // binding, not a pre-verifier refusal based on missing type descriptions.
  if(argc==5)for(auto &row:ebpfos::native_set::importNativeSymbolRelocations(*module,argv[2]))
    rows.push_back(std::move(row));
  if(verifyModule(*module,&errs()))return 4;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 5;
  WriteBitcodeToFile(*module,output);outs()<<json::Value(std::move(rows))<<'\n';
}
