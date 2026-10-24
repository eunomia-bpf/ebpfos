// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../component_link/undefined_operand.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <map>
#include <vector>

namespace ebpfos {
inline constexpr llvm::StringLiteral FiniteRecursionBody = "ebpfos.finite.recursion.body";
// A recursive call with literal arguments can select a nonrecursive part of
// the same source body. Clone and constant-fold that body, accepting the copy
// only when its available call closure has no path back to the original.
// Keep the public ABI and argument-producing effects. Code-size limits select optimizations, never limit
// source execution or verifier work.
inline unsigned specializeFiniteRecursion(llvm::Module &module) {
  using namespace llvm;
  SmallVector<CallInst *,16> calls;
  SmallPtrSet<Function *,16> recursive;
  for(Function &function:module) {
    if(function.isDeclaration() || function.isInterposable() || function.isVarArg() ||
       function.hasFnAttribute(Attribute::Naked) || function.hasFnAttribute(Attribute::ReturnsTwice) ||
       function.hasFnAttribute(Attribute::NoDuplicate) || function.hasFnAttribute(Attribute::Convergent) ||
       function.hasFnAttribute(Attribute::AllocSize) ||
       function.getInstructionCount()>4096)continue;
    bool unsupported=false;
    for(Instruction &instruction:instructions(function)) {
      unsupported|=StringRef(component_link::undefinedOperand(instruction)).ends_with("_control");
      if(auto *site=dyn_cast<CallBase>(&instruction))
        unsupported|=site->isConvergent() || site->hasFnAttr(Attribute::NoDuplicate) ||
                     site->hasFnAttr(Attribute::ReturnsTwice);
    }
    if(unsupported)continue;
    for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallInst>(&instruction))
        if(call->getCalledFunction()==&function && !call->isMustTailCall() &&
           !call->hasOperandBundles() && call->getFunctionType()==function.getFunctionType())
          recursive.insert(&function);
  }
  // Other members of a source cycle can enter this same function with the
  // terminating constants too. Resolve those edges before unit extraction
  // turns their real definitions into imports.
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallInst>(&instruction))
      if(recursive.contains(call->getCalledFunction()) && !call->isMustTailCall() &&
         !call->hasOperandBundles() && !call->isConvergent() && !call->hasFnAttr(Attribute::NoDuplicate) &&
         call->getFunctionType()==call->getCalledFunction()->getFunctionType())
        calls.push_back(call);
  using Constants=std::vector<std::pair<unsigned,ConstantInt *>>;
  std::map<std::pair<Function *,Constants>,Function *> copies;
  DenseMap<Function *,unsigned> attempts;
  unsigned changed=0;
  for(CallInst *call:calls) {
    Function *original=call->getCalledFunction();Constants constants;
    for(unsigned i=0;i<call->arg_size();++i)
      if(auto *value=dyn_cast<ConstantInt>(call->getArgOperand(i)))constants.push_back({i,value});
    if(constants.empty())continue;
    auto key=std::make_pair(original,constants);Function *copy=nullptr;
    if(auto found=copies.find(key);found!=copies.end())copy=found->second;
    else {
      if(attempts[original]++>=8)continue;
      copy=Function::Create(original->getFunctionType(),GlobalValue::InternalLinkage,
          original->getAddressSpace(),original->getName()+".constant.recursion",&module);
      copy->copyAttributesFrom(original);copy->copyMetadata(original,0);
      // The clone owns the scope used by its cloned locations, rather than
      // retaining the original attachment ahead of LLVM's metadata remap.
      copy->setSubprogram(nullptr);
      copy->setLinkage(GlobalValue::InternalLinkage);copy->setComdat(nullptr);
      copy->setVisibility(GlobalValue::DefaultVisibility);copy->setDSOLocal(true);
      ValueToValueMapTy values;
      for(Argument &argument:original->args())values[&argument]=copy->getArg(argument.getArgNo());
      for(auto [index,value]:constants)values[original->getArg(index)]=value;
      SmallVector<ReturnInst *,8> returns;
      CloneAndPruneFunctionInto(copy,original,values,false,returns);
      if(auto *scope=original->getSubprogram()) {
        auto *cloned=cast<DISubprogram>(MapMetadata(scope,values,RF_NoModuleLevelChanges));
        // Pruning can retain original locations on folded PHIs while other
        // locations use the cloned scope. Rebase both into one owned scope.
        copy->setSubprogram(scope);
        if(cloned!=scope)rebaseDebugSubprogram(*copy,cloned);
      }
      for(auto [index,value]:constants)copy->removeParamAttr(index,Attribute::Returned);
      bool backedge=false;SmallVector<Function *,16> pending{copy};SmallPtrSet<Function *,32> seen;
      while(!pending.empty() && !backedge) {
        auto *body=pending.pop_back_val();if(!seen.insert(body).second)continue;
        for(Instruction &instruction:instructions(*body))if(auto *site=dyn_cast<CallBase>(&instruction)) {
          if(isa<IntrinsicInst>(site))continue;
          auto *callee=dyn_cast<Function>(site->getCalledOperand()->stripPointerCastsAndAliases());
          if(!callee || callee==original || callee==copy || callee->isDeclaration()) {backedge=true;break;}
          pending.push_back(callee);
        }
      }
      if(backedge) {copy->dropAllReferences();copy->eraseFromParent();copy=nullptr;}
      else if(auto *scope=copy->getSubprogram()) {
        auto *revised=MDNode::replaceWithDistinct(scope->clone());
        revised->replaceLinkageName(MDString::get(module.getContext(),copy->getName()));
        rebaseDebugSubprogram(*copy,revised);normalizeDebugLinkage(*copy);
      }
      if(copy)copy->addFnAttr(FiniteRecursionBody);
      copies.emplace(std::move(key),copy);
    }
    if(!copy)continue;
    for(auto [index,value]:constants)call->removeParamAttr(index,Attribute::Returned);
    call->setCalledFunction(copy);++changed;
    errs()<<"FINITE_RECURSION "<<original->getName()<<" constants="<<constants.size()
          <<" caller="<<call->getFunction()->getName()<<'\n';
  }
  return changed;
}
} // namespace ebpfos
