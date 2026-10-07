// SPDX-License-Identifier: GPL-2.0-only
// Test schema builder: remove one integer member and compact equal-width peers.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
struct Member {std::string name;unsigned type;};
int main(int argc,char **argv) {
  if(argc!=6) {std::fprintf(stderr,"usage: remove-btf INPUT.btf OLD_STRUCT NEW_STRUCT FIELD OUTPUT.btf\n");return 2;}
  btf *types=btf__parse_raw(argv[1]);if(libbpf_get_error(types))return 1;
  unsigned source=0,matches=0;
  for(unsigned id=1;id<btf__type_cnt(types);++id) {
    auto *t=btf__type_by_id(types,id);
    if(btf_is_struct(t) && std::string(btf__name_by_offset(types,t->name_off))==argv[2]) {source=id;++matches;}
  }
  if(matches!=1 || btf__find_by_name_kind(types,argv[3],BTF_KIND_STRUCT)>=0) {btf__free(types);return 1;}
  auto *record=btf__type_by_id(types,source);unsigned width=0,removed=0;
  std::vector<Member> fields;
  for(unsigned i=0;i<btf_vlen(record);++i) {
    auto member=btf_members(record)[i];auto id=btf__resolve_type(types,member.type);
    auto *type=id>0?btf__type_by_id(types,id):nullptr;
    std::string name=btf__name_by_offset(types,member.name_off);
    if(name.empty() || btf_member_bitfield_size(record,i) || !type || !btf_is_int(type) ||
       (type->size!=1 && type->size!=2 && type->size!=4 && type->size!=8) ||
       btf_int_offset(type) || btf_int_bits(type)!=type->size*8 ||
       (width && width!=type->size) || btf_member_bit_offset(record,i)!=i*type->size*8) {
      btf__free(types);return 1;
    }
    width=type->size;
    if(name==argv[4])++removed;else fields.push_back({name,member.type});
  }
  if(removed!=1 || fields.empty() || btf__add_struct(types,argv[3],fields.size()*width)<0) {btf__free(types);return 1;}
  for(unsigned i=0;i<fields.size();++i) {
    auto &f=fields[i];
    if(btf__add_field(types,f.name.c_str(),f.type,i*width*8,0)<0) {btf__free(types);return 1;}
    std::printf("BTF_RETAIN field=%s new_offset=%u bytes=%u\n",f.name.c_str(),i*width,width);
  }
  unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);std::ofstream output(argv[5],std::ios::binary);
  if(data)output.write(static_cast<const char *>(data),bytes);
  bool okay=data && output.good();output.close();okay=okay && output.good();btf__free(types);
  return okay?0:1;
}
