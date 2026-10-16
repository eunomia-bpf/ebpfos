// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../native_import_names.h"
#include "call_witness.h"
#include "llvm/IR/InstIterator.h"
#include <cstdlib>

namespace ebpfos::native_set {
// Compiler-created kfunc declarations cross the same native boundary as
// source imports. Match their source prototype against the actual image; this is
// metadata for dependency accounting, not registration or pointer authority.
inline bool compilerImportABI(ImageTypes &types, llvm::FunctionType *physical,
                              unsigned prototype) {
  auto *signature=types.image.type(prototype);
  if(!signature || !btf_is_func_proto(signature) || physical->isVarArg() ||
      btf_vlen(signature)!=physical->getNumParams())return false;
  auto matches=[&](llvm::Type *value,unsigned id) {
    if(!id)return value->isVoidTy();
    auto *type=types.image.type(types.image.strip(id));
    if(!type)return false;
    if(btf_is_ptr(type))return value->isPointerTy() && !value->getPointerAddressSpace();
    return (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type)) &&
        (value->isIntegerTy(type->size*8) ||
         (btf_is_int(type) && (btf_int_encoding(type)&BTF_INT_BOOL) && value->isIntegerTy(1)));
  };
  if(!matches(physical->getReturnType(),signature->type))return false;
  for(unsigned i=0;i<physical->getNumParams();++i)
    if(!matches(physical->getParamType(i),btf_params(signature)[i].type))return false;
  return true;
}

inline unsigned bindCompilerImports(llvm::Module &module) {
  using namespace llvm;
  const char *path=std::getenv("EBPFOS_TYPE_BTF");
  if(!path)return 0;
  ImageTypes types(path,module.getDataLayout());
  unsigned count=0;
  for(Function &function:module) {
    if(!function.isDeclaration() || function.getSection()!=".ksyms" ||
        function.getMetadata("ebpfos.native.entry") || function.getAddressSpace() ||
        function.getCallingConv()!=CallingConv::C)continue;
    auto *scope=function.getSubprogram();
    if(!scope || !scope->getType())continue;
    auto ids=types.image.find(BTF_KIND_FUNC,nativeEssentialName(function.getName()));
    if(ids.size()!=1)continue;
    unsigned id=ids.front(),prototype=types.image.type(id)->type;
    if(!compilerImportABI(types,function.getFunctionType(),prototype) ||
        !types.describesParameter(prototype,scope->getType()))continue;
    SmallVector<CallInst *,8> calls;
    for(User *user:function.users())
      if(auto *call=dyn_cast<CallInst>(user);call && call->getCalledFunction()==&function &&
          call->getCallingConv()==CallingConv::C && !call->hasOperandBundles() &&
          !call->isMustTailCall() && call->getFunctionType()==function.getFunctionType() &&
          !call->getMetadata("ebpfos.native.entry"))calls.push_back(call);
    if(calls.empty())continue;
    auto number=[&](unsigned n) {return ConstantAsMetadata::get(
        ConstantInt::get(Type::getInt32Ty(module.getContext()),n));};
    auto *record=MDNode::get(module.getContext(),{MDString::get(module.getContext(),function.getName()),
        MDString::get(module.getContext(),nativeEssentialName(function.getName())),number(id),number(prototype)});
    function.setMetadata("ebpfos.native.entry",record);
    module.getOrInsertNamedMetadata("ebpfos.native.entries")->addOperand(record);
    for(CallInst *call:calls) {markNativeCall(*call,record);++count;}
  }
  return count;
}
}
