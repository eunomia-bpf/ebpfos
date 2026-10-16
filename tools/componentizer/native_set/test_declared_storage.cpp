// SPDX-License-Identifier: GPL-2.0-only
// Native definitions for seven stored pointers to declared C target types.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv){
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 unsigned target=btf__add_struct(b,mode=="name"?"different":"opaque",4);btf__add_field(b,"payload",integer,0,0);
 unsigned uni=btf__add_union(b,"opaque_union",4);btf__add_field(b,"payload",integer,0,0);
 if(mode=="duplicate"){btf__add_struct(b,"opaque",4);btf__add_field(b,"payload",integer,0,0);}
 unsigned ci=btf__add_const(b,target),alias=btf__add_typedef(b,"opaque_alias",target);
 unsigned pointer=btf__add_ptr(b,target),up=btf__add_ptr(b,uni),cp=btf__add_ptr(b,mode=="qualifier"?target:ci),ap=btf__add_ptr(b,alias);
 unsigned tag=btf__add_type_tag(b,"rcu",target),rp=btf__add_ptr(b,tag);
 for(auto entry:{std::pair<const char*,unsigned>{"plain_record",pointer},{"union_record",mode=="kind"?pointer:up},{"const_record",cp},{"alias_record",ap},{"tagged_record",rp}}){btf__add_struct(b,entry.first,8);btf__add_field(b,"value",entry.second,0,0);}
 unsigned array=btf__add_array(b,integer,pointer,2);btf__add_struct(b,"array_record",16);btf__add_field(b,"values",array,0,0);
 btf__add_struct(b,"mixed_record",16);btf__add_field(b,"left",pointer,0,0);btf__add_field(b,"right",up,64,0);
 if(mode=="contract")btf__add_decl_tag(b,"target-contract",target,-1);
 if(mode=="field-contract")btf__add_decl_tag(b,"target-field-contract",target,0);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
