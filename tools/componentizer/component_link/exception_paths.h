// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../btf/btf_debug_types.h"
#include "../plan/koperation_binding.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Object/ObjectFile.h"
namespace component_link {
// Import the actual stock exception prototype. The caller separately checks
// ORC availability and callback reachability before introducing this effect.
inline llvm::Function *checkedExceptionExit(llvm::Module &module,ebpfos::ImageTypes &types,
    llvm::StringRef sourceFile="checked-null-uses") {
  using namespace llvm;
  auto ids=types.image.find(BTF_KIND_FUNC,"bpf_throw");
  if(ids.size()!=1)return nullptr;
  auto *native=types.image.type(ids.front());
  auto *proto=types.image.type(native->type);
  if(!proto || !btf_is_func_proto(proto) || proto->type || btf_vlen(proto)!=1)return nullptr;
  auto *cookie=types.image.type(types.image.strip(btf_params(proto)[0].type));
  if(!cookie || !btf_is_int(cookie) || cookie->size!=8 ||
      btf_int_bits(cookie)!=64 || btf_int_encoding(cookie))return nullptr;
  auto *physical=FunctionType::get(Type::getVoidTy(module.getContext()),
      {Type::getInt64Ty(module.getContext())},false);
  auto *prior=module.getFunction("bpf_throw");
  if(prior && (!prior->isDeclaration() || prior->getFunctionType()!=physical ||
      prior->getCallingConv()!=CallingConv::C || prior->getAddressSpace() ||
      prior->isWeakForLinker() || prior->hasAvailableExternallyLinkage()))return nullptr;
  DIBuilder debug(module,true);auto *file=debug.createFile(sourceFile,".");
  ebpfos::DebugTypes source(types,debug,file,true);
  auto *signature=dyn_cast_or_null<DISubroutineType>(source.get(native->type));
  if(!signature || !source.supported) {debug.finalize();return nullptr;}
  auto *entry=prior ? prior : Function::Create(physical,GlobalValue::ExternalLinkage,"bpf_throw",module);
  entry->setSection(".ksyms");entry->setDSOLocal(false);
  entry->setMemoryEffects(MemoryEffects::unknown());
  for(auto attr:{Attribute::NoReturn,Attribute::WillReturn,Attribute::NoUnwind,
      Attribute::NoFree,Attribute::NoSync,Attribute::Speculatable})entry->removeFnAttr(attr);
  entry->setSubprogram(debug.createFunction(file,"bpf_throw","bpf_throw",file,0,
      signature,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();return entry;
}
// Stock x86 exceptions require real native ORC tables, not just a BTF FUNC.
inline bool hasStockExceptionUnwinder(llvm::StringRef path) {
  auto image=llvm::object::ObjectFile::createObjectFile(path);
  if(!image) {llvm::consumeError(image.takeError());return false;}
  if(image->getBinary()->getArch()!=llvm::Triple::x86_64)return false;
  bool unwind=false,ips=false;
  for(auto section:image->getBinary()->sections()) {
    auto name=section.getName();
    if(!name) {llvm::consumeError(name.takeError());return false;}
    unwind |= *name==".orc_unwind" && section.getSize();
    ips |= *name==".orc_unwind_ip" && section.getSize();
  }
  return unwind && ips;
}
// Stock exceptions cannot cross helper callback frames. Retention roots are
// not address uses; every actual address-use root and compiled callee is kept.
inline llvm::SmallPtrSet<llvm::Function *,16> exceptionCallbackClosure(llvm::Module &module) {
  llvm::SmallPtrSet<llvm::Function *,16> reachable;
  llvm::SmallVector<llvm::Function *,16> pending;
  for(auto &function:module)
    if(!function.isDeclaration() && function.hasAddressTaken(nullptr,false,true,true)) {
      reachable.insert(&function);pending.push_back(&function);
    }
  while(!pending.empty())
    for(auto &instruction:llvm::instructions(pending.pop_back_val()))
      if(auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction))
        if(auto *callee=llvm::dyn_cast<llvm::Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
            callee && !callee->isDeclaration() && reachable.insert(callee).second)
          pending.push_back(callee);
  return reachable;
}
inline unsigned terminalTrapDescriptor(const llvm::Module &module,const ebpfos::BTF &image) {
  if(!module.getNamedMetadata("ebpfos.koperation.bindings"))return 0;
  unsigned id=koperation_data::descriptorId(module,"ud2_terminal");
  auto ids=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_ud2_terminal");
  if(!id || ids.size()!=1 || ids.front()!=id)return 0;
  auto *prototype=image.type(image.type(id)->type);
  return prototype && btf_is_func_proto(prototype) && !prototype->type && !btf_vlen(prototype) ? id : 0;
}
// A new failure effect invalidates optimization promises through direct
// callers, never parameter bounds, ownership, lifetime or verifier contracts.
inline void invalidateFailureEffects(llvm::Module &module,llvm::SmallPtrSetImpl<llvm::Function *> &roots) {
  auto clear=[](auto &value) {
    value.setMemoryEffects(llvm::MemoryEffects::unknown());
    for(auto attr:{llvm::Attribute::WillReturn,llvm::Attribute::NoUnwind,llvm::Attribute::NoFree,
        llvm::Attribute::NoSync,llvm::Attribute::Speculatable,llvm::Attribute::NoReturn})value.removeFnAttr(attr);
  };
  for(auto *root:roots)clear(*root);
  bool changed=true;
  while(changed) {
    changed=false;
    for(auto &function:module)for(auto &instruction:llvm::instructions(function))
      if(auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction)) {
        auto *callee=llvm::dyn_cast<llvm::Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if(!callee || !roots.contains(callee))continue;
        clear(*call);clear(function);changed |= roots.insert(&function).second;
      }
  }
}

}
