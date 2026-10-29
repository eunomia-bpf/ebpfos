// SPDX-License-Identifier: GPL-2.0-only
// Apply the production result lowerings used by the retained census inputs.
#include "../componentizer/idioms/integer_result_abi.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
 if (argc != 3 && argc != 4) return 2;
 LLVMContext context; SMDiagnostic diagnostic;
 auto module = parseIRFile(argv[1], diagnostic, context);
 if (!module) return 2;
 module->setTargetTriple("bpf");
 module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 for (Function &function : *module)
  for (StringRef name : {"target-cpu", "target-features", "tune-cpu"}) function.removeFnAttr(name);
 ebpfos::lowerIntegerSRetABI(*module);
 ebpfos::lowerIntegerResultABI(*module);
 if (argc == 4) {
  auto *function = module->getFunction(argv[3]); if (!function) return 2;
  auto *s = function->getSubprogram();
  SmallVector<std::pair<unsigned,MDNode *>,8> metadata;
  function->getAllMetadata(metadata);
  function->deleteBody();
  for (auto [kind,node] : metadata) if (kind != LLVMContext::MD_dbg) function->setMetadata(kind,node);
  function->setSubprogram(DISubprogram::get(context,s->getScope(),s->getName(),s->getLinkageName(),
   s->getFile(),s->getLine(),s->getType(),s->getScopeLine(),s->getContainingType(),s->getVirtualIndex(),
   s->getThisAdjustment(),s->getFlags() & ~DINode::FlagAllCallsDescribed,DISubprogram::SPFlagZero,nullptr,s->getTemplateParams(),
   s->getDeclaration(),nullptr,s->getThrownTypes(),s->getAnnotations(),s->getTargetFuncName()));
 }
 std::error_code error;raw_fd_ostream output(argv[2],error);if(error)return 2;
 WriteBitcodeToFile(*module,output);return 0;
}
