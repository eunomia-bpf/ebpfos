// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/code_value_source.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link {
// A code address has no memory extent. Once indirect calls have been lowered
// to checked dispatch, an address-only formal can use the integer register ABI.
// In particular, this does not turn data pointers into integers or grant the
// recipient any memory capability. Unsupported consumers retain their ABI.
inline bool codeAddressAttributes(llvm::AttributeSet attributes) {
  using namespace llvm;
  for (Attribute attr:attributes) {
    if (attr.isStringAttribute()) {
      if (attr.getKindAsString()!="ebpfos.btf.pointee") return false;
    } else if (attr.getKindAsEnum()!=Attribute::NoCapture && attr.getKindAsEnum()!=Attribute::ReadOnly &&
               attr.getKindAsEnum()!=Attribute::ReadNone && attr.getKindAsEnum()!=Attribute::NoUndef) return false;
  }
  return true;
}
inline llvm::AttributeSet codeAddressWordAttributes(llvm::LLVMContext &context,llvm::AttributeSet before) {
  llvm::AttrBuilder builder(context);
  if (before.hasAttribute(llvm::Attribute::NoUndef)) builder.addAttribute(llvm::Attribute::NoUndef);
  builder.addAttribute("ebpfos.address.word");
  return llvm::AttributeSet::get(context,builder);
}
inline bool codeAddressFormal(llvm::Argument &argument) {
  using namespace llvm;
  auto &function=*argument.getParent();auto *scope=function.getSubprogram();
  if (function.isDeclaration() || function.isVarArg() || function.getSection()==".ksyms" ||
      function.getMetadata("ebpfos.native.entry") || function.hasAddressTaken(nullptr,false,true,true,true) ||
      !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
      !scope || !scope->isDistinct() || !scope->getType() ||
      !scope->getAnnotations().empty() || scope->getType()->getTypeArray().size()!=function.arg_size()+1 ||
      function.hasFnAttribute(Attribute::Naked) || function.hasFnAttribute(Attribute::AllocSize)) return false;
  if (!ebpfos::codeValueSourceArgument(argument)) return false;
  for (auto *node:scope->getRetainedNodes()) if (auto *v=dyn_cast<DILocalVariable>(node))
    if (v->getArg()==argument.getArgNo()+1 && !v->getAnnotations().empty()) return false;
  for (const Instruction &instruction:instructions(function)) if (auto *value=dyn_cast<DbgValueInst>(&instruction)) {
    auto *v=value->getVariable();
    if (v->getScope()==scope && v->getArg()==argument.getArgNo()+1 && !v->getAnnotations().empty()) return false;
  }
  return codeAddressAttributes(function.getAttributes().getParamAttrs(argument.getArgNo()));
}
inline bool codeAddressUses(llvm::Argument &argument,
                            llvm::SmallPtrSetImpl<llvm::Argument *> &active) {
  using namespace llvm;
  if (!codeAddressFormal(argument) || !active.insert(&argument).second) return false;
  SmallVector<const Value *,8> pending{&argument};SmallPtrSet<const Value *,16> seen;
  bool valid=true;
  while (valid && !pending.empty()) {
   const Value *value=pending.pop_back_val();if (!seen.insert(value).second) continue;
   for (const User *user:value->users()) {
    if (isa<DbgInfoIntrinsic>(user)) continue;
    if (auto *cast=dyn_cast<PtrToIntInst>(user);cast && cast->getType()->isIntegerTy(64)) continue;
    if ((isa<PHINode>(user) || isa<SelectInst>(user)) && user->getType()->isPointerTy()) {
      pending.push_back(user);continue;
    }
    if (auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality() &&
        (isa<ConstantPointerNull>(compare->getOperand(0)) || isa<ConstantPointerNull>(compare->getOperand(1)))) continue;
    auto *call=dyn_cast<CallInst>(user);auto *callee=call?call->getCalledFunction():nullptr;
    if (!callee || call->getCalledOperand()!=callee || call->isMustTailCall() || call->getNumOperandBundles() ||
        call->getFunctionType()!=callee->getFunctionType() || callee->isDeclaration()) {valid=false;break;}
    bool forwarded=false;
    for (unsigned i=0;i<call->arg_size();++i) if (call->getArgOperand(i)==value) {
      if (!codeAddressAttributes(call->getAttributes().getParamAttrs(i)) ||
          !codeAddressUses(*callee->getArg(i),active)) {valid=false;break;}
      forwarded=true;
    }
    if (!valid || !forwarded) {valid=false;break;}
   }
  }
  active.erase(&argument);return valid;
}
inline unsigned lowerCodeAddressArguments(llvm::Module &module) {
  using namespace llvm;
  if (!Triple(module.getTargetTriple()).isBPF() || module.getDataLayout().getPointerSizeInBits()!=64) return 0;
  struct Plan {Function *before;SmallVector<bool,8> code;Function *after=nullptr;};
  SmallVector<Plan,16> plans;
  for (Function &function:module) {
    Plan plan{&function,{}};bool any=false;
    for (Argument &argument:function.args()) {
      SmallPtrSet<Argument *,8> active;bool code=codeAddressUses(argument,active);
      plan.code.push_back(code);any|=code;
    }
    if (!any) continue;
    // Every actual use of the function itself must be an ordinary direct call.
    // llvm.used and escaping/aliased addresses require a separate interface.
    bool direct=all_of(function.users(),[&](User *user) {
      auto *call=dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand()!=&function || call->isMustTailCall() ||
          call->getNumOperandBundles() || call->getFunctionType()!=function.getFunctionType() ||
          call->getCallingConv()!=function.getCallingConv()) return false;
      for (unsigned i=0;i<plan.code.size();++i) if (plan.code[i] &&
          !codeAddressAttributes(call->getAttributes().getParamAttrs(i))) return false;
      return true;
    });
    if (direct) plans.push_back(std::move(plan));
  }
  DIBuilder debug(module,true);auto *word=debug.createBasicType("__ebpfos_address_bits",64,dwarf::DW_ATE_unsigned);
  unsigned changed=0;
  for (auto &plan:plans) {
    auto *before=plan.before;SmallVector<Type *,8> types;SmallVector<AttributeSet,8> attrs;
    for (Argument &arg:before->args()) {
      bool code=plan.code[arg.getArgNo()];types.push_back(code?Type::getInt64Ty(module.getContext()):arg.getType());
      attrs.push_back(code?codeAddressWordAttributes(module.getContext(),before->getAttributes().getParamAttrs(arg.getArgNo())):
          before->getAttributes().getParamAttrs(arg.getArgNo()));
      changed+=code;
    }
    auto *after=Function::Create(FunctionType::get(before->getReturnType(),types,false),before->getLinkage(),
        before->getAddressSpace(),"",&module);plan.after=after;
    module.getFunctionList().splice(before->getIterator(),module.getFunctionList(),after->getIterator());
    after->copyAttributesFrom(before);after->copyMetadata(before,0);
    after->setAttributes(AttributeList::get(module.getContext(),before->getAttributes().getFnAttrs(),
        before->getAttributes().getRetAttrs(),attrs));
    auto *source=before->getSubprogram();SmallVector<Metadata *,8> descriptions;
    auto signature=source->getType()->getTypeArray();descriptions.push_back(signature[0]);
    for (unsigned i=0;i<plan.code.size();++i) descriptions.push_back(plan.code[i]?word:signature[i+1]);
    auto *scope=debug.createFunction(source->getScope(),source->getName(),source->getLinkageName(),source->getFile(),
        source->getLine(),debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions),source->getType()->getFlags(),
        source->getType()->getCC()),source->getScopeLine(),source->getFlags(),source->getSPFlags(),
        source->getTemplateParams(),source->getDeclaration(),source->getThrownTypes(),source->getAnnotations());
    scope->replaceUnit(source->getUnit());after->setSubprogram(scope);
    if (!after->getMetadata("ebpfos.source.value-abi"))
      after->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),source->getType()));
    after->setMetadata("ebpfos.source.transport-abi",MDNode::get(module.getContext(),scope->getType()));
    IRBuilder<> builder(BasicBlock::Create(module.getContext(),"entry",after));
    builder.SetCurrentDebugLocation(DILocation::get(module.getContext(),source->getLine(),0,scope));
    SmallVector<Value *,8> arguments;SmallVector<Metadata *,8> parameters;
    for (Argument &arg:after->args()) {
      unsigned i=arg.getArgNo();Value *value=&arg;
      if (plan.code[i]) value=builder.CreateIntToPtr(value,before->getArg(i)->getType());
      arguments.push_back(value);
      DILocalVariable *original=nullptr;
      for (auto *node:source->getRetainedNodes()) if (auto *variable=dyn_cast<DILocalVariable>(node))
        if (variable->getScope()==source && variable->getArg()==i+1) original=variable;
      auto *variable=DILocalVariable::get(module.getContext(),scope,"code_abi_arg"+std::to_string(i),
          source->getFile(),source->getLine(),cast<DIType>(descriptions[i+1]),i+1,DINode::FlagArtificial,
          original?original->getAlignInBits():0,original?original->getAnnotations():DINodeArray());
      parameters.push_back(variable);debug.insertDbgValueIntrinsic(&arg,variable,debug.createExpression(),
          DILocation::get(module.getContext(),source->getLine(),0,scope),builder.GetInsertBlock());
    }
    scope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
    auto *call=builder.CreateCall(before,arguments);call->setCallingConv(before->getCallingConv());call->setAttributes(before->getAttributes());
    if (before->getReturnType()->isVoidTy()) builder.CreateRetVoid();else builder.CreateRet(call);
    InlineFunctionInfo info;
    if (!InlineFunction(*call,info).isSuccess()) report_fatal_error("code address ABI inline failed");
  }
  for (auto &plan:plans) {
    auto *before=plan.before;SmallVector<CallInst *,16> calls;
    for (User *user:before->users()) calls.push_back(cast<CallInst>(user));
    for (auto *call:calls) {
      IRBuilder<> builder(call);SmallVector<Value *,8> arguments;SmallVector<AttributeSet,8> attrs;
      for (unsigned i=0;i<call->arg_size();++i) {
        Value *value=call->getArgOperand(i);
        arguments.push_back(plan.code[i]?builder.CreatePtrToInt(value,builder.getInt64Ty()):value);
        attrs.push_back(plan.code[i]?codeAddressWordAttributes(module.getContext(),call->getAttributes().getParamAttrs(i)):
            call->getAttributes().getParamAttrs(i));
      }
      auto *next=builder.CreateCall(plan.after,arguments);next->setCallingConv(call->getCallingConv());
      next->setAttributes(AttributeList::get(module.getContext(),call->getAttributes().getFnAttrs(),
          call->getAttributes().getRetAttrs(),attrs));next->setTailCallKind(call->getTailCallKind());
      next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());next->takeName(call);
      call->replaceAllUsesWith(next);call->eraseFromParent();
    }
    plan.after->takeName(before);before->eraseFromParent();
  }
  debug.finalize();
  if (changed) errs()<<"code_address_formals "<<changed<<'\n';
  return changed;
}
} // namespace component_link
