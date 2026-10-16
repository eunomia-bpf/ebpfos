// SPDX-License-Identifier: GPL-2.0-only
// Host fixture: retained native vocabulary without any variable descriptions.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
int main(int argc,char **argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto *b=btf__new_empty();
 unsigned raw=btf__add_int(b,"unsigned long",8,mode=="signed"?BTF_INT_SIGNED:0);
 unsigned word=btf__add_typedef(b,"word",raw),index=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 unsigned character=btf__add_int(b,"char",1,(mode=="char-sign"?0:BTF_INT_SIGNED)|(mode=="char-display"?BTF_INT_CHAR:0));
 unsigned cchar=btf__add_const(b,character),ptr=btf__add_ptr(b,mode=="pointer-qualification"?character:cchar);
 if(mode=="pointer-tag")ptr=btf__add_type_tag(b,"percpu",ptr);
 unsigned record=btf__add_struct(b,"flag",mode=="record-size"?24:16);
 btf__add_field(b,mode=="member-name"?"different":"mask",word,0,0);
 btf__add_field(b,"name",ptr,mode=="member-offset"?72:64,0);
 if(mode=="record-duplicate") {btf__add_struct(b,"flag",16);btf__add_field(b,"mask",word,0,0);btf__add_field(b,"name",ptr,64,0);}
 if(mode=="type-contract")btf__add_decl_tag(b,"source-contract",record,-1);
 if(mode=="field-contract")btf__add_decl_tag(b,"field-contract",record,0);
 unsigned qual=btf__add_const(b,record);
 btf__add_array(b,index,qual,mode=="array-bound"?4:3);
 btf__add_array(b,index,cchar,4);btf__add_array(b,index,word,3);
 unsigned pair=btf__add_array(b,index,word,2);btf__add_array(b,index,pair,2);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
 Elf_Scn *section=nullptr;
 while((section=elf_nextscn(elf,section))) {
  GElf_Shdr h;if(!gelf_getshdr(section,&h))return 4;
  if(!(h.sh_flags&SHF_ALLOC) || h.sh_flags&(SHF_EXECINSTR|SHF_TLS) || !h.sh_size)continue;
  if(btf__add_datasec(b,elf_strptr(elf,strings,h.sh_name),h.sh_size)<0)return 4;
 }
 unsigned size;auto *data=btf__raw_data(b,&size);FILE *out=fopen(argv[3],"wb");
 if(!out || fwrite(data,1,size,out)!=size || fclose(out))return 5;
 btf__free(b);elf_end(elf);close(fd);return 0;
}
