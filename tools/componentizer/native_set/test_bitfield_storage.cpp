// SPDX-License-Identifier: GPL-2.0-only
// Native record vocabulary for bitfield storage, without variable entries.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <string>
int main(int argc,char**argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();
 unsigned u=btf__add_int(b,"unsigned int",4,0),i=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 unsigned c=btf__add_int(b,"unsigned char",1,BTF_INT_CHAR),boolean=btf__add_int(b,"_Bool",1,BTF_INT_BOOL);
 unsigned plain=btf__add_struct(b,"plain_record",mode=="size"?8:4);
 btf__add_field(b,mode=="name"?"different":"a",mode=="sign"?i:u,mode=="offset"?1:mode=="outside"?31:0,mode=="width"?4:mode=="zero"?0:3);
 btf__add_field(b,"b",u,3,5);
 btf__add_struct(b,"signed_record",4);btf__add_field(b,"a",i,0,3);btf__add_field(b,"b",i,3,5);
 btf__add_struct(b,"bool_record",1);btf__add_field(b,"a",boolean,0,1);btf__add_field(b,"b",boolean,1,1);
 btf__add_struct(b,"packed_record",3);btf__add_field(b,"prefix",c,0,0);btf__add_field(b,"a",u,8,9);btf__add_field(b,"b",u,17,7);
 btf__add_union(b,"union_record",4);btf__add_field(b,"a",u,0,3);btf__add_field(b,"whole",u,0,0);
 btf__add_struct(b,"nested_record",8);btf__add_field(b,"bits",plain,0,0);btf__add_field(b,"tail",u,32,0);
 unsigned pair=btf__add_array(b,i,plain,2);btf__add_struct(b,"array_record",8);btf__add_field(b,"bits",pair,0,0);
 if(mode=="contract")btf__add_decl_tag(b,"storage-contract",plain,-1);
 if(mode=="field-contract")btf__add_decl_tag(b,"field-contract",plain,0);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto*e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));){GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;}
 unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
