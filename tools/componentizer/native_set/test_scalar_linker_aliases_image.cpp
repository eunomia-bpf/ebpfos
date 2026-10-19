// SPDX-License-Identifier: GPL-2.0-only
// Host test vocabulary for one actual ELF allocation, without an alias VAR.
#include "global_storage_views.h"
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);
  auto *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t strings;
  if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
  uint64_t address=0,bytes=0;unsigned section=0;Elf_Scn *scn=nullptr;
  while((scn=elf_nextscn(elf,scn))) {
    GElf_Shdr header;if(!gelf_getshdr(scn,&header))return 3;
    if(header.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(scn,nullptr);
    for(unsigned i=0;i<header.sh_size/header.sh_entsize;++i) {
      GElf_Sym symbol;if(!gelf_getsym(data,i,&symbol))return 3;
      if(std::string(elf_strptr(elf,header.sh_link,symbol.st_name))!="backing")continue;
      if(bytes)return 3;
      bytes=symbol.st_size;address=symbol.st_value;section=symbol.st_shndx;
    }
  }
  if(!bytes || section>=SHN_LORESERVE)return 3;
  GElf_Shdr header;if(!gelf_getshdr(elf_getscn(elf,section),&header))return 3;
  auto *btf=btf__new_empty();if(!btf)return 3;
  std::string mode=argv[3];const char *name=mode=="native-signed"?"long long":bytes==8?"unsigned long long":"unsigned int";
  int integer=btf__add_int(btf,name,bytes,mode=="native-signed"?BTF_INT_SIGNED:0),value=integer;
  if(mode=="const-target" || mode=="volatile-const-target")value=btf__add_const(btf,value);
  if(mode=="volatile-const-target")value=btf__add_volatile(btf,value);
  if(mode=="type-tag")value=btf__add_type_tag(btf,"percpu",value);
  if(mode=="pointer-target")value=btf__add_ptr(btf,integer);
  int variable=btf__add_var(btf,"backing",BTF_VAR_GLOBAL_ALLOCATED,value);
  if(variable<0 || btf__add_datasec(btf,elf_strptr(elf,strings,header.sh_name),header.sh_size)<0 ||
      btf__add_datasec_var_info(btf,variable,address-header.sh_addr,bytes)<0)return 3;
  int views=ebpfos::native_set::describeGlobalStorageViews(btf);
  if(views<0)return 3;
  unsigned size;const void *raw=btf__raw_data(btf,&size);FILE *out=fopen(argv[2],"wb");
  if(!out || fwrite(raw,1,size,out)!=size || fclose(out))return 4;
  btf__free(btf);elf_end(elf);close(fd);return 0;
}
