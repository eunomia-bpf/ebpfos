// SPDX-License-Identifier: GPL-2.0-only
#include "bound_object_consumers.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=4)return 1;
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],llvm::errs());return 1;}
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
  unsigned count=ebpfos::native_set::forwardBoundObjectConsumers(*module,types,argv[2]);
  if(llvm::verifyModule(*module,&llvm::errs()))return 2;
  std::error_code error;llvm::raw_fd_ostream output(argv[3],error);
  if(error)return 3;llvm::WriteBitcodeToFile(*module,output);
  llvm::outs()<<"BOUND_OBJECT_CONSUMERS calls="<<count<<"\n";
}
