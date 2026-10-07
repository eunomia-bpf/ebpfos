// SPDX-License-Identifier: GPL-2.0-only
// Preserve an equality already established by every direct private caller.
#pragma once
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/Transforms/Utils/Cloning.h"
namespace ebpfos {
// Source variables keep their logical identity; BTF formal slots describe
// the actual reduced private ABI. An eliminated source parameter is a local
// alias, not a second formal parameter occupying a surviving slot.
inline void describeEqualArgumentABI(llvm::Function &function,
    llvm::ArrayRef<unsigned> survivors) {
  using namespace llvm;
  DISubprogram *old = function.getSubprogram();
  if (!old || !old->getType()) return;
  auto originalTypes = old->getType()->getTypeArray();
  if (!originalTypes.size() || llvm::any_of(survivors, [&](unsigned index) {
        return index + 1 >= originalTypes.size();
      })) return;
  DIBuilder debug(*function.getParent());
  SmallVector<Metadata *, 8> types{originalTypes[0]};
  for (unsigned index : survivors) types.push_back(originalTypes[index + 1]);
  auto *scope = MDNode::replaceWithDistinct(old->clone());
  scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
  DebugLinkageScopes scopes(old, scope);
  DenseMap<DILocalVariable *, DILocalVariable *> variables;
  auto variable = [&](DILocalVariable *source) {
    auto *mapped = cast<DILocalVariable>(scopes.map(source));
    if (mapped->getScope() != scope || !mapped->getArg()) return mapped;
    auto found = variables.find(mapped);
    if (found != variables.end()) return found->second;
    unsigned formal = 0;
    for (unsigned index = 0; index < survivors.size(); ++index)
      if (survivors[index] + 1 == mapped->getArg()) formal = index + 1;
    auto *revised = DILocalVariable::get(function.getContext(), scope,
        mapped->getName(), mapped->getFile(), mapped->getLine(), mapped->getType(),
        formal, mapped->getFlags(), mapped->getAlignInBits(), mapped->getAnnotations());
    variables[mapped] = revised;
    return revised;
  };
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : old->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? variable(cast<DILocalVariable>(node))
                                               : scopes.map(node));
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  for (Instruction &instruction : instructions(function)) {
    if (auto loc = instruction.getDebugLoc())
      instruction.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(loc.get()))));
    if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop))
      instruction.setMetadata(LLVMContext::MD_loop, cast<MDNode>(scopes.map(loop)));
    if (auto *description = dyn_cast<DbgVariableIntrinsic>(&instruction))
      description->setVariable(variable(description->getVariable()));
    else if (auto *label = dyn_cast<DbgLabelInst>(&instruction))
      label->setArgOperand(0, MetadataAsValue::get(function.getContext(),
          scopes.map(label->getLabel())));
    for (DPValue &value : instruction.getDbgValueRange()) {
      value.setVariable(variable(value.getVariable()));
      if (auto loc = value.getDebugLoc())
        value.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(loc.get()))));
    }
  }
  function.setSubprogram(scope);
  debug.finalize();
}
inline unsigned recoverPrivateArgumentEqualities(llvm::Module &module) {
  using namespace llvm;
  unsigned changed = 0;
  SmallVector<Function *, 16> functions;
  for (Function &function : module) functions.push_back(&function);
  for (Function *source : functions) {
    Function &function = *source;
    if (function.isDeclaration() || !function.hasLocalLinkage() ||
        function.isVarArg()) continue;
    if (auto *scope = function.getSubprogram())
      if (!scope->getType() ||
          scope->getType()->getTypeArray().size() != function.arg_size() + 1) continue;
    SmallVector<CallInst *, 8> callers;
    bool unsupported = false;
    for (User *user : function.users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != &function ||
          call->getFunction() == &function || call->isMustTailCall() ||
          call->getNumOperandBundles()) { unsupported = true; break; }
      callers.push_back(call);
    }
    if (unsupported || callers.empty()) continue;
    SmallVector<unsigned, 8> canonical, survivors;
    for (unsigned index = 0; index < function.arg_size(); ++index) canonical.push_back(index);
    // Identical actual pointer values need not denote identical formals:
    // byval copies, special ABI slots and parameter-specific memory promises
    // survive the call. Only merge ordinary slots with identical attributes.
    auto ordinary = [](AttributeSet attributes) {
      for (auto kind : {Attribute::NoAlias, Attribute::ByVal, Attribute::ByRef,
                        Attribute::InAlloca, Attribute::Preallocated,
                        Attribute::StructRet, Attribute::Nest,
                        Attribute::SwiftSelf, Attribute::SwiftError})
        if (attributes.hasAttribute(kind)) return false;
      return true;
    };
    unsigned reduced = 0;
    for (unsigned index = 1; index < function.arg_size(); ++index) {
      Argument *argument = function.getArg(index);
      if (argument->use_empty() || !argument->getType()->isPointerTy() ||
          !ordinary(function.getAttributes().getParamAttrs(index))) continue;
      for (unsigned earlier = 0; earlier < index; ++earlier) {
        Argument *replacement = function.getArg(earlier);
        if (replacement->getType() != argument->getType() ||
            function.getAttributes().getParamAttrs(earlier) !=
                function.getAttributes().getParamAttrs(index)) continue;
        if (!llvm::all_of(callers, [&](CallInst *call) {
              auto attributes = call->getAttributes().getParamAttrs(index);
              return ordinary(attributes) && attributes ==
                  call->getAttributes().getParamAttrs(earlier) &&
                  call->getArgOperand(index) == call->getArgOperand(earlier);
            })) continue;
        canonical[index] = canonical[earlier];
        errs() << "private_argument_equality " << function.getName() << " arg="
               << index << " equal_to=" << earlier << " callers="
               << callers.size() << '\n';
        ++reduced;
        break;
      }
    }
    if (!reduced) continue;
    SmallVector<Type *, 8> types;
    SmallVector<AttributeSet, 8> attributes;
    for (unsigned index = 0; index < canonical.size(); ++index)
      if (canonical[index] == index) {
        survivors.push_back(index);
        types.push_back(function.getArg(index)->getType());
        attributes.push_back(function.getAttributes().getParamAttrs(index));
      }
    auto *replacement = Function::Create(FunctionType::get(function.getReturnType(), types, false),
        function.getLinkage(), "", module);
    replacement->copyAttributesFrom(&function);
    replacement->setAttributes(AttributeList::get(module.getContext(),
        function.getAttributes().getFnAttrs(), function.getAttributes().getRetAttrs(), attributes));
    ValueToValueMapTy mapping;
    for (unsigned index = 0; index < survivors.size(); ++index) {
      replacement->getArg(index)->setName(function.getArg(survivors[index])->getName());
      mapping[function.getArg(survivors[index])] = replacement->getArg(index);
    }
    for (unsigned index = 0; index < canonical.size(); ++index)
      mapping[function.getArg(index)] = mapping[function.getArg(canonical[index])];
    SmallVector<ReturnInst *, 8> returns;
    CloneFunctionInto(replacement, &function, mapping, CloneFunctionChangeType::LocalChangesOnly, returns);
    describeEqualArgumentABI(*replacement, survivors);
    for (CallInst *call : callers) {
      SmallVector<Value *, 8> values;
      SmallVector<AttributeSet, 8> callAttributes;
      for (unsigned index : survivors) {
        values.push_back(call->getArgOperand(index));
        callAttributes.push_back(call->getAttributes().getParamAttrs(index));
      }
      IRBuilder<> builder(call);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *updated = builder.CreateCall(replacement, values);
      updated->setCallingConv(call->getCallingConv());
      updated->setTailCallKind(call->getTailCallKind());
      updated->setAttributes(AttributeList::get(module.getContext(),
          call->getAttributes().getFnAttrs(), call->getAttributes().getRetAttrs(), callAttributes));
      call->replaceAllUsesWith(updated);
      call->eraseFromParent();
    }
    replacement->takeName(&function);
    function.eraseFromParent();
    changed += reduced;
  }
  errs() << "PRIVATE_ARGUMENT_EQUALITIES arguments=" << changed << '\n';
  return changed;
}
} // namespace ebpfos
