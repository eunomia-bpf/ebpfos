// SPDX-License-Identifier: GPL-2.0-only
// Put the actual GP-variadic body at its existing checked native entry.
#pragma once
#include "declarations.h"
#include "inline_packet_body.h"
#include "../idioms/native_varargs.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
namespace ebpfos::native_set {
inline llvm::json::Object inlineVariadicEntries(llvm::Module &module, const List &list) {
  using namespace llvm;
  LoopAnalysisManager loops; FunctionAnalysisManager functions;
  CGSCCAnalysisManager scc; ModuleAnalysisManager modules; PassBuilder builder;
  builder.registerLoopAnalyses(loops); builder.registerFunctionAnalyses(functions);
  builder.registerCGSCCAnalyses(scc); builder.registerModuleAnalyses(modules);
  builder.crossRegisterProxies(loops, functions, scc, modules);
  FunctionPassManager cleanup;
  cleanup.addPass(SROAPass(SROAOptions::ModifyCFG));
  cleanup.addPass(InstCombinePass()); cleanup.addPass(SimplifyCFGPass());
  std::map<std::string, SmallVector<CallInst *, 16>> groups;
  json::Array rows; unsigned changed = 0;
  for (auto &[name, registration] : list.entries) {
    if (!StringRef(name).starts_with("__ebpfos_native_words_") &&
        !StringRef(name).starts_with("__ebpfos_native_literal_words_")) continue;
    auto *entry = module.getFunction(name);
    json::Object row{{"entry", name}};
    CallInst *site = nullptr; unsigned calls = 0;
    if (entry && !entry->isDeclaration()) for (auto &instruction : instructions(entry))
      if (auto *call = dyn_cast<CallInst>(&instruction); call && !call->isDebugOrPseudoInst() &&
          !(call->getCalledFunction() && call->getCalledFunction()->isIntrinsic())) {
        ++calls; site = call;
      }
    auto *body = site ? site->getCalledFunction() : nullptr;
    if (!entry || entry->isDeclaration()) row["status"] = "missing entry body";
    else if (!body || !body->isVarArg()) row["status"] = "already direct body";
    else if (calls != 1 || body->isDeclaration() || !ebpfos::nativeVarargsCall(site, *body))
      row["status"] = "not an ordinary variadic forwarder";
    else {
      // A recursive or self-address-observing body must retain its original
      // interface; expanding one edge would leave a private ABI behind.
      bool self = false;
      for (User *user : body->users())
        if (auto *instruction = dyn_cast<Instruction>(user); instruction && instruction->getFunction() == body)
          self = true;
      if (self || body->isInterposable() || !body->isDSOLocal() ||
          body->hasFnAttribute(Attribute::Naked) || body->hasFnAttribute(Attribute::AllocSize))
        row["status"] = "unsupported recursive or attributed body";
      else {
        groups[body->getName().str()].push_back(site); row["status"] = "selected";
        row["native_body"] = body->getName();
      }
    }
    rows.push_back(std::move(row));
  }
  for (auto &[original, sites] : groups) {
    auto *body = module.getFunction(original);
    // Scope argument-frame conversion to this disposable clone. Native Linux
    // originals and all unrelated va_copy/va_end consumers remain unchanged.
    ValueToValueMapTy values;
    auto *copy = CloneFunction(body, values);
    if (body->getSubprogram() && copy->getSubprogram() == body->getSubprogram())
      report_fatal_error("variadic clone shares its original debug scope");
    copy->setName("__ebpfos_variadic_inline_body_" + body->getName());
    copy->setLinkage(GlobalValue::InternalLinkage); copy->setComdat(nullptr);
    // The clone's private va_state prototype must not share the original's
    // DWARF name. Pahole drops that genuine native FUNC when the inlined
    // abstract origin advertises a different prototype under the same name.
    if (auto *scope=copy->getSubprogram()) {
      auto *named=DISubprogram::getDistinct(module.getContext(),scope->getScope(),
          copy->getName(),copy->getName(),scope->getFile(),scope->getLine(),
          scope->getType(),scope->getScopeLine(),scope->getContainingType(),
          scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),
          scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit,scope->getUnit(),
          scope->getTemplateParams(),scope->getDeclaration(),nullptr,
          scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName());
      ebpfos::rebaseDebugSubprogram(*copy,named);
    }
    std::string name = copy->getName().str();
    for (auto *site : sites) site->setCalledFunction(copy);
    unsigned lowered = ebpfos::lowerNativeVarargs(module, copy);
    auto *prepared = module.getFunction(name);
    if (!lowered || !prepared || prepared->isVarArg()) {
      for (auto *site : sites) site->setCalledFunction(body);
      if (prepared && prepared->use_empty()) prepared->eraseFromParent();
      for (auto &value : rows) if (auto *row = value.getAsObject(); row && row->getString("native_body") == body->getName())
        (*row)["status"] = "unsupported SysV GP body";
      continue;
    }
    SmallVector<CallInst *, 16> calls;
    for (User *user : prepared->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != prepared)
        report_fatal_error("prepared variadic body has an unexpected user");
      calls.push_back(call);
    }
    if (calls.size() != sites.size()) report_fatal_error("variadic entry call count changed");
    for (auto *call : calls) {
      std::string entry = call->getFunction()->getName().str();
      auto *function = call->getFunction();
      auto result = ebpfos::native_set::inlinePacketBody(*call);
      if (!result.isSuccess()) report_fatal_error(Twine("cannot inline prepared variadic body: ") + result.getFailureReason());
      // Fold the local list copies and known-present incoming-frame check.
      // Run ordinary LLVM cleanup on this changed entry only; originals and
      // every other native function keep their instructions and attributes.
      cleanup.run(*function, functions);
      for (auto &value : rows) if (auto *row = value.getAsObject(); row && row->getString("entry") == entry)
        (*row)["status"] = "inlined";
      ++changed;
    }
    if (!prepared->use_empty()) report_fatal_error("prepared variadic body still escapes");
    prepared->eraseFromParent();
  }
  return json::Object{{"changed", changed}, {"entries", std::move(rows)}};
}
}
