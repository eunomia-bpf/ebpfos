// SPDX-License-Identifier: GPL-2.0-only
#include "subprograms.h"
#include "stack_borrows.h"
#include "register_results.h"
#include "callsite_contracts.h"
#include "memory_call_contracts.h"
#include "unreachable_exits.h"
#include "object_arguments.h"
#include "atomic_rcu_regions.h"
#include "pointer_write_paths.h"
#include "../native_set/cpu_storage_calls.h"
#include "../idioms/pointer_predicates.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"

namespace {
struct CallsiteContracts : llvm::PassInfoMixin<CallsiteContracts> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    unsigned arguments = component_link::inferCallsiteContracts(module);
    llvm::errs() << "CALLSITE_CONTRACTS nonnull_arguments=" << arguments << '\n';
    return arguments ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
struct Subprograms : llvm::PassInfoMixin<Subprograms> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    // First retain parameters that unoptimized producers leave only in debug
    // intrinsics. Enforce every contract that will reach emitted BTF.
    bool changed = component_link::finalizeSubprograms(module);
    component_link::checkMemoryCallContracts(module);
    changed |= ebpfos::lowerPointerPredicates(module) != 0;
    unsigned storageCalls=ebpfos::native_set::outlineStorageCalls(module);
    if(storageCalls)llvm::errs()<<"NATIVE_STORAGE_CALLS "<<storageCalls<<'\n';
    changed |= storageCalls!=0;
    const char *image=std::getenv("EBPFOS_TYPE_BTF");
    if(image) {
      unsigned arguments=component_link::reconcileObjectArguments(module,image);
      if(arguments)llvm::errs()<<"LINKED_OBJECT_ARGUMENTS "<<arguments<<'\n';
      // The shared analysis can also retain a nullable pointer selection as
      // control flow without adding a parameter description.
      changed=true;
    }
    // First retain checked object inputs. Inlining must not remove the only
    // consumer from which a caller's existing input requirement is composed.
    // Exposing a helper can reveal another memory call on the caller's
    // typed object. Close those calls after argument composition, rather
    // than requiring another invocation of this pass. Each selected callee
    // has an acyclic call graph; explicit contracts and original writes are
    // checked again at every newly exposed call.
    while(component_link::inlineTypedMemoryWriters(module,true)) {
      changed=true;
      if(image) {
        unsigned arguments=component_link::reconcileObjectArguments(module,image);
        if(arguments)llvm::errs()<<"INLINED_OBJECT_ARGUMENTS "<<arguments<<'\n';
      }
    }
    if(image) {
      unsigned regions=component_link::retainAtomicRcuRegions(module,image);
      if(regions)llvm::errs()<<"ATOMIC_RCU_REGIONS "<<regions<<'\n';
    }
    unsigned paths=component_link::retainPointerWritePaths(module);
    unsigned loops=component_link::retainLoopPointerWritePaths(module);
    if(loops) {
      llvm::errs()<<"POINTER_WRITE_LOOPS "<<loops<<'\n';
      paths+=component_link::retainPointerWritePaths(module);
    }
    changed |= loops!=0;
    if(paths)llvm::errs()<<"POINTER_WRITE_PATHS "<<paths<<'\n';
    changed |= paths!=0;
    unsigned exits=component_link::materializeUnreachableExits(module);
    if(exits)llvm::errs()<<"UNREACHABLE_EXITS "<<exits<<'\n';
    changed |= exits!=0;
    return changed
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
struct RegisterResults : llvm::PassInfoMixin<RegisterResults> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    return component_link::inlineRegisterResults(module)
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
struct StackBorrows : llvm::PassInfoMixin<StackBorrows> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    return component_link::inlineStackBorrows(module)
      ? llvm::PreservedAnalyses::none() : llvm::PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK llvm::PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-component-subprograms", LLVM_VERSION_STRING,
    [](llvm::PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](llvm::StringRef name, llvm::ModulePassManager &passes,
          llvm::ArrayRef<llvm::PassBuilder::PipelineElement>) {
        if (name == "ebpfos-callsite-contracts")passes.addPass(CallsiteContracts());
        else if (name == "ebpfos-component-subprograms")passes.addPass(Subprograms());
        else if (name == "ebpfos-inline-register-results")passes.addPass(RegisterResults());
        else if (name == "ebpfos-inline-stack-borrows")passes.addPass(StackBorrows());
        else return false;
        return true;
      });
    }};
}
