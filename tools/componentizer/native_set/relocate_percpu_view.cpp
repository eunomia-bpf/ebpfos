// SPDX-License-Identifier: GPL-2.0-only
// Offline native relink: relocate an existing per-CPU storage view to its ELF.
// No fields, write permissions, function contracts or type IDs are introduced.
#include "../btf_image.h"
#include "static_data_identity.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
using namespace ebpfos;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 BTF input(argv[1]);if(!input.data)return 3;
 native_set::StaticDataIdentities allocations(argv[2]);uint64_t extent=0;
 if(!allocations.sectionExtent(".data..percpu",extent)||extent>0x1fffff)return 4;
 int root=btf__find_by_name_kind(input.data,"__percpu_layout",BTF_KIND_STRUCT);
 if(root<=0)return 5;
 const auto *layout=input.type(root);std::vector<btf_member> members;
 std::puts("field,old_offset,new_offset,bytes");
 for(unsigned i=0;i<btf_vlen(layout);++i){
  auto member=btf_members(layout)[i];uint64_t offset=0;
  auto bytes=btf__resolve_size(input.data,member.type);
  const char *name=btf__name_by_offset(input.data,member.name_off);
  if(btf_member_bitfield_size(layout,i)||btf_member_bit_offset(layout,i)%8||bytes<=0||
     !allocations.location(name,".data..percpu",bytes,offset)||
     offset>extent||uint64_t(bytes)>extent-offset)return 6;
  std::printf("%s,%u,%llu,%lld\n",name,btf_member_bit_offset(layout,i)/8,
    (unsigned long long)offset,(long long)bytes);
  member.offset=offset*8;members.push_back(member);
 }
 std::sort(members.begin(),members.end(),[](auto a,auto b){return a.offset<b.offset;});
 for(unsigned i=1;i<members.size();++i)
  if(uint64_t(members[i-1].offset)+btf__resolve_size(input.data,members[i-1].type)*8>members[i].offset)return 7;
 btf *out=btf__new_empty();if(libbpf_get_error(out))return 8;
 for(unsigned id=1;id<btf__type_cnt(input.data);++id)
  if(btf__add_type(out,input.data,input.type(id))!=int(id))return 8;
 for(auto &member:members){int name=btf__add_str(out,btf__name_by_offset(input.data,member.name_off));if(name<0)return 8;member.name_off=name;}
 auto *next=const_cast<btf_type*>(btf__type_by_id(out,root));next->size=extent;
 std::copy(members.begin(),members.end(),btf_members(next));
 for(unsigned id=1;id<btf__type_cnt(out);++id){
  auto *type=const_cast<btf_type*>(btf__type_by_id(out,id));
  if(!btf_is_datasec(type)||strcmp(btf__name_by_offset(out,type->name_off),".data..percpu"))continue;
  if(btf_vlen(type)!=1)return 9;
  auto *cell=btf_var_secinfos(type);const auto *var=btf__type_by_id(out,cell->type);
  if(!var||!btf_is_var(var)||input.strip(var->type)!=unsigned(root)||cell->offset)return 9;
  type->size=extent;cell->size=extent;
 }
 unsigned size,allocated;const auto *old_raw=btf__raw_data(input.data,&allocated);
 auto *raw=(const unsigned char*)btf__raw_data(out,&size);
 if(!old_raw||!raw||size>allocated)return 10;
 std::vector<unsigned char> buffer(raw,raw+size);buffer.resize(allocated,0);
 auto *header=(btf_header*)buffer.data();
 if(uint64_t(header->hdr_len)+header->str_off+header->str_len!=size)return 10;
 header->str_len+=allocated-size;
 btf *check=btf__new(buffer.data(),buffer.size());if(libbpf_get_error(check))return 11;
 FILE *file=fopen(argv[3],"wb");if(!file)return 12;
 bool okay=fwrite(buffer.data(),1,buffer.size(),file)==buffer.size();okay=fclose(file)==0&&okay;
 btf__free(check);btf__free(out);return okay?0:12;
}
