// SPDX-License-Identifier: GPL-2.0-only
// Retain direct-call and hardware-event dependencies introduced by compilation.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <elf.h>
#include <gelf.h>
#include <libelf.h>
#include <zlib.h>
#include <cstring>
#include <fstream>
#include <filesystem>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

struct Calls { std::set<std::string> all,native; };

static Calls calls(const std::string &path) {
  // gzopen also reads uncompressed files; canonical inputs are never copied.
  gzFile input=gzopen(path.c_str(),"rb");
  if(!input)throw std::runtime_error("cannot open object: "+path);
  std::vector<char> bytes;char buffer[32768];int n;
  while((n=gzread(input,buffer,sizeof(buffer)))>0)bytes.insert(bytes.end(),buffer,buffer+n);
  int error=gzclose(input);
  if(n<0 || error!=Z_OK)throw std::runtime_error("cannot read object: "+path);
  Elf *elf=elf_memory(bytes.data(),bytes.size());
  if(!elf)throw std::runtime_error("invalid ELF object: "+path);
  struct End {Elf *value;~End(){elf_end(value);}} end{elf};
  GElf_Ehdr header;
  if(!gelf_getehdr(elf,&header) || header.e_machine!=EM_BPF || header.e_type!=ET_REL)
    throw std::runtime_error("expected relocatable BPF object: "+path);
  Calls result;auto &targets=result.all;
  std::set<std::string> kfuncs;
  size_t names;
  if(elf_getshdrstrndx(elf,&names))throw std::runtime_error("invalid section names");
  Elf_Scn *section=nullptr;
  while((section=elf_nextscn(elf,section))) {
    GElf_Shdr relocation;
    if(!gelf_getshdr(section,&relocation))throw std::runtime_error("invalid ELF section");
    auto *sectionName=elf_strptr(elf,names,relocation.sh_name);
    if(sectionName && !std::strcmp(sectionName,".ebpfos.exceptions")) {
      // Instruction lowering adds event-entry dependencies, rather than a
      // direct BPF call. Their code still belongs in the measured closure.
      auto *data=elf_getdata(section,nullptr);
      if(!data || !data->d_size)throw std::runtime_error("empty exception entries");
      std::string entries(static_cast<char *>(data->d_buf),data->d_size);
      if(entries.back()!='\0')throw std::runtime_error("unterminated exception entries");
      bool named=false;
      // Each source module emits its own terminated string. LLVM linking
      // concatenates those records, with possible NUL alignment padding.
      for(size_t record=0;record<entries.size();) {
        size_t limit=entries.find('\0',record),begin=record,end;
        while((end=entries.find('\n',begin))!=std::string::npos && end<limit) {
          auto name=entries.substr(begin,end-begin);
          if(name.empty() || name.find_first_of("\t\r,\0",0,4)!=std::string::npos)
            throw std::runtime_error("invalid exception entry name");
          targets.insert(name);named=true;begin=end+1;
        }
        if(begin!=limit)throw std::runtime_error("partial exception entry");
        record=limit+1;
      }
      if(!named)throw std::runtime_error("empty exception entries");
    }
    if(sectionName && !std::strcmp(sectionName,".BTF")) {
      auto *data=elf_getdata(section,nullptr);
      if(!data || !data->d_buf || data->d_size>UINT32_MAX)
        throw std::runtime_error("invalid object BTF section");
      auto *types=btf__new(data->d_buf,data->d_size);
      if(!types || libbpf_get_error(types))throw std::runtime_error("invalid object BTF");
      struct Free {btf *value;~Free(){btf__free(value);}} free{types};
      for(unsigned id=1;id<btf__type_cnt(types);++id) {
        auto *type=btf__type_by_id(types,id);
        if(!btf_is_datasec(type) || std::strcmp(btf__name_by_offset(types,type->name_off),".ksyms"))continue;
        // The compiler's existing .ksyms FUNC records describe kfunc imports.
        // Data symbols and unused declarations are not callable graph edges.
        auto *entries=btf_var_secinfos(type);
        for(unsigned i=0;i<btf_vlen(type);++i) {
          auto *function=btf__type_by_id(types,entries[i].type);
          if(!function || !btf_is_func(function) || btf_vlen(function)!=BTF_FUNC_EXTERN)continue;
          auto *name=btf__name_by_offset(types,function->name_off);
          if(!name || !*name || std::strpbrk(name,"\t\r\n,"))
            throw std::runtime_error("invalid native call symbol name");
          kfuncs.insert(name);
        }
      }
    }
    if(relocation.sh_type!=SHT_REL && relocation.sh_type!=SHT_RELA)continue;
    auto *codeSection=elf_getscn(elf,relocation.sh_info);
    auto *symbolSection=elf_getscn(elf,relocation.sh_link);
    GElf_Shdr code,symbols;
    if(!codeSection || !symbolSection || !gelf_getshdr(codeSection,&code) ||
       !gelf_getshdr(symbolSection,&symbols))throw std::runtime_error("invalid relocation sections");
    if(!(code.sh_flags&SHF_EXECINSTR))continue;
    auto *entries=elf_getdata(section,nullptr),*table=elf_getdata(symbolSection,nullptr);
    auto *instructions=elf_getdata(codeSection,nullptr);
    if(!entries || !table || !instructions || !relocation.sh_entsize)
      throw std::runtime_error("invalid relocation contents");
    for(size_t i=0;i<relocation.sh_size/relocation.sh_entsize;++i) {
      GElf_Addr offset;GElf_Xword info;
      if(relocation.sh_type==SHT_REL) {
        GElf_Rel row;if(!gelf_getrel(entries,i,&row))throw std::runtime_error("invalid REL row");
        offset=row.r_offset;info=row.r_info;
      } else {
        GElf_Rela row;if(!gelf_getrela(entries,i,&row))throw std::runtime_error("invalid RELA row");
        offset=row.r_offset;info=row.r_info;
      }
      // R_BPF_64_32 is the direct-call relocation. Debug/data relocations
      // and function values do not acquire guessed call edges here.
      if(GELF_R_TYPE(info)!=R_BPF_64_32)continue;
      if(offset>instructions->d_size || instructions->d_size-offset<8 ||
         static_cast<unsigned char *>(instructions->d_buf)[offset]!=0x85)
        throw std::runtime_error("direct-call relocation does not name a BPF call");
      GElf_Sym symbol;
      if(!gelf_getsym(table,GELF_R_SYM(info),&symbol))throw std::runtime_error("invalid call symbol");
      // Calls to local compiled helpers are already in this object. Only
      // unresolved direct targets require another real source definition.
      if(symbol.st_shndx!=SHN_UNDEF)continue;
      auto *name=elf_strptr(elf,symbols.sh_link,symbol.st_name);
      if(!name || !*name || std::strpbrk(name,"\t\r\n,"))
        throw std::runtime_error("invalid call symbol name");
      targets.insert(name);
    }
  }
  for(auto &target:targets)if(kfuncs.count(target))result.native.insert(target);
  return result;
}

int main(int argc,char **argv) {
  if(argc!=3){std::cerr<<"usage: compiled_calls OBJECTS_TSV CALLS_TSV\n";return 2;}
  try {
    if(elf_version(EV_CURRENT)==EV_NONE)throw std::runtime_error("libelf initialization failed");
    std::ifstream input(argv[1]);std::ofstream output(argv[2]);
    if(!input || !output)throw std::runtime_error("cannot open call tables");
    output<<"id\tcallees\tnative_callees\n";
    std::string line;
    while(std::getline(input,line)) {
      auto at=line.find('\t');
      if(at==std::string::npos || at==0 || at+1==line.size())throw std::runtime_error("invalid object row");
      auto id=line.substr(0,at);
      if(id.find_first_not_of("0123456789")!=std::string::npos)throw std::runtime_error("invalid object ID");
      std::filesystem::path path=line.substr(at+1);
      if(path.is_relative())path=std::filesystem::path(argv[1]).parent_path()/path;
      auto targets=calls(path.string());output<<id<<'\t';
      bool first=true;for(auto &target:targets.all){if(!first)output<<',';output<<target;first=false;}
      output<<'\t';first=true;for(auto &target:targets.native){if(!first)output<<',';output<<target;first=false;}
      output<<'\n';
    }
    if(!input.eof() || !output)throw std::runtime_error("call table I/O failed");
    return 0;
  } catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
}
