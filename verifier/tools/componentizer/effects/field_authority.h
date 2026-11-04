// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Consume the shared source-effects result. No LLVM scan or alternative
// effects analysis lives here. Only exact scalar writes to direct arguments
// are currently representable as per-function component load permissions.
#include "llvm/Support/JSON.h"
#include "../../../../tools/componentizer/idioms/field_authority.h"
#include <bpf/btf.h>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

namespace ebpfos::effects {
inline unsigned fieldTypedef(const btf *types,unsigned id) {
 std::set<unsigned> seen;
 while(id){auto *type=btf__type_by_id(types,id);if(!type||!seen.insert(id).second)return 0;if(!btf_is_typedef(type))return id;id=type->type;}
 return 0;
}
inline std::vector<ebpfos_named_field_access> originalFieldAuthority(
 const llvm::json::Value &source,const btf *types,unsigned function,const char *compiled) {
 using namespace llvm;
 auto fail=[](){throw std::runtime_error("source write cannot be represented as a direct scalar field permission");};
 auto *object=source.getAsObject(),*definitions=object?object->getObject("definitions"):nullptr;
 auto *entry=definitions?definitions->getObject("$entry"):nullptr;
 auto *blocks=entry?entry->getArray("blocks"):nullptr;
 auto *native=btf__type_by_id(types,function);
 auto *proto=native&&btf_is_func(native)?btf__type_by_id(types,native->type):nullptr;
 if(!object||object->getBoolean("complete")!=true||object->getString("comparison")!="shared-state"||!definitions||definitions->size()!=1||!blocks||!proto||!btf_is_func_proto(proto))fail();
 std::set<std::tuple<unsigned,unsigned,unsigned>> selected;
 for(auto &block:*blocks){auto *b=block.getAsObject();auto *events=b?b->getArray("events"):nullptr;if(!events)fail();
  for(auto &value:*events){auto *event=value.getAsObject();if(!event)fail();if(event->getString("kind")!="write")continue;
   if(event->getBoolean("volatile")!=false||event->getString("order")!="0:scope=")fail();
   auto address=event->getString("address"),type=event->getString("type");unsigned bits=0;
   if(!address||!type||!type->consume_front("i")||type->getAsInteger(10,bits)||(bits!=8&&bits!=16&&bits!=32&&bits!=64))fail();
   StringRef location=*address;if(!location.consume_front("field(arg")||!location.consume_back(")"))fail();
   auto split=location.split(':');unsigned argument=0;if(split.first.getAsInteger(10,argument)||argument>=btf_vlen(proto))fail();
   auto *pointer=btf__type_by_id(types,fieldTypedef(types,btf_params(proto)[argument].type));
   unsigned record_id=pointer&&btf_is_ptr(pointer)?fieldTypedef(types,pointer->type):0;
   auto *record=btf__type_by_id(types,record_id);if(!record||!btf_is_struct(record))fail();
   StringRef shape=split.second;shape.consume_back(":inbounds");auto part=shape.rsplit(':');unsigned offset=0;
   auto name=StringRef(btf__name_by_offset(types,record->name_off));
   if(name.empty()||!part.first.starts_with("%struct."+name.str()+" = type ")||part.second.getAsInteger(10,offset)||offset>record->size||bits/8>record->size-offset)fail();
   bool found=false;
   for(unsigned i=0;i<btf_vlen(record);++i){auto member=btf_members(record)[i];
    if(btf_member_bitfield_size(record,i)||btf_member_bit_offset(record,i)!=uint64_t(offset)*8)continue;
    auto *leaf=btf__type_by_id(types,fieldTypedef(types,member.type));
    if(leaf&&(btf_is_int(leaf)||btf_is_enum(leaf)||btf_is_enum64(leaf))&&leaf->size==bits/8)found=true;
   }
   if(!found)fail();selected.emplace(record_id,offset,bits/8);
  }
 }
 std::vector<ebpfos_named_field_access> rows;
 for(auto [type,offset,size]:selected)rows.push_back({compiled,type,offset,size});
 return rows;
}
}
