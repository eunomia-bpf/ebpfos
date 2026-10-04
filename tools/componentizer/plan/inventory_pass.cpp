// SPDX-License-Identifier: GPL-2.0-only
// Record typed callback tables and inline assembly beside E2's in-Kbuild IR.
#include "llvm/IR/Constants.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/ADT/DenseSet.h"
#include "llvm/ADT/SmallVector.h"
#include <algorithm>
#include <cstdlib>
#include <string>

using namespace llvm;

namespace {
struct InventoryPass : PassInfoMixin<InventoryPass> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    const char *dir = std::getenv("P_PLAN_DIR");
    if (!dir) return PreservedAnalyses::all();
    SmallString<256> path(dir);
    StringRef source = M.getSourceFileName();
    std::string name = (Twine(sys::path::filename(sys::path::parent_path(source))) +
                        "_" + sys::path::filename(source) + ".tsv").str();
    sys::path::append(path, name);
    std::error_code error;
    raw_fd_ostream out(path, error, sys::fs::OF_None);
    if (error) { errs() << "PPLAN error " << path << ' ' << error.message() << '\n';
                 return PreservedAnalyses::all(); }
    DenseSet<const GlobalVariable *> tables;
    for (GlobalVariable &G : M.globals()) {
      if (!G.hasInitializer()) continue;
      auto *init = dyn_cast_or_null<ConstantStruct>(G.getInitializer());
      if (!init) continue;
      StructType *type = init->getType();
      if (!type->hasName()) continue;
      for (unsigned i = 0; i < init->getNumOperands(); ++i) {
        const Value *value = init->getOperand(i)->stripPointerCasts();
        if (const auto *F = dyn_cast<Function>(value)) {
          tables.insert(&G);
          out << "PPLAN\ttable\t" << source << '\t' << G.getName() << '\t'
              << type->getName() << '\t' << i << '\t' << F->getName() << '\n';
        }
      }
    }
    for (GlobalVariable &destination : M.globals()) {
      if (!destination.hasInitializer()) continue;
      SmallVector<const Constant *, 16> pending{destination.getInitializer()};
      DenseSet<const Constant *> seen;
      DenseSet<const GlobalVariable *> bound;
      SmallVector<const GlobalVariable *, 8> bindings;
      while (!pending.empty()) {
        const Constant *value = pending.pop_back_val();
        if (!seen.insert(value).second) continue;
        if (const auto *fields = dyn_cast<ConstantStruct>(value)) {
          StructType *type = fields->getType();
          if (type->hasName() && !type->isOpaque()) {
            const StructLayout *layout = M.getDataLayout().getStructLayout(type);
            for (unsigned i = 0; i < fields->getNumOperands(); ++i) {
              const Value *target = fields->getOperand(i)->stripPointerCasts();
              const auto *table = dyn_cast<GlobalVariable>(target);
              if (!table || !tables.contains(table)) continue;
              out << "PPLAN\ttable_static_store\t" << source << '\t'
                  << table->getName() << '\t' << type->getName() << '\t'
                  << i << '\t' << layout->getElementOffset(i) << '\t'
                  << layout->getSizeInBytes() << '\t'
                  << destination.getName() << '\n';
            }
          }
        }
        for (const Use &operand : value->operands()) {
          const Value *raw = operand.get();
          const Value *stripped = raw->stripPointerCasts();
          if (const auto *table = dyn_cast<GlobalVariable>(stripped)) {
            if (table != &destination && tables.contains(table) &&
                bound.insert(table).second)
              bindings.push_back(table);
          }
          if (const auto *nested = dyn_cast<Constant>(raw)) pending.push_back(nested);
        }
      }
      std::sort(bindings.begin(), bindings.end(),
                [](const GlobalVariable *a, const GlobalVariable *b) {
                  return a->getName() < b->getName();
                });
      for (const GlobalVariable *table : bindings)
        out << "PPLAN\ttable_binding\t" << source << '\t' << table->getName()
            << '\t' << destination.getName() << '\n';
    }
    for (Function &F : M) {
      std::string signature;
      raw_string_ostream sig(signature);
      F.getFunctionType()->print(sig);
      out << "PPLAN\tsignature\t" << source << '\t' << F.getName() << '\t'
          << sig.str() << '\t' << (F.isDeclaration() ? "import" : "definition") << '\n';
      if (DISubprogram *subprogram = F.getSubprogram()) {
        DIFile *file = subprogram->getFile();
        if (file)
          out << "PPLAN\tfunction_source\t" << source << '\t' << F.getName()
              << '\t' << file->getDirectory() << '/' << file->getFilename() << '\n';
      }
      if (!F.isDeclaration()) {
        for (BasicBlock &B : F) {
          for (Instruction &I : B) {
            if (auto *S = dyn_cast<StoreInst>(&I)) {
              auto *G = dyn_cast<GlobalVariable>(S->getValueOperand()->stripPointerCasts());
              if (G && tables.contains(G)) {
                StringRef destination = "<unknown>";
                long long field_index = -1, field_offset = -1, type_size = -1;
                if (auto *gep = dyn_cast<GetElementPtrInst>(
                        S->getPointerOperand()->stripPointerCasts())) {
                  auto *type = dyn_cast<StructType>(gep->getSourceElementType());
                  long long byte_offset = -1;
                  if (!type && gep->getSourceElementType()->isIntegerTy(8) &&
                      gep->getNumIndices() == 1) {
                    auto *byte = dyn_cast<ConstantInt>(gep->getOperand(1));
                    auto *base = dyn_cast<GetElementPtrInst>(
                        gep->getPointerOperand()->stripPointerCasts());
                    if (byte && !byte->isNegative() && base &&
                        base->getNumIndices() == 1) {
                      type = dyn_cast<StructType>(base->getSourceElementType());
                      byte_offset = byte->getZExtValue();
                    }
                  }
                  if (type) {
                    if (type->hasName() && !type->isOpaque()) {
                      destination = type->getName();
                      const StructLayout *layout = M.getDataLayout().getStructLayout(type);
                      type_size = layout->getSizeInBytes();
                      if (byte_offset >= 0 && byte_offset < type_size) {
                        for (unsigned member = 0; member < type->getNumElements(); ++member)
                          if (layout->getElementOffset(member) == byte_offset) {
                            field_index = member;
                            field_offset = byte_offset;
                            break;
                          }
                      } else if (gep->getNumIndices() == 2) {
                        auto *field = dyn_cast<ConstantInt>(gep->getOperand(2));
                        // The first index selects a struct in an array. Its
                        // value does not change the member's byte offset.
                        if (field &&
                            field->getZExtValue() < type->getNumElements()) {
                          field_index = field->getZExtValue();
                          field_offset = layout->getElementOffset(field_index);
                        }
                      }
                    }
                  }
                }
                out << "PPLAN\ttable_use\t" << source << '\t' << F.getName()
                    << '\t' << G->getName() << "\tstore\t" << destination
                    << '\t' << field_index << '\t' << field_offset << '\t'
                    << type_size << '\n';
              }
            } else if (auto *C = dyn_cast<CallBase>(&I)) {
              for (unsigned arg_index = 0; arg_index < C->arg_size(); arg_index++)
                if (auto *G = dyn_cast<GlobalVariable>(
                        C->getArgOperand(arg_index)->stripPointerCasts()))
                  if (tables.contains(G)) {
                    const auto *callee = C->getCalledFunction();
                    out << "PPLAN\ttable_use\t" << source << '\t' << F.getName()
                        << '\t' << G->getName() << "\tcall_arg\t"
                        << (callee ? callee->getName() : StringRef("<indirect>"))
                        << '\t' << arg_index << "\t-1\t-1\n";
                  }
              if (isa<InlineAsm>(C->getCalledOperand()))
                out << "PPLAN\tasm\t" << source << '\t' << F.getName() << '\n';
              const auto *callee = C->getCalledFunction();
              if (!callee) continue;
              StringRef name = callee->getName();
              if (name.starts_with("llvm.")) continue;
              if (!name.contains("register") && !name.contains("setup") &&
                  !name.contains("request_irq") && !name.contains("init_timer") &&
                  !name.contains("init_work") && !name.contains("notifier"))
                continue;
              bool found = false;
              unsigned arg_index = 0;
              for (const Use &arg : C->args()) {
                if (const auto *target = dyn_cast<Function>(arg.get()->stripPointerCasts())) {
                  out << "PPLAN\tcallback\t" << source << '\t' << F.getName()
                      << '\t' << name << '\t' << target->getName() << '\n';
                  out << "PPLAN\tcallback_arg\t" << source << '\t' << F.getName()
                      << '\t' << name << '\t' << arg_index << '\t'
                      << target->getName() << '\n';
                  found = true;
                }
                ++arg_index;
              }
              if (!found && (name.contains("register") || name.contains("request_irq") ||
                             name.contains("init_timer") || name.contains("init_work") ||
                             name.contains("notifier")))
                out << "PPLAN\tcallback_unresolved\t" << source << '\t'
                    << F.getName() << '\t' << name << "\t<runtime>\n";
            }
          }
        }
      }
    }
    return PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "component-plan-inventory", LLVM_VERSION_STRING,
          [](PassBuilder &PB) { PB.registerPipelineStartEPCallback(
              [](ModulePassManager &MPM, OptimizationLevel) {
                MPM.addPass(InventoryPass());
              }); }};
}
