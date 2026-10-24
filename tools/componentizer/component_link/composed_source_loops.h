// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/iterator_induction.h"
#include "decreasing_source_loops.h"
#include "llvm/Passes/PassBuilder.h"

namespace component_link {
// A declaration in an independently compiled unit can become a looping body
// only after composition. Retry the existing source-bound representation on
// that complete CFG, before publishing the final subprogram contracts.
inline void lowerComposedSourceLoops(llvm::Module &module) {
  using namespace llvm;
  LoopAnalysisManager loops;
  FunctionAnalysisManager functions;
  CGSCCAnalysisManager calls;
  ModuleAnalysisManager modules;
  PassBuilder builder;
  builder.registerModuleAnalyses(modules);
  builder.registerCGSCCAnalyses(calls);
  builder.registerFunctionAnalyses(functions);
  builder.registerLoopAnalyses(loops);
  builder.crossRegisterProxies(loops,functions,calls,modules);
  ModulePassManager passes;
  // Composition exposes callee bodies to the existing finite-state proof.
  // Analyze them before iterator calls make those source effects opaque.
  passes.addPass(ebpfos::FiniteMemoryLoopIterators());
  passes.addPass(ebpfos::SourceLoopIterators());
  passes.addPass(component_link::DecreasingSourceLoopIterators());
  passes.addPass(ebpfos::NumericIteratorInductions());
  passes.run(module,modules);
}
} // namespace component_link
