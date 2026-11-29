// SPDX-License-Identifier: GPL-2.0-only
// Test input adapter: preserve every body and retarget the fixture's scalar ABI.
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc, char **argv) {
  bool sourceSections=argc==4 && StringRef(argv[3])=="--source-sections";
  if (argc != 3 && !sourceSections) return 2;
  LLVMContext context; SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) {error.print(argv[0], errs()); return 1;}
  module->setTargetTriple("bpf");
  module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  for (auto &function : *module) {
    for (StringRef name : {"target-cpu", "target-features", "tune-cpu"})
      function.removeFnAttr(name);
    if (!function.isDeclaration()) {
      if (!sourceSections) function.setSection("raw_tp/" + function.getName().str());
      function.addFnAttr("ebpfos.asm.native-entry");
      if (auto *scope = function.getSubprogram();
          scope && !function.getMetadata("ebpfos.source.value-abi"))
        function.setMetadata("ebpfos.source.value-abi",
            MDNode::get(context, {scope->getType()}));
    }
  }
  std::error_code ec; raw_fd_ostream out(argv[2], ec, sys::fs::OF_None);
  if (ec) return 1;
  WriteBitcodeToFile(*module, out);
}
