// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../componentizer/debug_linkage.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"

namespace aot {
// The census uses an offset result for closed writer calls. An ELF symbol is
// also callable by native Linux, so expose the original pointer and remove
// the corresponding compiler-owned decoder at each retained direct caller.
inline bool restoreCursorResult(llvm::Function &old) {
  using namespace llvm;
  auto marker = old.getFnAttribute("ebpfos.cursor.result");
  if (!marker.isValid()) return true;
  unsigned base;
  auto *saved = old.getMetadata("ebpfos.source.value-abi");
  auto *logical = saved && saved->getNumOperands() == 1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)) : nullptr;
  auto *scope = old.getSubprogram();
  if (!marker.isStringAttribute() || marker.getValueAsString().getAsInteger(10, base) ||
      base >= old.arg_size() || !old.getArg(base)->getType()->isPointerTy() ||
      !old.getReturnType()->isIntegerTy(64) || old.isVarArg() || !logical ||
      logical->getTypeArray().size() != old.arg_size() + 1 || !scope || !scope->getType() ||
      scope->getType()->getTypeArray().size() != old.arg_size() + 1) return false;
  SmallVector<CallInst *, 8> calls;
  for (Use &use : old.uses()) {
    auto *call = dyn_cast<CallInst>(use.getUser());
    if (!call || !call->isCallee(&use) || call->getFunctionType() != old.getFunctionType() ||
        call->hasOperandBundles() || call->isMustTailCall()) return false;
    calls.push_back(call);
  }
  auto &module = *old.getParent();
  SmallVector<Type *, 8> parameters;
  for (Argument &argument : old.args()) parameters.push_back(argument.getType());
  auto *next = Function::Create(FunctionType::get(old.getArg(base)->getType(), parameters, false),
      old.getLinkage(), old.getAddressSpace(), "", &module);
  next->copyAttributesFrom(&old);
  SmallVector<std::pair<unsigned, MDNode *>, 8> metadata;
  old.getAllMetadata(metadata);
  for (auto [kind, node] : metadata) next->setMetadata(kind, node);
  next->removeFnAttr("ebpfos.cursor.result");
  next->takeName(&old);
  next->splice(next->begin(), &old);
  for (Argument &argument : old.args()) {
    auto *replacement = next->getArg(argument.getArgNo());
    replacement->takeName(&argument);
    argument.replaceAllUsesWith(replacement);
  }
  for (BasicBlock &block : *next)
    if (auto *ret = dyn_cast<ReturnInst>(block.getTerminator())) {
      IRBuilder<> builder(ret);
      builder.SetCurrentDebugLocation(ret->getDebugLoc());
      builder.CreateRet(builder.CreateGEP(builder.getInt8Ty(), next->getArg(base),
          ret->getReturnValue(), "native.cursor"));
      ret->eraseFromParent();
    }
  auto signature = scope->getType()->getTypeArray();
  SmallVector<Metadata *, 8> types(signature.begin(), signature.end());
  types[0] = logical->getTypeArray()[0];
  auto *physical = DISubroutineType::get(module.getContext(), scope->getType()->getFlags(),
      scope->getType()->getCC(), MDTuple::get(module.getContext(), types));
  auto pending = DISubprogram::getTemporary(module.getContext(), scope->getScope(),
      scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(),
      physical, scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
      scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
      scope->getTemplateParams(), scope->getDeclaration(), nullptr, scope->getThrownTypes(),
      scope->getAnnotations(), scope->getTargetFuncName());
  if (next->isDeclaration()) {
    // Declaration scopes must be uniqued, including their retained formals.
    ebpfos::rebaseDebugSubprogram(*next, pending.get());
    auto *revised = MDNode::replaceWithUniqued(std::move(pending));
    revised->resolveCycles();
    next->setSubprogram(revised);
  } else {
    auto *revised = MDNode::replaceWithDistinct(std::move(pending));
    ebpfos::rebaseDebugSubprogram(*next, revised);
  }
  old.setSubprogram(nullptr);
  for (CallInst *call : calls) {
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *, 8> arguments(call->args());
    auto *replacement = builder.CreateCall(next, arguments, "native.cursor.result");
    replacement->setCallingConv(call->getCallingConv());
    replacement->setAttributes(call->getAttributes());
    replacement->copyMetadata(*call);
    SmallVector<User *, 4> decoders(call->users());
    for (User *user : decoders) {
      auto *decoder = dyn_cast<GetElementPtrInst>(user);
      if (!decoder || !decoder->getSourceElementType()->isIntegerTy(8) ||
          decoder->getNumIndices() != 1 || decoder->getOperand(1) != call ||
          decoder->getPointerOperand() != call->getArgOperand(base)) continue;
      decoder->replaceAllUsesWith(replacement);
      decoder->eraseFromParent();
    }
    // Optimization can consume the encoded offset directly, for example as
    // the length returned by the original source pointer subtraction. Keep
    // that value while still making the one existing call use the native ABI.
    if (!call->use_empty())
      call->replaceAllUsesWith(builder.CreateSub(
          builder.CreatePtrToInt(replacement, builder.getInt64Ty()),
          builder.CreatePtrToInt(arguments[base], builder.getInt64Ty()), "cursor.offset"));
    call->eraseFromParent();
  }
  old.eraseFromParent();
  return true;
}
}
