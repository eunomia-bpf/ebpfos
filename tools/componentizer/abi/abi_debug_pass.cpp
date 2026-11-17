// SPDX-License-Identifier: GPL-2.0-only
// Describe generated ABI parameters so LLVM emits valid defined-function BTF.
#include "../debug_linkage.h"
#include "../component_link/value_debug.h"
#include "../component_link/global_fragment_debug.h"
#include "../component_link/overflow_results.h"
#include "../component_link/undefined_operand.h"
#include "../idioms/finite_global_loads.h"
#include "../idioms/integer_result_abi.h"
#include "../idioms/finite_symbol_results.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallBitVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;
namespace {
struct AbiDebug : PassInfoMixin<AbiDebug> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    DIBuilder debug(module, true);
    bool changed = false;
    changed |= component_link::lowerMultiplyOverflow(module);
    changed |= ebpfos::lowerIntegerSRetABI(module) != 0;
    if(Triple(module.getTargetTriple()).isBPF())
      // A caller forwarding a decoded argument choice can itself use the
      // same result ABI. Each iteration removes pointer-returning functions.
      while(ebpfos::lowerFiniteSymbolResults(module,true))changed=true;
    // LLVM may leave an unused scalar formal as undef/poison after optimizing
    // a private callee. BPF calls must still supply a scalar register for its
    // independent prototype check. Pick a valid refinement of that undefined
    // integer value after optimization, without changing any defined operand.
    if (Triple(module.getTargetTriple()).isBPF())
      for (Function &function : module) {
        changed |= component_link::materializeUndefinedPhiInputs(function) != 0;
        for (Instruction &instruction : instructions(function)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          if (!call || call->isInlineAsm() || isa<IntrinsicInst>(call)) continue;
          for (Use &argument : call->args())
            if (argument->getType()->isIntegerTy() &&
                argument->getType()->getIntegerBitWidth() <= 64 &&
                isa<UndefValue>(argument.get())) {
              argument.set(ConstantInt::get(argument->getType(), 0));
              changed = true;
            }
        }
      }
    for (Function &function : module) {
      // Native kfunc BTF describes the registered C interface. Compiled
      // global ABI descriptions must not retarget that import prototype.
      if (function.isDeclaration() && function.getSection() == ".ksyms") continue;
      if (Triple(module.getTargetTriple()).isBPF())
        if (unsigned reads = ebpfos::lowerFiniteStackLoads(function)) {
          errs() << "finite_stack_reads " << function.getName() << " reads=" << reads << '\n';
          changed = true;
        }
      changed |= component_link::normalizeVoidResultABI(function);
      changed |= component_link::normalizePrunedIntegerResultABI(function);
      changed |= component_link::normalizeIntegerWrapperABI(function);
      if (Triple(module.getTargetTriple()).isBPF())
        changed |= component_link::normalizeFragmentParameters(function);
      changed |= component_link::normalizePointerResultABI(function);
      changed |= component_link::normalizeNativeVariadicRegisterABI(function);
    }
    changed |= ebpfos::lowerIntegerResultABI(module) != 0;
    changed |= component_link::normalizeGlobalFragments(module, debug) != 0;
    for (Function &function : module) {
      DISubprogram *scope = function.getSubprogram();
      if (function.isDeclaration() || !scope || !scope->getType()) continue;
      // Internalization changes the callable interface. BTF must describe
      // actual private subprograms as static and real exports as global.
      // A source-level flag left on an internalized helper is not its ABI.
      if (ebpfos::normalizeDebugLinkage(function)) {
        scope = function.getSubprogram();
        errs() << "abi_debug_linkage\t" << function.getName() << '\t'
               << (function.hasLocalLinkage() ? "static" : "global") << '\n';
        changed = true;
      }
      auto types = scope->getType()->getTypeArray();
      if (types.size() != function.arg_size() + 1) continue;
      SmallBitVector named(function.arg_size());
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : scope->getRetainedNodes()) {
        retained.push_back(node);
        if (auto *variable = dyn_cast<DILocalVariable>(node)) {
          unsigned index = variable->getArg();
          if (index && index <= named.size() && !variable->getName().empty())
            named.set(index - 1);
        }
      }
      for (Instruction &instruction : instructions(function))
        if (auto *description = dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          DILocalVariable *variable = description->getVariable();
          unsigned index = variable->getArg();
          if (variable->getScope() == scope && index && index <= named.size() &&
              !variable->getName().empty()) named.set(index - 1);
        }
      for (Argument &argument : function.args()) {
        unsigned index = argument.getArgNo();
        if (named[index]) continue;
        auto *type = dyn_cast_or_null<DIType>(types[index + 1]);
        // ABI lowering must supply the real type. Names cannot repair an
        // absent prototype, and must not invent pointer authority.
        if (!type) continue;
        auto *variable = debug.createParameterVariable(
            scope, "ebpfos_arg" + std::to_string(index + 1), index + 1,
            scope->getFile(), scope->getLine(), type, true);
        // LLVM's BTF emitter uses retained parameter descriptions. DIBuilder
        // does not append to a subprogram's already finalized retainedNodes.
        retained.push_back(variable);
        scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
        debug.insertDbgValueIntrinsic(
            &argument, variable, debug.createExpression(),
            DILocation::get(module.getContext(), scope->getLine(), 0, scope),
            &*function.getEntryBlock().getFirstInsertionPt());
        errs() << "abi_debug_parameter\t" << function.getName() << '\t'
               << index + 1 << '\n';
        changed = true;
      }
    }
    debug.finalize();
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-abi-debug", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-abi-debug") return false;
                  passes.addPass(AbiDebug());
                  return true;
                });
          }};
}
