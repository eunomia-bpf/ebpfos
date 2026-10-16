// SPDX-License-Identifier: GPL-2.0-only
// A native scalar vocabulary, without VARs or invented allocation coordinates.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <string>
#include <cstdio>
int main(int argc,char **argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto *b=btf__new_empty();
 btf__add_int(b,"unsigned char",1,BTF_INT_CHAR);btf__add_int(b,"unsigned short",2,0);btf__add_int(b,"unsigned int",4,0);
 unsigned word=btf__add_int(b,"unsigned long",8,0);
 if(mode!="missing-sign")btf__add_int(b,"long",8,BTF_INT_SIGNED);
 btf__add_typedef(b,"word",word);
 if(mode!="missing-qualifier")btf__add_const(b,word);
 btf__add_volatile(b,word);
 if(mode=="contract")btf__add_decl_tag(b,"storage-contract",word,-1);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);auto *e=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(e,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;
  if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;
 }
 elf_end(e);close(fd);unsigned size;auto *raw=btf__raw_data(b,&size);auto *f=fopen(argv[3],"wb");return !f||fwrite(raw,1,size,f)!=size||fclose(f)?3:0;
}
