// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Transforms/Utils/Local.h"

namespace x86_effects {
using namespace llvm;
// Addressability records are linker metadata, not a callable pointer escape.
// Real function tables, aliases and executable observations still require an
// unchanged signature. Check every use of a private discard record as well.
inline bool cpuMetadataAddress(User *root, SmallPtrSetImpl<User *> &seen) {
  if (!seen.insert(root).second) return true;
  if (auto *global = dyn_cast<GlobalVariable>(root)) {
    if (global->getName() == "llvm.used" || global->getName() == "llvm.compiler.used") return true;
    if (!global->hasLocalLinkage() || !global->getSection().starts_with(".discard.addressable")) return false;
  } else if (!isa<ConstantExpr>(root) && !isa<ConstantArray>(root)) return false;
  if (root->user_empty() && !isa<GlobalVariable>(root)) return false;
  for (User *user : root->users()) if (!cpuMetadataAddress(user, seen)) return false;
  return true;
}
// A CPU argument used solely to select one static object becomes that object's
// instance capability. The caller proves the array bound. No scalar-to-pointer
// cast, index clamp, nullable fallback, trust or lifetime annotation is added.
inline unsigned lowerCpuArguments(Module &module, const SmallPtrSetImpl<Function *> &literal) {
  unsigned changed = 0;
  SmallVector<Function *, 32> functions;
  for (auto &function : module) if (!function.isDeclaration() && !function.isVarArg()) functions.push_back(&function);
  for (auto *old : functions) {
    SmallVector<CallInst *, 8> calls;
    bool direct = true;
    for (auto *user : old->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call) {
        SmallPtrSet<User *, 16> seen;
        if (cpuMetadataAddress(user, seen)) continue;
      }
      if (!call || call->getCalledOperand() != old || call->getFunctionType() != old->getFunctionType() ||
          call->isMustTailCall() || call->getNumOperandBundles()) { direct = false; break; }
      calls.push_back(call);
    }
    auto *scope = old->getSubprogram();
    if (literal.contains(old) || !direct || !scope || !scope->getType() || scope->getType()->getTypeArray().size() != old->arg_size()+1) continue;
    for (auto &argument : old->args()) {
      if (!argument.getType()->isIntegerTy()) continue;
      SmallPtrSet<User *, 16> seen;
      SmallVector<User *, 16> pending(argument.users());
      SmallVector<GetElementPtrInst *, 4> views;
      SmallVector<Instruction *, 4> casts;
      GlobalVariable *storage = nullptr;
      bool valid = true;
      while (valid && !pending.empty()) {
        auto *user = pending.pop_back_val();
        if (!seen.insert(user).second) continue;
        if (isa<DbgInfoIntrinsic>(user)) continue;
        if (auto *cast = dyn_cast<CastInst>(user)) {
          if (cast->getOpcode() != Instruction::SExt && cast->getOpcode() != Instruction::ZExt) { valid = false; break; }
          casts.push_back(cast); append_range(pending, cast->users()); continue;
        }
        auto *view = dyn_cast<GetElementPtrInst>(user);
        auto *global = view ? dyn_cast<GlobalVariable>(view->getPointerOperand()) : nullptr;
        if (!view || !global || !global->getMetadata("ebpfos.percpu.source") || view->getNumIndices() != 2 ||
            !isa<ConstantInt>(view->idx_begin()->get()) || !cast<ConstantInt>(view->idx_begin()->get())->isZero() ||
            (storage && global != storage)) { valid = false; break; }
        storage = global; views.push_back(view);
      }
      if (!valid || views.empty() || !storage) continue;
      // The instance pointee is the real source type, with its original field
      // extent. Alignment padding is not part of the capability's type.
      auto *origin = dyn_cast<MDString>(storage->getMetadata("ebpfos.percpu.source")->getOperand(0));
      auto *source = origin ? module.getGlobalVariable(origin->getString(), true) : nullptr;
      SmallVector<DIGlobalVariableExpression *, 1> descriptions;
      if (source) source->getDebugInfo(descriptions);
      if (!source || descriptions.empty()) continue;
      auto *pointee = descriptions.front()->getVariable()->getType();
      DIType *extent = pointee;
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(extent)) extent = derived->getBaseType();
      if (!extent || extent->getSizeInBits() != module.getDataLayout().getTypeAllocSize(source->getValueType()) * 8) continue;
      unsigned index = argument.getArgNo();
      SmallVector<Type *, 8> parameters(old->getFunctionType()->params());
      parameters[index] = PointerType::get(module.getContext(), 0);
      auto *next = Function::Create(FunctionType::get(old->getReturnType(),parameters,false),old->getLinkage(),
          old->getAddressSpace(),"",&module);
      next->copyAttributesFrom(old); next->setCallingConv(old->getCallingConv()); next->takeName(old);
      next->removeParamAttr(index,Attribute::SExt); next->removeParamAttr(index,Attribute::ZExt);
      next->removeParamAttr(index,Attribute::InReg);
      next->addParamAttr(index,Attribute::NonNull);
      next->addParamAttr(index,Attribute::get(module.getContext(),"ebpfos.percpu.source",source->getName()));
      next->setMemoryEffects(old->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::ModRef));
      next->splice(next->begin(),old);
      auto *capability = next->getArg(index); capability->setName("cpu.instance");
      for (auto *view : views) { view->replaceAllUsesWith(capability); view->eraseFromParent(); }
      for (auto *cast : llvm::reverse(casts)) if (cast->use_empty()) cast->eraseFromParent();
      // Rebind every source parameter and its debug value. The CPU number is
      // no longer an executable value in this body; its ABI value is the view.
      for (auto &arg : old->args()) {
        auto *replacement = next->getArg(arg.getArgNo());
        if (arg.getArgNo() != index) arg.replaceAllUsesWith(replacement);
        else {
          for (auto &block : *next) for (auto &instruction : block) {
            if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
              if (is_contained(debug->location_ops(), &arg)) debug->replaceVariableLocationOp(&arg,replacement);
            for (auto &record : instruction.getDbgValueRange())
              if (is_contained(record.location_ops(), &arg)) record.replaceVariableLocationOp(&arg,replacement);
          }
          arg.replaceAllUsesWith(PoisonValue::get(arg.getType()));
        }
      }
      next->setSubprogram(scope); old->setSubprogram(nullptr);
      DIBuilder debug(module,true);
      auto *pointerType = debug.createPointerType(pointee,module.getDataLayout().getPointerSizeInBits());
      SmallVector<Metadata *, 8> signature;
      for (auto *type : scope->getType()->getTypeArray()) signature.push_back(type);
      signature[index+1] = pointerType;
      scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(signature)));
      DenseMap<DILocalVariable *,DILocalVariable *> variables;
      auto replace = [&](DILocalVariable *variable) {
        if (!variable || variable->getScope()!=scope || variable->getArg()!=index+1) return variable;
        auto found=variables.find(variable); if(found!=variables.end())return found->second;
        SmallVector<Metadata *, 2> annotations;
        if (!next->hasLocalLinkage()) annotations.push_back(debug.getOrCreateArray({
            MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:nonnull")}).get());
        auto *revised=DILocalVariable::get(module.getContext(),scope,variable->getName(),variable->getFile(),
            variable->getLine(),pointerType,index+1,variable->getFlags(),variable->getAlignInBits(),
            debug.getOrCreateArray(annotations).get());
        variables[variable]=revised; return revised;
      };
      SmallVector<Metadata *, 8> retained;
      for(auto *node:scope->getRetainedNodes()) {
        if(auto *variable=dyn_cast<DILocalVariable>(node))retained.push_back(replace(variable)); else retained.push_back(node);
      }
      scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
      for(auto &block:*next)for(auto &instruction:block) {
        if(auto *intrinsic=dyn_cast<DbgVariableIntrinsic>(&instruction))intrinsic->setVariable(replace(intrinsic->getVariable()));
        for(auto &record:instruction.getDbgValueRange())record.setVariable(replace(record.getVariable()));
      }
      debug.finalize();
      // Calls retain their original CPU value only in the selection at the
      // caller. Its range and the resulting pointer are checked there.
      auto *array = cast<ArrayType>(storage->getValueType());
      bool padding = module.getDataLayout().getTypeAllocSize(array->getElementType()) !=
                     module.getDataLayout().getTypeAllocSize(source->getValueType());
      for(auto *call:calls) {
        IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
        SmallVector<Value *, 8> args(call->args());
        auto *cpu=builder.CreateSExtOrTrunc(args[index],builder.getInt64Ty());
        Value *view=builder.CreateGEP(array,storage,{builder.getInt32(0),cpu});
        if(padding)view=builder.CreateStructGEP(array->getElementType(),view,0);
        args[index]=view;
        auto *replacement=builder.CreateCall(next,args);
        replacement->setCallingConv(call->getCallingConv()); replacement->setAttributes(call->getAttributes());
        replacement->setMemoryEffects(call->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::ModRef));
        replacement->removeParamAttr(index,Attribute::SExt); replacement->removeParamAttr(index,Attribute::ZExt);
        replacement->removeParamAttr(index,Attribute::InReg); replacement->addParamAttr(index,Attribute::NonNull);
        replacement->setTailCallKind(call->getTailCallKind()); replacement->copyMetadata(*call);
        replacement->takeName(call); call->replaceAllUsesWith(replacement); call->eraseFromParent();
      }
      // Only the non-executable address records validated above remain.
      old->replaceAllUsesWith(next);
      old->eraseFromParent(); ++changed;
      errs()<<"U_PERCPU_ARGUMENT "<<next->getName()<<" arg="<<index<<" source="<<source->getName()<<'\n';
      break; // At most one source object capability per function this round.
    }
  }
  return changed;
}
}
