// SPDX-License-Identifier: GPL-2.0-only
#include "../btf_image_types.h"
#include "source_initializer_witnesses.h"
#include "llvm/IR/Operator.h"
namespace ebpfos {
#include "../btf/btf_storage_types.h"
}
#include "typed_scalar_store_widths.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],llvm::errs());return 2;}
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
#ifdef EBPFOS_TYPED_BULK_SETS
  auto roots=ebpfos::scalarStoreSymbolRoots(*module,types,
      [&](llvm::Type *type,unsigned id){return ebpfos::matchesStorage(types,type,id);});
  auto count=ebpfos::lowerTypedScalarBulkSets(*module,types,roots);
#elif defined(EBPFOS_BEFORE_WIDTH_SYMBOLS)
  auto count=ebpfos::preserveTypedScalarStoreWidths(*module,types);
#else
  auto roots=ebpfos::scalarStoreSymbolRoots(*module,types,
      [&](llvm::Type *type,unsigned id){return ebpfos::matchesStorage(types,type,id);});
  auto count=ebpfos::preserveTypedScalarStoreWidths(*module,types,roots);
#endif
  if(llvm::verifyModule(*module,&llvm::errs()))return 3;
  std::error_code failure;llvm::raw_fd_ostream output(argv[3],failure);
  if(failure)return 4;llvm::WriteBitcodeToFile(*module,output);
  llvm::outs()<<"WIDTHS "<<count<<'\n';
}
