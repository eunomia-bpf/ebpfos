// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Address bits remain data. Resolve every original function through the normal
// checked reference importer before expanding a constant expression. No cast
// here grants a pointer capability or makes an encoded address callable.
struct EncodedFunctionReference {
  Use *use;
  SmallVector<Function *,2> targets;
  static bool collect(Constant *value,SmallVectorImpl<Function *> &targets,
                      SmallPtrSetImpl<Constant *> &seen) {
    if(!seen.insert(value).second)return true;
    if(auto *target=function(value)) {
      if(target->isIntrinsic() || target->getAddressSpace())return false;
      if(!llvm::is_contained(targets,target))targets.push_back(target);
      return true;
    }
    if(isa<ConstantInt>(value))return true;
    auto *expression=dyn_cast<ConstantExpr>(value);
    if(!expression)return false;
    // Keep the source's exact operation and integer width. In particular,
    // truncating an address is not a native call ABI or a text-span proof.
    switch(expression->getOpcode()) {
    case Instruction::PtrToInt: case Instruction::Trunc: case Instruction::Sub:
      break;
    default:return false;
    }
    if(!expression->getType()->isIntegerTy() ||
       expression->getType()->getIntegerBitWidth()>64)return false;
    for(auto &operand:expression->operands())
      if(!collect(cast<Constant>(operand.get()),targets,seen))return false;
    return true;
  }
  static std::optional<EncodedFunctionReference> get(Use &use) {
    auto *instruction=dyn_cast<Instruction>(use.getUser());
    auto *expression=dyn_cast<ConstantExpr>(use.get());
    if(!instruction || !expression || !expression->getType()->isIntegerTy())return std::nullopt;
    auto &layout=instruction->getModule()->getDataLayout();
    if(layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0))return std::nullopt;
    // Repeated switch edges require one identical SSA input per predecessor.
    // Plan that expression once; replacement updates its sibling edges too.
    if(auto *phi=dyn_cast<PHINode>(instruction))for(unsigned i=0;i<use.getOperandNo();++i)
      if(phi->getIncomingBlock(i)==phi->getIncomingBlock(use.getOperandNo()) &&
         phi->getIncomingValue(i)==expression)return std::nullopt;
    // An assembly immediate has its own instruction contract. A call target
    // has its own checked-dispatch path; neither is an ordinary data operand.
    if(auto *call=dyn_cast<CallBase>(instruction))
      if(call->isInlineAsm() || call->hasOperandBundles() || !call->isArgOperand(&use))return std::nullopt;
    EncodedFunctionReference result{&use,{}};SmallPtrSet<Constant *,16> seen;
    if(!collect(expression,result.targets,seen) || result.targets.empty())return std::nullopt;
    return result;
  }
  bool replace(const std::map<Function *,Function *> &getters) const {
    auto *instruction=cast<Instruction>(use->getUser());
    Instruction *point=instruction;
    if(auto *phi=dyn_cast<PHINode>(instruction))
      point=phi->getIncomingBlock(use->getOperandNo())->getTerminator();
    if(!point || point->isEHPad())return false;
    // Preflight the entire DAG. A missing second symbol must not leave a
    // half-rewritten difference of native and BPF function addresses.
    for(auto *target:targets) {
      auto found=getters.find(target);
      if(found==getters.end() || !found->second || !found->second->arg_empty() ||
         found->second->getParent()!=instruction->getModule() ||
         !found->second->getReturnType()->isIntegerTy(64))return false;
    }
    IRBuilder<> builder(point);builder.SetCurrentDebugLocation(instruction->getDebugLoc());
    DenseMap<Constant *,Value *> values;
    std::function<Value *(Constant *)> expand=[&](Constant *constant)->Value * {
      auto found=values.find(constant);if(found!=values.end())return found->second;
      Value *value=constant;
      if(auto *target=function(constant))
        value=builder.CreateIntToPtr(builder.CreateCall(getters.at(target)),constant->getType());
      else if(auto *expression=dyn_cast<ConstantExpr>(constant)) {
        auto *copy=expression->getAsInstruction();
        for(unsigned i=0;i<copy->getNumOperands();++i)
          copy->setOperand(i,expand(cast<Constant>(copy->getOperand(i))));
        builder.Insert(copy);value=copy;
      }
      values[constant]=value;return value;
    };
    auto *original=cast<Constant>(use->get());auto *replacement=expand(original);
    if(auto *phi=dyn_cast<PHINode>(instruction)) {
      auto *predecessor=phi->getIncomingBlock(use->getOperandNo());
      for(unsigned i=0;i<phi->getNumIncomingValues();++i)
        if(phi->getIncomingBlock(i)==predecessor && phi->getIncomingValue(i)==original)
          phi->setIncomingValue(i,replacement);
    } else *use=replacement;
    return true;
  }
};
