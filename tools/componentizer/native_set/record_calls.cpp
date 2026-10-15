// SPDX-License-Identifier: GPL-2.0-only
#include "record_calls.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
  if(argc!=8){llvm::errs()<<"usage: record-calls INPUT_IR CALLER_SHIMS_IR IMAGE_BTF NATIVE_DEF MANIFEST_JSON OUTPUT_IR REPORT_JSON\n";return 2;}
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context),model=llvm::parseIRFile(argv[2],diagnostic,context);
  if(!module || !model){diagnostic.print(argv[0],llvm::errs());return 1;}
  ebpfos::ImageTypes image(argv[3],module->getDataLayout());auto list=ebpfos::native_set::read(argv[4]);
  auto data=ebpfos::native_set::bindRecordCalls(*module,std::move(model),image,list,argv[5]);
  std::error_code error;llvm::raw_fd_ostream output(argv[6],error);if(error)return 1;llvm::WriteBitcodeToFile(*module,output);
  llvm::raw_fd_ostream report(argv[7],error);if(error)return 1;
  report<<llvm::formatv("{0:2}\n",llvm::json::Value(std::move(data)));
}
