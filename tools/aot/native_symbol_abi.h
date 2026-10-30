// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../componentizer/debug_linkage.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/IR/ConstantRange.h"
#include "llvm/Support/KnownBits.h"
#include "llvm/Transforms/Utils/Local.h"

namespace aot {
// Reverse the recorded finite-pointer result codec. Pointer PHIs/selects use
// the same edges and conditions as the encoded result; no new condition runs.
inline bool restoreSymbolResult(llvm::Function &old) {
  using namespace llvm;
  auto marker = old.getFnAttribute("ebpfos.symbol.results");
  if (!marker.isValid()) return true;
  if (!marker.isStringAttribute() || !old.getReturnType()->isIntegerTy(32) || old.isVarArg())
    return false;
  auto &module = *old.getParent();
  auto &context = module.getContext();
  struct Choice { int argument = -1; Constant *fixed = nullptr; };
  SmallVector<Choice, 8> choices;
  StringRef text = marker.getValueAsString();
  while (!text.empty()) {
    if (text.consume_front("N;")) {
      choices.push_back({-1, ConstantPointerNull::get(PointerType::get(context, 0))});
    } else if (text.consume_front("A")) {
      auto [index, rest] = text.split(';');
      unsigned argument;
      if (!rest.data() || index.getAsInteger(10, argument) || argument >= old.arg_size() ||
          !old.getArg(argument)->getType()->isPointerTy()) return false;
      choices.push_back({static_cast<int>(argument), nullptr});
      text = rest;
    } else {
      auto [length, rest] = text.split(':');
      uint64_t count, offset;
      if (!rest.data() || length.getAsInteger(10, count) || !count || count >= rest.size())
        return false;
      auto name = rest.take_front(count);
      rest = rest.drop_front(count);
      if (!rest.consume_front(":")) return false;
      auto [number, tail] = rest.split(';');
      if (!tail.data() || number.getAsInteger(10, offset)) return false;
      auto *global = module.getNamedGlobal(name);
      if (!global || global->getAddressSpace() || !global->getValueType()->isSized() ||
          offset > module.getDataLayout().getTypeAllocSize(global->getValueType())) return false;
      // The recorded offset is within this declared object (or one past).
      // Preserve nullable weak-symbol arithmetic without an inbounds claim.
      auto *address = ConstantExpr::getGetElementPtr(Type::getInt8Ty(context), global,
          ConstantInt::get(Type::getInt64Ty(context), offset), !global->hasExternalWeakLinkage());
      choices.push_back({-1, address});
      text = tail;
    }
    if (choices.size() > 256) return false;
  }
  auto *scope = old.getSubprogram();
  auto *saved = old.getMetadata("ebpfos.source.value-abi");
  auto *logical = saved && saved->getNumOperands() == 1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)) : nullptr;
  if (choices.empty() || !scope || !scope->getType() || !logical ||
      !logical->getTypeArray().size() ||
      scope->getType()->getTypeArray().size() != old.arg_size()+1) return false;
  auto *result = dyn_cast_or_null<DIType>(logical->getTypeArray()[0]);
  SmallPtrSet<DIType *, 8> seen;
  while (auto *derived = dyn_cast_or_null<DIDerivedType>(result)) {
    if (!seen.insert(derived).second) return false;
    unsigned tag = derived->getTag();
    if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
        tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
    result = derived->getBaseType();
  }
  auto *pointer = dyn_cast_or_null<DIDerivedType>(result);
  if (!pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
      pointer->getSizeInBits() != 64 || pointer->getDWARFAddressSpace()) return false;
  SmallVector<CallInst *, 8> calls;
  for (Use &use : old.uses()) {
    auto *call = dyn_cast<CallInst>(use.getUser());
    if (!call || !call->isCallee(&use) || call->getFunctionType() != old.getFunctionType() ||
        call->hasOperandBundles() || call->isMustTailCall()) return false;
    calls.push_back(call);
  }
  SmallVector<Type *, 8> parameters;
  for (Argument &arg : old.args()) parameters.push_back(arg.getType());
  auto *next = Function::Create(FunctionType::get(PointerType::get(context, 0), parameters, false),
      old.getLinkage(), old.getAddressSpace(), "", &module);
  next->copyAttributesFrom(&old);
  SmallVector<AttributeSet, 8> attributes;
  for (unsigned i = 0; i < old.arg_size(); i++) attributes.push_back(old.getAttributes().getParamAttrs(i));
  next->setAttributes(AttributeList::get(context, old.getAttributes().getFnAttrs(), {}, attributes));
  SmallVector<std::pair<unsigned, MDNode *>, 8> metadata;
  old.getAllMetadata(metadata);
  for (auto [kind, node] : metadata) next->setMetadata(kind, node);
  next->removeFnAttr("ebpfos.symbol.results");
  next->takeName(&old);
  next->splice(next->begin(), &old);
  for (Argument &arg : old.args()) {
    auto *replacement = next->getArg(arg.getArgNo());
    replacement->takeName(&arg);
    arg.replaceAllUsesWith(replacement);
  }
  auto choice = [&](unsigned index, CallInst *call = nullptr) -> Value * {
    if (index >= choices.size()) return nullptr;
    auto &item = choices[index];
    return item.argument >= 0 ? (call ? call->getArgOperand(item.argument) : next->getArg(item.argument)) : item.fixed;
  };
  AssumptionCache returnAssumptions(*next);
  LazyValueInfo returnValues(&returnAssumptions, &module.getDataLayout());
  DenseMap<Value *, Value *> decoded;
  auto decode = [&](auto &&self, Value *value) -> Value * {
    if (auto *number = dyn_cast<ConstantInt>(value))
      return number->getValue().getActiveBits() <= 32 ? choice(number->getZExtValue()) : nullptr;
    if (auto found = decoded.find(value); found != decoded.end()) return found->second;
    if (auto *phi = dyn_cast<PHINode>(value)) {
      auto *replacement = PHINode::Create(PointerType::get(context, 0), phi->getNumIncomingValues(),
                                          "native.symbol", phi);
      decoded[value] = replacement;
      for (unsigned i = 0; i < phi->getNumIncomingValues(); i++) {
        Value *encoded = phi->getIncomingValue(i);
        if (auto *known = returnValues.getConstantOnEdge(encoded,
                phi->getIncomingBlock(i), phi->getParent()))
          encoded = known;
        auto *incoming = self(self, encoded);
        if (!incoming) return nullptr;
        replacement->addIncoming(incoming, phi->getIncomingBlock(i));
      }
      return replacement;
    }
    auto *instruction = dyn_cast<Instruction>(value);
    if (!instruction) return nullptr;
    IRBuilder<> builder(instruction);
    builder.SetCurrentDebugLocation(instruction->getDebugLoc());
    if (auto *select = dyn_cast<SelectInst>(instruction)) {
      auto *yes = self(self, select->getTrueValue());
      auto *no = self(self, select->getFalseValue());
      return yes && no ? decoded[value] = builder.CreateSelect(select->getCondition(), yes, no) : nullptr;
    }
    if (auto *extend = dyn_cast<ZExtInst>(instruction); extend && extend->getSrcTy()->isIntegerTy(1) && choices.size() >= 2)
      return decoded[value] = builder.CreateSelect(extend->getOperand(0), choice(1), choice(0));
    if (choices.size() >= 2 && value->getType()->isIntegerTy() &&
        computeKnownBits(value, module.getDataLayout()).getMaxValue().ule(1)) {
      // InstCombine may keep the same source Boolean as an i32 AND rather
      // than a zext of i1. Recover that Boolean without adding a condition.
      builder.SetInsertPoint(instruction->getNextNode());
      return decoded[value] = builder.CreateSelect(
          builder.CreateTrunc(value, builder.getInt1Ty()), choice(1), choice(0));
    }
    auto *call = dyn_cast<CallInst>(value);
    auto *callee = call ? call->getCalledFunction() : nullptr;
    if (callee && !callee->isDeclaration() && value->getType()->isIntegerTy(32) &&
        !callee->hasFnAttribute("ebpfos.symbol.results")) {
      // A scalar computation can retain the original array index after the
      // pointer result was encoded. LLVM's return ranges delimit the same
      // existing choices; reconstruct their affine address without a guard.
      AssumptionCache assumptions(*callee);
      LazyValueInfo ranges(&assumptions, &module.getDataLayout());
      auto possible = ConstantRange::getEmpty(32);
      for (Instruction &item : instructions(callee))
        if (auto *ret = dyn_cast<ReturnInst>(&item))
          possible = possible.unionWith(ranges.getConstantRange(ret->getReturnValue(), ret, false));
      if (possible.isEmptySet() || possible.isFullSet() ||
          possible.getUnsignedMax().uge(choices.size())) return nullptr;
      unsigned first = possible.getUnsignedMin().getZExtValue();
      unsigned last = possible.getUnsignedMax().getZExtValue();
      SmallVector<APInt, 8> offsets;
      Value *base = nullptr;
      for (unsigned i = first; i <= last; i++) {
        if (choices[i].argument >= 0) return nullptr;
        APInt offset(64, 0);
        auto *source = choice(i)->stripAndAccumulateConstantOffsets(
            module.getDataLayout(), offset, true);
        if (!isa<GlobalVariable>(source) || (base && source != base)) return nullptr;
        base = source;offsets.push_back(offset);
      }
      APInt stride = offsets.size() > 1 ? offsets[1]-offsets[0] : APInt(64, 0);
      for (unsigned i = 0; i < offsets.size(); i++)
        if (offsets[i] != offsets[0]+stride*i) return nullptr;
      builder.SetInsertPoint(instruction->getNextNode());
      Value *index = builder.CreateZExt(value, builder.getInt64Ty());
      index = builder.CreateSub(index, builder.getInt64(first));
      Value *offset = builder.CreateAdd(builder.CreateMul(index,
          ConstantInt::get(context, stride)), ConstantInt::get(context, offsets[0]));
      return decoded[value] = builder.CreateGEP(builder.getInt8Ty(), base, offset);
    }
    return nullptr;
  };
  SmallVector<ReturnInst *, 8> returns;
  for (Instruction &instruction : instructions(next))
    if (auto *ret = dyn_cast<ReturnInst>(&instruction)) returns.push_back(ret);
  for (ReturnInst *ret : returns) {
    auto *value = decode(decode, ret->getReturnValue());
    if (!value) { errs() << "unsupported finite return in " << next->getName() << ": " << *ret << '\n'; return false; }
    IRBuilder<> builder(ret);
    builder.SetCurrentDebugLocation(ret->getDebugLoc());
    builder.CreateRet(value);
    ret->eraseFromParent();
  }
  for (CallInst *call : calls) {
    // Recognize the compiler's complete pointer decoder, retaining every
    // caller use of that pointer. Legacy codecs which lost that view are
    // pipeline defects; they must be recompiled with native pointer results.
    SmallVector<SelectInst *, 8> views;
    SmallVector<User *, 16> pending(call->users());
    SmallPtrSet<User *, 16> visited;
    while (!pending.empty()) {
      User *user = pending.pop_back_val();
      if (!visited.insert(user).second) continue;
      auto *instruction = dyn_cast<Instruction>(user);
      if (!instruction || (!isa<ICmpInst>(instruction) && !isa<SelectInst>(instruction))) continue;
      if (auto *select = dyn_cast<SelectInst>(instruction); select && select->getType()->isPointerTy())
        views.push_back(select);
      for (User *nextUser : user->users()) pending.push_back(nextUser);
    }
    auto evaluate = [&](auto &&self, Value *value, unsigned code, unsigned depth = 0) -> Value * {
      if (depth > 512) return nullptr;
      auto *select = dyn_cast<SelectInst>(value);
      if (!select) return value;
      auto *compare = dyn_cast<ICmpInst>(select->getCondition());
      if (!compare || compare->getOperand(0) != call ||
          (compare->getPredicate() != ICmpInst::ICMP_EQ && compare->getPredicate() != ICmpInst::ICMP_NE)) return value;
      auto *number = dyn_cast<ConstantInt>(compare->getOperand(1));
      if (!number) return nullptr;
      bool yes = number->equalsInt(code);
      if (compare->getPredicate() == ICmpInst::ICMP_NE) yes = !yes;
      return self(self, yes ? select->getTrueValue() : select->getFalseValue(), code, depth+1);
    };
    SmallVector<WeakTrackingVH, 8> complete;
    AssumptionCache assumptions(*call->getFunction());
    LazyValueInfo constraints(&assumptions, &module.getDataLayout());
    for (SelectInst *view : views) {
      bool valid = true;
      auto possible = constraints.getConstantRange(call, view, false);
      for (unsigned i = 0; i < choices.size(); i++) {
        // Simplification can move the NULL case into an existing branch,
        // leaving a complete decoder only for this block's incoming values.
        if (!possible.contains(APInt(32, i))) continue;
        auto *value = evaluate(evaluate, view, i);
        APInt actualOffset(64, 0), expectedOffset(64, 0);
        auto *actualBase = value ? value->stripAndAccumulateConstantOffsets(
            module.getDataLayout(), actualOffset, true) : nullptr;
        auto *expectedBase = choice(i, call)->stripAndAccumulateConstantOffsets(
            module.getDataLayout(), expectedOffset, true);
        bool same = actualBase && actualBase == expectedBase && actualOffset == expectedOffset;
        valid &= same;
      }
      if (valid) complete.push_back(view);
    }
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *, 8> args(call->args());
    auto *replacement = builder.CreateCall(next, args);
    replacement->setCallingConv(call->getCallingConv());
    replacement->setAttributes(AttributeList::get(context,
        call->getAttributes().getFnAttrs().removeAttribute(context, "ebpfos.symbol.results"), {}, attributes));
    replacement->copyMetadata(*call);
    replacement->setMetadata(LLVMContext::MD_range, nullptr);
    WeakTrackingVH previous(call);
    for (auto &candidate : complete) {
      auto *view = dyn_cast_or_null<SelectInst>(static_cast<Value *>(candidate));
      if (!view) continue;
      view->replaceAllUsesWith(replacement);
      RecursivelyDeleteTriviallyDeadInstructions(view);
    }
    if (previous) {
      SmallVector<User *, 8> scalarUses(call->users());
      for (User *user : scalarUses) {
        auto *compare = dyn_cast<ICmpInst>(user);
        if (!compare || (compare->getPredicate() != ICmpInst::ICMP_EQ &&
                         compare->getPredicate() != ICmpInst::ICMP_NE)) continue;
        auto *number = dyn_cast<ConstantInt>(compare->getOperand(1));
        if (compare->getOperand(0) != call || !number ||
            number->getZExtValue() >= choices.size()) continue;
        unsigned index = number->getZExtValue();
        Value *expected = choice(index, call);
        // This integer is a compiler-owned pointer codec. Restore its
        // logical pointer comparison, including when two choices alias.
        // The original C caller could not observe an ordinal distinction.
        builder.SetInsertPoint(compare);
        builder.SetCurrentDebugLocation(compare->getDebugLoc());
        compare->replaceAllUsesWith(builder.CreateICmp(compare->getPredicate(), replacement, expected));
        compare->eraseFromParent();
      }
      if (!call->use_empty()) { errs() << "unsupported finite caller of " << next->getName() << ": " << *call << '\n'; for (User *user : call->users()) errs() << *user << '\n'; return false; }
      call->eraseFromParent();
    }
  }
  auto types = scope->getType()->getTypeArray();
  SmallVector<Metadata *, 8> signature(types.begin(), types.end());
  signature[0] = logical->getTypeArray()[0];
  auto *physical = DISubroutineType::get(context, scope->getType()->getFlags(),
      scope->getType()->getCC(), MDTuple::get(context, signature));
  auto revised = DISubprogram::getTemporary(context, scope->getScope(), scope->getName(),
      scope->getLinkageName(), scope->getFile(), scope->getLine(), physical, scope->getScopeLine(),
      scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
      scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(), scope->getDeclaration(), nullptr,
      scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName());
  ebpfos::rebaseDebugSubprogram(*next, revised.get());
  auto *debug = next->isDeclaration() ? MDNode::replaceWithUniqued(std::move(revised)) :
                                      MDNode::replaceWithDistinct(std::move(revised));
  debug->resolveCycles();next->setSubprogram(debug);
  next->setMetadata("ebpfos.source.transport-abi", MDNode::get(context, {physical}));
  old.setSubprogram(nullptr);old.eraseFromParent();
  return true;
}
}
