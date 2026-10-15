// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../plan/koperation_binding.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Object/ObjectFile.h"
namespace component_link {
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
