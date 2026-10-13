// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "returning_loop_steps.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos::returning_steps {
using namespace llvm;
inline void describe(Function &step, Function &source, const ebpfos::returning_steps::Plan &plan) {
  Module &module = *step.getParent();
  DIBuilder debug(module, true);
  auto *old = source.getSubprogram();
  auto *file = old ? old->getFile() : debug.createFile("returning_steps", ".");
  auto *unit = old ? old->getUnit() : debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM returning steps", false, "", 0);
  auto *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  auto *pointer = debug.createPointerType(nullptr, 64);
  SmallVector<Metadata *, 64> members;
  for (unsigned i = 0; i < plan.fields.size(); ++i) {
    Type *type = plan.fields[i];
    DIType *field = type->isPointerTy() ? static_cast<DIType *>(pointer) :
        static_cast<DIType *>(debug.createBasicType("saved integer", type->getIntegerBitWidth(), dwarf::DW_ATE_unsigned));
    members.push_back(debug.createMemberType(file, ("slot" + Twine(i)).str(), file, 1,
        type->isPointerTy() ? 64 : type->getIntegerBitWidth(), 64, i * 64, DINode::FlagZero, field));
  }
  auto *state = debug.createStructType(file, (source.getName() + ".continuation").str(), file, 1,
      plan.slots * 64, 64, DINode::FlagZero, nullptr, debug.getOrCreateArray(members));
  SmallVector<Metadata *, 8> types{word};
  auto sourceTypes = old && old->getType() ? old->getType()->getTypeArray() : DITypeRefArray();
  for (unsigned i = 0; i < source.arg_size(); ++i) {
    Type *type = source.getArg(i)->getType();
    types.push_back(sourceTypes.size() == source.arg_size() + 1 ? sourceTypes[i + 1] :
        type->isPointerTy() ? static_cast<DIType *>(pointer) :
        static_cast<DIType *>(debug.createBasicType("argument integer", type->getIntegerBitWidth(), dwarf::DW_ATE_unsigned)));
  }
  types.push_back(debug.createPointerType(state, 64));
  auto *scope = debug.createFunction(file, step.getName(), step.getName(), file, 1,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)), 1,
      DINode::FlagPrototyped, DISubprogram::SPFlagDefinition);
  scope->replaceUnit(unit); step.setSubprogram(scope);
  SmallVector<Metadata *, 8> variables;
  for (unsigned i = 0; i < step.arg_size(); ++i) {
    auto *argument = step.getArg(i);
    DILocalVariable *original = nullptr;
    SmallVector<Metadata *, 8> annotations;
    auto inspect = [&](DILocalVariable *variable) {
      if (i < source.arg_size() && variable->getScope() == old &&
          variable->getArg() == i + 1 && variable->getType() == types[i + 1]) {
        if (!original) original = variable;
        if (auto *array = variable->getAnnotations().get())
          for (const MDOperand &operand : array->operands())
            if (!llvm::is_contained(annotations, operand.get())) annotations.push_back(operand.get());
      }
    };
    if (old) for (DINode *node : old->getRetainedNodes())
      if (auto *variable = dyn_cast<DILocalVariable>(node)) inspect(variable);
    for (Instruction &inst : instructions(source))
      if (auto *value = dyn_cast<DbgVariableIntrinsic>(&inst)) inspect(value->getVariable());
    if (original) argument->setName(original->getName());
    else if (!argument->hasName()) argument->setName("argument" + Twine(i));
    // Appending the record leaves source parameter indices unchanged. Retain
    // their checked nullability/address contracts, including compiler-created
    // formal variables whose source local no longer describes the ABI.
    auto *variable = debug.createParameterVariable(scope, argument->getName(), i + 1, file, 1,
        cast<DIType>(types[i + 1]), true, DINode::FlagZero,
        debug.getOrCreateArray(annotations));
    variables.push_back(variable);
    debug.insertDbgValueIntrinsic(argument, variable, debug.createExpression(),
        DILocation::get(module.getContext(), 1, 1, scope), &*step.getEntryBlock().getFirstInsertionPt());
  }
  debug.finalizeSubprogram(scope);
  debug.finalize();
  scope->replaceRetainedNodes(debug.getOrCreateArray(variables));
  for (Instruction &inst : instructions(step)) inst.setDebugLoc(DILocation::get(module.getContext(), 1, 1, scope));
}

} // namespace ebpfos::returning_steps
