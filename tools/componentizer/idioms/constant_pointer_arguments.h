// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../component_link/parameter_debug.h"
#include "numeric_address_uses.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/IR/IRBuilder.h"
#include <map>
#include <vector>

namespace ebpfos {
inline bool fixedArgumentAddress(llvm::Constant *value) {
  using namespace llvm;
  // Preserve exactly the source global and constant byte offset. Do not bind
  // poison/undef offsets, integer-address expressions or external storage.
  while (auto *expression = dyn_cast_or_null<ConstantExpr>(value)) {
    if (expression->getOpcode() == Instruction::GetElementPtr) {
      for (unsigned index = 1; index < expression->getNumOperands(); ++index)
        if (!isa<ConstantInt>(expression->getOperand(index))) return false;
    } else if (expression->getOpcode() != Instruction::BitCast) return false;
    value = dyn_cast<Constant>(expression->getOperand(0));
  }
  // A bound source function address is a constant input too. Substituting
  // the same symbol preserves its source calls and their linkage obligations;
  // it does not convey memory access or transport a code pointer as bits.
  if (auto *function = dyn_cast_or_null<Function>(value))
    return !function->isDeclaration() && !function->isInterposable() &&
        (function->hasLocalLinkage() || function->isDSOLocal());
  auto *global = dyn_cast_or_null<GlobalVariable>(value);
  return global && global->isConstant() && global->hasInitializer();
}
// Bind literal scalar, NULL, immutable global and bound function inputs at direct calls whose registers
// would otherwise exceed BPF's ABI. Each specialized body is the real source
// body with those inputs substituted; other calls and the original interface
// remain. No pointer is converted to bits or recovered from an argument slot.
inline unsigned specializeConstantPointerArguments(llvm::Module &module) {
  using namespace llvm;
  SmallVector<CallInst *, 64> pending;
  for (Function &function : module) for (Instruction &instruction : instructions(function))
    if (auto *call = dyn_cast<CallInst>(&instruction)) pending.push_back(call);
  std::map<std::pair<Function *, std::vector<std::pair<unsigned, Constant *>>>, Function *> copies;
  unsigned changed = 0;
  while (!pending.empty()) {
    CallInst *call = pending.pop_back_val();
    Function *original = call->getCalledFunction();
    if (!original || original->isDeclaration() || original->isIntrinsic() ||
        original->isInterposable() || original->isVarArg() || original->arg_size() <= 5 ||
        call->getFunctionType() != original->getFunctionType() || call->isMustTailCall() ||
        call->hasOperandBundles() || call->getMetadata("ebpfos.binding") || original->hasFnAttribute(Attribute::Naked) ||
        original->hasFnAttribute(Attribute::AllocSize)) continue;
    unsigned pointers = 0;
    std::vector<unsigned> bound;
    std::vector<std::pair<unsigned, Constant *>> constants;
    for (Argument &argument : original->args()) {
      unsigned index = argument.getArgNo();
      if (argument.getType()->isIntegerTy() &&
          isa<ConstantInt>(call->getArgOperand(index))) {
        bound.push_back(index);
        constants.emplace_back(index, cast<Constant>(call->getArgOperand(index)));
        continue;
      }
      if (!argument.getType()->isPointerTy()) continue;
      auto descriptor = original->getAttributes().getParamAttr(index, "ebpfos.address.value");
      // Existing numeric/ignored/read address slots already fit the ordinary
      // argument record. Specialize only the remaining memory capabilities.
      if (descriptor.isStringAttribute() && (descriptor.getValueAsString() == "unused" ||
          descriptor.getValueAsString() == "read" || descriptor.getValueAsString() == "i64")) continue;
      ++pointers;
      auto *value = dyn_cast<Constant>(call->getArgOperand(index));
      bool fixed = value && (isa<ConstantPointerNull>(value) ||
          fixedArgumentAddress(value));
      if (!argument.getType()->getPointerAddressSpace() && fixed &&
          !argument.hasByValAttr() && !argument.hasStructRetAttr() &&
          !argument.hasInAllocaAttr() && !argument.hasPreallocatedAttr()) {
        bound.push_back(index);
        constants.emplace_back(index, value);
      }
    }
    unsigned boundPointers = llvm::count_if(bound, [&](unsigned index) {
      return original->getArg(index)->getType()->isPointerTy();
    });
    // A five-register body needs no scalar packet. Reserve its register only
    // when remaining inputs still require the existing packet ABI.
    if (pointers <= 4 || bound.empty() ||
        (original->arg_size() - bound.size() > 5 && pointers - boundPointers > 4)) continue;
    if (llvm::any_of(instructions(*original), [](Instruction &instruction) {
          auto *site = dyn_cast<CallBase>(&instruction);
          return site && site->isMustTailCall();
        })) continue;
    auto *scope = original->getSubprogram();
    if (!scope || !scope->getType() || scope->getType()->getTypeArray().size() != original->arg_size() + 1) continue;
    auto signature = scope->getType()->getTypeArray();
    bool described = true;
    for (Argument &argument : original->args())
      described &= component_link::parameterTypeMatches(signature[argument.getArgNo()+1],
          argument.getType(), module.getDataLayout());
    if (!described) continue;
    // Equal bound positions with different globals or offsets need different
    // bodies. Keep the actual constants, including their GEPs, in the key.
    auto key = std::make_pair(original, constants);
    Function *copy = nullptr;
    if (auto found = copies.find(key); found != copies.end()) copy = found->second;
    else {
      ValueToValueMapTy values;
      std::string suffix;
      for (unsigned index : bound) {
        values[original->getArg(index)] = cast<Constant>(call->getArgOperand(index));
        suffix += "_" + std::to_string(index);
      }
      copy = CloneFunction(original, values);
      bool nullOnly = llvm::all_of(constants, [](const auto &entry) {
        return isa<ConstantPointerNull>(entry.second);
      });
      copy->setName((nullOnly ? "__ebpfos_null_args_" : "__ebpfos_constant_args_") +
          original->getName() + suffix + (nullOnly ? "" : "_" + std::to_string(copies.size())));
      copy->setLinkage(GlobalValue::InternalLinkage);
      copy->setComdat(nullptr);
      SmallVector<AttributeSet, 8> parameters;
      SmallVector<Metadata *, 8> types{signature[0]};
      for (Argument &argument : original->args()) if (!is_contained(bound, argument.getArgNo())) {
        parameters.push_back(original->getAttributes().getParamAttrs(argument.getArgNo()));
        types.push_back(signature[argument.getArgNo()+1]);
      }
      copy->setAttributes(AttributeList::get(module.getContext(), original->getAttributes().getFnAttrs(),
          original->getAttributes().getRetAttrs(), parameters));
      DIBuilder debug(module, true);
      auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
      auto *clonedScope = copy->getSubprogram();
      auto *namedScope = DISubprogram::getDistinct(module.getContext(), clonedScope->getScope(),
          copy->getName(), copy->getName(), clonedScope->getFile(), clonedScope->getLine(), type,
          clonedScope->getScopeLine(), clonedScope->getContainingType(), clonedScope->getVirtualIndex(),
          clonedScope->getThisAdjustment(), clonedScope->getFlags(),
          clonedScope->getSPFlags() | DISubprogram::SPFlagLocalToUnit, clonedScope->getUnit(),
          clonedScope->getTemplateParams(), clonedScope->getDeclaration(), nullptr,
          clonedScope->getThrownTypes(), clonedScope->getAnnotations(), clonedScope->getTargetFuncName());
      rebaseDebugSubprogram(*copy, namedScope);
      clonedScope = namedScope;
      // CloneFunction retains source parameter indices. Bound parameters are
      // locals; remaining formals get their actual positions in this export.
      DenseMap<DILocalVariable *, DILocalVariable *> variables;
      auto remap = [&](DILocalVariable *variable) {
        if (variable->getScope() != clonedScope || !variable->getArg()) return variable;
        auto [found, fresh] = variables.try_emplace(variable, nullptr);
        if (fresh) {
          unsigned old = variable->getArg()-1;
          unsigned index = is_contained(bound, old) ? 0 : variable->getArg() - llvm::count_if(bound, [&](unsigned i) { return i < old; });
          found->second = DILocalVariable::get(module.getContext(), clonedScope, variable->getName(),
              variable->getFile(), variable->getLine(), variable->getType(), index,
              variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
        }
        return found->second;
      };
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : clonedScope->getRetainedNodes())
        retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
      for (Instruction &instruction : instructions(*copy)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(remap(value->getVariable()));
        for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
        if (auto *site = dyn_cast<CallInst>(&instruction)) pending.push_back(site);
      }
      clonedScope->replaceType(type);
      clonedScope->replaceRetainedNodes(debug.getOrCreateArray(retained));
      // This is a separate partially bound export, with its remaining source
      // types. It is not interchangeable with the original full prototype.
      copy->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {type}));
      debug.finalize();
      // Binding changes the use graph (including paths made constant-dead).
      // Retain copied scalar summaries only when this body's uses justify them.
      for (Argument &argument : copy->args())
        if (copy->getAttributes().getParamAttr(argument.getArgNo(),
                "ebpfos.numeric.graph").isStringAttribute() &&
            !numericAddressUses(argument))
          copy->removeParamAttr(argument.getArgNo(), "ebpfos.numeric.graph");
      copies.emplace(std::move(key), copy);
      ++changed;
      errs() << (nullOnly ? "NULL_ARGUMENT_SPECIALIZATION " : "CONSTANT_ARGUMENT_SPECIALIZATION ")
             << original->getName() << " -> " << copy->getName()
             << " arguments=" << bound.size() << '\n';
    }
    SmallVector<Value *, 8> arguments;
    SmallVector<AttributeSet, 8> parameters;
    for (unsigned index = 0; index < call->arg_size(); ++index) if (!is_contained(bound, index)) {
      arguments.push_back(call->getArgOperand(index));
      parameters.push_back(call->getAttributes().getParamAttrs(index));
    }
    IRBuilder<> builder(call);
    auto *replacement = builder.CreateCall(copy->getFunctionType(), copy, arguments);
    replacement->setCallingConv(call->getCallingConv());
    replacement->setTailCallKind(call->getTailCallKind());
    replacement->setAttributes(AttributeList::get(module.getContext(), call->getAttributes().getFnAttrs(),
        call->getAttributes().getRetAttrs(), parameters));
    replacement->copyIRFlags(call);
    replacement->copyMetadata(*call);
    replacement->setDebugLoc(call->getDebugLoc());
    replacement->takeName(call);
    call->replaceAllUsesWith(replacement);
    call->eraseFromParent();
  }
  return changed;
}
} // namespace ebpfos
