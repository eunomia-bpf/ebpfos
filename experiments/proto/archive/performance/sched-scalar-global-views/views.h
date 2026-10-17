// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstring>
#include <string>
#include <fstream>
#include <sstream>
#include <vector>
struct View {std::string alias,owner,section;unsigned offset,size,type;unsigned long long section_offset;};
static const btf_type *unqual(btf *b,unsigned &id){for(unsigned i=0;i<32;i++){auto *t=btf__type_by_id(b,id);if(!t)return nullptr;if(!btf_is_mod(t)&&!btf_is_typedef(t)&&!btf_is_type_tag(t))return t;id=t->type;}return nullptr;}
// Recover the complete scalar leaf from the native containing allocation.
// Refuse bitfields, unions, pointer traversal and overlapping/inexact spans.
static unsigned scalar_leaf(btf *b,unsigned id,unsigned offset,unsigned bytes,unsigned depth=0){
 if(depth>32)return 0;auto *t=unqual(b,id);if(!t)return 0;
 if(btf_is_int(t)||btf_is_enum(t)||btf_is_enum64(t))return !offset&&t->size==bytes?id:0;
 if(btf_is_array(t)){auto *a=btf_array(t);auto n=btf__resolve_size(b,a->type);if(n<=0||offset/unsigned(n)>=a->nelems)return 0;return scalar_leaf(b,a->type,offset%n,bytes,depth+1);}
 if(!btf_is_struct(t)||offset>t->size||bytes>t->size-offset)return 0;
 for(unsigned i=0;i<btf_vlen(t);i++){auto m=btf_members(t)[i];auto bits=btf_member_bit_offset(t,i);if(btf_member_bitfield_size(t,i)||bits%8||bits/8>offset)continue;auto result=scalar_leaf(b,m.type,offset-bits/8,bytes,depth+1);if(result)return result;}
 return 0;
}
static bool valid_view(btf *b,const View &v){if(v.size!=4&&v.size!=8)return false;int id=btf__find_by_name_kind(b,v.owner.c_str(),BTF_KIND_VAR);if(id<1)return false;auto *t=btf__type_by_id(b,id);auto bytes=btf__resolve_size(b,t->type);if(bytes<=0||v.offset>unsigned(bytes)||v.size>unsigned(bytes)-v.offset||v.offset%v.size)return false;return scalar_leaf(b,t->type,v.offset,v.size)==v.type;}
static std::vector<View> read_views(const char *path){std::ifstream f(path);std::vector<View> out;View v;while(f>>v.alias>>v.owner>>v.offset>>v.size>>v.type>>v.section>>v.section_offset)out.push_back(v);return out;}
