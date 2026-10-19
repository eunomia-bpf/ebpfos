// SPDX-License-Identifier: GPL-2.0-only
// Preserve declared C call boundaries before source optimization in the eBPF
// preparation build. The ordinary native image does not use this plugin.
// This does not import a function: the later NativeSet pass still checks the
// matching image FUNC_PROTO, contracts and outgoing calls before importing it.
#include "declarations.h"
#include "source_scope_calls.h"
#include "source_declaration_debug.h"
#include "source_boundary_calls.h"
#include "../btf_image.h"
#include "llvm/IR/Attributes.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/ErrorHandling.h"
#include <set>
#include <memory>
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <cstdlib>

using namespace llvm;

namespace {
struct NativeSourceBoundaries : PassInfoMixin<NativeSourceBoundaries> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned declarations=ebpfos::native_set::sourceDeclarationDebug(module);
    const char *path = std::getenv("EBPFOS_NATIVE_SET");
    const char *roots = std::getenv("EBPFOS_SOURCE_ROOTS");
    if (!path && !roots)
      return declarations?PreservedAnalyses::none():PreservedAnalyses::all();
    std::set<std::string> selected, native, requested;
    if (path) {
      // A census candidate is not necessarily a callable image boundary.
      // Forcing an absent inline helper out of line manufactures an extern
      // which ordinary configured C would have inlined. Keep its original
      // source behavior; any surviving outgoing call is still checked by
      // NativeSet against the actual image and registration as usual.
      std::unique_ptr<ebpfos::BTF> image;
      if (const char *btf = std::getenv("EBPFOS_TYPE_BTF")) {
        image=std::make_unique<ebpfos::BTF>(btf);
        if (!image->data)report_fatal_error(Twine(image->error));
      }
      for (const auto &entry : ebpfos::native_set::read(path).sources) {
        if (image && image->find(BTF_KIND_FUNC,entry.second).empty())continue;
        selected.insert(entry.first);
        native.insert(entry.first);
      }
    }
    // Extraction occurs after optimization. Requested private definitions
    // need the same complete source ABI as native boundaries: otherwise
    // inlining or argument specialization can erase the named replacement.
    if (roots) {
      auto input = MemoryBuffer::getFile(roots);
      if (!input)
        report_fatal_error(Twine("cannot read requested source roots: ") + input.getError().message());
      SmallVector<StringRef, 16> names;
      input.get()->getBuffer().split(names, '\n');
      for (auto name : names)
        if (!name.trim().empty()) {
          selected.insert(name.trim().str());
          requested.insert(name.trim().str());
        }
    }
    unsigned scopes = ebpfos::native_set::lowerStockSourceScopes(module);
    unsigned retained = 0, opaque = 0;
    DIBuilder debug(module, true);
    SmallPtrSet<GlobalValue *, 16> used;
    SmallVector<GlobalValue *, 16> existing;
    collectUsedGlobalVariables(module, existing, true);
    used.insert(existing.begin(), existing.end());
    for (const auto &name : selected) {
      auto *function = module.getFunction(name);
      if (!function || function->isDeclaration())
        continue;
      if (native.count(name) && !requested.count(name))
        opaque += ebpfos::native_set::opaqueSourceCalls(*function, debug);
      bool changed = false;
      if (native.count(name)) {
        changed = function->hasFnAttribute(Attribute::AlwaysInline) ||
                  !function->hasFnAttribute(Attribute::NoInline);
        function->removeFnAttr(Attribute::AlwaysInline);
        function->addFnAttr(Attribute::NoInline);
      }
      // Requested roots need an addressable definition, not a new call
      // boundary. Keep ordinary source inlining into their sibling callers;
      // otherwise a selected inline helper becomes an unavailable extern.
      // noinline alone still permits IPSCCP/DeadArgumentElimination to
      // specialize a constant call's ABI. Keep the original typed address
      // observable, just as Linux's native inline-body retention does.
      if (used.insert(function).second) {
        appendToCompilerUsed(module, {function});
        changed = true;
      }
      retained += changed;
    }
    debug.finalize();
    if (!retained && !opaque && !scopes && !declarations)
      return PreservedAnalyses::all();
    errs() << "ebpfos-native-source: retained " << retained
           << " original definitions; opaque native boundaries " << opaque << '\n';
    return PreservedAnalyses::none();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-native-source", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(NativeSourceBoundaries());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-native-source")
                    return false;
                  passes.addPass(NativeSourceBoundaries());
                  return true;
                });
          }};
}
