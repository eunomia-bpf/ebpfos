// SPDX-License-Identifier: GPL-2.0-only
// Discover existing native entry trace sites for the register-compatible set.
#include "../btf_image.h"
#include "native_entry_abi.h"
#include "native_entry_slots.h"
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/raw_ostream.h>
#include <gelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <map>
#include <set>
#include <functional>
#include <memory>
using namespace llvm;
struct Symbol {GElf_Sym value;GElf_Shdr section;};
// Keep the two actual emitted contracts beside a refusal. An argument ordinal
// alone cannot distinguish a stronger object precondition from a representation
// mismatch; the linking decision itself remains entryTypeRefusal's decision.
static json::Array contractType(const btf *types,unsigned id) {
 json::Array chain;
 for(unsigned depth=0;depth<16;++depth){
  if(!id){chain.push_back(json::Object{{"id",0},{"kind","void"}});break;}
  const auto *type=btf__type_by_id(types,id);if(!type)break;
  json::Object row{{"id",int64_t(id)},{"kind",int(btf_kind(type))},
    {"name",btf__name_by_offset(types,type->name_off)},
    {"bytes",int64_t(btf__resolve_size(types,id))}};
  bool qualifier=btf_is_typedef(type)||btf_is_mod(type)||btf_is_type_tag(type);
  bool pointer=btf_is_ptr(type);
  if(btf_is_struct(type)||btf_is_union(type)) {
   json::Array members;
   for(unsigned i=0;i<btf_vlen(type);++i){auto &m=btf_members(type)[i];
    members.push_back(json::Object{{"name",btf__name_by_offset(types,m.name_off)},
      {"type",int64_t(m.type)},{"bit_offset",int64_t(btf_member_bit_offset(type,i))},
      {"bit_size",int64_t(btf_member_bitfield_size(type,i))}});}
   row["members"]=std::move(members);
  }
  chain.push_back(std::move(row));if(!qualifier&&!pointer)break;id=type->type;
 }
 return chain;
}
int main(int argc,char**argv) {
 if(argc!=3 && argc!=4){errs()<<"usage: entry-points VMLINUX ABI_REPORT.json [COMPILED_ELF]\n";return 2;}
 auto buffer=MemoryBuffer::getFile(argv[2]);if(!buffer)return 3;
 auto parsed=json::parse((*buffer)->getBuffer());if(!parsed)return 3;
 auto *object=parsed->getAsObject();auto *functions=object?object->getArray("functions"):nullptr;if(!functions)return 3;
 std::set<std::string> selected;std::map<std::string,bool> pure;
 for(auto &item:*functions){auto *row=item.getAsObject();if(row && row->getString("status")=="compatible"){auto name=row->getString("function");if(!name)return 3;selected.insert(name->str());pure[name->str()]=row->getBoolean("pure").value_or(false);}}
 ebpfos::BTF image(argv[1]);if(!image.data || elf_version(EV_CURRENT)==EV_NONE)return 4;
 std::unique_ptr<ebpfos::BTF> compiled;
 if(argc==4){compiled=std::make_unique<ebpfos::BTF>(argv[3]);if(!compiled->data)return 4;}
 int fd=open(argv[1],O_RDONLY);Elf *elf=fd<0?nullptr:elf_begin(fd,ELF_C_READ,nullptr);if(!elf)return 4;
 size_t strings=0;if(elf_getshdrstrndx(elf,&strings))return 4;
 std::map<std::string,std::vector<Symbol>> symbols;Elf_Scn *scn=nullptr;
 while((scn=elf_nextscn(elf,scn))){GElf_Shdr sh;gelf_getshdr(scn,&sh);if(sh.sh_type!=SHT_SYMTAB)continue;
  auto *data=elf_getdata(scn,nullptr);
  for(size_t i=0;i<sh.sh_size/sh.sh_entsize;i++){GElf_Sym sym;gelf_getsym(data,i,&sym);if(!sym.st_value || sym.st_shndx>=SHN_LORESERVE)continue;
   const char *name=elf_strptr(elf,sh.sh_link,sym.st_name);if(!name || !*name)continue;GElf_Shdr section;gelf_getshdr(elf_getscn(elf,sym.st_shndx),&section);
   symbols[name].push_back({sym,section});
  }
 }
 std::set<uint64_t> sites;
 auto start=symbols.find("__start_mcount_loc"),end=symbols.find("__stop_mcount_loc");
 if(start==symbols.end() || end==symbols.end() || start->second.size()!=1 || end->second.size()!=1)return 5;
 uint64_t begin=start->second[0].value.st_value,limit=end->second[0].value.st_value;
 if(limit<begin || (limit-begin)%8)return 5;
 scn=nullptr;
 while((scn=elf_nextscn(elf,scn))){GElf_Shdr sh;gelf_getshdr(scn,&sh);
  if(sh.sh_type!=SHT_PROGBITS || begin<sh.sh_addr || limit>sh.sh_addr+sh.sh_size)continue;
  auto *data=elf_getdata(scn,nullptr);if(!data || limit-sh.sh_addr>data->d_size)return 5;
  for(uint64_t i=begin-sh.sh_addr;i<limit-sh.sh_addr;i+=8){uint64_t ip;memcpy(&ip,(char*)data->d_buf+i,8);sites.insert(ip);}
 }
 std::map<std::string,std::vector<ebpfos::component_link::NativeEntryGlobal>> globals;
 for(auto &[name,values]:symbols)
  for(auto &value:values)globals[name].push_back({value.value.st_value,value.value.st_size});
 std::set<uint64_t> reserved;
 uint64_t rodataStart=0,rodataEnd=0;
 auto roStart=symbols.find("__start_rodata"),roEnd=symbols.find("__end_rodata");
 if(roStart!=symbols.end() && roEnd!=symbols.end() && roStart->second.size()==1 && roEnd->second.size()==1){
  rodataStart=roStart->second[0].value.st_value;rodataEnd=roEnd->second[0].value.st_value;
 }
 try {
  reserved=ebpfos::component_link::reservedNativeEntries(globals,
   [&](uint64_t address,void *destination,uint64_t bytes,ebpfos::component_link::NativeEntryRegion region){
    Elf_Scn *section=nullptr;
    while((section=elf_nextscn(elf,section))){GElf_Shdr sh;gelf_getshdr(section,&sh);
     // Kernel output .rodata can inherit SHF_WRITE from a merged input.
     // Linux protects this symbol-delimited range in mark_rodata_ro().
     bool protectedConstant=region==ebpfos::component_link::NativeEntryRegion::Constant &&
       rodataStart<rodataEnd && address>=rodataStart && address<=rodataEnd && bytes<=rodataEnd-address;
     if(sh.sh_type!=SHT_PROGBITS || !(sh.sh_flags&SHF_ALLOC) || ((sh.sh_flags&SHF_WRITE) && !protectedConstant) ||
        (region==ebpfos::component_link::NativeEntryRegion::Text && !(sh.sh_flags&SHF_EXECINSTR)) ||
        address<sh.sh_addr || address-sh.sh_addr>sh.sh_size || bytes>sh.sh_size-(address-sh.sh_addr))continue;
     auto *data=elf_getdata(section,nullptr);uint64_t offset=address-sh.sh_addr;
     if(!data || offset>data->d_size || bytes>data->d_size-offset)return false;
     if(destination)memcpy(destination,(char*)data->d_buf+offset,bytes);
     return true;
    }
    return false;
   });
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 5;}
 if(sites.empty() && reserved.empty()){errs()<<"no retained native entry sites\n";return 5;}
 auto textBegin=symbols.find("_stext"),textEnd=symbols.find("_etext");
 if(textBegin==symbols.end() || textEnd==symbols.end() || textBegin->second.size()!=1 || textEnd->second.size()!=1)return 5;
 uint64_t textStart=textBegin->second[0].value.st_value,textLimit=textEnd->second[0].value.st_value;
 json::Array entries,refused;
 for(auto &name:selected){auto f=image.find(BTF_KIND_FUNC,name);auto symbol=symbols.find(name);
  json::Object row{{"function",name}};
  if(f.size()!=1 || symbol==symbols.end() || symbol->second.size()!=1){row["status"]="native_symbol";refused.push_back(std::move(row));continue;}
  // Type and text-site obligations are independent. A first type refusal
  // must not hide a missing patch site: repairing its context contract alone
  // cannot make a notrace callback publishable. Keep the historical primary
  // status and acceptance decision, but report every cold obligation.
  json::Array obligations;
  auto refuse=[&](std::string reason){obligations.push_back(std::move(reason));};
  // Mirror the existing native replacement interface before advertising a
  // cold-link candidate. Matching pointer prototypes alone does not make
  // pointer results supported by BPF_TRACE_REPLACE.
  const auto *prototype=image.type(image.type(f[0])->type);
  auto *result=prototype->type?image.type(image.strip(prototype->type)):nullptr;
  unsigned recordResult=ebpfos::component_link::singleScalarRecordBits(image.data,prototype->type);
  bool result2=false;
  if(compiled) {
   auto ids=compiled->find(BTF_KIND_FUNC,name);
   if(ids.size()==1) {
    auto *cp=compiled->type(compiled->type(ids[0])->type);
    result2=ebpfos::component_link::nativeResult2Register(image.data,prototype->type,compiled->data,cp->type,ids[0]);
   }
  }
  if(prototype->type && !result2 && !recordResult && (!result || !(btf_is_int(result)||btf_is_enum(result)||btf_is_enum64(result)) ||
     !result->size || result->size>8))
   refuse("replacement_result_not_scalar_or_void");
  if(compiled){
   auto functions=compiled->find(BTF_KIND_FUNC,name);
   auto reason=functions.size()==1?ebpfos::component_link::entryTypeRefusal(image.data,f[0],compiled->data,functions[0]):"function";
   if(!reason.empty()){
    refuse("emitted_native_contract_"+reason);
    if(functions.size()==1){
     auto *emitted=compiled->type(compiled->type(functions[0])->type);
     unsigned index=0;StringRef detail=reason;
     bool argument=detail.consume_front("argument_")&&!detail.getAsInteger(10,index);
     if(emitted&&btf_is_func_proto(emitted)&&(reason=="result"||
        (argument&&index<btf_vlen(prototype)&&index<btf_vlen(emitted))))
      row["contract_difference"]=json::Object{{"position",reason},
       {"native",contractType(image.data,argument?btf_params(prototype)[index].type:prototype->type)},
       {"compiled",contractType(compiled->data,argument?btf_params(emitted)[index].type:emitted->type)}};
    }
   }
  }
  const auto &sym=symbol->second[0].value;
  row["entry_address"]=int64_t(sym.st_value);
  auto site=sites.lower_bound(sym.st_value);
  // Mirror stock x86 ftrace: records beyond ENDBR are disabled. L1
  // consults the checked reservation when no usable ftrace record exists.
  bool hasTrace=site!=sites.end() && *site>=sym.st_value &&
    *site-sym.st_value<sym.st_size && *site-sym.st_value<=4;
  bool hasReservation=!hasTrace && reserved.count(sym.st_value+4);
  if(sym.st_value<textStart || sym.st_value>=textLimit)refuse("outside_live_core_text");
  else if(hasReservation && sym.st_size>=9){row["trace_address"]=int64_t(sym.st_value+4);row["entry_site_kind"]="reserved_instruction";}
  else if(!hasTrace)refuse("no_entry_trace_site");
  else row["trace_address"]=int64_t(*site);
  if(!obligations.empty()) {
   row["status"]=obligations.front().getAsString()->str();
   row["obligations"]=std::move(obligations);
   refused.push_back(std::move(row));continue;
  }
  bool scalar=true;json::Array widths;
  for(unsigned i=0;i<btf_vlen(prototype);++i){auto *type=image.type(image.strip(btf_params(prototype)[i].type));
   bool numeric=type && (btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type));widths.push_back(numeric?int(type->size*8):0);scalar&=numeric;}
  bool numericResult=result && (btf_is_int(result)||btf_is_enum(result)||btf_is_enum64(result));
  row["argument_bits"]=std::move(widths);row["result_bits"]=numericResult?int(result->size*8):int(recordResult);
  row["scalar_differential"]=pure[name]&&scalar&&(!prototype->type||numericResult);
  row["native_btf_id"]=int(f[0]);row["entry_address"]=int64_t(sym.st_value);row["trace_address"]=int64_t(hasReservation?sym.st_value+4:*site);row["status"]="prepared";entries.push_back(std::move(row));
 }
 outs()<<json::Value(json::Object{{"selected",int(selected.size())},{"entries",std::move(entries)},{"refused",std::move(refused)}})<<'\n';elf_end(elf);close(fd);return 0;
}
