// SPDX-License-Identifier: GPL-2.0-only
// Host BTF vocabulary and exact ELF coordinates; no kernel execution.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
struct Allocation {std::string section;unsigned offset,size;};
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);
  size_t strings;if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
  std::map<std::string,Allocation> objects;std::map<std::string,unsigned> areas;
  Elf_Scn *scn=nullptr;
  while((scn=elf_nextscn(elf,scn))) {
    GElf_Shdr h;gelf_getshdr(scn,&h);if(h.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(scn,nullptr);
    for(unsigned i=0;i<h.sh_size/h.sh_entsize;++i) {
      GElf_Sym sym;gelf_getsym(data,i,&sym);
      if(GELF_ST_TYPE(sym.st_info)!=STT_OBJECT || !sym.st_size || sym.st_shndx>=SHN_LORESERVE)continue;
      GElf_Shdr area;gelf_getshdr(elf_getscn(elf,sym.st_shndx),&area);
      std::string name=elf_strptr(elf,h.sh_link,sym.st_name),section=elf_strptr(elf,strings,area.sh_name);
      objects[name]={section,unsigned(sym.st_value-area.sh_addr),unsigned(sym.st_size)};areas[section]=area.sh_size;
    }
  }
  std::string mode=argv[2];
  for(bool fresh:{false,true}) {
    btf *types=btf__new_empty();
    unsigned word=btf__add_int(types,"unsigned long",8,0);
    unsigned integer=btf__add_int(types,"unsigned int",4,0);
    unsigned byte=btf__add_int(types,"unsigned char",1,0);
    unsigned signedWord=btf__add_int(types,"long",8,BTF_INT_SIGNED);
    unsigned pointer=btf__add_ptr(types,word);
    unsigned header=btf__add_struct(types,"header",8);btf__add_field(types,"count",word,0,0);
    if(!fresh) {btf__add_struct(types,"header",8);btf__add_field(types,"count",word,0,0);}
    std::vector<std::pair<std::string,unsigned>> variables;
    for(auto name:{"one","two","four","narrow","signed_tail","nested"}) {
      unsigned element=std::string(name)=="narrow"?integer:std::string(name)=="signed_tail"?signedWord:word;
      if(fresh && mode=="pointer-tail")element=pointer;
      unsigned tail=btf__add_array(types,integer,element,mode=="fixed-tail"?1:0);
      unsigned rec=btf__add_struct(types,(std::string("record_")+name).c_str(),mode=="fixed-tail"?16:8);
      btf__add_field(types,std::string(name)=="nested"?"head":"count",std::string(name)=="nested"?header:mode=="prefix-type"?signedWord:word,0,0);
      if(!fresh && mode=="ambiguous-root" && std::string(name)=="nested") {btf__add_struct(types,"record_nested",8);btf__add_field(types,"head",header,0,0);btf__add_field(types,"tail",tail,64,0);}
      btf__add_field(types,"tail",tail,mode=="misplaced-tail"?0:64,0);
      variables.push_back({name,rec});
    }
    std::map<std::string,std::vector<btf_var_secinfo>> cells;
    if(fresh)for(auto [name,type]:variables) {
      auto object=objects.at(name);
      if(mode=="wrong-offset")++object.offset;
      if(mode=="wrong-extent")--object.size;
      if(mode=="wrong-section")object.section=".rodata";
      if(mode=="init-storage")object.section=".init.data";
      unsigned linkage=mode=="extern"?BTF_VAR_GLOBAL_EXTERN:name=="one"?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED;
      unsigned var=btf__add_var(types,name.c_str(),linkage,type);
      if(mode=="variable-contract")btf__add_decl_tag(types,"contract",var,-1);
      cells[object.section].push_back({var,object.offset,object.size});
    }
    for(auto [section,size]:areas) {
      btf__add_datasec(types,section.c_str(),size);
      for(auto c:cells[section])btf__add_datasec_var_info(types,c.type,c.offset,c.size);
    }
    unsigned n;auto *raw=btf__raw_data(types,&n);FILE *out=fopen(argv[fresh?4:3],"wb");
    if(!out || fwrite(raw,1,n,out)!=n || fclose(out))return 4;
    btf__free(types);
  }
  elf_end(elf);close(fd);return 0;
}
