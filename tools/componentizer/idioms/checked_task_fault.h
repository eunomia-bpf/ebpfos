// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "llvm/IR/IRBuilder.h"

namespace ebpfos {
// Import the real task-binding failure operation. Its kernel implementation
// drops only current's view and retains live JIT frames through retirement.
// This is a compiler failure exit, never a dispatch on the successful path.
inline llvm::Function *checkedTaskFaultExit(llvm::Module &module,ImageTypes &types) {
  using namespace llvm;
  constexpr const char *name="bpf_ebpfos_task_view_revoke";
  auto ids=types.image.find(BTF_KIND_FUNC,name);
  if(ids.size()!=1)return nullptr;
  auto *native=types.image.type(ids.front()),*proto=types.image.type(native->type);
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto))return nullptr;
  auto *result=types.image.type(types.image.strip(proto->type));
  if(!result || !btf_is_int(result) || result->size!=4 || btf_int_bits(result)!=32 ||
      btf_int_encoding(result)!=BTF_INT_SIGNED)return nullptr;
  auto *physical=FunctionType::get(Type::getInt32Ty(module.getContext()),false);
  auto *prior=module.getFunction(name);
  if(prior && (!prior->isDeclaration() || prior->getFunctionType()!=physical ||
      prior->getCallingConv()!=CallingConv::C || prior->getAddressSpace() ||
      prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
  DIBuilder debug(module,true);auto *file=debug.createFile("checked-task-fault",".");
  DebugTypes source(types,debug,file,true);
  auto *signature=dyn_cast_or_null<DISubroutineType>(source.get(native->type));
  if(!signature || !source.supported){debug.finalize();return nullptr;}
  auto *entry=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
  entry->setSection(".ksyms");entry->setDSOLocal(false);entry->setMemoryEffects(MemoryEffects::unknown());
  entry->setSubprogram(debug.createFunction(file,name,name,file,0,signature,0,
      DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();return entry;
}
}
