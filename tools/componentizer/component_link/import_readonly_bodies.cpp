// SPDX-License-Identifier: GPL-2.0-only
#include "native_readonly_bodies.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
int main(int argc,char **argv) {
  if(argc!=5) {llvm::errs()<<"usage: import-readonly-bodies INPUT_IR NATIVE_IR IMAGE_BTF OUTPUT_IR\n";return 2;}
  llvm::LLVMContext context;llvm::SMDiagnostic error;
  auto module=llvm::parseIRFile(argv[1],error,context);
  if(!module) {error.print(argv[0],llvm::errs());return 1;}
  ebpfos::ImageTypes image(argv[3],module->getDataLayout());
  component_link::NativeReadonlyBodies importer(*module,image,argv[2]);
  unsigned count=importer.run(llvm::Triple(module->getTargetTriple()).getArch()==llvm::Triple::x86_64);if(llvm::verifyModule(*module,&llvm::errs()))return 1;
  std::error_code ec;llvm::raw_fd_ostream out(argv[4],ec);if(ec)return 1;
  llvm::WriteBitcodeToFile(*module,out);llvm::outs()<<"expanded_calls="<<count<<'\n';
}
