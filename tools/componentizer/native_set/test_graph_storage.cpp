// SPDX-License-Identifier: GPL-2.0-only
// Preserve C-produced type IDs; omit only fixture variable descriptions.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
#include <map>
#include <vector>
#include <cstring>
int main(int argc,char**argv) {
 if(argc!=5)return 2;std::string mode=argv[3];auto*source=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(source))return 3;
 std::map<std::string,unsigned> records;
 for(unsigned id=1;id<btf__type_cnt(source);++id){auto*t=btf__type_by_id(source,id);if(btf_is_struct(t))records[btf__name_by_offset(source,t->name_off)]=id;}
 for(auto name:{"plain","qualified","tagged","callback","array","enumerated","unioned"})
  for(unsigned n=0;n<80;++n)if(!records.count(std::string(name)+"_"+std::to_string(n))){fprintf(stderr,"missing complete %s_%u\n",name,n);return 4;}
 if(mode=="contract"&&btf__add_decl_tag(source,"deep-contract",records["plain_79"],-1)<0)return 3;
 if(mode=="parameter-contract") {
  auto*r=btf__type_by_id(source,records["callback_79"]);auto*p=btf__type_by_id(source,btf_members(r)[0].type);
  if(!btf_is_ptr(p)||btf__add_decl_tag(source,"deep-parameter-contract",p->type,0)<0)return 3;
 }
 // Forced BPF globals materialize every C record, but are not native
 // allocations. Remove their VAR/DATASEC entries and remap type edges.
 std::map<unsigned,unsigned> ids{{0,0}};unsigned next=1;
 for(unsigned id=1;id<btf__type_cnt(source);++id){auto*t=btf__type_by_id(source,id);if(!btf_is_var(t)&&!btf_is_datasec(t))ids[id]=next++;}
 auto*out=btf__new_empty();elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 std::map<std::string,unsigned> areas;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if((h.sh_flags&SHF_ALLOC)&&!(h.sh_flags&(SHF_EXECINSTR|SHF_TLS))&&h.sh_size)areas[elf_strptr(e,strings,h.sh_name)]=h.sh_size;}
 for(unsigned id=1;id<btf__type_cnt(source);++id) {
  auto*t=btf__type_by_id(source,id);if(btf_is_var(t)||btf_is_datasec(t))continue;
  unsigned words=0,kind=btf_kind(t);
  switch(kind){case BTF_KIND_INT:case BTF_KIND_DECL_TAG:words=1;break;case BTF_KIND_ARRAY:words=3;break;case BTF_KIND_STRUCT:case BTF_KIND_UNION:case BTF_KIND_ENUM64:words=3*btf_vlen(t);break;case BTF_KIND_ENUM:case BTF_KIND_FUNC_PROTO:words=2*btf_vlen(t);break;}
  std::vector<uint32_t> copy(3+words);memcpy(copy.data(),t,copy.size()*4);auto*c=reinterpret_cast<btf_type*>(copy.data());
  auto remap=[&](unsigned&ref){auto p=ids.find(ref);if(p==ids.end())return false;ref=p->second;return true;};
  if(kind==BTF_KIND_PTR||kind==BTF_KIND_TYPEDEF||kind==BTF_KIND_VOLATILE||kind==BTF_KIND_CONST||kind==BTF_KIND_RESTRICT||kind==BTF_KIND_FUNC||kind==BTF_KIND_FUNC_PROTO||kind==BTF_KIND_TYPE_TAG||kind==BTF_KIND_DECL_TAG)if(!remap(c->type))return 3;
  if(btf_is_array(c)){auto*a=reinterpret_cast<struct btf_array*>(c+1);if(!remap(a->type)||!remap(a->index_type))return 3;}
  if(btf_is_struct(c)||btf_is_union(c)){auto*m=reinterpret_cast<btf_member*>(c+1);for(unsigned n=0;n<btf_vlen(c);++n)if(!remap(m[n].type))return 3;}
  if(btf_is_func_proto(c)){auto*p=reinterpret_cast<btf_param*>(c+1);for(unsigned n=0;n<btf_vlen(c);++n)if(!remap(p[n].type))return 3;}
  if(btf__add_type(out,source,c)!=int(ids[id]))return 3;
 }
 if(mode=="duplicate") {
  auto*r=btf__type_by_id(source,records["plain_0"]);if(btf__add_struct(out,"plain_0",r->size)<0)return 3;
  for(unsigned n=0;n<btf_vlen(r);++n){auto m=btf_members(r)[n];if(btf__add_field(out,btf__name_by_offset(source,m.name_off),ids[m.type],btf_member_bit_offset(r,n),btf_member_bitfield_size(r,n))<0)return 3;}
 }
 if(mode=="deep-ambiguity") {
  auto*r=btf__type_by_id(source,records["shallow"]);unsigned word=ids[btf_members(r)[1].type],start=btf__type_cnt(out);
  for(unsigned n=0;n<80;++n) {
   unsigned record=btf__add_struct(out,"shallow",16);if(record!=start+2*n)return 3;
   if(btf__add_field(out,"next",record+1,0,0)<0||btf__add_field(out,"value",word,64,0)<0||btf__add_ptr(out,start+2*((n+1)%80))!=int(record+1))return 3;
  }
 }
 for(auto &[name,bytes]:areas)if(btf__add_datasec(out,name.c_str(),bytes)<0)return 3;
 unsigned size;auto*data=btf__raw_data(out,&size);auto*f=fopen(argv[4],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
