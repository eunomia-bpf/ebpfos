// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include "../plan/koperation_emitter.h"
#include "../plan/koperation_binding.h"

namespace component_link {
// The first five physical words retain their native register positions.
// Capture a sixth scalar before any source call; its original logical type
// remains in source.value-abi. Reading raw bits grants no memory authority.
inline bool captureNativeSixthScalar(llvm::Function &entry, ebpfos::ImageTypes &types,
                                    const btf_type *prototype) {
  using namespace llvm;
  if(entry.arg_size()!=6 || btf_vlen(prototype)!=6 || !entry.use_empty() ||
      !entry.getArg(5)->getType()->isIntegerTy() ||
      entry.getArg(5)->getType()->getIntegerBitWidth()>64 ||
      entry.getParent()->getDataLayout().getPointerSizeInBits()!=64)return false;
  auto *native=types.image.type(types.image.strip(btf_params(prototype)[5].type));
  if(!native || !(btf_is_int(native)||btf_is_enum(native)||btf_is_enum64(native)) ||
      !native->size || native->size>8)return false;
  auto ids=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_native_argument6");
  if(ids.size()!=1)return false;
  auto *signature=types.image.type(types.image.type(ids[0])->type);
  auto *result=signature && btf_is_func_proto(signature)?
      types.image.type(types.image.strip(signature->type)):nullptr;
  if(!signature || !btf_is_func_proto(signature) || btf_vlen(signature) ||
      !result || !btf_is_int(result) || result->size!=8 ||
      btf_int_bits(result)!=64 || btf_int_offset(result) ||
      btf_int_encoding(result)!=0)return false;
  auto &module=*entry.getParent();auto *table=module.getNamedMetadata("ebpfos.koperation.bindings");
  unsigned bound=koperation_data::descriptorId(module,"native_argument6");
  if(bound && bound!=ids[0])return false;
  // A new execution image can add this descriptor after old source extraction.
  // Preserve every other binding; resolve this one from the actual image.
  if(!bound) {
    table=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
    table->addOperand(MDNode::get(module.getContext(),{
        MDString::get(module.getContext(),"native_argument6"),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0]))}));
  }
  IRBuilder<> builder(&*entry.getEntryBlock().getFirstInsertionPt());
  if(auto *scope=entry.getSubprogram())builder.SetCurrentDebugLocation(
      DILocation::get(module.getContext(),scope->getLine(),0,scope));
  auto *bits=koperation_data::emitKoperation(builder,ids[0],ids[0],{},64,true);
  auto *value=builder.CreateTruncOrBitCast(bits,entry.getArg(5)->getType(),"native.sixth");
  entry.getArg(5)->replaceAllUsesWith(value);
  entry.setMemoryEffects(MemoryEffects::unknown());
  return true;
}
}
