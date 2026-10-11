// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_object_layout.h"
#include "llvm/IR/Operator.h"

namespace x86_effects {
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf_storage_types.h"

// Bind source template objects to actual BTF VARs in Linux's per-CPU section.
// This metadata supplies symbol/type identity, never field or lifetime rights.
inline void bindCpuSymbols(Module &module, const char *path) {
  ImageTypes types(path,module.getDataLayout());
  DenseSet<unsigned> variables;
  for (auto id:types.image.find(BTF_KIND_DATASEC,".data..percpu")) {
    auto *section=types.image.type(id);
    for (unsigned n=0;n<btf_vlen(section);++n)
      variables.insert(btf_var_secinfos(section)[n].type);
  }
  unsigned bound=0;
  for (auto &global:module.globals()) {
    bool source=global.getSection().starts_with(".data..percpu") ||
        (global.getSection()==".ksyms" && global.getMetadata("ebpfos.percpu.symbol"));
    global.setMetadata("ebpfos.percpu.symbol",nullptr);
    global.setMetadata("ebpfos.percpu.pointer-producer",nullptr);
    if (!source ||
        global.isConstant() || global.isThreadLocal() || global.getAddressSpace())continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if (ids.size()!=1 || !variables.count(ids[0]) || types.declarationTags.count(ids[0]))continue;
    unsigned type=types.image.type(ids[0])->type;
    if (!matchesStorage(types,global.getValueType(),type))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    global.getDebugInfo(descriptions);
    bool valid=!descriptions.empty();
    for (auto *description:descriptions)
      valid &= description->getExpression()->getNumElements()==0 &&
          ebpfos::objectParameterLayout(types,type,description->getVariable()->getType());
    if (!valid)continue;
    global.setMetadata("ebpfos.percpu.symbol",MDNode::get(module.getContext(),{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0])),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),type))}));
    // The current-task producer is already a stock typed helper expanded by
    // L1 as one GS MOV. A slot load cannot recreate that pointer capability.
    // Bind only the actual symbol and the identical native return type.
    if (global.getName()=="current_task" && global.getValueType()->isPointerTy()) {
      auto functions=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task");
      if (functions.size()==1 && !types.functionSignatureTags.count(functions[0])) {
        auto *signature=types.image.type(types.image.type(functions[0])->type);
        if (signature && btf_is_func_proto(signature) && !btf_vlen(signature) &&
            types.image.strip(signature->type,false)==types.image.strip(type,false))
          global.setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(module.getContext(),
              ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),functions[0]))));
      }
    }
    ++bound;
  }
  errs()<<"Per-CPU original symbols: "<<bound<<" matching storage layouts\n";
}
} // namespace x86_effects
