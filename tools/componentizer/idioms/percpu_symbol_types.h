// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "percpu_area_types.h"
#include "source_initializer_witnesses.h"
#include "llvm/IR/Operator.h"

namespace x86_effects {
using namespace llvm;
using ebpfos::ImageTypes;
using ebpfos::Address;
#include "../btf/btf_storage_types.h"

// The existing producer supplies its own checked pointer capability. Its
// return is independent of a source template initializer. This metadata is
// consumed only by cpuPointerRead: it grants no storage binding or writes.
inline void bindCpuPointerProducer(Module &module,GlobalVariable &global,
                                  ImageTypes &types,unsigned type) {
 // The current-task producer is already a stock typed helper expanded by
 // L1 as one GS MOV. A slot load cannot recreate that pointer capability.
 // Bind only the actual symbol and the identical native return type.
 if (global.getName()=="current_task" && global.getValueType()->isPointerTy()) {
   auto functions=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task");
   bool contracts=false;
   if(functions.size()==1)
     for(auto [flag,index,name]:types.image.storageDeclTags[functions[0]])
       contracts |= flag || index!=-1 ||
           (name!="bpf_kfunc" && name!="bpf_kop_payload_id:0" &&
            !StringRef(name).starts_with("bpf_kop_preserved_regs:"));
   // The payload codec describes this instruction's ID encoding, not a
   // parameter or result contract. Invocation register effects do not change
   // the return type either. This producer emits the ID at bit zero;
   // other codecs and actual callable contracts remain unmatched.
   if (functions.size()==1 && !contracts) {
     auto *signature=types.image.type(types.image.type(functions[0])->type);
     if (signature && btf_is_func_proto(signature) && !btf_vlen(signature) &&
         types.image.strip(signature->type,false)==types.image.strip(type,false)) {
       global.setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(module.getContext(),
           ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),functions[0]))));
       // The typed-symbol proof above selects this producer separately
       // from scalar recipes. Retain its image-local identity too, so
       // emitted calls survive extraction and cross-image linking.
       auto *bindings=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
       auto *row=MDNode::get(module.getContext(),{
           MDString::get(module.getContext(),"current_task"),
           ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),functions[0]))});
       if (llvm::none_of(bindings->operands(),[&](MDNode *existing){return existing==row;}))
         bindings->addOperand(row);
     }
   }
 }
}

// Bind source template objects to actual BTF VARs in Linux's per-CPU section.
// This metadata supplies symbol/type identity, never field or lifetime rights.
inline void bindCpuSymbols(Module &module, const char *path,bool pointerSlots=false) {
  ImageTypes types(path,module.getDataLayout());
  auto area=ebpfos::cpuAreaView(types.image);
  DenseSet<unsigned> variables;
  for (auto id:types.image.find(BTF_KIND_DATASEC,".data..percpu")) {
    auto *section=types.image.type(id);
    for (unsigned n=0;n<btf_vlen(section);++n)
      variables.insert(btf_var_secinfos(section)[n].type);
  }
  unsigned bound=0;
  for (auto &global:module.globals()) {
    if (global.getName()=="__percpu_area" && global.getMetadata("ebpfos.percpu.area.root")) {
      if (!area || global.hasInitializer() || global.getSection()!=".ksyms")
        global.setMetadata("ebpfos.percpu.symbol",nullptr);
      continue;
    }
    bool source=global.getSection().starts_with(".data..percpu") ||
        (global.getSection()==".ksyms" && (global.getMetadata("ebpfos.percpu.symbol") ||
         global.getMetadata("ebpfos.percpu.pointer-producer")));
    global.setMetadata("ebpfos.percpu.symbol",nullptr);
    global.setMetadata("ebpfos.percpu.pointer-producer",nullptr);
    global.setMetadata("ebpfos.percpu.area",nullptr);
    if (!source ||
        global.isConstant() || global.isThreadLocal() || global.getAddressSpace())continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if (ids.size()!=1 || (!area && !variables.count(ids[0])) || types.declarationTags.count(ids[0]))continue;
    unsigned type=types.image.type(ids[0])->type;
    // Layout is read only by the image linker. Source/native storage identity
    // remains available to the existing lowering consumers.
    auto offset=area ? std::optional<unsigned>{0}:std::optional<unsigned>{};
    // Validate actual source/native type identity before selecting either
    // a checked read producer or a native storage binding.
    if (!matchesStorage(types,global.getValueType(),type))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    global.getDebugInfo(descriptions);
    bool valid=!descriptions.empty();
    // An assembly address names the pointer slot, not its target object.
    // Compare the slot's complete storage and nominal pointee here, as for
    // pointer members. A consumer still checks target layout before access;
    // this neither binds an initializer nor grants field-write authority.
    for (auto *description:descriptions)
      valid &= description->getExpression()->getNumElements()==0 &&
          ebpfos::objectParameterLayout(types,type,description->getVariable()->getType(),
              false,!pointerSlots || !global.getValueType()->isPointerTy());
    if (!valid)continue;
    bindCpuPointerProducer(module,global,types,type);
    if (area) {
      auto *record=types.image.type(area->type);
      for (unsigned n=0;n<btf_vlen(record);++n) {
        auto &member=btf_members(record)[n];
        if (global.getName()!=btf__name_by_offset(types.image.data,member.name_off) ||
            member.type==type)continue;
        // Extra field obligations also apply to source static initializers.
        // This format accepts an actual global object of the same pointee
        // layout; integer addresses, NULL and absent initialization reject.
        Constant *initial=global.hasInitializer()?global.getInitializer():nullptr;
        if (!initial)if (auto *node=global.getMetadata("ebpfos.percpu.initializer"))
          if (node->getNumOperands()==1)
            if (auto *value=dyn_cast<ConstantAsMetadata>(node->getOperand(0)))initial=value->getValue();
        auto *target=initial?dyn_cast<GlobalVariable>(initial->stripPointerCasts()):nullptr;
        auto *pointer=types.image.type(types.image.strip(type));
        if (!target || !pointer || !btf_is_ptr(pointer) || target->getAddressSpace() ||
            !target->hasDefinitiveInitializer() || target->isExternallyInitialized() ||
            !matchesStorage(types,target->getValueType(),pointer->type)) {
          offset.reset();break;
        }
        SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(*target,descriptions);
        if (descriptions.empty()) { offset.reset();break; }
        for (auto *description:descriptions)
          if (!ebpfos::objectParameterLayout(types,pointer->type,description->getVariable()->getType()))
            offset.reset();
      }
      if (!offset) { errs()<<"Per-CPU initializer violates field obligation: "<<global.getName()<<'\n';continue; }
    }
    global.setMetadata("ebpfos.percpu.symbol",MDNode::get(module.getContext(),{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0])),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),type))}));
    if (area)global.setMetadata("ebpfos.percpu.area",MDNode::get(module.getContext(),{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),area->variable)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),area->type)),
        MDString::get(module.getContext(),global.getName()),
        MDString::get(module.getContext(),"__percpu_layout")}));
    ++bound;
  }
  errs()<<"Per-CPU original symbols: "<<bound<<" matching storage layouts\n";
}
} // namespace x86_effects
