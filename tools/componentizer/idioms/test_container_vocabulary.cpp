// SPDX-License-Identifier: GPL-2.0-only
#include "container_argument_contracts.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>

int main(int argc,char **argv) {
  assert(argc==4);
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[2],error,context);assert(module);
  ebpfos::ImageTypes types(argv[1],module->getDataLayout());
  assert(types.image.data);
  bool supported=ebpfos::hasContainerArgumentContracts(types.image);
  ebpfos::markContainerArguments(*module);
  unsigned count=ebpfos::describeContainerArguments(*module,types);
  assert(!llvm::verifyModule(*module,&llvm::errs()));
  std::error_code ec;llvm::raw_fd_ostream out(argv[3],ec);assert(!ec);
  llvm::WriteBitcodeToFile(*module,out);
  llvm::outs()<<supported<<' '<<count<<'\n';
}
