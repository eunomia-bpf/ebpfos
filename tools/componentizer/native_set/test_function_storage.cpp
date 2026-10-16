// SPDX-License-Identifier: GPL-2.0-only
// Complete stored function-pointer prototypes without variable descriptions.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();
 unsigned i=btf__add_int(b,"int",4,BTF_INT_SIGNED),u=btf__add_int(b,"unsigned int",4,0);
 unsigned ci=btf__add_const(b,i),ip=btf__add_ptr(b,i),cp=btf__add_ptr(b,mode=="qualifier"?i:ci);
 unsigned tag=btf__add_type_tag(b,mode=="tag"?"user":"rcu",i),rp=btf__add_ptr(b,tag);
 unsigned simple=btf__add_func_proto(b,mode=="return"?u:i);if(mode!="missing")btf__add_func_param(b,"native_name",mode=="argument"?u:i);
 if(mode=="extra")btf__add_func_param(b,"extra",i);
 unsigned simplep=btf__add_ptr(b,simple);
 unsigned nothing=btf__add_func_proto(b,mode=="void-return"?i:0),vp=btf__add_ptr(b,nothing);
 unsigned qualified=btf__add_func_proto(b,ip);btf__add_func_param(b,"",cp);unsigned qp=btf__add_ptr(b,qualified);
 unsigned tagged=btf__add_func_proto(b,i);btf__add_func_param(b,"",rp);unsigned tp=btf__add_ptr(b,tagged);
 unsigned variable=btf__add_func_proto(b,i);btf__add_func_param(b,"",i);if(mode!="variadic")btf__add_func_param(b,"",0);unsigned varp=btf__add_ptr(b,variable);
 unsigned recursive=btf__type_cnt(b)+3,recp=btf__add_ptr(b,recursive);
 unsigned recurse=btf__add_func_proto(b,i);btf__add_func_param(b,"",recp);unsigned recurfn=btf__add_ptr(b,recurse);
 if(btf__add_struct(b,"recursive_record",8)!=int(recursive))return 3;btf__add_field(b,"value",recurfn,0,0);
 for(auto entry:{std::pair<const char*,unsigned>{"plain_record",simplep},{"void_record",vp},{"qualified_record",qp},{"tagged_record",tp},{"variadic_record",varp}}){btf__add_struct(b,entry.first,8);btf__add_field(b,"value",entry.second,0,0);}
 unsigned pair=btf__add_array(b,i,simplep,2);btf__add_struct(b,"array_record",16);btf__add_field(b,"values",pair,0,0);
 if(mode=="contract")btf__add_decl_tag(b,"callback-contract",simple,-1);
 if(mode=="parameter-contract")btf__add_decl_tag(b,"parameter-contract",simple,0);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
