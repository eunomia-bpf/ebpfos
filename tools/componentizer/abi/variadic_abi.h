// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <map>

namespace ebpfos {
// Specialize direct calls with available bodies before the native cut. The
// source SysV ABI puts integer/pointer varargs in six 8-byte GP slots, then
// 8-byte stack slots. Clang's body already decodes that va_list layout; keep
// those operations and materialize its two backing areas from typed formals.
// Floating/aggregate arguments and other source ABIs remain unsupported.
inline unsigned specializeVariadic(llvm::Module &module) {
  using namespace llvm;
  Triple triple(module.getTargetTriple());
  const DataLayout &layout = module.getDataLayout();
  if (triple.getArch() != Triple::x86_64 || !triple.isOSLinux() ||
      !layout.isLittleEndian() || layout.getPointerSize() != 8) return 0;
  auto scalar = [](Type *type) {
    return (type->isIntegerTy() && type->getIntegerBitWidth() <= 64) ||
           (type->isPointerTy() && cast<PointerType>(type)->getAddressSpace() == 0);
  };
  auto plain = [](AttributeList attrs, unsigned index) {
    for (auto kind : {Attribute::ByVal, Attribute::ByRef, Attribute::StructRet,
                     Attribute::InAlloca, Attribute::Preallocated,
                     Attribute::InReg, Attribute::Nest, Attribute::SwiftSelf,
                     Attribute::SwiftError})
      if (attrs.hasParamAttr(index, kind)) return false;
    return true;
  };
  SmallVector<CallInst *, 64> pending;
  auto collect = [&](Function &function) {
    for (Instruction &inst : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&inst))
        if (call->getFunctionType()->isVarArg()) pending.push_back(call);
  };
  for (Function &function : module) collect(function);
  std::map<std::pair<Function *, FunctionType *>, Function *> instances;
  unsigned count = 0, calls = 0;
  for (unsigned cursor = 0; cursor < pending.size(); ++cursor) {
    CallInst *call = pending[cursor];
    auto *source = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
    if (!source || source->isDeclaration() || source->isInterposable() || !source->isVarArg() ||
        source->getCallingConv() != CallingConv::C ||
        call->getCallingConv() != CallingConv::C || call->isMustTailCall() ||
        call->getFunctionType() != source->getFunctionType() ||
        call->arg_size() < source->arg_size()) continue;
    SmallVector<Type *, 16> types;
    bool supported = true;
    for (unsigned i = 0; i < call->arg_size(); ++i) {
      Type *type = call->getArgOperand(i)->getType();
      supported &= scalar(type) && plain(call->getAttributes(), i) &&
                   (i >= source->arg_size() || plain(source->getAttributes(), i));
      // C's default argument promotions precede this pass. Do not guess
      // promotion/extension semantics for hand-authored narrow IR varargs.
      if (i >= source->arg_size() && type->isIntegerTy() &&
          type->getIntegerBitWidth() != 32 && type->getIntegerBitWidth() != 64)
        supported = false;
      types.push_back(type);
    }
    // A raw LLVM va_arg has not been decoded by the source frontend.
    for (Instruction &inst : instructions(source))
      if (isa<VAArgInst>(inst)) supported = false;
    if (!supported) continue;
    auto *signature = FunctionType::get(source->getReturnType(), types, false);
    Function *&target = instances[{source, signature}];
    if (!target) {
      target = Function::Create(signature, GlobalValue::InternalLinkage,
          source->getName() + ".ebpfos.va." + Twine(count++), &module);
      ValueToValueMapTy values;
      for (Argument &arg : source->args()) values[&arg] = target->getArg(arg.getArgNo());
      SmallVector<ReturnInst *, 8> returns;
      CloneFunctionInto(target, source, values,
                        CloneFunctionChangeType::LocalChangesOnly, returns);
      target->setLinkage(GlobalValue::InternalLinkage);
      target->setDSOLocal(true);
      target->setSection("");
      auto &context = module.getContext();
      IRBuilder<> entry(&*target->getEntryBlock().getFirstInsertionPt());
      auto *i64 = entry.getInt64Ty();
      unsigned fixed = source->arg_size();
      unsigned gp = std::min(fixed, 6U);
      unsigned registerArgs = std::min(unsigned(types.size()) - fixed, 6U - gp);
      unsigned stackArgs = unsigned(types.size()) - fixed - registerArgs;
      // Initialize only the actual operand bytes. Missing operands and the
      // padding above promoted int values supply no initialized tail storage.
      // Pointer values remain pointer stores.
      auto *registerType = ArrayType::get(i64, 6);
      AllocaInst *registers = entry.CreateAlloca(registerType, nullptr, "va.registers");
      registers->setAlignment(Align(8));
      auto *stackType = ArrayType::get(i64, std::max(stackArgs, 1U));
      AllocaInst *stack = entry.CreateAlloca(stackType, nullptr, "va.stack");
      stack->setAlignment(Align(8));
      for (unsigned i = 0; i < types.size() - fixed; ++i) {
        Value *slot = i < registerArgs ?
          entry.CreateConstInBoundsGEP2_32(registerType, registers, 0, gp + i) :
          entry.CreateConstInBoundsGEP2_32(stackType, stack, 0, i - registerArgs);
        entry.CreateStore(target->getArg(fixed + i), slot);
      }
      auto *tag = StructType::get(context, {entry.getInt32Ty(), entry.getInt32Ty(),
                                           entry.getPtrTy(), entry.getPtrTy()});
      SmallVector<IntrinsicInst *, 8> intrinsics;
      for (Instruction &inst : instructions(target))
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(&inst))
          if (intrinsic->getIntrinsicID() == Intrinsic::vastart ||
              intrinsic->getIntrinsicID() == Intrinsic::vacopy ||
              intrinsic->getIntrinsicID() == Intrinsic::vaend)
            intrinsics.push_back(intrinsic);
      for (IntrinsicInst *intrinsic : intrinsics) {
        IRBuilder<> at(intrinsic);
        at.SetCurrentDebugLocation(intrinsic->getDebugLoc());
        Value *list = intrinsic->getArgOperand(0);
        if (intrinsic->getIntrinsicID() == Intrinsic::vastart) {
          at.CreateStore(at.getInt32(gp * 8), at.CreateStructGEP(tag, list, 0));
          at.CreateStore(at.getInt32(48), at.CreateStructGEP(tag, list, 1));
          at.CreateStore(stack, at.CreateStructGEP(tag, list, 2));
          at.CreateStore(registers, at.CreateStructGEP(tag, list, 3));
        } else if (intrinsic->getIntrinsicID() == Intrinsic::vacopy) {
          at.CreateMemCpy(list, MaybeAlign(8), intrinsic->getArgOperand(1),
                         MaybeAlign(8), layout.getTypeAllocSize(tag));
        }
        // SysV va_end releases no resource; copies own independent offsets.
        intrinsic->eraseFromParent();
      }
      if (auto *scope = target->getSubprogram()) {
        DIBuilder debug(module, true);
        auto old = scope->getType()->getTypeArray();
        SmallVector<Metadata *, 16> description{old[0]};
        for (unsigned i = 0; i < types.size(); ++i) {
          DIType *type = nullptr;
          if (i < fixed && i + 1 < old.size()) type = old[i + 1];
          if (!type) {
            if (types[i]->isPointerTy()) type = debug.createPointerType(nullptr, 64);
            else type = debug.createBasicType("vararg_bits", types[i]->getIntegerBitWidth(),
                                              dwarf::DW_ATE_unsigned);
          }
          description.push_back(type);
        }
        auto *revised = DISubprogram::getDistinct(context, scope->getScope(),
            scope->getName(), target->getName(), scope->getFile(), scope->getLine(),
            debug.createSubroutineType(debug.getOrCreateTypeArray(description)),
            scope->getScopeLine(), scope->getContainingType(), scope->getVirtualIndex(),
            scope->getThisAdjustment(), scope->getFlags(),
            scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit, scope->getUnit(),
            scope->getTemplateParams(), scope->getDeclaration(), nullptr,
            scope->getThrownTypes(), scope->getAnnotations(), scope->getTargetFuncName());
        rebaseDebugSubprogram(*target, revised);
        scope = revised;
        SmallVector<Metadata *, 16> retained;
        for (DINode *node : scope->getRetainedNodes()) retained.push_back(node);
        for (unsigned i = fixed; i < types.size(); ++i) {
          auto name = "vararg" + std::to_string(i - fixed);
          target->getArg(i)->setName(name);
          auto *variable = debug.createParameterVariable(scope, name,
              i + 1, scope->getFile(), scope->getLine(), cast<DIType>(description[i + 1]));
          retained.push_back(variable);
          debug.insertDbgValueIntrinsic(target->getArg(i), variable,
            debug.createExpression(), DILocation::get(context, 0, 0, scope),
            &*target->getEntryBlock().getFirstInsertionPt());
        }
        debug.finalize();
        scope->replaceRetainedNodes(MDTuple::get(context, retained));
      }
      collect(*target);
      errs() << "variadic_specialization\t" << source->getName() << '\t'
             << target->getName() << '\t' << types.size() << '\t'
             << registerArgs << '\t' << stackArgs << '\n';
    }
    IRBuilder<> at(call);
    SmallVector<Value *, 16> arguments(call->args());
    SmallVector<OperandBundleDef> bundles;
    call->getOperandBundlesAsDefs(bundles);
    auto *replacement = at.CreateCall(target, arguments, bundles);
    replacement->setCallingConv(call->getCallingConv());
    replacement->setAttributes(call->getAttributes());
    replacement->setDebugLoc(call->getDebugLoc());
    call->replaceAllUsesWith(replacement);
    call->eraseFromParent();
    ++calls;
  }
  if (calls) errs() << "variadic_calls\t" << calls << '\n';
  return calls;
}
} // namespace ebpfos
