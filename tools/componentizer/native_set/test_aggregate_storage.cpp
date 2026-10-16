// SPDX-License-Identifier: GPL-2.0-only
// Native type vocabulary; allocation coordinates come from the fixture ELF.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
#include <vector>
int main(int argc,char **argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto *b=btf__new_empty();
 unsigned integer=btf__add_int(b,"int",4,BTF_INT_SIGNED),word=btf__add_int(b,"unsigned long",8,0),sign=btf__add_int(b,"long",8,BTF_INT_SIGNED);
 unsigned pointer=btf__add_ptr(b,word);
 unsigned pid=btf__add_struct(b,"upid",16);btf__add_field(b,"nr",mode=="field-type"?word:integer,0,0);btf__add_field(b,"ns",pointer,mode=="field-offset"?32:64,0);
 unsigned pair=btf__add_struct(b,"pair",16);btf__add_field(b,"a",word,0,0);btf__add_field(b,"b",word,64,0);
 unsigned choice=btf__add_union(b,"choice",8);btf__add_field(b,"a",word,0,0);btf__add_field(b,"b",sign,0,0);
 unsigned alias=btf__add_typedef(b,"pid_element",pid),qualified=btf__add_const(b,pid);
 unsigned fixed=btf__add_array(b,integer,word,mode=="element-bound"?0:2);
 unsigned vector=btf__add_struct(b,"vector",16);btf__add_field(b,"values",fixed,0,0);
 if(mode=="element-contract")btf__add_decl_tag(b,"element-contract",pid,-1);
 for(auto entry:std::vector<std::pair<std::string,unsigned>>{{"pid",pid},{"pair",pair},{"union",choice},{"alias",alias},{"qualified",qualified},{"array",vector},{"pointer",pointer}}) {
  unsigned tail=btf__add_array(b,integer,entry.second,mode=="fixed-tail"?1:0);
  unsigned record=btf__add_struct(b,(entry.first+"_record").c_str(),8);
  btf__add_field(b,"count",word,0,0);btf__add_field(b,"tail",tail,64,0);
 }
 elf_version(EV_CURRENT);int fd=open(argv[1],mode=="short-extent"?O_RDWR:O_RDONLY);auto *e=elf_begin(fd,mode=="short-extent"?ELF_C_RDWR:ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn *s=nullptr;(s=elf_nextscn(e,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if(mode=="short-extent"&&h.sh_type==SHT_SYMTAB) {
   auto *data=elf_getdata(s,nullptr);bool changed=false;
   for(size_t k=0;k<h.sh_size/h.sh_entsize;++k) {GElf_Sym sym;if(!gelf_getsym(data,k,&sym))return 3;
    if(std::string(elf_strptr(e,h.sh_link,sym.st_name))=="pid_cell") {if(sym.st_size!=40)return 3;--sym.st_size;if(!gelf_update_sym(data,k,&sym))return 3;changed=true;}}
   if(!changed)return 3;
  }
  if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;
  if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;
 }
 if(mode=="short-extent") {elf_flagelf(e,ELF_C_SET,ELF_F_LAYOUT);if(elf_update(e,ELF_C_WRITE)<0)return 3;}
 elf_end(e);close(fd);unsigned size;auto *data=btf__raw_data(b,&size);auto *f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
