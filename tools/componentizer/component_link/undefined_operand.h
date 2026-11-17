// SPDX-License-Identifier: GPL-2.0-only
// Handle explicit LLVM undefined values at executable semantic boundaries.
#pragma once
#include <llvm/IR/Instructions.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/Function.h>
#include <string>
namespace component_link {
inline std::string undefinedOperand(const llvm::Instruction &instruction) {
 using namespace llvm;
 auto kind=[](const Value *v)->std::string {
  if(isa<PoisonValue>(v))return "poison";
  if(isa<UndefValue>(v))return "undef";
  return {};
 };
 if(isa<DbgInfoIntrinsic>(instruction))return {};
 const Value *control=nullptr;
 if(auto *branch=dyn_cast<BranchInst>(&instruction)){
  if(branch->isConditional())control=branch->getCondition();
 }else if(auto *branch=dyn_cast<SwitchInst>(&instruction))control=branch->getCondition();
 else if(auto *branch=dyn_cast<IndirectBrInst>(&instruction))control=branch->getAddress();
 if(control){auto value=kind(control);if(!value.empty())return value+"_control";}
 if(auto *call=dyn_cast<CallBase>(&instruction)){
  auto *callee=call->getCalledFunction();
  for(unsigned i=0;i<call->arg_size();++i){
   bool noundef=call->paramHasAttr(i,Attribute::NoUndef)||
       (callee&&i<callee->arg_size()&&callee->hasParamAttribute(i,Attribute::NoUndef));
   auto value=kind(call->getArgOperand(i));
   if(noundef&&!value.empty())return value+"_noundef_argument_"+std::to_string(i);
  }
 }return {};
}
// A PHI's undef incoming value permits any value of that type. Choose zero
// before BPF instruction selection instead of exposing an IMPLICIT_DEF as an
// unreadable machine register. Defined inputs and poison stay unchanged.
inline unsigned materializeUndefinedPhiInputs(llvm::Function &function) {
 using namespace llvm;
 unsigned changed=0;
 for(BasicBlock &block:function)for(PHINode &phi:block.phis()) {
  Type *type=phi.getType();
  if(!((type->isIntegerTy() && type->getIntegerBitWidth()<=64) ||
       (type->isPointerTy() && !type->getPointerAddressSpace())))continue;
  for(Use &input:phi.incoming_values())
   if(isa<UndefValue>(input.get()) && !isa<PoisonValue>(input.get())) {
    input.set(Constant::getNullValue(type));++changed;
   }
 }
 return changed;
}
}
