// SPDX-License-Identifier: GPL-2.0-only
// Test the whole-image preparation contract without changing executable IR.
#include "address_value_arguments.h"
#include "writable_source_record_arguments.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  ebpfos::lowerAddressValueArguments(*module,true);
  ebpfos::markRecordWriterContracts(*module);
  if(ebpfos::lowerAddressValueArguments(*module,true))return 2;
  auto *function=module->getFunction("copy");
  if(!function || !function->getArg(1)->getType()->isPointerTy() ||
      function->getAttributes().getParamAttr(1,"ebpfos.address.value").getValueAsString()!="user" ||
      !function->getAttributes().hasParamAttr(0,"ebpfos.record.writer.extent"))return 2;
  if(verifyModule(*module,&errs()))return 2;
  std::error_code ec;raw_fd_ostream output(argv[2],ec,sys::fs::OF_None);
  if(ec)return 2;WriteBitcodeToFile(*module,output);return 0;
}
