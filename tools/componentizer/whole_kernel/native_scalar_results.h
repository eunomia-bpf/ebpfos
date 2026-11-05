// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/scalar_shift_counts.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// A C bool/char/short result defines only its low return-register bits.
// LLVM's BPF call lowering otherwise permits a wider test of that register.
// Keep the logical result type and prototype; materialize its width at
// the physical call boundary, where InstCombine cannot erase the narrowing.
// Compiled globals need this at address or extent consumers: their independent
// verifier checks do not transfer narrow scalar result bounds to callers.
inline unsigned normalizeNarrowScalarResults(llvm::Module &module) {
 using namespace llvm;
 if(!Triple(module.getTargetTriple()).isBPF())return 0;
 SmallVector<CallInst *,16> calls;
 for(Function &function:module)for(Instruction &instruction:instructions(function)) {
  auto *call=dyn_cast<CallInst>(&instruction);
  auto *callee=call?call->getCalledFunction():nullptr;
  if(!call || (callee && callee->isIntrinsic()) || !call->getType()->isIntegerTy())continue;
  auto *target=call->getCalledOperand()->stripPointerCastsAndAliases();
  bool indirect=!call->isInlineAsm() && !isa<Function>(target);
  if(auto *constant=dyn_cast<ConstantExpr>(target))
    if(constant->getOpcode()==Instruction::IntToPtr &&
       isa<ConstantInt>(constant->getOperand(0)))indirect=false;
  // .ksyms includes module kfuncs whose BTF IDs are assigned at load time.
  // They have the same native return ABI as vmlinux imports, even without
  // a vmlinux entry-identity record.
  bool native=indirect || (callee && callee->isDeclaration() && callee->getSection()==".ksyms");
  bool compiled=callee && !callee->hasLocalLinkage() && callee->getSection()!=".ksyms" &&
      (call->hasRetAttr(Attribute::ZExt) || call->hasRetAttr(Attribute::SExt)) &&
      scalarNeedsCallerContext(call);
  if(!native && !compiled)continue;
  unsigned width=call->getType()->getIntegerBitWidth();
  if(width==1 || width==8 || width==16)calls.push_back(call);
 }
 unsigned changed=0;
 for(CallInst *call:calls) {
  unsigned width=call->getType()->getIntegerBitWidth();
  std::string mask="$0 &= "+std::to_string((1u<<width)-1);
  CallInst *normalized=nullptr; bool needed=false;
  for(User *user:call->users()) {
   if(isa<DbgInfoIntrinsic>(user))continue;
   auto *site=dyn_cast<CallInst>(user);
   auto *assembly=site?dyn_cast<InlineAsm>(site->getCalledOperand()):nullptr;
   if(assembly && assembly->getAsmString()==mask && assembly->getConstraintString()=="=r,0" &&
      site->arg_size()==1 && site->getArgOperand(0)==call && site->getType()==call->getType()) {
     normalized=site;
     normalized->addFnAttr(Attribute::get(module.getContext(),"bpf.asm"));
    }
   else needed=true;
  }
  // A musttail result is forwarded in the original narrow return ABI; it
  // has no local consumer whose wider use needs normalization. Preserve the
  // required tail call and leave its emission to LLVM.
  if(!needed || call->isMustTailCall())continue;
  if(!normalized) {
   IRBuilder<> builder(call->getNextNode());builder.SetCurrentDebugLocation(call->getDebugLoc());
   auto *signature=FunctionType::get(call->getType(),{call->getType()},false);
   auto *assembly=InlineAsm::get(signature,mask,"=r,0",false);
   normalized=builder.CreateCall(assembly,{call},"call.result.lowbits");
   normalized->addFnAttr(Attribute::get(module.getContext(),"bpf.asm"));
   call->setTailCallKind(CallInst::TCK_None);
  }
  for(Use &use:make_early_inc_range(call->uses()))
   if(use.getUser()!=normalized && !isa<DbgInfoIntrinsic>(use.getUser()))use.set(normalized);
  ++changed;
 }
 return changed;
}
// An i1 return is a logical bit, even when SelectionDAG uses an i8 load
// whose source range metadata removes the comparison. Materialize that bit
// in the physical result register; BTF alone supplies no byte-value proof.
// This is result emission, not a runtime test or a new caller precondition.
inline unsigned materializeBooleanResults(llvm::Module &module) {
 using namespace llvm;
 if(!Triple(module.getTargetTriple()).isBPF())return 0;
 SmallVector<ReturnInst *,16> returns;
 for(Function &function:module)for(Instruction &instruction:instructions(function)) {
  auto *ret=dyn_cast<ReturnInst>(&instruction);
  auto *value=ret ? ret->getReturnValue():nullptr;
  if(!value || !value->getType()->isIntegerTy(1) || isa<ConstantInt>(value))continue;
  if(auto *call=dyn_cast<CallInst>(value)) {
   // A musttail return must remain adjacent to its call. Preserve the
   // original ABI and let LLVM decide whether it can emit that tail.
   if(call->isMustTailCall())continue;
   auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
   if(assembly && assembly->getAsmString()=="$0 &= 1" &&
       assembly->getConstraintString()=="=r,0" && call->arg_size()==1)continue;
  }
  returns.push_back(ret);
 }
 for(ReturnInst *ret:returns) {
  Value *value=ret->getReturnValue();
  if(auto *call=dyn_cast<CallInst>(value))call->setTailCallKind(CallInst::TCK_None);
  IRBuilder<> builder(ret);builder.SetCurrentDebugLocation(ret->getDebugLoc());
  auto *signature=FunctionType::get(value->getType(),{value->getType()},false);
  auto *assembly=InlineAsm::get(signature,"$0 &= 1","=r,0",false);
  auto *result=builder.CreateCall(assembly,{value},"return.logical.bit");
  result->addFnAttr(Attribute::get(module.getContext(),"bpf.asm"));
  ret->setOperand(0,result);
 }
 return returns.size();
}
} // namespace ebpfos
