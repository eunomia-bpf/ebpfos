// SPDX-License-Identifier: GPL-2.0-only
// Native vocabulary for C void pointer declarations and their qualifiers.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 for(auto name:{"plain","constant","volatile","combined","alias","qualified_alias","tagged","array"}) {
  std::string n=name;unsigned target=0;
  if(n=="constant")target=btf__add_const(b,mode=="target"?integer:0);
  if(n=="volatile")target=btf__add_volatile(b,0);
  if(n=="combined")target=btf__add_const(b,btf__add_volatile(b,0));
  if(n=="alias")target=btf__add_typedef(b,mode=="alias"?"wrong_alias":"void_alias",0);
  if(n=="qualified_alias")target=btf__add_typedef(b,"const_void_alias",btf__add_const(b,0));
  if(n=="tagged")target=btf__add_type_tag(b,mode=="tag"?"user":"rcu",btf__add_const(b,0));
  if(n=="array")target=btf__add_const(b,0);
  if(mode=="contract"&&n=="constant")btf__add_decl_tag(b,"void-target-contract",target,-1);
  unsigned pointer=btf__add_ptr(b,n=="constant"&&mode=="qualifier"?0:target);
  unsigned value=n=="array"?btf__add_array(b,integer,pointer,mode=="array"?1:2):pointer;
  unsigned record=btf__add_struct(b,(n+"_record").c_str(),n=="array"|| (n=="constant"&&mode=="extent")?16:8);
  btf__add_field(b,"value",value,0,0);
  if(mode=="field-contract"&&n=="constant")btf__add_decl_tag(b,"void-field-contract",record,0);
 }
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
