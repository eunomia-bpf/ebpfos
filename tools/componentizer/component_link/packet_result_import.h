// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Transforms/Utils/Cloning.h"

namespace component_link::compiled_import {
// Fixed-data/NULL result decoding is independent of the input registers. Prove
// both existing adaptations on a copy before changing any real caller. The
// packet proof still checks every slot, scalar width, pointer SSA value and
// source signature; argument-result indices cannot cross this composition.
static Function *bindPacketResult(Function &old,const Function &provider) {
 if(old.getFnAttribute("ebpfos.scalar-tail")==provider.getFnAttribute("ebpfos.scalar-tail") ||
    (!old.hasFnAttribute("ebpfos.scalar-tail") && !provider.hasFnAttribute("ebpfos.scalar-tail")) ||
    !old.getReturnType()->isPointerTy() || !provider.getReturnType()->isIntegerTy(32))return nullptr;
 auto apply=[&](Function &declaration)->Function * {
  auto *encoded=bindArgumentResult(declaration,provider,true);
  if(!encoded)return nullptr;
  return provider.hasFnAttribute("ebpfos.scalar-tail") ?
      repackPacketArguments(*encoded,provider):restorePacketArguments(*encoded,provider);
 };
 auto probe=CloneModule(*old.getParent());
 auto *declaration=probe->getFunction(old.getName());
 if(!declaration || !apply(*declaration))return nullptr;
 auto *result=apply(old);
 assert(result && "proved packet/result import must reproduce on original callers");
 outs()<<"packet_result_import "<<result->getName()<<'\n';
 return result;
}
} // namespace component_link::compiled_import
