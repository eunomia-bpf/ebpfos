// SPDX-License-Identifier: GPL-2.0
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/Transforms/IPO/ExtractGV.h"

#include <cstdlib>
#include <functional>
#include <memory>
#include <vector>

using namespace llvm;

namespace {
StringRef unitName(const Module &module) {
  StringRef source = module.getSourceFileName();
  if (source.ends_with("/fs/eventfd.c")) return "eventfd";
  if (source.ends_with("/fs/pipe.c")) return "pipe";
  return {};
}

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
  if (name == "eventfd_ctx" || name.starts_with("eventfd_ctx."))
    return "eventfd_ctx";
  if (name == "file" || name.starts_with("file.")) return "file";
  if (name == "inode" || name.starts_with("inode.")) return "inode";
  if (name == "task_struct" || name.starts_with("task_struct.")) return "task_struct";
  if (name == "page" || name.starts_with("page.")) return "page";
  if (name == "folio" || name.starts_with("folio.")) return "folio";
  return {};
}

bool owned(StringRef unit, StringRef name) {
  if (unit == "eventfd") return name == "eventfd_ctx";
  return name == "pipe_inode_info" || name == "pipe_buffer" ||
         name == "pipe_buf_operations";
}

class PipeInventory : public PassInfoMixin<PipeInventory> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    StringRef unit = unitName(module);
    if (unit.empty()) return PreservedAnalyses::all();
    std::unique_ptr<raw_fd_ostream> file;
    raw_ostream *out = &errs();
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-inventory.tsv").str());
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) {
        errs() << "componentizer: " << error.message() << '\n';
        return PreservedAnalyses::all();
      }
      out = file.get();
      SmallString<256> layoutPath(dir);
      sys::path::append(layoutPath, (unit + "-layout.tsv").str());
      std::error_code layoutError;
      raw_fd_ostream layouts(layoutPath, layoutError, sys::fs::OF_None);
      if (!layoutError) {
        layouts << "llvm_type\tclass\tbytes\talign\n";
        const DataLayout &data = module.getDataLayout();
        for (StructType *type : module.getIdentifiedStructTypes()) {
          StringRef cls = objectClass(type);
          if (cls.empty() || type->isOpaque()) continue;
          layouts << type->getName() << '\t' << cls << '\t'
                  << data.getTypeAllocSize(type).getFixedValue() << '\t'
                  << data.getABITypeAlign(type).value() << '\n';
        }
      }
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
          kind = owned(unit, cls) ? "owned_gep" : "import_candidate_gep";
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

class PipePackage : public PassInfoMixin<PipePackage> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    StringRef unit = unitName(module);
    if (unit.empty()) return PreservedAnalyses::all();
    SmallPtrSet<GlobalValue *, 32> seen;
    std::vector<GlobalValue *> selected;
    std::function<void(Value *)> visit = [&](Value *value) {
      value = value->stripPointerCasts();
      if (auto *global = dyn_cast<GlobalValue>(value)) {
        if (!seen.insert(global).second) return;
        if (auto *function = dyn_cast<Function>(global)) {
          if (function->isDeclaration()) return;
          selected.push_back(function);
          for (Instruction &instruction : instructions(function))
            for (Value *operand : instruction.operands())
              if (isa<GlobalValue>(operand) || isa<Constant>(operand)) visit(operand);
        } else if (auto *variable = dyn_cast<GlobalVariable>(global)) {
          if (!variable->hasInitializer()) return;
          selected.push_back(variable);
          visit(variable->getInitializer());
        }
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (Value *operand : constant->operands()) visit(operand);
      }
    };
    SmallVector<StringRef, 4> entries;
    if (unit == "eventfd")
      entries = {"eventfd_read", "eventfd_write", "eventfd_poll", "eventfd_release"};
    else
      entries = {"anon_pipe_read", "anon_pipe_write", "pipe_poll", "pipe_release"};
    for (StringRef name : entries) {
      Function *entry = module.getFunction(name);
      if (!entry || entry->isDeclaration()) {
        errs() << "componentizer: missing " << unit << " entry " << name << '\n';
        return PreservedAnalyses::all();
      }
      visit(entry);
    }
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      if (unit == "eventfd") {
        SmallString<256> rootsPath(dir);
        sys::path::append(rootsPath, "eventfd-roots.tsv");
        std::error_code rootsError;
        raw_fd_ostream roots(rootsPath, rootsError, sys::fs::OF_None);
        if (!rootsError) {
          roots << "function\tfield_index\troot\tlocation\n";
          for (GlobalValue *global : selected) {
            auto *function = dyn_cast<Function>(global);
            if (!function) continue;
            for (Instruction &instruction : instructions(function)) {
              auto *gep = dyn_cast<GetElementPtrInst>(&instruction);
              if (!gep || objectClass(gep->getSourceElementType()) != "eventfd_ctx")
                continue;
              StringRef root = "unknown";
              Value *base = gep->getPointerOperand()->stripPointerCasts();
              if (auto *load = dyn_cast<LoadInst>(base)) {
                auto *origin = dyn_cast<GetElementPtrInst>(
                    load->getPointerOperand()->stripPointerCasts());
                if (origin && objectClass(origin->getSourceElementType()) == "file" &&
                    origin->getNumIndices() == 2) {
                  if (auto *field = dyn_cast<ConstantInt>(origin->getOperand(2));
                      field && field->getZExtValue() == 4)
                    root = "native_file.private_data";
                }
              } else if (isa<Argument>(base)) root = "function_argument";
              else if (isa<CallBase>(base)) root = "call_result";
              roots << function->getName() << '\t';
              if (gep->getNumIndices() == 2)
                if (auto *field = dyn_cast<ConstantInt>(gep->getOperand(2)))
                  roots << field->getZExtValue();
              roots << '\t' << root << '\t';
              if (DebugLoc loc = instruction.getDebugLoc())
                roots << loc->getFilename() << ':' << loc.getLine();
              else roots << "<no-debug>";
              roots << '\n';
            }
          }
        }
      }
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-package.tsv").str());
      std::error_code error;
      raw_fd_ostream report(path, error, sys::fs::OF_None);
      if (!error) {
        report << "kind\tfunction\ttarget\tlocation\n";
        for (GlobalValue *global : selected) {
          auto *function = dyn_cast<Function>(global);
          if (!function) continue;
          report << "definition\t" << function->getName() << "\t-\t-\n";
          for (Instruction &instruction : instructions(function)) {
            auto *call = dyn_cast<CallBase>(&instruction);
            if (!call) continue;
            Function *callee = call->getCalledFunction();
            if (callee && (!callee->isDeclaration() || callee->isIntrinsic()))
              continue;
            report << (callee ? "external" : "indirect") << '\t'
                   << function->getName() << '\t'
                   << (callee ? callee->getName() : StringRef("<unknown>")) << '\t';
            if (DebugLoc loc = instruction.getDebugLoc())
              report << loc->getFilename() << ':' << loc.getLine();
            else report << "<no-debug>";
            report << '\n';
          }
        }
      }
    }
    errs() << "componentizer: package retains " << selected.size()
           << " definitions from " << module.getSourceFileName() << '\n';
    ExtractGVPass extract(selected, false, false);
    return extract.run(module, analyses);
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
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("Z_COMPONENT_PACKAGE"))
                    passes.addPass(PipePackage());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name == "z-componentizer") passes.addPass(PipeInventory());
                  else if (name == "z-package") passes.addPass(PipePackage());
                  else return false;
                  return true;
                });
          }};
}
