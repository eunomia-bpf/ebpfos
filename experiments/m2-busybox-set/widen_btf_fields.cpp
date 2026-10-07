// SPDX-License-Identifier: GPL-2.0-only
// Test schema builder: double plain integer member widths in a saved BTF struct.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include <set>
#include <string>
#include <vector>
struct Member { std::string name; unsigned width, encoding, target; };
int main(int argc,char **argv) {
  if(argc!=5) {std::fprintf(stderr,"usage: widen-btf INPUT.btf OLD_STRUCT NEW_STRUCT OUTPUT.btf\n");return 2;}
  btf *types=btf__parse_raw(argv[1]);
  if(libbpf_get_error(types))return 1;
  unsigned source=0,matches=0;
  for(unsigned id=1;id<btf__type_cnt(types);++id) {
    auto *t=btf__type_by_id(types,id);
    if(btf_is_struct(t) && std::string(btf__name_by_offset(types,t->name_off))==argv[2]) {source=id;++matches;}
  }
  if(matches!=1 || btf__find_by_name_kind(types,argv[3],BTF_KIND_STRUCT)>=0) {btf__free(types);return 1;}
  auto *record=btf__type_by_id(types,source);
  std::vector<Member> fields;
  for(unsigned i=0;i<btf_vlen(record);++i) {
    auto member=btf_members(record)[i];unsigned id=member.type;std::set<unsigned> seen;
    const btf_type *type=nullptr;
    while(id && seen.insert(id).second) {
      type=btf__type_by_id(types,id);
      if(type && btf_is_typedef(type)) {id=type->type;continue;}
      break;
    }
    std::string name=btf__name_by_offset(types,member.name_off);
    if(name.empty() || btf_member_bitfield_size(record,i) || !type || !btf_is_int(type) ||
       (type->size!=1 && type->size!=2 && type->size!=4) || btf_int_offset(type) ||
       btf_int_bits(type)!=type->size*8 || (btf_int_encoding(type)&~BTF_INT_SIGNED)) {
      btf__free(types);return 1;
    }
    fields.push_back({name,type->size*2,btf_int_encoding(type),0});
  }
  if(fields.empty()) {btf__free(types);return 1;}
  unsigned size=0;
  for(auto &f:fields) {
    auto spelling=std::string(argv[3])+"_"+f.name+"_integer";
    int id=btf__add_int(types,spelling.c_str(),f.width,f.encoding);
    if(id<0) {btf__free(types);return 1;}
    f.target=id;size=(size+f.width-1)/f.width*f.width+f.width;
  }
  unsigned alignment=1;for(auto &f:fields)if(f.width>alignment)alignment=f.width;
  size=(size+alignment-1)/alignment*alignment;
  if(btf__add_struct(types,argv[3],size)<0) {btf__free(types);return 1;}
  unsigned offset=0;
  for(auto &f:fields) {
    offset=(offset+f.width-1)/f.width*f.width;
    if(btf__add_field(types,f.name.c_str(),f.target,offset*8,0)<0) {btf__free(types);return 1;}
    std::printf("BTF_WIDEN field=%s bytes=%u offset=%u signed=%u\n",f.name.c_str(),f.width,offset,bool(f.encoding&BTF_INT_SIGNED));
    offset+=f.width;
  }
  unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);
  std::ofstream output(argv[4],std::ios::binary);
  if(data)output.write(static_cast<const char *>(data),bytes);
  bool okay=data && output.good();output.close();okay=okay && output.good();btf__free(types);
  return okay?0:1;
}
