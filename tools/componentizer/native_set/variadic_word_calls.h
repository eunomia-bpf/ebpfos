// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "variadic_words.h"
#include "declarations.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Support/MD5.h"
#include "llvm/ADT/SmallString.h"

namespace ebpfos::native_set {
inline std::string variadicWordSource(const VariadicWords &words) {
  llvm::MD5 hash; hash.update(words.format); llvm::MD5::MD5Result digest; hash.final(digest);
  llvm::SmallString<32> name; llvm::MD5::stringifyResult(digest, name);
  return words.call->getCalledFunction()->getName().str() + ".native_words_" +
      std::to_string(words.fixed) + "_" + (words.profile.empty() ? "none" : words.profile) + "_" + name.str().str();
}
inline llvm::DIType *variadicStringType(llvm::DITypeRefArray types, unsigned fixed) {
  using namespace llvm;
  // The format is the last fixed formal. An earlier char pointer can be a
  // writable output buffer and cannot supply the string argument contract.
  if (fixed && fixed < types.size()) {
    auto *type = types[fixed];
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      if (derived->getTag() == dwarf::DW_TAG_pointer_type) {
        type = derived->getBaseType();
        while (auto *qualifier = dyn_cast_or_null<DIDerivedType>(type)) {
          if (qualifier->getTag() != dwarf::DW_TAG_const_type &&
              qualifier->getTag() != dwarf::DW_TAG_volatile_type &&
              qualifier->getTag() != dwarf::DW_TAG_typedef) break;
          type = qualifier->getBaseType();
        }
        auto *basic = dyn_cast_or_null<DIBasicType>(type);
        if (basic && basic->getName() == "char" && basic->getSizeInBits() == 8) return types[fixed];
        break;
      }
      if (derived->getTag() != dwarf::DW_TAG_const_type &&
          derived->getTag() != dwarf::DW_TAG_volatile_type &&
          derived->getTag() != dwarf::DW_TAG_typedef) break;
      type = derived->getBaseType();
    }
  }
  return nullptr;
}
// This restores values already present in a compiler-generated frame. The
// ordinary NativeSet importer still checks the matching image prototype and
// every resulting outgoing call. No registered helper means no rewrite.
inline unsigned bindVariadicWordCalls(llvm::Module &module, const List &list) {
  using namespace llvm;
  SmallVector<CallInst *> calls;
  for (Function &function : module) for (BasicBlock &block : function)
    for (Instruction &instruction : block) if (auto *call = dyn_cast<CallInst>(&instruction))
      if (auto *callee = call->getCalledFunction(); callee && callee->hasFnAttribute("ebpfos.varargs"))
        calls.push_back(call);
  DIBuilder debug(module, true); unsigned changed = 0;
  auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  for (CallInst *call : calls) {
    auto words = recoverVariadicWords(*call);
    if (!words.reason.empty()) continue;
    std::string source = variadicWordSource(words);
    auto mapping = list.sources.find(source);
    if (mapping == list.sources.end() || !list.entries.count(mapping->second)) continue;
    auto *old = call->getCalledFunction();
    auto *abi = old->getMetadata("ebpfos.source.value-abi");
    auto *signature = abi && abi->getNumOperands() == 1 ?
        dyn_cast_or_null<DISubroutineType>(abi->getOperand(0).get()) : nullptr;
    auto types = signature ? signature->getTypeArray() : DITypeRefArray();
    auto *scope = old->getSubprogram();
    if (!scope || types.size() != words.fixed + 2 || types[types.size()-1]) continue;
    auto *string = variadicStringType(types, words.fixed);
    if (words.profile.find('s') != std::string::npos && !string) continue;
    SmallVector<Type *> parameters; SmallVector<Metadata *> descriptions{types[0]};
    SmallVector<AttributeSet> attributes;
    bool supported = true;
    for (unsigned i = 0; i < words.arguments.size(); ++i) {
      auto *value = words.arguments[i]; parameters.push_back(value->getType());
      if (i < words.fixed) {
        supported &= types[i + 1] != nullptr;
        descriptions.push_back(types[i + 1]); attributes.push_back(call->getAttributes().getParamAttrs(i));
      } else {
        descriptions.push_back(value->getType()->isPointerTy() ? string : word);
        attributes.push_back(AttributeSet());
      }
    }
    if (!supported) continue;
    auto *type = FunctionType::get(call->getType(), parameters, false);
    const auto &native = mapping->second;
    auto *helper = module.getFunction(native);
    if (helper && (helper->getFunctionType() != type || !helper->isDeclaration())) continue;
    if (!helper) {
      helper = Function::Create(type, GlobalValue::ExternalLinkage, native, module);
      auto *description = debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
      auto *named = DISubprogram::get(module.getContext(), scope->getScope(), native, native,
          scope->getFile(), scope->getLine(), description, scope->getScopeLine(), nullptr, 0, 0,
          DINode::FlagPrototyped, DISubprogram::SPFlagZero, nullptr);
      helper->setSubprogram(named);
      helper->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {description}));
    }
    IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
    auto *next = builder.CreateCall(helper, words.arguments);
    next->setCallingConv(CallingConv::C);
    next->setAttributes(AttributeList::get(module.getContext(), AttributeSet(),
        call->getAttributes().getRetAttrs(), attributes));
    // Preserve source call annotations other than the obsolete packet ABI.
    next->copyMetadata(*call); next->takeName(call);
    call->replaceAllUsesWith(next); call->eraseFromParent(); ++changed;
    if (old->isDeclaration() && old->use_empty()) old->eraseFromParent();
  }
  debug.finalize(); return changed;
}
} // namespace ebpfos::native_set
