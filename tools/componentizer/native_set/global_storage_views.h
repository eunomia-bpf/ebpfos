// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <linux/btf.h>
#include <map>
#include <set>
#include <string>
#include <cstring>
#include <cstdint>

namespace ebpfos::native_set {
// A C typedef changes a name, not the allocated object. A structure VAR must
// name the same record used by pointer prototypes: the verifier retains the
// VAR's type ID when it creates the symbol pointer. Do not cross qualifiers,
// type tags or declaration contracts while resolving aliases.
inline unsigned globalStorageRecord(const btf *image,unsigned value) {
  std::set<unsigned> aliases;
  auto *type=btf__type_by_id(image,value);
  while(type && btf_is_typedef(type)) {
    if(!aliases.insert(value).second)return 0;
    value=type->type;type=btf__type_by_id(image,value);
  }
  if(aliases.empty() || !type || !btf_is_struct(type))return 0;
  for(unsigned id=1;id<btf__type_cnt(image);++id) {
    auto *tag=btf__type_by_id(image,id);
    if(tag && btf_is_decl_tag(tag) && aliases.count(tag->type))return 0;
  }
  return value;
}
// A VAR whose C type is a pointer, scalar, array or union still denotes an
// allocated object. Describe its storage with one field at offset zero so
// stock typed-structure accesses retain the actual field type. No bytes,
// symbols, pointee types, function prototypes or lifetime tags are changed.
inline int describeGlobalStorageViews(btf *image,unsigned firstVariable=1) {
  std::set<unsigned> variables;
  unsigned total=btf__type_cnt(image);
  for(unsigned id=1;id<total;++id) {
    const auto *section=btf__type_by_id(image,id);
    if(!btf_is_datasec(section))continue;
    std::string name=btf__name_by_offset(image,section->name_off);
    if(name.rfind(".init",0)==0 || name.rfind(".exit",0)==0 ||
        name.rfind(".tdata",0)==0 || name.rfind(".tbss",0)==0 ||
        name.find("percpu")!=std::string::npos)continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      variables.insert(btf_var_secinfos(section)[i].type);
  }
  std::map<unsigned,unsigned> views;int count=0;
  for(unsigned id:variables) {
    if(id<firstVariable)continue;
    const auto *variable=btf__type_by_id(image,id);
    if(!variable || !btf_is_var(variable) ||
        btf_var(variable)->linkage==BTF_VAR_GLOBAL_EXTERN)continue;
    unsigned value=variable->type,root=value;
    if(unsigned record=globalStorageRecord(image,value)) {
      auto *changed=const_cast<btf_type *>(btf__type_by_id(image,id));
      changed->type=record;++count;continue;
    }
    const btf_type *type;
    std::set<unsigned> seen;
    while((type=btf__type_by_id(image,root)) &&
        (btf_is_typedef(type) || btf_is_const(type) ||
         btf_is_volatile(type) || btf_is_restrict(type))) {
      if(!seen.insert(root).second)return -1;
      root=type->type;
    }
    if(!type || btf_is_struct(type) ||
        !(btf_is_ptr(type) || btf_is_int(type) || btf_is_enum(type) ||
          btf_is_enum64(type) || btf_is_array(type) || btf_is_union(type)))continue;
    auto bytes=btf__resolve_size(image,value);
    if(bytes<=0 || uint64_t(bytes)>UINT32_MAX)continue;
    unsigned view=views[value];
    if(!view) {
      std::string name="__btf_global_storage_"+std::to_string(value);
      int added=btf__add_struct(image,name.c_str(),bytes);
      if(added<0 || btf__add_field(image,"__value",value,0,0)<0)return -1;
      view=added;views[value]=view;
    }
    // Adding types can relocate the BTF buffer: reacquire the VAR afterwards.
    auto *changed=const_cast<btf_type *>(btf__type_by_id(image,id));
    changed->type=view;++count;
  }
  return count;
}

// Return the original C value type only for the complete storage form above.
// This recognizes a representation, not pointer trust or field lifetime.
inline unsigned globalStorageValue(const btf *image,unsigned id) {
  const auto *type=btf__type_by_id(image,id);
  if(!type || !btf_is_struct(type) || btf_vlen(type)!=1 ||
      std::strncmp(btf__name_by_offset(image,type->name_off),
                   "__btf_global_storage_",21))return 0;
  auto field=btf_members(type)[0];
  if(std::strcmp(btf__name_by_offset(image,field.name_off),"__value") ||
      btf_member_bit_offset(type,0) || btf_member_bitfield_size(type,0) ||
      btf__resolve_size(image,field.type)!=type->size)return 0;
  return field.type;
}
} // namespace ebpfos::native_set
