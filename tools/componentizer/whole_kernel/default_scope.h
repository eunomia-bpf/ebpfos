// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../scope/protocol_loops.h"
#include "../scope/tiers.h"

namespace ebpfos {
// Select source protocols before extraction or native imports remove their
// original loops. E assumes native progress; it proves no termination theorem
// and changes no executable instruction. F is the verifier's default policy,
// recorded separately from options actually used by this function.
inline unsigned prepareDefaultScopes(llvm::Module &module) {
  using namespace llvm;
  auto &context=module.getContext();unsigned changed=0;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    function.setMetadata("ebpfos.verifier.enabled",MDNode::get(context,
        {MDString::get(context,"E"),MDString::get(context,"F")}));
    if(!function.getMetadata("ebpfos.verifier.scope"))
      function.setMetadata("ebpfos.verifier.scope",MDNode::get(context,{}));
    auto loops=scope::protocolLoops(function);
    if(loops.eligible()) {scope::declareProtocolLoops(function);++changed;}
    else if(loops.existing)scope::record(function,"E");
  }
  return changed;
}
} // namespace ebpfos
