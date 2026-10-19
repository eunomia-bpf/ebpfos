// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "call_sites.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos::native_set {
inline constexpr char sourceBoundarySuffix[] = ".source-native-boundary";

// Resolve a frontend's opaque call declaration only through the current native
// selection. This adds no registration: NativeSet checks the declaration,
// image prototype, contracts and call arguments in its ordinary import loop.
inline void selectSourceBoundaries(llvm::Module &module, List &list) {
  using namespace llvm;
  for (Function &function : module) {
    StringRef name = function.getName();
    if (!name.consume_back(sourceBoundarySuffix)) continue;
    // Named extraction retains the source ABI but may cut arbitrary function
    // metadata. Resolve the deterministic spelling, never an image-local ID.
    auto selected = list.sources.find(name.str());
    if (!function.isDeclaration() || selected == list.sources.end())
      report_fatal_error("opaque source call has no declared native boundary");
    auto inserted = list.sources.emplace(function.getName().str(), selected->second);
    if (!inserted.second && inserted.first->second != selected->second)
      report_fatal_error("opaque source call has a conflicting native selection");
  }
}

// Keep the original body and all stored addresses intact. Only direct native
// calls get an opaque declaration before IPO can erase unused actual values.
// The separate declaration carries the complete original physical signature.
inline unsigned opaqueSourceCalls(llvm::Function &source, llvm::DIBuilder &debug) {
  using namespace llvm;
  auto *scope = source.getSubprogram();
  if (!scope || !scope->getType() || source.isVarArg() ||
      !scope->getAnnotations().empty()) return 0;
  for (DINode *node : scope->getRetainedNodes())
    if (auto *variable = dyn_cast<DILocalVariable>(node))
      if (!variable->getAnnotations().empty()) return 0;
  SmallVector<CallBase *, 8> calls;
  for (CallBase *call : directCallSites(source))
    if (call->getCalledFunction() == &source &&
        call->getFunctionType() == source.getFunctionType() &&
        call->getCallingConv() == source.getCallingConv() &&
        !call->isMustTailCall() && !call->hasOperandBundles()) calls.push_back(call);
  if (calls.empty()) return 0;
  auto &module = *source.getParent();
  std::string name = (source.getName() + sourceBoundarySuffix).str();
  if (module.getNamedValue(name)) report_fatal_error("opaque source call name collision");
  auto *entry = Function::Create(source.getFunctionType(), GlobalValue::ExternalLinkage,
                                source.getAddressSpace(), name, &module);
  entry->setCallingConv(source.getCallingConv());
  entry->setAttributes(source.getAttributes());
  auto *declaration = debug.createFunction(scope->getScope(), scope->getName(), name,
      scope->getFile(), scope->getLine(), scope->getType(), scope->getScopeLine(),
      scope->getFlags() & ~DINode::FlagAllCallsDescribed, DISubprogram::SPFlagZero);
  entry->setSubprogram(declaration);
  entry->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {scope->getType()}));
  for (CallBase *call : calls) call->setCalledFunction(entry);
  return calls.size();
}
}
