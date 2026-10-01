// SPDX-License-Identifier: GPL-2.0
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"

#include <cstdlib>
#include <memory>

using namespace llvm;

namespace {
StringRef objectClass(Type *type) {
  auto *record = dyn_cast<StructType>(type);
  if (!record || !record->hasName()) return {};
  StringRef name = record->getName();
  if (name.starts_with("struct.")) name = name.drop_front(7);
  if (name == "pipe_inode_info" || name.starts_with("pipe_inode_info."))
    return "pipe_inode_info";
  if (name == "pipe_buffer" || name.starts_with("pipe_buffer."))
    return "pipe_buffer";
  if (name == "pipe_buf_operations" || name.starts_with("pipe_buf_operations."))
    return "pipe_buf_operations";
  if (name == "file" || name.starts_with("file.")) return "file";
  if (name == "inode" || name.starts_with("inode.")) return "inode";
  if (name == "task_struct" || name.starts_with("task_struct.")) return "task_struct";
  if (name == "page" || name.starts_with("page.")) return "page";
  if (name == "folio" || name.starts_with("folio.")) return "folio";
  return {};
}

bool owned(StringRef name) {
  return name == "pipe_inode_info" || name == "pipe_buffer" ||
         name == "pipe_buf_operations";
}

class PipeInventory : public PassInfoMixin<PipeInventory> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (!StringRef(module.getSourceFileName()).ends_with("/fs/pipe.c"))
      return PreservedAnalyses::all();
    std::unique_ptr<raw_fd_ostream> file;
    raw_ostream *out = &errs();
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, "pipe-inventory.tsv");
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) {
        errs() << "componentizer: " << error.message() << '\n';
        return PreservedAnalyses::all();
      }
      out = file.get();
    }
    *out << "kind\tfunction\tclass\taddress_space\tlocation\n";
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      for (Instruction &instruction : instructions(function)) {
        StringRef kind, cls;
        unsigned addressSpace = 0;
        if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) {
          cls = objectClass(gep->getSourceElementType());
          if (cls.empty()) continue;
          kind = owned(cls) ? "owned_gep" : "import_candidate_gep";
          addressSpace = gep->getPointerAddressSpace();
        } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
          Function *callee = call->getCalledFunction();
          if (!callee) continue;
          StringRef name = callee->getName();
          if (name.contains("kzalloc") || name.contains("kmalloc")) {
            kind = "allocation_candidate";
            cls = "unknown";
          } else if (name.contains("mutex_") || name.contains("spin_") ||
                     name.contains("rcu_")) {
            kind = "sync_candidate";
            cls = "unknown";
          } else continue;
        } else continue;
        *out << kind << '\t' << function.getName() << '\t' << cls << '\t'
             << addressSpace << '\t';
        if (DebugLoc loc = instruction.getDebugLoc())
          *out << loc->getFilename() << ':' << loc.getLine();
        else *out << "<no-debug>";
        *out << '\n';
      }
    }
    return PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "z-componentizer", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(PipeInventory());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "z-componentizer") return false;
                  passes.addPass(PipeInventory());
                  return true;
                });
          }};
}
