// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "llvm/IR/Instructions.h"

namespace ebpfos {
// Declare the destination layout of an actual typed native return. This is
// field permission only: the verifier must still establish the returned
// register's type, nullability, writeability and lifetime and check each value.
inline unsigned nativeReturnedStorage(llvm::CallBase &call, ImageTypes &image) {
  using namespace llvm;
  auto *callee=call.getCalledFunction();
  auto *scope=callee ? callee->getSubprogram():nullptr;
  auto *source=scope ? scope->getType():nullptr;
  if(!callee || !callee->isDeclaration() || callee->getSection()!=".ksyms" ||
      callee->isVarArg() || call.getFunctionType()!=callee->getFunctionType() ||
      call.getCallingConv()!=CallingConv::C || callee->getCallingConv()!=CallingConv::C ||
      call.hasOperandBundles() || !call.getType()->isPointerTy() ||
      call.getType()->getPointerAddressSpace() || !source)return 0;
  auto ids=image.image.find(BTF_KIND_FUNC,callee->getName());
  if(ids.size()!=1)return 0;
  auto *prototype=image.image.type(image.image.type(ids[0])->type);
  if(!prototype || !btf_is_func_proto(prototype) ||
      btf_vlen(prototype)!=call.arg_size())return 0;
  std::set<std::pair<unsigned,DIType *>> seen;
  if(!image.describes(image.image.type(ids[0])->type,source,seen,true,true))return 0;
  auto *pointer=image.image.type(image.image.strip(prototype->type));
  if(!pointer || !btf_is_ptr(pointer))return 0;
  unsigned record=image.image.strip(pointer->type);
  auto *type=image.image.type(record);
  return type && btf_is_struct(type) && type->size ? record:0;
}
}
