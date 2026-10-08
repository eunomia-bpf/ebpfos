// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/LazyValueInfo.h"
#include "llvm/Transforms/Utils/Cloning.h"

namespace asm_lifter {
struct RegisterResultProjection {
  // Original result positions: a proven input identity, constant, or retained result.
  std::vector<int> inputs;
  std::vector<Constant *> constants;
  std::vector<unsigned> retained;
  Value *reconstruct(IRBuilder<> &builder,CallBase &source,Value *result) const {
    if (inputs.empty()) return result;
    Value *aggregate=PoisonValue::get(source.getType());unsigned next=0;
    for (unsigned i=0;i<inputs.size();++i) {
      Value *value=constants[i]?constants[i]:inputs[i]>=0?source.getArgOperand(inputs[i]):
          retained.size()==1?result:builder.CreateExtractValue(result,next++);
      aggregate=builder.CreateInsertValue(aggregate,value,i);
    }
    return aggregate;
  }
};

// Register constraints can include outputs that merely forward an input,
// such as the balanced stack register in ASM_CALL_CONSTRAINT. Prove identity
// from the lifted SSA at every return. No register name selects this rule.
inline RegisterResultProjection projectRegisterResults(Function *&function,
    FunctionRegisterABI &abi) {
  RegisterResultProjection projection;
  auto *structure=dyn_cast<StructType>(function->getReturnType());
  if (!structure || !function->hasFnAttribute("ebpfos.asm.register-abi") ||
      !function->use_empty() || structure->getNumElements()!=abi.outputs.size()) return projection;
  SmallVector<ReturnInst *> returns;
  for (auto &block:*function) if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) returns.push_back(ret);
  if (returns.empty()) return projection;
  FunctionAnalysisManager analyses;PassBuilder passes;
  passes.registerFunctionAnalyses(analyses);
  auto &values=analyses.getResult<LazyValueAnalysis>(*function);
  bool changed=false;
  for (unsigned i=0;i<structure->getNumElements();++i) {
    Argument *identity=nullptr;bool same=true;
    for (auto *ret:returns) {
      auto *argument=dyn_cast_or_null<Argument>(FindInsertedValue(ret->getReturnValue(),{i}));
      if (!argument || (identity && identity!=argument)) {same=false;break;}
      identity=argument;
    }
    Constant *constant=nullptr;bool fixed=true;
    for (auto *ret:returns) {
      Value *element=FindInsertedValue(ret->getReturnValue(),{i});
      Constant *observed=element?values.getConstant(element,ret):nullptr;
      if ((!isa_and_nonnull<ConstantInt>(observed) && !isa_and_nonnull<ConstantPointerNull>(observed)) ||
          (constant && constant!=observed)) {fixed=false;break;}
      constant=observed;
    }
    projection.constants.push_back(fixed?constant:nullptr);
    if (same) {projection.inputs.push_back(identity->getArgNo());changed=true;}
    else if (fixed) {projection.inputs.push_back(-1);changed=true;}
    else {projection.inputs.push_back(-1);projection.retained.push_back(i);}
  }
  if (!changed) return {};
  for (auto *ret:returns) for (unsigned i:projection.retained)
    if (!FindInsertedValue(ret->getReturnValue(),{i})) return {};
  SmallVector<Type *> outputs;
  std::vector<std::string> registers;
  for (unsigned i:projection.retained) {outputs.push_back(structure->getElementType(i));registers.push_back(abi.outputs[i]);}
  Type *result=outputs.empty()?Type::getVoidTy(function->getContext()):
      outputs.size()==1?outputs[0]:StructType::get(function->getContext(),outputs);
  auto *signature=FunctionType::get(result,function->getFunctionType()->params(),false);
  auto *copy=Function::Create(signature,function->getLinkage(),"",function->getParent());
  copy->takeName(function);copy->copyAttributesFrom(function);
  ValueToValueMapTy mapping;mapping[function]=copy;
  auto destination=copy->arg_begin();
  for (auto &argument:function->args()) {destination->setName(argument.getName());mapping[&argument]=&*destination++;}
  SmallVector<ReturnInst *> cloned;
  CloneFunctionInto(copy,function,mapping,CloneFunctionChangeType::LocalChangesOnly,cloned);
  for (unsigned r=0;r<returns.size();++r) {
    auto *ret=cast<ReturnInst>(mapping[returns[r]]);IRBuilder<> builder(ret);
    Value *value=outputs.size()>1?PoisonValue::get(result):nullptr;
    for (unsigned j=0;j<projection.retained.size();++j) {
      Value *element=MapValue(FindInsertedValue(returns[r]->getReturnValue(),{projection.retained[j]}),mapping);
      assert(element && "retained register result must have a cloned value");
      value=outputs.size()==1?element:builder.CreateInsertValue(value,element,j);
    }
    if (value) builder.CreateRet(value);else builder.CreateRetVoid();
    ret->eraseFromParent();
  }
  // Remove the now-dead aggregate construction before code generation.
  bool removed;
  do {
    removed=false;
    for (auto &block:*copy) for (auto &instruction:make_early_inc_range(block))
      if (isInstructionTriviallyDead(&instruction)) {instruction.eraseFromParent();removed=true;}
  } while (removed);
  analyses.clear();
  function->eraseFromParent();function=copy;abi.outputs=std::move(registers);
  return projection;
}
} // namespace asm_lifter
