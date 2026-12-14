// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "koperation_emitter.h"
#include "../btf_image.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/raw_ostream.h"

namespace koperation_data {
// The backend and the pre-import packager use the same payload translation.
inline bool rebindKoperation(llvm::CallBase &call, unsigned target, uint64_t shifts) {
  using namespace llvm;
  unsigned old=ebpfos::koperationFunction(call);
  auto payload=ebpfos::koperationPayload(call);
  if (!target || !payload) {
    errs()<<"KOperation has no target image binding or payload: "<<old<<'\n';return false;
  }
  if (shifts) {
    std::optional<unsigned> selected;
    for (unsigned shift=0;shift<52;++shift)
      if ((shifts&(uint64_t(1)<<shift)) && (*payload>>shift)==old) {
        if (selected) {errs()<<"ambiguous KOperation payload ID codec\n";return false;}
        selected=shift;
      }
    if (!selected) {errs()<<"KOperation payload differs from its declared ID codec\n";return false;}
    unsigned shift=*selected;
    if (uint64_t(target)>=(uint64_t(1)<<(52-shift))) {
      errs()<<"Rebound KOperation ID exceeds its payload field\n";return false;
    }
    *payload=(uint64_t(target)<<shift)|(*payload&((uint64_t(1)<<shift)-1));
  }
  auto *assembly=cast<InlineAsm>(call.getCalledOperand());
  call.setCalledOperand(InlineAsm::get(assembly->getFunctionType(),
      koperationAssembly(target,*payload,call.arg_size(),isa<CallBrInst>(call)),
      assembly->getConstraintString(),assembly->hasSideEffects(),
      assembly->isAlignStack(),assembly->getDialect(),assembly->canThrow()));
  ebpfos::describeKoperation(call,target);
  call.setMetadata("ebpfos.koperation.payload",MDNode::get(call.getContext(),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(call.getContext()),*payload))));
  call.addFnAttr(Attribute::get(call.getContext(),"ebpfos.koperation.payload",std::to_string(*payload)));
  return true;
}

// A numeric call cannot distinguish two names after their modules have
// been linked. Check before exporting the table or rewriting any call.
using KoperationNames = llvm::MapVector<unsigned, llvm::MDString *>;
inline bool readKoperationNames(llvm::NamedMDNode &table, KoperationNames &names) {
  using namespace llvm;
  for (auto *row : table.operands()) {
    auto *name = row->getNumOperands()==2 ? dyn_cast<MDString>(row->getOperand(0)) : nullptr;
    auto *old = name ? mdconst::dyn_extract<ConstantInt>(row->getOperand(1)) : nullptr;
    if (!old || old->getBitWidth()!=32) {
      errs()<<"invalid retained KOperation binding\n";
      return false;
    }
    unsigned id = old->getZExtValue();
    auto [it, inserted] = names.insert({id, name});
    if (!inserted && it->second != name) {
      errs()<<"conflicting KOperation ID "<<id<<" for "<<it->second->getString()
            <<" and "<<name->getString()<<". Bind each module before linking.\n";
      return false;
    }
  }
  return true;
}

// Each input module still has its own unambiguous source ID table here.
// Normalize before linking providers, where unrelated old IDs can collide.
inline std::optional<bool> bindModuleKoperations(llvm::Module &module, const ebpfos::BTF &image) {
  using namespace llvm;
  auto *table=module.getNamedMetadata("ebpfos.koperation.bindings");
  if (!table) return false;
  struct Binding { unsigned id; uint64_t shifts; };
  DenseMap<unsigned,Binding> bindings;
  SmallVector<MDNode *,32> rows;
  bool changed=false;
  KoperationNames names;
  if (!readKoperationNames(*table, names)) return {};
  for (auto [source, name] : names) {
    auto targets=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_"+name->getString().str());
    unsigned target=targets.empty() ? 0:targets.front();
    uint64_t shifts=0;
    if (auto tags=image.declTagIds.find(target);tags!=image.declTagIds.end())
      for (unsigned tag:tags->second) {
        if (btf_decl_tag(image.type(tag))->component_idx!=-1) continue;
        std::string text=image.name(tag);StringRef payloadTag(text);
        if (!payloadTag.consume_front("bpf_kop_payload_id:")) continue;
        unsigned shift;
        if (payloadTag.getAsInteger(10,shift) || shift>51) {
          errs()<<"invalid KOperation payload ID codec\n";return {};
        }
        shifts|=uint64_t(1)<<shift;
      }
    bindings[source]={target,shifts};
    changed|=source!=target;
    // Keep missing targets for call validation, but never publish ID zero.
    if (target) rows.push_back(MDNode::get(module.getContext(),{name,ConstantAsMetadata::get(
        ConstantInt::get(Type::getInt32Ty(module.getContext()),target))}));
  }
  for (Function &function:module) for (Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallBase>(&instruction);
    unsigned old=call ? ebpfos::koperationFunction(*call):0;
    if (!old) continue;
    auto found=bindings.find(old);
    if (found==bindings.end()) {
      errs()<<"KOperation has no target image binding or payload: "<<old<<'\n';return {};
    }
    if (!rebindKoperation(*call,found->second.id,found->second.shifts)) return {};
  }
  table->clearOperands();
  for (auto *row:rows) table->addOperand(row);
  return changed;
}
}
