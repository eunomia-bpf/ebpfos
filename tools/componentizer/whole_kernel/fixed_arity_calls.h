// SPDX-License-Identifier: GPL-2.0-only
// A variadic callee at a fixed arity is a fixed-argument function.
//
// The verifier accepts a callee only with fixed arguments, while a kernel
// static-call target such as `__SCT__WARN_trap` is declared with `...` and is
// called at more than one arity in one version. Each call site therefore gets
// a clone of the declaration whose signature ends at that call's arity, and
// the call is redirected to it.
//
// The clone keeps the original's attributes, section and metadata, so the
// native binding, the source prototype (`ebpfos.source.value-abi`) and the
// image symbol all still name the same kernel function. Nothing is inserted on
// a call path: the call is already there, only its callee's type becomes
// exact.
#ifndef EBPFOS_COMPONENTIZER_WHOLE_KERNEL_FIXED_ARITY_CALLS_H
#define EBPFOS_COMPONENTIZER_WHOLE_KERNEL_FIXED_ARITY_CALLS_H

#include <llvm/IR/Function.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <memory>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <map>
#include <llvm/ADT/STLExtras.h>
#include "../native_import_names.h"
#include "../component_link/private_subprograms.h"
#include <string>
#include <vector>

namespace ebpfos {

// Returns the number of call sites redirected.
inline unsigned fixedArityCalls(llvm::Module &module) {
  using namespace llvm;
  std::vector<Function *> variadic;
  for (Function &function : module)
    if (function.isDeclaration() && function.isVarArg()) variadic.push_back(&function);

  unsigned redirected = 0;
  // One builder for the whole pass. A temporary builder finalized inside the
  // loop destroys metadata the module still references, and the corruption
  // surfaces as a segfault in a later unit (measured 2026-11-12).
  std::unique_ptr<DIBuilder> builder;
  for (Function *function : variadic) {
    // Keyed by the parameter types, not just their count: two calls of the
    // same name at the same arity may pass different types, and one clone
    // cannot serve both. The first clone keeps the kernel symbol's exact
    // name, so the loader still matches it.
    std::map<FunctionType *, Function *> clones;
    const std::string originalName = function->getName().str();
    const std::string originalTarget = nativeImportTarget(*function).str();

    std::vector<std::pair<CallBase *, unsigned>> sites;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallBase>(user);
      if (!call || call->getCalledFunction() != function) continue;
      // A variadic call passes at least the fixed arguments; a call that is
      // already a different callee's is not this function's.
      if (call->arg_size() < function->arg_size()) continue;
      sites.emplace_back(call, unsigned(call->arg_size()) - function->arg_size());
    }
    if (sites.empty()) continue;
    // The kernel symbol must keep its exact name on the clone the loader has
    // to match, so the original steps aside once, before any clone is made.
    bool steppedAside = false;
    for (auto &[call, extra] : sites) {
      (void)extra;  // the parameter types below determine the clone
      auto *type = FunctionType::get(function->getReturnType(),
                                      SmallVector<Type *, 8>(llvm::map_range(call->args(),
                                          [](Value *argument) { return argument->getType(); })), false);
      auto found = clones.find(type);
      if (found == clones.end()) {


        if (!steppedAside) {
          function->setName(originalName + ".variadic");
          steppedAside = true;
        }
        // The existing native-import flavor mechanism gives each physical
        // signature a distinct ELF/BTF name while retaining one native target.
        const std::string name = nativeImportName(module, originalName, type);
        auto *clone = Function::Create(type, function->getLinkage(),
                                       name, module);
        // Reuse the physical ABI describer, including declarations without
        // source DI. A null DISubroutineType crashes BTFDebug. The new shape
        // ends exactly at this call's arity; extra pointers describe void*,
        // never invented pointees or memory contracts.
        component_link::describePrivateSubprogram(*clone, true);
        if (auto *physical = clone->getSubprogram()) {
          auto *scope = function->getSubprogram();
          if (!scope) scope = physical;
          SmallVector<Metadata *, 8> signature;
          for (auto *entry : physical->getType()->getTypeArray()) signature.push_back(entry);
          if (auto *source = scope->getType()) {
            auto original = source->getTypeArray();
            for (unsigned i = 0; i < signature.size() && i < original.size() &&
                 i <= function->arg_size(); ++i)
              if (!i || original[i]) signature[i] = original[i];
          }
          if (!builder) builder = std::make_unique<DIBuilder>(module, true);
          auto *shape = builder->createSubroutineType(builder->getOrCreateTypeArray(signature));
          clone->setSubprogram(DISubprogram::get(module.getContext(), scope->getScope(),
              name, name, scope->getFile(), scope->getLine(), shape, scope->getScopeLine(),
              scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
              scope->getFlags() & ~DINode::FlagAllCallsDescribed,
              scope->getSPFlags() & ~DISubprogram::SPFlagDefinition & ~DISubprogram::SPFlagLocalToUnit,
              nullptr, scope->getTemplateParams(), scope->getDeclaration(), nullptr,
              scope->getThrownTypes(), scope->getAnnotations()));
          renameNativeImport(*clone, name, originalTarget);
        }
        // Only the argument-independent attributes carry over: the original's
        // parameter attributes describe its own, shorter signature.
        clone->setAttributes(AttributeList::get(module.getContext(),
                                                function->getAttributes().getFnAttrs(),
                                                {}, {}));
        // The clone takes the kernel symbol's own name, so the loader still
        // matches it; the original keeps a distinct name for the remaining
        // arities and is not referenced once every call is redirected.
        clone->setSection(function->getSection());

        clone->setCallingConv(function->getCallingConv());
        // The clone carries the original's metadata, so the native binding
        // and the source prototype describe the same kernel function.
        for (const char *kind : {"ebpfos.source.value-abi"})
          if (auto *node = function->getMetadata(kind)) clone->setMetadata(kind, node);
        // The clone is a declaration: the body, if any, belongs to the
        // original and describes a variadic function's registers.
        found = clones.emplace(type, clone).first;
      }
      // LLVM updates the function type as well as the callee. Keep invoke
      // successors, operand bundles, tail kind and every existing instruction.
      call->setCalledFunction(found->second);
      ++redirected;
    }
  }
  if (builder) builder->finalize();
  return redirected;
}

}

#endif
