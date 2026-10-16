// SPDX-License-Identifier: GPL-2.0-only
// Retained native vocabulary for seven pointer-tag storage shapes.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv){
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();
 unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 unsigned rcu=btf__add_type_tag(b,"rcu",0),user=btf__add_type_tag(b,"user",integer),cpu=btf__add_type_tag(b,"percpu",integer);
 unsigned ci=btf__add_const(b,integer),qualified=btf__add_type_tag(b,"rcu",ci);
 auto pointer=[&](unsigned tag){
  if(mode=="missing")return unsigned(btf__add_ptr(b,btf__type_by_id(b,tag)->type));
  if(mode=="changed")return unsigned(btf__add_ptr(b,btf__add_type_tag(b,"different",btf__type_by_id(b,tag)->type)));
  if(mode=="extra")tag=btf__add_type_tag(b,"extra",tag);
  return unsigned(btf__add_ptr(b,tag));
 };
 unsigned rp=pointer(rcu),up=pointer(user),cp=pointer(cpu),qp=pointer(qualified);
 unsigned pair=btf__add_ptr(b,btf__add_type_tag(b,"rcu",btf__add_type_tag(b,"user",0)));
 if(mode=="missing" || mode=="changed" || mode=="extra")pair=pointer(rcu);
 if(mode=="reordered")pair=btf__add_ptr(b,btf__add_type_tag(b,"user",btf__add_type_tag(b,"rcu",0)));
 btf__add_struct(b,"pair_record",8);btf__add_field(b,"value",pair,0,0);
 unsigned record=btf__add_struct(b,"rcu_record",8);btf__add_field(b,"value",rp,0,0);
 unsigned usr=btf__add_struct(b,"user_record",8);btf__add_field(b,"value",up,0,0);
 unsigned percpu=btf__add_struct(b,"cpu_record",8);btf__add_field(b,"value",cp,0,0);
 unsigned constant=btf__add_struct(b,"qualified_record",8);btf__add_field(b,"value",qp,0,0);
 unsigned records=btf__add_array(b,integer,record,2);
 btf__add_struct(b,"nested_record",16);btf__add_field(b,"values",records,0,0);
 unsigned pointers=btf__add_array(b,integer,rp,2);
 btf__add_struct(b,"array_record",16);btf__add_field(b,"values",pointers,0,0);
 if(mode=="contract")btf__add_decl_tag(b,"storage-contract",rcu,-1);
 if(mode=="field-contract")btf__add_decl_tag(b,"field-contract",record,0);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*bytes=btf__raw_data(b,&size);FILE*f=fopen(argv[3],"wb");return !f||fwrite(bytes,1,size,f)!=size||fclose(f)?3:0;
}
