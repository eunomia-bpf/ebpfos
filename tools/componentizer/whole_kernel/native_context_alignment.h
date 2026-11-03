// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <bpf/libbpf.h>

namespace ebpfos {
// Native tracing arguments occupy aligned u64 slots. Retain a full slot load
// through code generation: byte expansion would erase the verifier's typed
// pointer result. This is an entry ABI fact, not an ordinary pointer promise.
inline unsigned retainNativeContextSlotAlignment(llvm::Module &module) {
 using namespace llvm;
 unsigned changed=0;
 for(Function &function:module) {
  auto section=function.getSection();
  bpf_prog_type programType; bpf_attach_type attachType;
  bool native=false;
  if(!libbpf_prog_type_by_name(section.str().c_str(),&programType,&attachType))
   switch(attachType) {
    case BPF_TRACE_FENTRY: case BPF_TRACE_FEXIT: case BPF_MODIFY_RETURN:
    case BPF_TRACE_FSESSION: case BPF_TRACE_RAW_TP:
    case BPF_LSM_MAC: case BPF_LSM_CGROUP: native=true;break;
    default:break;
   }
  if(!native || function.isDeclaration() || function.isVarArg() || function.arg_size()!=1 ||
     !function.getArg(0)->getType()->isPointerTy() || function.getArg(0)->getType()->getPointerAddressSpace() ||
     function.getArg(0)->hasByValAttr() || function.getArg(0)->hasInAllocaAttr() ||
     function.getArg(0)->hasPreallocatedAttr())continue;
  // A callable or escaped C function does not have this exclusive entry ABI.
  SmallVector<User *,8> users(function.users());SmallPtrSet<User *,16> seen;
  bool entry=true;
  while(!users.empty()) {
   User *user=users.pop_back_val();if(!seen.insert(user).second)continue;
   if(auto *global=dyn_cast<GlobalVariable>(user)) {
    if(global->getName()!="llvm.used" && global->getName()!="llvm.compiler.used")entry=false;
   } else if(isa<ConstantArray>(user) || isa<ConstantExpr>(user))append_range(users,user->users());
   else entry=false;
  }
  if(!entry)continue;
  const auto &layout=module.getDataLayout();
  for(Instruction &instruction:instructions(function)) {
   auto *load=dyn_cast<LoadInst>(&instruction);if(!load || load->isAtomic() ||
      load->getPointerAddressSpace() || load->getAlign()>=Align(8))continue;
   if(!load->getType()->isPointerTy() && !load->getType()->isIntegerTy(64))continue;
   auto size=layout.getTypeStoreSize(load->getType());
   if(size.isScalable() || size.getFixedValue()!=8)continue;
   int64_t offset=0;
   if(GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout)!=function.getArg(0) ||
      offset<0 || offset%8)continue;
   load->setAlignment(Align(8));++changed;
  }
 }
 return changed;
}
} // namespace ebpfos
