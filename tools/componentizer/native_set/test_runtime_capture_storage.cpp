// SPDX-License-Identifier: GPL-2.0-only
// Host vocabulary for one actual pointer/word allocation.
#include "global_storage_views.h"
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <cstdio>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  std::string mode=argv[2];btf *b=btf__new_empty();
  unsigned word=btf__add_int(b,"unsigned long",8,0);
  unsigned signedWord=btf__add_int(b,"long",8,BTF_INT_SIGNED);
  unsigned alias=btf__add_typedef(b,"word",word),qualified=btf__add_const(b,word);
  unsigned node=btf__add_struct(b,"node",8);btf__add_field(b,"value",word,0,0);
  unsigned pointer=btf__add_ptr(b,node);
  unsigned type=mode=="signed"?signedWord:mode=="alias"?alias:
      mode=="const"?qualified:mode=="pointer"?pointer:word;
  unsigned variable=btf__add_var(b,"target",mode=="static"?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED,type);
  if(mode=="contract")btf__add_decl_tag(b,"source-contract",variable,-1);
  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);size_t names;
  if(!elf || elf_getshdrstrndx(elf,&names))return 3;
  GElf_Sym object{};unsigned found=0;
  for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
    GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
    if(h.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(s,nullptr);if(!data || !h.sh_entsize)return 3;
    for(unsigned i=0;i<h.sh_size/h.sh_entsize;++i) {
      GElf_Sym symbol;if(!gelf_getsym(data,i,&symbol))return 3;
      if(!strcmp(elf_strptr(elf,h.sh_link,symbol.st_name),"target")) {object=symbol;++found;}
    }
  }
  if(found!=1 || object.st_size!=8 || GELF_ST_TYPE(object.st_info)!=STT_OBJECT)return 3;
  for(Elf_Scn *s=nullptr;(s=elf_nextscn(elf,s));) {
    GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
    if(!(h.sh_flags&SHF_ALLOC) || h.sh_flags&(SHF_EXECINSTR|SHF_TLS) || !h.sh_size)continue;
    if(btf__add_datasec(b,elf_strptr(elf,names,h.sh_name),h.sh_size)<0)return 3;
    if(elf_ndxscn(s)==object.st_shndx) {
      if(object.st_value<h.sh_addr || object.st_value-h.sh_addr>h.sh_size ||
          object.st_size>h.sh_size-(object.st_value-h.sh_addr))return 3;
      if(btf__add_datasec_var_info(b,variable,object.st_value-h.sh_addr,object.st_size)<0)return 3;
    }
  }
  if(ebpfos::native_set::describeGlobalStorageViews(b)<0)return 3;
  unsigned size;auto *bytes=btf__raw_data(b,&size);FILE *out=fopen(argv[3],"wb");
  return !out || fwrite(bytes,1,size,out)!=size || fclose(out)?3:0;
}
