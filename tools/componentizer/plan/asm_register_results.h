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
  std::vector<unsigned> arguments;
  bool aggregate=false;
  Value *reconstruct(IRBuilder<> &builder,CallBase &source,Value *result) const {
    if (inputs.empty()) return result;
    if (!aggregate) return constants[0]?constants[0]:source.getArgOperand(inputs[0]);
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
  Type *originalResult=function->getReturnType();
  unsigned count=structure?structure->getNumElements():originalResult->isVoidTy()?0:1;
  if (!function->hasFnAttribute("ebpfos.asm.register-abi") ||
      !function->use_empty() || !count || count!=abi.outputs.size()) return projection;
  projection.aggregate=bool(structure);
  auto element=[&](ReturnInst *ret,unsigned index)->Value * {
    return structure?FindInsertedValue(ret->getReturnValue(),{index}):ret->getReturnValue();
  };
  SmallVector<ReturnInst *> returns;
  for (auto &block:*function) if (auto *ret=dyn_cast<ReturnInst>(block.getTerminator())) returns.push_back(ret);
  if (returns.empty()) return projection;
  FunctionAnalysisManager analyses;PassBuilder passes;
  passes.registerFunctionAnalyses(analyses);
  auto &values=analyses.getResult<LazyValueAnalysis>(*function);
  bool changed=false;
  for (unsigned i=0;i<count;++i) {
    Argument *identity=nullptr;bool same=true;
    for (auto *ret:returns) {
      auto *argument=dyn_cast_or_null<Argument>(element(ret,i));
      if (!argument || (identity && identity!=argument)) {same=false;break;}
      identity=argument;
    }
    Constant *constant=nullptr;bool fixed=true;
    for (auto *ret:returns) {
      Value *value=element(ret,i);
      Constant *observed=value?values.getConstant(value,ret):nullptr;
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
    if (!element(ret,i)) return {};
  SmallVector<Type *> outputs;
  std::vector<std::string> registers;
  for (unsigned i:projection.retained) {outputs.push_back(structure?structure->getElementType(i):originalResult);registers.push_back(abi.outputs[i]);}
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
      Value *part=MapValue(element(returns[r],projection.retained[j]),mapping);
      assert(part && "retained register result must have a cloned value");
      value=outputs.size()==1?part:builder.CreateInsertValue(value,part,j);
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
  SmallVector<Type *> parameters;
  std::vector<std::string> inputs;
  std::set<unsigned> zeroHigh;
  for (auto &argument:function->args()) if (!argument.use_empty()) {
    unsigned old=argument.getArgNo();
    if (abi.zeroHighInputs.count(old)) zeroHigh.insert(parameters.size());
    projection.arguments.push_back(old);parameters.push_back(argument.getType());inputs.push_back(abi.inputs[old]);
  }
  if (parameters.size()!=function->arg_size()) {
    auto *reduced=Function::Create(FunctionType::get(result,parameters,false),function->getLinkage(),"",function->getParent());
    reduced->takeName(function);reduced->copyAttributesFrom(function);
    ValueToValueMapTy reducedMapping;reducedMapping[function]=reduced;
    auto next=reduced->arg_begin();
    for (auto &argument:function->args()) {
      if (argument.use_empty()) reducedMapping[&argument]=PoisonValue::get(argument.getType());
      else {next->setName(argument.getName());reducedMapping[&argument]=&*next++;}
    }
    SmallVector<ReturnInst *> reducedReturns;
    CloneFunctionInto(reduced,function,reducedMapping,CloneFunctionChangeType::LocalChangesOnly,reducedReturns);
    function->eraseFromParent();function=reduced;abi.inputs=std::move(inputs);abi.zeroHighInputs=std::move(zeroHigh);
  }
  return projection;
}

// A proved scalar stack identity can close Clang's ASM_CALL_CONSTRAINT pair.
// Require that both machine-register intrinsics exist solely for this site;
// no observed stack address or other register write is removed.
inline std::pair<CallInst *,CallInst *> projectedStackIdentity(CallInst &source,
    const RegisterResultProjection &projection) {
  if (projection.aggregate || projection.inputs.size()!=1 || projection.inputs[0]<0 || projection.constants[0]) return {};
  auto *read=dyn_cast<CallInst>(source.getArgOperand(projection.inputs[0]));
  auto *write=dyn_cast_or_null<CallInst>(source.getNextNonDebugInstruction());
  auto stack=[](CallInst *call,Intrinsic::ID kind) {
    if (!call || call->getIntrinsicID()!=kind || call->arg_empty()) return false;
    auto *value=dyn_cast<MetadataAsValue>(call->getArgOperand(0));
    auto *node=value?dyn_cast<MDNode>(value->getMetadata()):nullptr;
    auto *name=node && node->getNumOperands()==1?dyn_cast<MDString>(node->getOperand(0)):nullptr;
    return name && name->getString()=="rsp";
  };
  if (!stack(read,Intrinsic::read_register) || !read->hasOneUse() ||
      read->getNextNonDebugInstruction()!=&source || !source.hasOneUse() ||
      !stack(write,Intrinsic::write_register) || write->arg_size()!=2 || write->getArgOperand(1)!=&source) return {};
  return {read,write};
}
} // namespace asm_lifter
