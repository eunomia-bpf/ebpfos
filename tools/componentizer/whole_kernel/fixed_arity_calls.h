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
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <map>
#include <llvm/ADT/STLExtras.h>
#include "../native_import_names.h"
#include <string>
#include <vector>

namespace ebpfos {

// Returns the number of call sites redirected.
inline unsigned fixedArityCalls(llvm::Module &module) {
  using namespace llvm;
  std::vector<Function *> variadic;
  for (Function &function : module)
    if (function.isVarArg()) variadic.push_back(&function);

  unsigned redirected = 0;
  for (Function *function : variadic) {
    // Keyed by the parameter types, not just their count: two calls of the
    // same name at the same arity may pass different types, and one clone
    // cannot serve both. The first clone keeps the kernel symbol's exact
    // name, so the loader still matches it.
    std::map<FunctionType *, Function *> clones;
    const std::string originalName = function->getName().str();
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
        // Declarations only: the kernel supplies the body, and one symbol can
        // carry several declarations in LLVM as long as the names differ. The
        // first keeps the exact kernel name, which is what the verifier
        // resolves; the rest are aliases of it under a suffixed name.
        auto *clone = Function::Create(type, function->getLinkage(),
                                       originalName, module);
        // The clone's name must exist as a BTF row, because the loader
        // resolves each .ksyms extern through BTF by its ELF name. The ksym
        // declaration tag is what makes the backend emit that row, and it has
        // to name the clone itself rather than the kernel symbol.
        const std::string name = clones.empty() ? originalName
            : originalName + ".arity" + std::to_string(clones.size());
        if (name != originalName) clone->setName(name);
        // The original may be an implicit declaration with no debug record
        // at all - the module only ever calls it - so the clone builds one
        // from the module's own compile unit. Without it the backend emits no
        // BTF row, and the loader resolves a .ksyms extern through BTF.
        DISubprogram *scope = function->getSubprogram();
        if (!scope)
          if (auto *units = module.getNamedMetadata("llvm.dbg.cu"))
            if (units->getNumOperands()) {
              auto *unit = cast<DICompileUnit>(units->getOperand(0));
              scope = DISubprogram::get(module.getContext(), unit->getFile(), name, name,
                                        unit->getFile(), 0, nullptr, 0, nullptr, 0, 0,
                                        DINode::FlagPrototyped, DISubprogram::SPFlagZero,
                                        nullptr, nullptr, nullptr, nullptr, nullptr, nullptr);
            }
        if (scope) {
          SmallVector<Metadata *, 4> annotations;
          annotations.push_back(MDTuple::get(module.getContext(), {
              MDString::get(module.getContext(), "btf_decl_tag"),
              // The loader resolves each extern through BTF by its ELF name,
              // and any BTF type of that name satisfies it, so the tag names
              // the clone itself; the kernel symbol is on the base clone.
              MDString::get(module.getContext(), ("ksym:name:" + name).c_str())}));
          auto flags = scope->getSPFlags() & ~DISubprogram::SPFlagDefinition &
                       ~DISubprogram::SPFlagLocalToUnit;
          clone->setSubprogram(DISubprogram::get(
              module.getContext(), scope->getScope(), name, name, scope->getFile(),
              scope->getLine(), scope->getType(), scope->getScopeLine(),
              scope->getContainingType(), scope->getVirtualIndex(),
              scope->getThisAdjustment(), scope->getFlags() & ~DINode::FlagAllCallsDescribed,
              flags, scope->getUnit(), scope->getTemplateParams(), scope->getDeclaration(),
              nullptr, scope->getThrownTypes(), MDTuple::get(module.getContext(), annotations)));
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
        if (auto *row = function->getMetadata(LLVMContext::MD_dbg))
          clone->setMetadata(LLVMContext::MD_dbg, row);
        for (const char *kind : {"ebpfos.source.value-abi"})
          if (auto *node = function->getMetadata(kind)) clone->setMetadata(kind, node);
        // The clone is a declaration: the body, if any, belongs to the
        // original and describes a variadic function's registers.
        found = clones.emplace(type, clone).first;
      }
      // Build the call again with the clone as callee. A CallInst's function
      // type cannot be edited in place, and a stale type is exactly what makes
      // LLVM find the call's parameters disagreeing with its declaration.
      SmallVector<Value *, 8> arguments(call->args());
      auto *replacement = CallInst::Create(found->second->getFunctionType(),
                                           found->second, arguments, "", call);
      replacement->setCallingConv(call->getCallingConv());
      replacement->setAttributes(call->getAttributes());
      replacement->setDebugLoc(call->getDebugLoc());
      if (auto *tail = dyn_cast<CallInst>(call)) {
        replacement->setTailCallKind(tail->getTailCallKind());
        replacement->copyMetadata(*tail);
      } else {
        replacement->copyMetadata(*call);
      }
      if (!call->use_empty()) call->replaceAllUsesWith(replacement);
      call->eraseFromParent();
      ++redirected;
    }
  }
  return redirected;
}

}

#endif