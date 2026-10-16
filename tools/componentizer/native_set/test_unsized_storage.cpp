// SPDX-License-Identifier: GPL-2.0-only
// Native type vocabulary; allocation extents come only from the fixture ELF.
#include <bpf/btf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <string>
#include <vector>
int main(int argc,char**argv) {
 if(argc!=4)return 2;std::string mode=argv[2];auto*b=btf__new_empty();
 unsigned i=btf__add_int(b,"int",4,BTF_INT_SIGNED),word=btf__add_int(b,"unsigned long",8,0);
 unsigned character=btf__add_int(b,"char",1,mode=="element-sign"?0:BTF_INT_SIGNED);
 unsigned narrow=btf__add_int(b,"unsigned int",4,0),sign=btf__add_int(b,"long",8,BTF_INT_SIGNED);
 unsigned enumeration=btf__add_enum(b,"tail_enum",4);btf__add_enum_value(b,"TAIL_A",0);btf__add_enum_value(b,"TAIL_B",3);
 unsigned alias=btf__add_typedef(b,"tail_word",word),qualified=btf__add_const(b,word);
 auto array=[&](unsigned type){return btf__add_array(b,i,type,mode=="fixed-tail"?1:0);};
 unsigned chars=array(character),words=array(word),narrows=array(narrow),signs=array(sign),enums=array(enumeration),aliases=array(alias),quals=array(qualified);
 unsigned header=btf__add_struct(b,"header",8);btf__add_field(b,"count",word,0,0);
 unsigned charRecord=0;
 for(auto entry:std::vector<std::pair<std::string,unsigned>>{{"char",chars},{"word",words},{"narrow",narrows},{"signed",signs},{"enum",enums},{"alias",aliases},{"qualified",quals},{"nested",chars},{"zero",chars}}) {
  unsigned record=btf__add_struct(b,(entry.first+"_record").c_str(),entry.first=="char"&&mode=="record-size"?16:8);
  btf__add_field(b,entry.first=="nested"?"head":"count",entry.first=="nested"?header:word,0,0);
  btf__add_field(b,"tail",entry.second,entry.first=="char"&&mode=="offset"?32:64,0);
  if(entry.first=="char")charRecord=record;
 }
 if(mode=="contract")btf__add_decl_tag(b,"storage-contract",charRecord,-1);
 if(mode=="array-contract")btf__add_decl_tag(b,"tail-contract",chars,-1);
 elf_version(EV_CURRENT);int fd=open(argv[1],mode=="short-extent"?O_RDWR:O_RDONLY);auto*e=elf_begin(fd,mode=="short-extent"?ELF_C_RDWR:ELF_C_READ,nullptr);size_t strings;
 if(!e||elf_getshdrstrndx(e,&strings))return 3;
 for(Elf_Scn*s=nullptr;(s=elf_nextscn(e,s));) {
  GElf_Shdr h;if(!gelf_getshdr(s,&h))return 3;
  if(mode=="short-extent"&&h.sh_type==SHT_SYMTAB) {
   auto*d=elf_getdata(s,nullptr);bool changed=false;
   for(size_t k=0;k<h.sh_size/h.sh_entsize;++k){GElf_Sym sym;if(!gelf_getsym(d,k,&sym))return 3;
    if(std::string(elf_strptr(e,h.sh_link,sym.st_name))=="word_cell") {if(sym.st_size!=24)return 3;sym.st_size=23;if(!gelf_update_sym(d,k,&sym))return 3;changed=true;}}
   if(!changed)return 3;
  }
  if(!(h.sh_flags&SHF_ALLOC)||h.sh_flags&(SHF_EXECINSTR|SHF_TLS)||!h.sh_size)continue;
  if(btf__add_datasec(b,elf_strptr(e,strings,h.sh_name),h.sh_size)<0)return 3;
 }
 if(mode=="short-extent"){elf_flagelf(e,ELF_C_SET,ELF_F_LAYOUT);if(elf_update(e,ELF_C_WRITE)<0)return 3;}
 elf_end(e);close(fd);unsigned size;auto*data=btf__raw_data(b,&size);auto*f=fopen(argv[3],"wb");return !f||fwrite(data,1,size,f)!=size||fclose(f)?3:0;
}
