// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../plan/koperation_data.h"
#include "llvm/ADT/StringSwitch.h"
#include <map>

namespace koperation_data {
using namespace llvm;
inline void bindPreservedRegisters(Module &module,const ebpfos::BTF &image) {
  auto *table=module.getOrInsertNamedMetadata("ebpfos.koperation.preserved-regs");
  table->clearOperands();
  for (const auto &[id,tags]:image.declTagIds) {
    const auto *type=image.type(id);
    if (!type || !btf_is_func(type))continue;
    std::string functionName=image.name(id);
    StringRef operation=functionName;
    if (!operation.consume_front("bpf_ebpfos_kop_"))continue;
    std::optional<unsigned> preserved;
    for (unsigned tag:tags) {
      if (btf_decl_tag(image.type(tag))->component_idx!=-1)continue;
      std::string declaration=image.name(tag);
      StringRef value=declaration;
      if (!value.consume_front("bpf_kop_preserved_regs:"))continue;
      unsigned mask=0;
      if (value.getAsInteger(0,mask))continue;
      preserved=preserved ? *preserved & mask : mask;
    }
    if (preserved)table->addOperand(MDNode::get(module.getContext(),{
        MDString::get(module.getContext(),operation),ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(module.getContext()),*preserved))}));
  }
  refreshPreservedScratchRegisters(module);
}
inline unsigned bindDescriptors(Module &module,const ebpfos::BTF &image,
    std::map<std::string,unsigned> retained={}) {
  bindPreservedRegisters(module,image);
  auto *table = module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  table->clearOperands();
  std::map<std::string, std::string> abis;
  for (const auto &recipe : koperation_data::opcodeRecipes())
    abis.emplace(recipe.kfunc.str(), recipe.abi.str());
  // Existing fixed-width memory effect ABIs. current_task is deliberately
  // absent: BTF existence cannot establish a per-CPU pointer's provenance.
  for (auto entry : {std::make_pair("tzcnt64", "u64(u64)"),
                     std::make_pair("xadd64", "u64(u64*,u64)"),
                     std::make_pair("atomic64", "u64(u64*,u64,u64)"),
                     std::make_pair("atomic32", "u32(u32*,u32,u32)"),
                     std::make_pair("bit64", "u64(u64*,u64)"),
                     std::make_pair("local_bit64_carry", "u64(u64*,u64)"),
                     std::make_pair("local_btc64", "u64(u64*,u64)"),
                     std::make_pair("local_add32", "u32(u32*,u32)"),
                     std::make_pair("local_add64", "u64(u64*,u64)"),
                     std::make_pair("local_cmpxchg32", "u32(u32*,u32,u32)"),
                     std::make_pair("local_cmpxchg64", "u64(u64*,u64,u64)"),
                     std::make_pair("load32", "u32(u32*)")})
    abis.emplace(entry.first, entry.second);
  for (unsigned bits : {8u, 16u, 32u, 64u}) for (StringRef operation : {"and", "or"})
    abis.emplace("local_" + operation.str() + std::to_string(bits),
        "u32(u" + std::to_string(bits) + "*,u" + std::to_string(bits < 32 ? 32 : bits) + ")");
  for (unsigned bits : {8u,16u}) for (StringRef operation : {"and","or","xor"})
    abis.emplace("locked_"+operation.str()+std::to_string(bits),
        "u32(u"+std::to_string(bits)+"*,u32)");
  for (unsigned bits : {8u,16u})
    abis.emplace("locked_xchg"+std::to_string(bits),
        "u32(u"+std::to_string(bits)+"*,u32)");
  for (unsigned bits : {8u, 16u, 32u, 64u})
    abis.emplace("fault_mov"+std::to_string(bits),"u64(u64,u64*,u32*)");
  for (unsigned destination : {16U,32U,64U}) for (unsigned source : {8U,16U})
    if (source<destination)
      abis.emplace("fault_movzx"+std::to_string(destination)+"rm"+std::to_string(source),
          "u64(u64,void*,u32*)");
  abis.emplace("fault_rep_movsb","u64(void*,void*,u64)");
  abis.emplace("fault_rep_movsq","u64(void*,void*,u64)");
  abis.emplace("buffer_stosb","u64(void*,u64,u64,u64,u64)");
  for (unsigned bits:{8,16,32,64}) {
    abis.emplace("buffer_fault_load"+std::to_string(bits),"u64(void*,u64,u64,u32*)");
    abis.emplace("buffer_fault_load"+std::to_string(bits)+"_address_seed","u64(void*,u64,u64,u32*)");
    abis.emplace("buffer_store"+std::to_string(bits),"u64(void*,u64,u64,u64)");
  }
  abis.emplace("irq_restore_if","void(unsigned long*)");
  abis.emplace("user_access_open","u64()");
  abis.emplace("user_access_close","u64(void*)");
  for (unsigned bits : {32U,64U})
    abis.emplace("fault_ntstore"+std::to_string(bits),"u64(u64,void*,u32*)");
  abis.emplace("rdmsr","u64(u32,u32*)");
  abis.emplace("native_argument6","u64()");
  abis.emplace("native_result2","u64(u64,u64)");
  abis.emplace("rdmsr_unchecked","u64(u32,u32*)");
  abis.emplace("ud2_terminal","void()");
  abis.emplace("wrmsr","u32(u32,u64)");
  abis.emplace("wrmsr_unchecked","u32(u32,u64)");
  abis.emplace("sfence","u64()");
  for (unsigned width:{8U,16U,32U,64U})
    abis.emplace("percpu_read"+std::to_string(width),"u64(void*)");
  for (unsigned width:{8U,16U,32U,64U})
    abis.emplace("percpu_store"+std::to_string(width),"u64(void*)");
  for (unsigned width:{32U,64U}) for (StringRef operation:{"add","sub","inc","dec","and","or","xor","xadd"})
    abis.emplace("percpu_"+operation.str()+std::to_string(width),"u64(void*,u64)");
  for (unsigned width:{8U,16U}) for (StringRef operation:{"add","sub","inc","dec","and","or","xor","xadd"})
    abis.emplace("percpu_"+operation.str()+std::to_string(width),"u64(void*,u64)");
  for (unsigned width:{8U,16U,32U,64U})
    abis.emplace("percpu_regstore"+std::to_string(width),"u64(void*,u64)");
  // Wider offsets name fields in the original section's root BTF struct.
  // Distinct descriptor names preserve the existing per-symbol payload ABI.
  for (unsigned width:{8U,16U,32U,64U}) {
    abis.emplace("percpu_area_read"+std::to_string(width),"u64(void*)");
    abis.emplace("percpu_area_store"+std::to_string(width),"u64(void*)");
    abis.emplace("percpu_area_regstore"+std::to_string(width),"u64(void*,u64)");
    for (StringRef operation:{"add","sub","inc","dec","and","or","xor"})
      abis.emplace("percpu_area_"+operation.str()+std::to_string(width),"u64(void*,u64)");
    abis.emplace("percpu_area_xadd"+std::to_string(width),"u64(void*,u64)");
    abis.emplace("percpu_area_cmpxchg"+std::to_string(width),"u64(void*,u64,u64)");
  }
  for (StringRef operation : {"return_address0", "frame_address0"})
    abis.emplace(operation.str(), "u64()");
  unsigned bound = 0;
  for (const auto &[operation, abi] : abis) {
    auto ids = image.find(BTF_KIND_FUNC, "bpf_ebpfos_kop_" + operation);
    unsigned selected = 0;
    for (unsigned id : ids) {
      selected = id;
    }
    if (!selected) continue;
    auto &context = module.getContext();
    table->addOperand(MDNode::get(context, {
        MDString::get(context, operation), ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(context), selected))}));
    ++bound;
    retained.erase(operation);
  }
  // Source-proven producers (notably current_task) cannot be inferred from
  // BTF existence. Completion retains their already rebased certificates;
  // known instruction ABIs still have to pass the ordinary matcher above.
  for (const auto &[operation,id]:retained) {

    auto &context=module.getContext();
    table->addOperand(MDNode::get(context,{MDString::get(context,operation),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),id))}));
    ++bound;
  }
  return bound;
}
} // namespace koperation_data
