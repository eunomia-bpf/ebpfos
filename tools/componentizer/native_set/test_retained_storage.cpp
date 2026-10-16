// SPDX-License-Identifier: GPL-2.0-only
// Retained type vocabulary with one existing allocation and a checked FUNC.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv) {
 bool constant=argc==4 && !strcmp(argv[3],"--const-anchor");
 if(argc!=3 && !constant)return 2;
 btf *b=btf__new_empty();
 unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED);
 btf__add_int(b,"unsigned char",1,BTF_INT_CHAR);
 btf__add_int(b,"_Bool",1,BTF_INT_BOOL);
 btf__add_array(b,integer,integer,2);
 unsigned cell=btf__add_struct(b,"cell",4);btf__add_field(b,"value",integer,0,0);
 btf__add_const(b,integer);
 unsigned prototype=btf__add_func_proto(b,integer);btf__add_func_param(b,"x",integer);
 unsigned function=btf__add_func(b,"retained_entry",BTF_FUNC_GLOBAL,prototype);
 btf__add_decl_tag(b,"bpf_kfunc",function,-1);
 unsigned anchorType=constant?btf__add_const(b,cell):cell;
 unsigned variable=btf__add_var(b,"retained_anchor",BTF_VAR_GLOBAL_ALLOCATED,anchorType);
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t names;
 if(!elf||elf_getshdrstrndx(elf,&names))return 3;
 GElf_Sym anchor{};bool found=false;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if(h.sh_type!=SHT_SYMTAB)continue;
  auto *data=elf_getdata(s,nullptr);if(!data||!h.sh_entsize)return 3;
  for(unsigned i=0;i<h.sh_size/h.sh_entsize;++i) {
   GElf_Sym symbol;if(!gelf_getsym(data,i,&symbol))return 3;
   if(!strcmp(elf_strptr(elf,h.sh_link,symbol.st_name),"retained_anchor")) {
    if(found||symbol.st_size!=4)return 3;
    anchor=symbol;found=true;
   }
  }
 }
 if(!found)return 3;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if(!(h.sh_flags&SHF_ALLOC)||(h.sh_flags&(SHF_EXECINSTR|SHF_TLS))||!h.sh_size)continue;
  if(btf__add_datasec(b,elf_strptr(elf,names,h.sh_name),h.sh_size)<0)return 3;
  if(elf_ndxscn(s)==anchor.st_shndx) {
   if(anchor.st_value<h.sh_addr || anchor.st_value-h.sh_addr>h.sh_size ||
       anchor.st_size>h.sh_size-(anchor.st_value-h.sh_addr))return 3;
   if(btf__add_datasec_var_info(b,variable,anchor.st_value-h.sh_addr,anchor.st_size)<0)return 3;
  }
 }
 unsigned size;auto *bytes=btf__raw_data(b,&size);FILE *f=fopen(argv[2],"wb");
 return !f||fwrite(bytes,1,size,f)!=size||fclose(f)?3:0;
}
