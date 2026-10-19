// SPDX-License-Identifier: GPL-2.0-only
// A diagnostic pipeline entry for the production LLVM MC instruction lifter.
#include "../../tools/componentizer/plan/asm_lifter.h"
#include "../../tools/componentizer/plan/mc_bit_update.h"
#include "../../tools/componentizer/plan/koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/ADT/StringSet.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
using namespace llvm;
struct ClosureAsm : PassInfoMixin<ClosureAsm> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    // This arm emits BPF. Its explicit stack has no x86 red-zone ABI.
    unsigned codegenAttributes = 0;
    for (Function &function : module)
      if (function.hasFnAttribute(Attribute::NoRedZone)) {
        function.removeFnAttr(Attribute::NoRedZone);
        ++codegenAttributes;
      }
    SmallVector<CallBase *, 8> sites;
    unsigned operations = 0;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (call->isInlineAsm()) {
            // Product lowering has already emitted this instruction's proof
            // call. Its bytes and proof are still checked by the real loader;
            // they are not another source x86 template to decode here.
            if (ebpfos::koperationFunction(*call)) ++operations;
            else sites.push_back(call);
          }
    SmallPtrSet<const Instruction *, 16> privateAccesses;
    unsigned unsupported = 0;
    for (CallBase *call : sites) {
      auto *assembly = cast<InlineAsm>(call->getCalledOperand());
      if (!asm_lifter::liftMemoryBitUpdate(call, assembly, &privateAccesses) &&
          !asm_lifter::lift(call, assembly)) {
        ++unsupported;
        errs() << "CLOSURE_ASM_UNSUPPORTED function=" << call->getFunction()->getName()
               << "\n";
        call->print(errs());
        errs() << '\n';
      }
    }
    if (unsupported) {
      errs() << "CLOSURE_ASM unsupported=" << unsupported << " total=" << sites.size() << '\n';
      report_fatal_error("unsupported closure instructions; original unsupported asm retained; no object emitted");
    }
    errs() << "CLOSURE_ASM lifted=" << sites.size()
           << " koperations=" << operations
           << " codegen_attributes=" << codegenAttributes << '\n';
    return sites.empty() && !codegenAttributes ? PreservedAnalyses::all()
                                             : PreservedAnalyses::none();
  }
};
// Tighten optimizer library assumptions uniformly inside this test component.
// Source restrictions are never removed. LLVM otherwise refuses ordinary
// inlining when its TargetLibraryInfo differs between a source and fixture.
struct ClosureInlineContext : PassInfoMixin<ClosureInlineContext> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    StringSet<> restrictions;
    for (Function &function : module)
      for (Attribute attribute : function.getAttributes().getFnAttrs())
        if (attribute.isStringAttribute() &&
            (attribute.getKindAsString() == "no-builtins" ||
             attribute.getKindAsString().starts_with("no-builtin-")))
          restrictions.insert(attribute.getKindAsString());
    unsigned additions = 0;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      for (auto &restriction : restrictions)
        if (!function.hasFnAttribute(restriction.getKey())) {
          function.addFnAttr(restriction.getKey());
          ++additions;
        }
    }
    errs() << "CLOSURE_INLINE_CONTEXT library_restrictions="
           << restrictions.size() << " additions=" << additions << '\n';
    return additions ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "closure-asm", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name == "v-closure-asm") manager.addPass(ClosureAsm());
        else if (name == "v-closure-inline-context")
          manager.addPass(ClosureInlineContext());
        else return false;
        return true;
      });
    }};
}
