// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "call_witness.h"

namespace ebpfos::native_set {
inline bool checkedNativePointerArgument(ImageTypes &types,unsigned id,
                                         const llvm::CallBase &call,unsigned index) {
 using namespace llvm;
 auto *record=ebpfos::native_set::checkedNativeCall(call);
 if(!record)return false;
 auto name=cast<MDString>(record->getOperand(1))->getString();
 auto functions=types.image.find(BTF_KIND_FUNC,name);
 unsigned function=mdconst::extract<ConstantInt>(record->getOperand(2))->getZExtValue();
 unsigned prototype=mdconst::extract<ConstantInt>(record->getOperand(3))->getZExtValue();
 if(functions.size()!=1 || functions[0]!=function ||
     types.image.type(function)->type!=prototype)return false;
 auto *native=types.image.type(prototype);
 if(!native || !btf_is_func_proto(native) || btf_vlen(native)!=call.arg_size() ||
     index>=btf_vlen(native) ||
     !types.equivalent(id,btf_params(native)[index].type))return false;
 for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
     Attribute::InAlloca,Attribute::Preallocated})
  if(call.paramHasAttr(index,kind) ||
      call.getCalledFunction()->hasParamAttribute(index,kind))return false;
 return true;
}
}
