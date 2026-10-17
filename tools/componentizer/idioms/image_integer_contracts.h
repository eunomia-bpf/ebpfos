// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "image_integer_bounds.h"
#include "image_nonnull_assembly.h"
#include "../native_set/forwarded_scalar_bounds.h"

namespace ebpfos {
// This is a preserved source obligation, not an LLVM range promise. Width is
// part of the record: a later physical ABI change cannot reinterpret it.
inline constexpr const char *ClosedImageIntegerAttribute="ebpfos.source.unsigned_max";
inline ImageIntegerResult retainClosedImageIntegerArguments(llvm::Module &module) {
  using namespace llvm;
  for(Function &function:module)
    for(Argument &argument:function.args())
      function.removeParamAttr(argument.getArgNo(),ClosedImageIntegerAttribute);
  ImageIntegerOptions options;options.completeImage=true;
  auto assembly=collectImageNonnullAssembly(module);
  options.openCallers=[&](const Function &function){return assembly.opens(function);};
  auto result=inferImageIntegerBounds(module,options);
  for(Function &function:module)for(Argument &formal:function.args()) {
    auto found=result.facts.arguments.find(&formal);
    if(found==result.facts.arguments.end())continue;
    auto *argument=&formal;const auto &bound=found->second;
    unsigned width=argument->getType()->getIntegerBitWidth();
    // The existing verifier contract represents an unsigned 32-bit maximum.
    // Keep wider facts in the census, without truncating them into contracts.
    if((width!=32 && width!=64) || bound.maximum>UINT32_MAX)continue;
    auto value=std::to_string(width)+":"+std::to_string(bound.maximum);
    argument->getParent()->addParamAttr(argument->getArgNo(),
        Attribute::get(module.getContext(),ClosedImageIntegerAttribute,value));
  }
  return result;
}

inline unsigned describeClosedImageIntegerArguments(llvm::Module &module) {
  using namespace llvm;
  native_set::ScalarBounds bounds;
  for(Function &function:module) {
    if(function.isDeclaration() || function.hasLocalLinkage())continue;
    for(Argument &argument:function.args()) {
      auto attribute=function.getAttributes().getParamAttr(argument.getArgNo(),ClosedImageIntegerAttribute);
      if(!attribute.isStringAttribute() || !argument.getType()->isIntegerTy())continue;
      auto parts=attribute.getValueAsString().split(':');unsigned width;uint32_t maximum;
      if(parts.first.getAsInteger(10,width) || parts.second.getAsInteger(10,maximum) ||
          (width!=32 && width!=64) || !argument.getType()->isIntegerTy(width))continue;
      bounds[&function][argument.getArgNo()]=maximum;
    }
  }
  // Inference has already checked every source caller. Do not turn a bound
  // into a new requirement on unrelated forwarding functions. L1 checks each
  // remaining BPF call against the emitted arg:max contract independently.
  return native_set::describeForwardedScalarBounds(module,std::move(bounds),false);
}
} // namespace ebpfos
