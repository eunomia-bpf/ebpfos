// SPDX-License-Identifier: GPL-2.0-only
// Discover existing, read-only, typed Linux function-call cells from BTF/ELF.
#include "../btf_image.h"
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/raw_ostream.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <map>
#include <set>
#include <functional>
using namespace llvm;
struct Symbol {GElf_Sym value;GElf_Shdr section;};
int main(int argc,char**argv) {
 if(argc!=3){errs()<<"usage: call-cells VMLINUX ABI_REPORT.json\n";return 2;}
 auto buffer=MemoryBuffer::getFile(argv[2]);if(!buffer)return 3;
 auto parsed=json::parse((*buffer)->getBuffer());if(!parsed)return 3;
 auto *object=parsed->getAsObject();auto *functions=object?object->getArray("functions"):nullptr;if(!functions)return 3;
 std::set<std::string> selected;
 for(auto &item:*functions){auto *row=item.getAsObject();if(row && row->getString("status")=="compatible"){auto name=row->getString("function");if(!name)return 3;selected.insert(name->str());}}
 ebpfos::BTF image(argv[1]);if(!image.data || elf_version(EV_CURRENT)==EV_NONE)return 4;
 int fd=open(argv[1],O_RDONLY);Elf *elf=fd<0?nullptr:elf_begin(fd,ELF_C_READ,nullptr);if(!elf)return 4;
 size_t strings=0;if(elf_getshdrstrndx(elf,&strings))return 4;
 std::map<std::string,std::vector<Symbol>> symbols;Elf_Scn *scn=nullptr;
 while((scn=elf_nextscn(elf,scn))){GElf_Shdr sh;gelf_getshdr(scn,&sh);if(sh.sh_type!=SHT_SYMTAB)continue;
  auto *data=elf_getdata(scn,nullptr);
  for(size_t i=0;i<sh.sh_size/sh.sh_entsize;i++){GElf_Sym sym;gelf_getsym(data,i,&sym);if(!sym.st_value || !sym.st_size || sym.st_shndx>=SHN_LORESERVE)continue;
   const char *name=elf_strptr(elf,sh.sh_link,sym.st_name);if(!name || !*name)continue;GElf_Shdr section;gelf_getshdr(elf_getscn(elf,sym.st_shndx),&section);
   symbols[name].push_back({sym,section});
  }
 }
 std::map<uint64_t,std::pair<std::string,unsigned>> targets;
 for(auto &name:selected){auto f=image.find(BTF_KIND_FUNC,name);auto s=symbols.find(name);if(f.size()==1 && s!=symbols.end() && s->second.size()==1)targets[s->second[0].value.st_value]={name,f[0]};}
 json::Array cells,refused;unsigned variables=0;
 for(unsigned id=1;id<btf__type_cnt(image.data);++id){auto *var=image.type(id);if(!var || !btf_is_var(var))continue;
  auto name=image.name(id);auto found=symbols.find(name);auto size=btf__resolve_size(image.data,var->type);
  if(found==symbols.end() || found->second.size()!=1 || image.find(BTF_KIND_VAR,name).size()!=1 || size<=0)continue;
  auto symbol=found->second[0];auto sh=symbol.section;
  auto *sectionName=elf_strptr(elf,strings,sh.sh_name);
  // Linux's linker range establishes rodata permissions after boot; an
  // input section can leave SHF_WRITE on the linked ELF section.
  if(!(sh.sh_flags&SHF_ALLOC) || (sh.sh_flags&SHF_EXECINSTR) || !sectionName ||
     StringRef(sectionName)!=".rodata" || sh.sh_type!=SHT_PROGBITS || uint64_t(size)>symbol.value.st_size)continue;
  ++variables;auto *bytes=elf_getdata(elf_getscn(elf,symbol.value.st_shndx),nullptr);if(!bytes)continue;
  uint64_t base=symbol.value.st_value-sh.sh_addr;
  if(base>bytes->d_size || uint64_t(size)>bytes->d_size-base)continue;
  std::set<std::pair<unsigned,uint64_t>> seen;
  std::function<void(unsigned,uint64_t)> visit=[&](unsigned type,uint64_t offset){
   if(!seen.insert({type,offset}).second)return;auto *t=image.type(type);if(!t)return;
   if(btf_is_typedef(t)||btf_is_const(t)||btf_is_volatile(t)||btf_is_restrict(t)||btf_is_type_tag(t)){visit(t->type,offset);return;}
   if(btf_is_ptr(t)){auto *proto=image.type(image.strip(t->type));if(!proto || !btf_is_func_proto(proto) || offset>uint64_t(size) || 8>uint64_t(size)-offset)return;
    uint64_t value;memcpy(&value,(char*)bytes->d_buf+base+offset,8);auto target=targets.find(value);if(target==targets.end())return;
    std::set<std::pair<unsigned,unsigned>> comparisons;bool match=image.sameGraph(t->type,image.type(target->second.second)->type,comparisons);
    json::Object row{{"variable",name},{"variable_btf_id",int(id)},{"offset",int64_t(offset)},
      {"cell_address",int64_t(symbol.value.st_value+offset)},{"function",target->second.first},
      {"native_btf_id",int(target->second.second)},{"prototype_matches",match}};
    if(match)cells.push_back(std::move(row));else refused.push_back(std::move(row));return;
   }
   if(btf_is_struct(t)||btf_is_union(t))for(unsigned i=0;i<btf_vlen(t);i++){
    if(btf_member_bitfield_size(t,i)||btf_member_bit_offset(t,i)%8)continue;
    visit(btf_members(t)[i].type,offset+btf_member_bit_offset(t,i)/8);
   }
   if(btf_is_array(t)){auto *array=btf_array(t);auto stride=btf__resolve_size(image.data,array->type);if(stride<=0)return;
    for(uint64_t i=0;i<array->nelems && offset+i*stride<uint64_t(size);i++)visit(array->type,offset+i*stride);
   }
  };visit(var->type,0);
 }
 outs()<<json::Value(json::Object{{"selected",int(selected.size())},{"read_only_variables",int(variables)},
  {"cells",std::move(cells)},{"refused",std::move(refused)}})<<'\n';elf_end(elf);close(fd);return 0;
}
