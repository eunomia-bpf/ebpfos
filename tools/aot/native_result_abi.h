// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../componentizer/debug_linkage.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Scalar/SROA.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"

namespace aot {
// Read the compiler's integer-result storage grammar, rather than guessing
// a result from a particular store which optimization can split into fields.
inline llvm::Type *resultStorage(llvm::LLVMContext &context, llvm::StringRef &text,
                                 unsigned depth = 0) {
  using namespace llvm;
  if (depth > 32) return nullptr;
  if (text.consume_front("i")) {
    size_t digits = text.find_first_not_of("0123456789");
    if (digits == StringRef::npos) digits = text.size();
    unsigned width;
    if (!digits || text.take_front(digits).getAsInteger(10, width) || !width || width > 64)
      return nullptr;
    text = text.drop_front(digits);
    return IntegerType::get(context, width);
  }
  if (text.consume_front("[")) {
    auto parts = text.split(':');
    uint64_t count;
    if (parts.first.getAsInteger(10, count) || !count || count > 256) return nullptr;
    text = parts.second;
    auto *element = resultStorage(context, text, depth+1);
    if (!element || !text.consume_front("]")) return nullptr;
    return ArrayType::get(element, count);
  }
  bool packed = text.consume_front("p");
  if (!text.consume_front("{")) return nullptr;
  SmallVector<Type *, 8> fields;
  while (!text.consume_front("}")) {
    if (fields.size() >= 256) return nullptr;
    auto *field = resultStorage(context, text, depth+1);
    if (!field || !text.consume_front(";")) return nullptr;
    fields.push_back(field);
  }
  return fields.empty() ? nullptr : StructType::get(context, fields, packed);
}

inline void resultDebug(llvm::Function &function, llvm::DISubprogram *scope,
                        llvm::DIType *result, unsigned removed) {
  using namespace llvm;
  auto oldTypes = scope->getType()->getTypeArray();
  SmallVector<Metadata *, 8> types(oldTypes.begin(), oldTypes.end());
  types[0] = result;
  types.erase(types.begin()+removed+1);
  auto *physical = DISubroutineType::get(function.getContext(), scope->getType()->getFlags(),
      scope->getType()->getCC(), MDTuple::get(function.getContext(), types));
  auto pending = DISubprogram::getTemporary(function.getContext(), scope->getScope(),
      scope->getName(), scope->getLinkageName(), scope->getFile(), scope->getLine(), physical,
      scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
      scope->getThisAdjustment(), scope->getFlags(), scope->getSPFlags(), scope->getUnit(),
      scope->getTemplateParams(), scope->getDeclaration(), nullptr, scope->getThrownTypes(),
      scope->getAnnotations(), scope->getTargetFuncName());
  ebpfos::rebaseDebugSubprogram(function, pending.get());
  DenseMap<DILocalVariable *, DILocalVariable *> mapped;
  auto local = [&](DILocalVariable *variable) {
    if (variable->getScope() != pending.get() || !variable->getArg()) return variable;
    auto [found, inserted] = mapped.try_emplace(variable, nullptr);
    if (inserted) {
      unsigned argument = variable->getArg();
      argument = argument == removed+1 ? 0 : argument > removed+1 ? argument-1 : argument;
      found->second = DILocalVariable::get(function.getContext(), pending.get(), variable->getName(),
          variable->getFile(), variable->getLine(), variable->getType(), argument,
          variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
    }
    return found->second;
  };
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : pending->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? local(cast<DILocalVariable>(node)) : node);
  for (Instruction &instruction : instructions(function)) {
    if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(local(value->getVariable()));
    for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(local(value.getVariable()));
  }
  pending->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  auto *revised = function.isDeclaration() ? MDNode::replaceWithUniqued(std::move(pending)) :
                                            MDNode::replaceWithDistinct(std::move(pending));
  revised->resolveCycles();
  function.setSubprogram(revised);
  function.setMetadata("ebpfos.source.transport-abi", MDNode::get(function.getContext(), {physical}));
}

inline bool restoreIntegerResult(llvm::Function &old) {
  using namespace llvm;
  auto marker = old.getFnAttribute("ebpfos.integer.result");
  if (!marker.isValid()) return true;
  if (!marker.isStringAttribute() || !old.getReturnType()->isVoidTy() || old.arg_empty() || old.isVarArg())
    return false;
  auto &module = *old.getParent();
  StringRef text = marker.getValueAsString();
  bool sret = text.consume_front("sret:");
  Type *storage = nullptr;
  if (sret && text.consume_front("bytes")) {
    unsigned bytes;
    if (text.getAsInteger(10, bytes) || !bytes || bytes > 256) return false;
    storage = ArrayType::get(Type::getInt8Ty(module.getContext()), bytes);
    text = {};
  } else storage = resultStorage(module.getContext(), text);
  auto *scope = old.getSubprogram();
  auto *saved = old.getMetadata("ebpfos.source.value-abi");
  auto *logical = saved && saved->getNumOperands() == 1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)) : nullptr;
  if (!storage || !text.empty() || module.getDataLayout().getTypeAllocSize(storage) > 256 ||
      !scope || !scope->getType() || scope->getType()->getTypeArray().size() != old.arg_size()+1 ||
      !logical || !logical->getTypeArray().size()) return false;
  auto *result = dyn_cast_or_null<DIType>(logical->getTypeArray()[0]);
  unsigned removed = sret ? 0 : old.arg_size()-1;
  auto *output = old.getArg(removed);
  if (!result || !output->getType()->isPointerTy()) return false;
  SmallVector<CallInst *, 8> calls;
  for (Use &use : old.uses()) {
    auto *call = dyn_cast<CallInst>(use.getUser());
    if (!call || !call->isCallee(&use) || call->getFunctionType() != old.getFunctionType() ||
        call->hasOperandBundles() || call->isMustTailCall()) return false;
    calls.push_back(call);
  }
  if (sret) {
    auto attribute = Attribute::getWithStructRetType(module.getContext(), storage);
    old.addParamAttr(0, attribute);
    for (CallInst *call : calls) call->addParamAttr(0, attribute);
    old.removeFnAttr("ebpfos.integer.result");
    resultDebug(old, scope, result, 0);
    return true;
  }
  SmallVector<Type *, 8> parameters;
  SmallVector<AttributeSet, 8> attributes;
  for (Argument &argument : old.args()) if (&argument != output) {
    parameters.push_back(argument.getType());
    attributes.push_back(old.getAttributes().getParamAttrs(argument.getArgNo()));
  }
  auto *next = Function::Create(FunctionType::get(storage, parameters, false), old.getLinkage(),
      old.getAddressSpace(), "", &module);
  next->copyAttributesFrom(&old);
  next->setAttributes(AttributeList::get(module.getContext(), old.getAttributes().getFnAttrs(), {}, attributes));
  SmallVector<std::pair<unsigned, MDNode *>, 8> metadata;
  old.getAllMetadata(metadata);
  for (auto [kind, node] : metadata) next->setMetadata(kind, node);
  next->removeFnAttr("ebpfos.integer.result");
  next->takeName(&old);
  next->splice(next->begin(), &old);
  for (Argument &argument : old.args()) if (&argument != output) {
    auto *replacement = next->getArg(argument.getArgNo());
    replacement->takeName(&argument);
    argument.replaceAllUsesWith(replacement);
  }
  if (!next->isDeclaration()) {
    IRBuilder<> entry(&*next->getEntryBlock().getFirstInsertionPt());
    auto *slot = entry.CreateAlloca(storage, nullptr, "native.result");
    slot->setAlignment(module.getDataLayout().getABITypeAlign(storage));
    output->replaceAllUsesWith(slot);
    for (BasicBlock &block : *next) if (auto *ret = dyn_cast<ReturnInst>(block.getTerminator())) {
      IRBuilder<> builder(ret);
      builder.SetCurrentDebugLocation(ret->getDebugLoc());
      builder.CreateRet(builder.CreateLoad(storage, slot));
      ret->eraseFromParent();
    }
  }
  resultDebug(*next, scope, result, removed);
  old.setSubprogram(nullptr);
  for (CallInst *call : calls) {
    IRBuilder<> builder(call);
    builder.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *, 8> arguments(call->args());
    auto *destination = arguments.pop_back_val();
    auto *replacement = builder.CreateCall(next, arguments);
    replacement->setCallingConv(call->getCallingConv());
    SmallVector<AttributeSet, 8> callAttributes;
    for (unsigned i = 0; i < arguments.size(); i++) callAttributes.push_back(call->getAttributes().getParamAttrs(i));
    replacement->setAttributes(AttributeList::get(module.getContext(), call->getAttributes().getFnAttrs(), {}, callAttributes));
    replacement->copyMetadata(*call);
    builder.CreateAlignedStore(replacement, destination, module.getDataLayout().getABITypeAlign(storage));
    call->eraseFromParent();
  }
  old.eraseFromParent();
  if (!next->isDeclaration()) {
    LoopAnalysisManager loops; FunctionAnalysisManager functions;
    CGSCCAnalysisManager cgscc; ModuleAnalysisManager modules;
    PassBuilder passes;
    passes.registerModuleAnalyses(modules); passes.registerCGSCCAnalyses(cgscc);
    passes.registerFunctionAnalyses(functions); passes.registerLoopAnalyses(loops);
    passes.crossRegisterProxies(loops, functions, cgscc, modules);
    FunctionPassManager cleanup;
    cleanup.addPass(SROAPass(SROAOptions::ModifyCFG)); cleanup.addPass(InstCombinePass());
    cleanup.run(*next, functions);
  }
  return true;
}
}
