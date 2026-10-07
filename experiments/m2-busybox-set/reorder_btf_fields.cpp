// SPDX-License-Identifier: GPL-2.0-only
// Test schema builder: reverse equal-width scalar members of a source BTF struct.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <algorithm>
#include <cstdio>
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <vector>
struct Member { std::string name; unsigned type, offset; };
int main(int argc,char **argv) {
  if(argc<5) { std::fprintf(stderr,"usage: reorder-btf INPUT.btf OLD_STRUCT NEW_STRUCT OUTPUT.btf [OLD=NEW ...]\n");return 2; }
  std::map<std::string,std::string> renamed;
  std::set<std::string> targets;
  for(int i=5;i<argc;++i) {
    std::string text=argv[i];auto equal=text.find('=');
    if(equal==std::string::npos || !equal || equal+1==text.size() ||
       text.find('=',equal+1)!=std::string::npos) return 2;
    auto from=text.substr(0,equal),to=text.substr(equal+1);
    if(from==to || !renamed.emplace(from,to).second || !targets.insert(to).second)return 2;
  }
  btf *types=btf__parse_raw(argv[1]);
  if(libbpf_get_error(types))return 1;
  unsigned source=0,matches=0;
  for(unsigned id=1;id<btf__type_cnt(types);++id) {
    auto *t=btf__type_by_id(types,id);
    if(btf_is_struct(t) && std::string(btf__name_by_offset(types,t->name_off))==argv[2]) {source=id;++matches;}
  }
  if(matches!=1 || btf__find_by_name_kind(types,argv[3],BTF_KIND_STRUCT)>=0) {btf__free(types);return 1;}
  auto *record=btf__type_by_id(types,source);
  unsigned size=record->size, width=0;
  std::vector<Member> fields;
  for(unsigned i=0;i<btf_vlen(record);++i) {
    auto member=btf_members(record)[i];
    auto id=btf__resolve_type(types,member.type);
    auto *type=id>0?btf__type_by_id(types,id):nullptr;
    std::string name=btf__name_by_offset(types,member.name_off);
    auto bytes=btf__resolve_size(types,member.type);
    if(name.empty() || btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8 ||
       !type || (!btf_is_int(type) && !btf_is_enum(type) && !btf_is_enum64(type)) ||
       bytes<=0 || (width && bytes!=width)) {btf__free(types);return 1;}
    width=bytes;fields.push_back({name,member.type,btf_member_bit_offset(record,i)});
  }
  if(fields.size()<2) {btf__free(types);return 1;}
  for(auto &pair:renamed)
    if(!std::any_of(fields.begin(),fields.end(),[&](auto &f){return f.name==pair.first;}) ||
        std::any_of(fields.begin(),fields.end(),[&](auto &f){return f.name==pair.second;})) {
      btf__free(types);return 1;
    }
  std::sort(fields.begin(),fields.end(),[](auto &a,auto &b){return a.offset<b.offset;});
  for(unsigned i=0;i<fields.size();++i)
    if(fields[i].offset/8+width>size || (i && fields[i].offset<fields[i-1].offset+width*8)) {btf__free(types);return 1;}
  int target=btf__add_struct(types,argv[3],size);
  if(target<0) {btf__free(types);return 1;}
  for(unsigned i=0;i<fields.size();++i) {
    auto &field=fields[fields.size()-1-i];
    auto found=renamed.find(field.name);
    auto name=found==renamed.end()?field.name:found->second;
    if(btf__add_field(types,name.c_str(),field.type,fields[i].offset,0)<0) {btf__free(types);return 1;}
    std::printf("BTF_REORDER field=%s new_field=%s old_bits=%u new_bits=%u\n",field.name.c_str(),name.c_str(),field.offset,fields[i].offset);
  }
  unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);
  std::ofstream output(argv[4],std::ios::binary);
  if(data)output.write(static_cast<const char *>(data),bytes);
  bool okay=data && output.good();output.close();okay=okay && output.good();btf__free(types);
  return okay?0:1;
}
