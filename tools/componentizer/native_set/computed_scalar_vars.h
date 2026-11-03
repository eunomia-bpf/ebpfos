// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "scalar_storage_expression.h"
#include "static_data_identity.h"
#include "direct_storage_types.h"
#include "flexible_storage_extent.h"
#include "source_array_storage.h"
#include <elfutils/libdw.h>
#include <dwarf.h>
#include <fcntl.h>
#include <unistd.h>
namespace ebpfos::native_set {
// Encoded values describe their physical bytes only. Their logical-value
// contract must be composed before any source allocation can bind to them.
inline constexpr const char *encodedStorageContract="ebpfos.storage.encoded_value";
struct ComputedScalar { StaticAllocation allocation; unsigned type; bool direct=false,encoded=false;
  unsigned linkage=BTF_VAR_STATIC; std::vector<SourceStorageType> shape; std::string encodedSource; };
inline std::vector<ComputedScalar> computedScalarVariables(const char *path,BTF &image,
    const StaticDataIdentities &allocations) {
  int fd=open(path,O_RDONLY);if(fd<0)return {};
  Dwarf *debug=dwarf_begin(fd,DWARF_C_READ);
  if(!debug){close(fd);return {};}
  std::map<std::string,ComputedScalar> selected;std::set<std::string> ambiguous;
  DirectStorageTypes directTypes(image);
  auto scalarType=[&](auto &&self,Dwarf_Die die,unsigned depth)->unsigned {
    if(depth>16 || dwarf_haschildren(&die))return 0;
    unsigned tag=dwarf_tag(&die),kind=0;
    if(tag==DW_TAG_base_type)kind=BTF_KIND_INT;
    else if(tag==DW_TAG_typedef)kind=BTF_KIND_TYPEDEF;
    else if(tag==DW_TAG_const_type)kind=BTF_KIND_CONST;
    else return 0;
    const char *rawName=dwarf_diename(&die);std::string name=rawName?rawName:"";
    unsigned child=0,bytes=0,encoding=0;Dwarf_Attribute attr;Dwarf_Word value;
    if(kind==BTF_KIND_INT) {
      if(!dwarf_attr(&die,DW_AT_byte_size,&attr) || dwarf_formudata(&attr,&value))return 0;
      if(value!=1 && value!=2 && value!=4 && value!=8)return 0;
      bytes=value;
      if(!dwarf_attr(&die,DW_AT_encoding,&attr) || dwarf_formudata(&attr,&value))return 0;
      if(value==DW_ATE_boolean)encoding=BTF_INT_BOOL;
      else if(value==DW_ATE_signed)encoding=BTF_INT_SIGNED;
      else if(value==DW_ATE_unsigned)encoding=0;
      else if(value==DW_ATE_signed_char)encoding=BTF_INT_SIGNED|BTF_INT_CHAR;
      else if(value==DW_ATE_unsigned_char)encoding=BTF_INT_CHAR;
      else return 0;
      if(bytes!=1 && bytes!=2 && bytes!=4 && bytes!=8)return 0;
    } else {
      Dwarf_Die target;
      if(!dwarf_attr(&die,DW_AT_type,&attr) || !dwarf_formref_die(&attr,&target))return 0;
      child=self(self,target,depth+1);if(!child)return 0;
    }
    for(unsigned id:image.find(kind,name)) {
      auto *type=image.type(id);
      if(image.storageDeclTags.count(id))continue;
      if(kind==BTF_KIND_INT ? (type->size==bytes && btf_int_bits(type)==bytes*8 &&
          !btf_int_offset(type) && btf_int_encoding(type)==encoding) : type->type==child)return id;
    }
    return 0;
  };
  auto visit=[&](auto &&self,Dwarf_Die die,unsigned depth)->void {
    if(depth>128)return;
    if(dwarf_tag(&die)==DW_TAG_variable && !dwarf_haschildren(&die)) {
      Dwarf_Attribute location,typeAttr;Dwarf_Die type;Dwarf_Op *ops;size_t count;
      if(dwarf_attr(&die,DW_AT_location,&location) &&
          !dwarf_getlocation(&location,&ops,&count) && count>0 &&
          dwarf_attr(&die,DW_AT_type,&typeAttr) && dwarf_formref_die(&typeAttr,&type)) {
        bool pieces=false;
        for(size_t i=0;i<count;++i)pieces|=ops[i].atom==DW_OP_piece;
        if(pieces) {
          Dwarf_Word extent=0;
          uint64_t offset=0;bool valid=!dwarf_aggregate_size(&type,&extent) && extent>0;
          std::vector<ComputedScalar> fragments;
          for(size_t i=0;valid && i<count;++i) {
            std::optional<Dwarf_Addr> address;
            if(ops[i].atom==DW_OP_addr)address=ops[i++].number;
            else if(ops[i].atom==DW_OP_addrx) {
              Dwarf_Attribute absolute;Dwarf_Addr value;
              if(!dwarf_getlocation_attr(&location,&ops[i],&absolute) &&
                  !dwarf_formaddr(&absolute,&value))address=value;
              else valid=false;
              ++i;
            }
            if(!valid || i>=count || ops[i].atom!=DW_OP_piece || !ops[i].number ||
                offset>uint64_t(extent) || ops[i].number>uint64_t(extent)-offset) {valid=false;break;}
            auto bytes=ops[i].number;
            if(address && (bytes==1 || bytes==2 || bytes==4 || bytes==8))
              if(unsigned id=directTypes.scalarFragment(type,offset,bytes))
                if(auto allocation=allocations.allocationAt(*address,bytes))
                  fragments.push_back({*allocation,id,true,false});
            offset+=bytes;
          }
          if(valid && offset==uint64_t(extent))for(auto fragment:fragments) {
            auto [entry,inserted]=selected.emplace(fragment.allocation.name,fragment);
            if(!inserted && (entry->second.type!=fragment.type || entry->second.encoded))
              ambiguous.insert(fragment.allocation.name);
          }
        }
        Dwarf_Addr address=0;bool located=false;
        if(ops[0].atom==DW_OP_addr){address=ops[0].number;located=true;}
        else if(ops[0].atom==DW_OP_addrx) {
          Dwarf_Attribute absolute;
          located=!dwarf_getlocation_attr(&location,ops,&absolute) &&
              !dwarf_formaddr(&absolute,&address);
        }
        auto directAllocation=located && count==1?allocations.allocationAt(address):
            std::optional<StaticAllocation>{};
        // The caller already keeps an existing VAR. Neither a local location
        // nor an already described allocation needs its DWARF graph resolved.
        bool needed=located && (count!=1 || (directAllocation &&
            image.find(BTF_KIND_VAR,directAllocation->name).empty()));
        unsigned id=!needed?0:count==1?directTypes.find(type):scalarType(scalarType,type,0);
        auto bytes=id?btf__resolve_size(image.data,id):0;
        std::vector<StorageValueOperation> expression;
        for(size_t i=1;i<count;++i)expression.push_back({ops[i].atom,ops[i].number});
        bool encoded=false;
        if(count!=1 && bytes>0 && !identityScalarStorage(expression,bytes)) {
          auto physical=scalarStorageExpression(expression);
          // Preserve the existing native type graph. A compressed integer
          // gets an unsigned physical cell, never its larger logical C type.
          // Qualifiers/contracts and unsupported value expressions refuse.
          auto *logical=image.type(id);unsigned storage=0;
          if(physical && physical->factor && physical->bytes<=uint64_t(bytes) &&
              logical && btf_is_int(logical) && !image.storageDeclTags.count(id))
            for(unsigned candidate=1;candidate<btf__type_cnt(image.data);++candidate) {
              auto *type=image.type(candidate);
              if(btf_is_int(type) && type->size==physical->bytes &&
                  btf_int_bits(type)==physical->bytes*8 && !btf_int_offset(type) &&
                  !(btf_int_encoding(type)&~BTF_INT_CHAR) &&
                  !image.storageDeclTags.count(candidate)) {storage=candidate;break;}
            }
          if(storage) {id=storage;bytes=physical->bytes;encoded=true;}
          else id=0;
        }
        if(located && id && bytes>0 && (count==1 || encoded || identityScalarStorage(expression,bytes)))
          if(auto allocation=count==1?directAllocation:allocations.allocationAt(address,bytes);
              allocation && (count!=1 || allocatedStorageExtent(image,id,allocation->bytes))) {
            auto [entry,inserted]=selected.emplace(allocation->name,ComputedScalar{*allocation,id,count==1,encoded});
            if(!inserted && (entry->second.type!=id || entry->second.encoded!=encoded))ambiguous.insert(allocation->name);
          }
      }
    }
    Dwarf_Die child;
    if(!dwarf_child(&die,&child))do{self(self,child,depth+1);}while(!dwarf_siblingof(&child,&child));
  };
  Dwarf_CU *cu=nullptr,*next;Dwarf_Die die,sub;
  while(!dwarf_get_units(debug,cu,&next,nullptr,nullptr,&die,&sub)) {visit(visit,die,0);cu=next;}
  dwarf_end(debug);close(fd);std::vector<ComputedScalar> result;
  for(auto &[name,value]:selected)if(!ambiguous.count(name))result.push_back(value);
  return result;
}
} // namespace ebpfos::native_set
