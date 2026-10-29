// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../plan/koperation_data.h"
#include "llvm/ADT/StringSwitch.h"
#include <map>

namespace koperation_data {
using namespace llvm;
// Native prototypes identify existing instruction descriptors. This does
// not establish any source pointer provenance or stored-value contract.
inline bool matchesDescriptorType(const ebpfos::BTF &image, unsigned id, StringRef spelling) {
  spelling = spelling.trim();
  id = image.strip(id);
  if (spelling.consume_back("*")) {
    const auto *type = image.type(id);
    if (!type || btf_kind(type) != BTF_KIND_PTR) return false;
    return matchesDescriptorType(image, type->type, spelling);
  }
  if (spelling == "void") return id == 0;
  if (spelling.consume_front("struct")) {
    // Fixed record ABIs describe layout, not an image-specific type name.
    // Example: struct10{0:u16;2:u64} is the packed ten-byte IDTR operand.
    auto shape = spelling.split('{');
    unsigned size;
    if (shape.first.getAsInteger(10, size) || !shape.second.consume_back("}"))
      return false;
    const auto *type = image.type(id);
    if (!type || btf_kind(type) != BTF_KIND_STRUCT || type->size != size)
      return false;
    SmallVector<StringRef> fields;
    if (!shape.second.empty()) shape.second.split(fields, ';');
    if (fields.size() != btf_vlen(type)) return false;
    for (unsigned i = 0; i < fields.size(); ++i) {
      auto field = fields[i].split(':');
      uint64_t offset;
      if (field.first.getAsInteger(10, offset) || offset > size ||
          btf_member_bitfield_size(type, i) ||
          btf_member_bit_offset(type, i) != offset * 8 ||
          !matchesDescriptorType(image, btf_members(type)[i].type, field.second))
        return false;
    }
    return true;
  }
  unsigned bytes = StringSwitch<unsigned>(spelling)
      .Case("u8", 1).Case("u16", 2).Case("u32", 4).Cases("u64", "unsigned long", 8)
      .Default(0);
  const auto *type = image.type(id);
  return bytes && type && btf_kind(type) == BTF_KIND_INT &&
      type->size == bytes && btf_int_bits(type) == bytes * 8 &&
      btf_int_offset(type) == 0 && !(btf_int_encoding(type) & BTF_INT_SIGNED);
}

inline bool matchesDescriptorAbi(const ebpfos::BTF &image, unsigned id, StringRef abi) {
  const auto *function = image.type(id);
  const auto *proto = function ? image.type(function->type) : nullptr;
  if (!proto || btf_kind(proto) != BTF_KIND_FUNC_PROTO) return false;
  auto parts = abi.split('(');
  if (parts.first == abi || !parts.second.consume_back(")") ||
      !matchesDescriptorType(image, proto->type, parts.first)) return false;
  SmallVector<StringRef> arguments;
  if (!parts.second.empty()) parts.second.split(arguments, ',');
  if (arguments.size() != btf_vlen(proto)) return false;
  for (unsigned i = 0; i < arguments.size(); ++i)
    if (!matchesDescriptorType(image, btf_params(proto)[i].type, arguments[i])) return false;
  return true;
}

inline unsigned bindDescriptors(Module &module,const ebpfos::BTF &image,
    std::map<std::string,unsigned> retained={}) {
  auto *table = module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  table->clearOperands();
  std::map<std::string, std::string> abis;
  for (const auto &recipe : koperation_data::opcodeRecipes())
    abis.emplace(recipe.kfunc.str(), recipe.abi.str());
  // Existing fixed-width memory effect ABIs. current_task is deliberately
  // absent: BTF existence cannot establish a per-CPU pointer's provenance.
  for (auto entry : {std::make_pair("fault_call", "void(u64)"),
                     std::make_pair("tzcnt64", "u64(u64)"),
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
  abis.emplace("fault_rep_movsb","u64(void*,u64,void*)");
  abis.emplace("fault_rep_movsq","u64(void*,u64,void*)");
  abis.emplace("buffer_stosb","u64(void*,u64,u64,u64,u64)");
  for (unsigned bits:{8,16,32,64}) {
    abis.emplace("buffer_fault_load"+std::to_string(bits),"u64(void*,u64,u64,u32*)");
    abis.emplace("buffer_fault_load"+std::to_string(bits)+"_address_seed","u64(void*,u64,u64,u32*)");
    abis.emplace("buffer_store"+std::to_string(bits),"u64(void*,u64,u64,u64)");
  }
  abis.emplace("irq_restore_if","void(unsigned long*)");
  abis.emplace("user_access_open","u64()");
  abis.emplace("user_access_close","u64(void*)");
  for (unsigned bits : {8U,16U,32U,64U})
    abis.emplace("fault_store"+std::to_string(bits),"u64(u64,void*,u32*)");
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
      if (!matchesDescriptorAbi(image, id, abi)) continue;
      if (selected) report_fatal_error(Twine("ambiguous KOperation descriptor: ") + operation);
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
    if (abis.count(operation)) report_fatal_error("incompatible retained KOperation prototype");
    auto &context=module.getContext();
    table->addOperand(MDNode::get(context,{MDString::get(context,operation),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),id))}));
    ++bound;
  }
  return bound;
}
} // namespace koperation_data
