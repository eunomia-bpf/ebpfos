// SPDX-License-Identifier: GPL-2.0-only
// Host fixture BTF for test_append_static_vars.py; never loaded or executed.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
#include "diagnostic_native_contracts.h"
struct Object { std::string section; unsigned offset,size; };
static void save(btf *types,const char *path) {
  unsigned n;auto *raw=btf__raw_data(types,&n);FILE *out=fopen(path,"wb");
  if(!out || fwrite(raw,1,n,out)!=n || fclose(out))__builtin_trap();
}
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  if(std::string(argv[2])=="diagnostic") {
    btf *types=btf__new_empty();
    unsigned word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,word);
    for(const char *name:{"reader","reader_alias","caller","read_forward","external"}) {
      unsigned prototype=btf__add_func_proto(types,word);
      btf__add_func_param(types,"pointer",pointer);
      btf__add_func(types,name,BTF_FUNC_GLOBAL,prototype);
    }
    save(types,argv[3]);btf__free(types);
    if(diagnosticNativeContracts(argv[1],argv[3]))return 10;
    types=btf__parse(argv[3],nullptr);std::map<std::string,std::vector<std::string>> tags;
    for(unsigned id=1;id<btf__type_cnt(types);++id) {
      auto *tag=btf__type_by_id(types,id);if(!btf_is_decl_tag(tag))continue;
      auto *owner=btf__type_by_id(types,tag->type);
      tags[btf__name_by_offset(types,owner->name_off)].push_back(btf__name_by_offset(types,tag->name_off));
    }
    auto has=[&](const char *name,const char *tag) {
      auto &values=tags[name];return std::find(values.begin(),values.end(),tag)!=values.end();
    };
    bool valid=has("reader","ablation:direct-contract") &&
      has("reader","ablation:arg:bytes:32") &&
      has("reader_alias","ablation:direct-contract") &&
      has("reader_alias","ablation:arg:bytes:32") &&
      has("caller","ablation:direct-contract") &&
      !has("caller","ablation:arg:bytes:32") &&
      has("read_forward","ablation:direct-contract") &&
      !has("read_forward","ablation:arg:readonly") && tags["external"].empty();
    btf__free(types);return valid?0:11;
  }

  elf_version(EV_CURRENT);int fd=open(argv[1],O_RDONLY);Elf *elf=elf_begin(fd,ELF_C_READ,nullptr);
  size_t strings;if(!elf || elf_getshdrstrndx(elf,&strings))return 3;
  std::map<std::string,Object> objects;std::map<std::string,unsigned> areas;
  Elf_Scn *scn=nullptr;
  while((scn=elf_nextscn(elf,scn))) {
    GElf_Shdr h;gelf_getshdr(scn,&h);
    if(h.sh_type!=SHT_SYMTAB)continue;
    auto *data=elf_getdata(scn,nullptr);
    for(unsigned i=0;i<h.sh_size/h.sh_entsize;++i) {
      GElf_Sym sym;gelf_getsym(data,i,&sym);
      if(GELF_ST_TYPE(sym.st_info)!=STT_OBJECT || !sym.st_size || sym.st_shndx>=SHN_LORESERVE)continue;
      GElf_Shdr area;gelf_getshdr(elf_getscn(elf,sym.st_shndx),&area);
      std::string name=elf_strptr(elf,h.sh_link,sym.st_name),section=elf_strptr(elf,strings,area.sh_name);
      objects[name]={section,unsigned(sym.st_value-area.sh_addr),unsigned(sym.st_size)};areas[section]=area.sh_size;
    }
  }
  std::string mode=argv[2];bool duplicate=mode.rfind("ambiguous-",0)==0;
  if(mode=="check-live") {
    btf *types=btf__parse(argv[3],nullptr);
    if(libbpf_get_error(types))return 4;
    for(unsigned id=1;id<btf__type_cnt(types);++id) {
      auto *type=btf__type_by_id(types,id);if(!btf_is_datasec(type))continue;
      std::string section=btf__name_by_offset(types,type->name_off);
      if(type->size!=areas.at(section))return 5;
      for(unsigned k=0;k<btf_vlen(type);++k) {
        auto c=btf_var_secinfos(type)[k];auto *var=btf__type_by_id(types,c.type);
        auto o=objects.at(btf__name_by_offset(types,var->name_off));
        if(o.section!=section || o.offset!=c.offset || o.size!=c.size ||
            btf__resolve_size(types,var->type)!=c.size)return 6;
      }
    }
    btf__free(types);elf_end(elf);close(fd);return 0;
  }
  bool rebase=mode.rfind("rebase-",0)==0;
  for(bool fresh:{false,true}) {
    btf *types=btf__new_empty();
    unsigned word=btf__add_int(types,"word",8,fresh && mode=="different-graph" ? BTF_INT_SIGNED:0);
    unsigned byte=btf__add_int(types,"byte",1,0);
    unsigned rec=btf__add_struct(types,"object",8);btf__add_field(types,"value",word,0,0);
    unsigned ptr=btf__add_ptr(types,rec),array=btf__add_array(types,word,byte,8);
    unsigned records=btf__add_array(types,word,rec,1);
    unsigned qual=btf__add_const(types,word);
    if(!fresh && duplicate) {btf__add_struct(types,"object",8);btf__add_field(types,"value",word,0,0);}
    if(fresh && mode=="type-contract")btf__add_decl_tag(types,"not-the-old-contract",word,-1);
    std::map<std::string,std::vector<btf_var_secinfo>> cells;
    std::vector<std::pair<std::string,unsigned>> selected;
    if(mode=="poc")selected={{"scalar",word},{"record",rec},{"pointer",ptr},{"array",array},{"flag",byte},{"qualified",qual}};
    else if(mode=="ambiguous-pointer")selected={{"pointer",ptr}};
    else if(mode=="ambiguous-array")selected={{"records",records}};
    else selected={{duplicate?"record":"scalar",duplicate?rec:word}};
    if(rebase) {
      std::string target=mode.substr(7);
      std::map<std::string,unsigned> values={{"scalar",word},{"record",rec},
          {"pointer",ptr},{"array",array},{"flag",byte},{"qualified",qual}};
      selected={{target,values.at(target)}};
      if(!fresh)selected={{target=="scalar"?"record":"scalar",target=="scalar"?rec:word}};
    }
    if(fresh || rebase || mode=="existing" || mode=="overlap")for(auto [name,value]:selected) {
      auto o=objects.at(name);
      if(fresh && mode=="wrong-offset")++o.offset;
      if(fresh && mode=="wrong-extent")--o.size;
      if(fresh && mode=="wrong-section")o.section=".data";
      if(fresh && mode=="init-storage")o.section=".init.data";
      if(fresh && mode=="missing-symbol")name="absent";
      if(!fresh && mode=="overlap")name="occupied";
      if(!fresh && rebase)++o.offset;
      unsigned var=btf__add_var(types,name.c_str(),mode=="external"?BTF_VAR_GLOBAL_ALLOCATED:BTF_VAR_STATIC,value);
      if(fresh && mode=="variable-contract")btf__add_decl_tag(types,"variable-contract",var,-1);
      cells[o.section].push_back({var,o.offset,o.size});
    }
    for(auto [section,size]:areas) {
      if(rebase)size=fresh?size+128:1;
      btf__add_datasec(types,section.c_str(),size);
      for(auto c:cells[section])btf__add_datasec_var_info(types,c.type,c.offset,c.size);
    }
    save(types,argv[fresh?4:3]);btf__free(types);
  }
  elf_end(elf);close(fd);return 0;
}
