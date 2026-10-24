// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "variadic_words.h"
#include "literal_variadic_name.h"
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
inline llvm::CallInst *bindVariadicWordCall(llvm::Module &module,const List &list,
    llvm::DIBuilder &debug,const VariadicWords &words,bool emit=true) {
  using namespace llvm;
  auto *call=words.call;
  auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    std::string source = variadicWordSource(words);
    // Source lowering can keep the original spelling when no escaped native
    // body needs a private clone. Both forms carry the same source-value ABI.
    // Accept only an explicitly registered alias; final image checks still run.
    if (!call->getCalledFunction()->getName().starts_with("__ebpfos_direct_varargs_")) {
      std::string cloned = "__ebpfos_direct_varargs_" + source;
      if (list.sources.count(cloned + ".literal-format") || list.sources.count(cloned)) source = cloned;
    }
    // Removing the format pointer also changes its identity. Require the
    // source's global unnamed_addr promise, an immutable whole C string, and
    // the exact format carried by the registered target name. Named arrays,
    // interior pointers and dynamic formats keep their ordinary boundary.
    auto *formatValue = words.arguments[words.fixed - 1];
    int64_t offset = 0;
    auto *formatGlobal = dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(
        formatValue, offset, module.getDataLayout()));
    bool literal = formatGlobal && formatGlobal->isConstant() && formatGlobal->hasDefinitiveInitializer() &&
        formatGlobal->hasGlobalUnnamedAddr() && !offset;
    auto mapping = literal ? list.sources.find(source + ".literal-format") : list.sources.end();
    if (mapping != list.sources.end()) {
      StringRef original; unsigned fixed = 0; std::string profile, format;
      StringRef callee = call->getCalledFunction()->getName();
      callee.consume_front("__ebpfos_direct_varargs_");
      literal = literalVariadicName(mapping->second, original, fixed, profile, format) &&
          original == callee && fixed == words.fixed && profile == words.profile && format == words.format;
      if (!literal) mapping = list.sources.end();
    } else literal = false;
    if (mapping == list.sources.end()) { mapping = list.sources.find(source); literal = false; }
    if (mapping == list.sources.end() || !list.entries.count(mapping->second)) return nullptr;
    if (!literal && words.arguments.size() > 5) return nullptr;
    auto *old = call->getCalledFunction();
    auto *abi = old->getMetadata("ebpfos.source.value-abi");
    auto *signature = abi && abi->getNumOperands() == 1 ?
        dyn_cast_or_null<DISubroutineType>(abi->getOperand(0).get()) : nullptr;
    auto *scope = old->getSubprogram();
    if (!signature && old->isVarArg() && scope) signature = scope->getType();
    auto types = signature ? signature->getTypeArray() : DITypeRefArray();
    if (!scope || types.size() != words.fixed + 2 || types[types.size()-1]) return nullptr;
    auto *string = variadicStringType(types, words.fixed);
    if (words.profile.find('s') != std::string::npos && !string) return nullptr;
    SmallVector<Type *> parameters; SmallVector<Metadata *> descriptions{types[0]};
    SmallVector<AttributeSet> attributes;
    bool supported = true;
    for (unsigned i = 0; i < words.arguments.size(); ++i) {
      if (literal && i == words.fixed - 1) continue;
      auto *value = words.arguments[i];
      auto *type = i >= words.fixed && value->getType()->isIntegerTy(32) ?
          Type::getInt64Ty(module.getContext()) : value->getType();
      parameters.push_back(type);
      if (i < words.fixed) {
        supported &= types[i + 1] != nullptr;
        descriptions.push_back(types[i + 1]); attributes.push_back(call->getAttributes().getParamAttrs(i));
      } else {
        descriptions.push_back(value->getType()->isPointerTy() ? string : word);
        attributes.push_back(AttributeSet());
      }
    }
    if (!supported) return nullptr;
    auto *type = FunctionType::get(call->getType(), parameters, false);
    const auto &native = mapping->second;
    auto *helper = module.getFunction(native);
    if (helper && (helper->getFunctionType() != type || !helper->isDeclaration())) return nullptr;
    if (!emit) return call;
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
    SmallVector<Value *, 8> arguments;
    for (unsigned i = 0; i < words.arguments.size(); ++i)
      if (!literal || i != words.fixed - 1) {
        Value *value = words.arguments[i];
        if (i >= words.fixed && value->getType()->isIntegerTy(32))
          value = builder.CreateZExt(value, Type::getInt64Ty(module.getContext()));
        arguments.push_back(value);
      }
    auto *next = builder.CreateCall(helper, arguments);
    next->setCallingConv(CallingConv::C);
    next->setAttributes(AttributeList::get(module.getContext(), AttributeSet(),
        call->getAttributes().getRetAttrs(), attributes));
    // Preserve source call annotations other than the obsolete packet ABI.
    next->copyMetadata(*call); next->takeName(call);
    call->replaceAllUsesWith(next); call->eraseFromParent();
    if (old->isDeclaration() && old->use_empty()) old->eraseFromParent();
  return next;
}
inline unsigned bindVariadicWordCalls(llvm::Module &module,const List &list) {
  using namespace llvm;
  SmallVector<CallInst *,8> calls;
  for(Function &function:module)for(BasicBlock &block:function)
    for(Instruction &instruction:block)if(auto *call=dyn_cast<CallInst>(&instruction))
      if(auto *callee=call->getCalledFunction();callee &&
          (callee->hasFnAttribute("ebpfos.varargs") || callee->isVarArg()))calls.push_back(call);
  DIBuilder debug(module,true);unsigned changed=0;
  for(CallInst *call:calls) {
    auto words=recoverVariadicWords(*call,6);
    if(words.reason.empty()) {changed+=bindVariadicWordCall(module,list,debug,words)!=nullptr;continue;}
    auto arms=finiteVariadicWords(words);
    if(arms.size()!=2 || !bindVariadicWordCall(module,list,debug,arms[0],false) ||
        !bindVariadicWordCall(module,list,debug,arms[1],false))continue;
    auto *choice=cast<SelectInst>(words.arguments[words.fixed-1]);
    auto *block=call->getParent();auto *function=block->getParent();
    auto *continuation=block->splitBasicBlock(call->getIterator(),"format.continue");
    block->getTerminator()->eraseFromParent();
    auto *yes=BasicBlock::Create(module.getContext(),"format.true",function,continuation);
    auto *no=BasicBlock::Create(module.getContext(),"format.false",function,continuation);
    // A select can carry an indeterminate scalar without branching on it.
    // Freeze only this scalar choice so lowering introduces no stronger UB;
    // the two validated source literals and all pointer contracts stay exact.
    IRBuilder<> control(block);
    auto *condition=control.CreateFreeze(choice->getCondition(),"format.condition");
    BranchInst::Create(yes,no,condition,block);
    PHINode *result=call->getType()->isVoidTy()?nullptr:
        PHINode::Create(call->getType(),2,"format.result",call);
    for(unsigned i=0;i<2;++i) {
      auto *path=i?no:yes;
      auto *copy=cast<CallInst>(call->clone());copy->insertInto(path,path->end());
      arms[i].call=copy;
      auto *next=bindVariadicWordCall(module,list,debug,arms[i]);
      assert(next && "finite format preflight must remain valid");
      if(result)result->addIncoming(next,path);
      BranchInst::Create(continuation,path);
    }
    auto *original=call->getCalledFunction();
    if(result)call->replaceAllUsesWith(result);
    call->eraseFromParent();
    if(original->isDeclaration() && original->use_empty())original->eraseFromParent();
    ++changed;
  }
  debug.finalize();return changed;
}
} // namespace ebpfos::native_set
