// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "../../../kernel/kernel/ebpfos/function_layout.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos {
// The native kernel ABI has no floating-point argument registers. Keep that
// source property when retargeting so the BPF backend can build its SysV
// register-save and overflow areas without guessing BPF's va_list layout.
inline bool nativeVaListsUseGPRs(const llvm::Function &function) {
  if (!function.hasFnAttribute("target-features"))
    return false;
  llvm::SmallVector<llvm::StringRef, 64> features;
  function.getFnAttribute("target-features").getValueAsString().split(features, ',');
  bool noSSE = false, noSSE2 = false, noMMX = false, noX87 = false;
  for (auto feature : features) {
    if (feature.starts_with("+sse") || feature.starts_with("+ssse") ||
        feature.starts_with("+avx") || feature.starts_with("+fma") ||
        feature == "+mmx" || feature == "+x87" || feature == "+xop")
      return false;
    noSSE |= feature == "-sse";
    noSSE2 |= feature == "-sse2";
    noMMX |= feature == "-mmx";
    noX87 |= feature == "-x87";
  }
  return noSSE && noSSE2 && noMMX && noX87;
}

// SysV x86-64 va_list is {gp_offset, fp_offset, overflow_arg_area,
// reg_save_area}. Its copy is a value copy and its end releases no resource.
// Retain that source ABI before retargeting: BPF's pointer-sized va_list
// cannot describe a borrowed native list. va_start remains a backend decision.
inline unsigned lowerNativeVaLists(llvm::Module &module) {
  llvm::Triple triple(module.getTargetTriple());
  if (triple.getArch() != llvm::Triple::x86_64 || !triple.isOSLinux() ||
      module.getDataLayout().getPointerSize() != 8)
    return 0;
  llvm::SmallVector<llvm::IntrinsicInst *, 16> sites;
  unsigned descriptions = 0;
  for (llvm::Function &function : module) {
    // Linux also has Win64-ABI entries. Their pointer-sized argument lists
    // remain with the backend instead of acquiring the SysV record layout.
    if (function.getCallingConv() == llvm::CallingConv::Win64)
      continue;
    if (!function.isDeclaration() && function.isVarArg() &&
        nativeVaListsUseGPRs(function)) {
      function.addFnAttr("bpf-native-varargs", "sysv-gpr");
      unsigned required=0;bool ambiguous=false;std::string widths;
      auto *scope=function.getSubprogram();
      auto *annotations=scope?llvm::dyn_cast_or_null<llvm::MDNode>(scope->getRawAnnotations()):nullptr;
      if(annotations)for(const auto &entry:annotations->operands()) {
        auto *pair=llvm::dyn_cast_or_null<llvm::MDNode>(entry.get());
        if(!pair || pair->getNumOperands()!=2)continue;
        auto *key=llvm::dyn_cast<llvm::MDString>(pair->getOperand(0));
        auto *value=llvm::dyn_cast<llvm::MDString>(pair->getOperand(1));
        if(!key || !value || key->getString()!="btf_decl_tag")continue;
        unsigned count=cell_variadic_scalar_tail_tag(value->getString().str().c_str());
        if(!count)continue;
        if(required || count==~0U)ambiguous=true;
        required=count;
        if(count!=~0U) {
          auto types=value->getString().drop_front(sizeof("native:variadic_scalar_tail:")-1);
          widths.clear();
          for(unsigned i=0;i<count;++i) {
            if(i)widths+=",";
            widths+=types[i*4+1]=='3'?"4":"8";
          }
        }
      }
      if(required && !ambiguous) {
        function.addFnAttr("bpf-native-vararg-count",std::to_string(required));
        function.addFnAttr("bpf-native-vararg-widths",widths);
      }
      ++descriptions;
    }
    for (llvm::Instruction &instruction : llvm::instructions(function))
      if (auto *call = llvm::dyn_cast<llvm::IntrinsicInst>(&instruction))
        if (call->getIntrinsicID() == llvm::Intrinsic::vacopy ||
            call->getIntrinsicID() == llvm::Intrinsic::vaend)
          sites.push_back(call);
  }
  for (auto *call : sites) {
    if (call->getIntrinsicID() == llvm::Intrinsic::vacopy) {
      llvm::IRBuilder<> builder(call);
      builder.SetCurrentDebugLocation(call->getDebugLoc());
      builder.CreateMemCpy(call->getArgOperand(0), llvm::Align(8),
                          call->getArgOperand(1), llvm::Align(8), 24);
    }
    call->eraseFromParent();
  }
  return descriptions + sites.size();
}
} // namespace ebpfos
