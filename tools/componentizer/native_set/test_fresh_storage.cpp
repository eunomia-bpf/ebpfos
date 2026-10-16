// SPDX-License-Identifier: GPL-2.0-only
// Host fixture vocabulary: actual native ELF/DWARF supplies the allocations.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 if(!strcmp(argv[2],"--writers")) {
  btf *b=btf__parse(argv[1],nullptr);if(!b)return 3;
  FILE *out=fopen(argv[3],"w");if(!out)return 3;
  fprintf(out,"symbol,btf_id\n");
  for(unsigned id=1;id<btf__type_cnt(b);++id) {
   auto *type=btf__type_by_id(b,id);
   if(btf_is_var(type))fprintf(out,"%s,%u\n",btf__name_by_offset(b,type->name_off),type->type);
  }
  return fclose(out)?3:0;
 }
 btf *b=btf__new_empty();
 unsigned integer=btf__add_int(b,"int",4,!strcmp(argv[2],"sign")?0:BTF_INT_SIGNED);
 btf__add_int(b,"unsigned char",1,BTF_INT_CHAR);
 btf__add_int(b,"_Bool",1,BTF_INT_BOOL);
 btf__add_array(b,integer,integer,2);
 unsigned record=btf__add_struct(b,"cell",4);btf__add_field(b,"value",integer,0,0);
 btf__add_const(b,integer);
 if(!strcmp(argv[2],"type-contract"))btf__add_decl_tag(b,"value-contract",integer,-1);
 if(!strcmp(argv[2],"field-contract"))btf__add_decl_tag(b,"field-contract",record,0);
 if(!strcmp(argv[2],"duplicate-records")){btf__add_struct(b,"cell",4);btf__add_field(b,"value",integer,0,0);}
 elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
 if(!elf||elf_getshdrstrndx(elf,&strings))return 3;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if((h.sh_flags&SHF_ALLOC)&&!(h.sh_flags&(SHF_EXECINSTR|SHF_TLS))&&h.sh_size)
   if(btf__add_datasec(b,elf_strptr(elf,strings,h.sh_name),h.sh_size)<0)return 3;
 }
 unsigned size;auto *bytes=btf__raw_data(b,&size);FILE *f=fopen(argv[3],"wb");
 return !f||fwrite(bytes,1,size,f)!=size||fclose(f)?3:0;
}
