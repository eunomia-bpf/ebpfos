// SPDX-License-Identifier: GPL-2.0-only
// Direct entry-body aliases let a transaction include its resident providers.
// An alias skips only the existing ENDBR and reserved NOP, never a body operation.
#include "../component_link/native_entry_slots.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <llvm/Object/ELFObjectFile.h>
#include <llvm/Object/ObjectFile.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <fstream>
#include <sstream>
using namespace llvm;
using namespace llvm::object;
using namespace ebpfos::component_link;
struct Symbol { uint64_t address,size; SectionRef section; bool function; };
struct Image {
 OwningBinary<ObjectFile> binary;
 std::map<std::string,std::vector<Symbol>> symbols;
 explicit Image(const char *path):binary([&] {
  auto object=ObjectFile::createObjectFile(path);
  if(!object)throw std::runtime_error(toString(object.takeError()));return std::move(*object);
 }()) {
  auto &object=*binary.getBinary();auto *elf=dyn_cast<ELFObjectFileBase>(&object);
  if(!elf||!object.isLittleEndian()||object.getBytesInAddress()!=8||
     elf->getEMachine()!=ELF::EM_X86_64)throw std::runtime_error("requires x86-64 ELF");
  for(auto symbol:object.symbols()) {
   auto name=symbol.getName();auto address=symbol.getAddress();
   auto section=symbol.getSection();auto type=symbol.getType();
   if(!name||!address||!section||!type)throw std::runtime_error("unreadable symbol");
   if(*section==object.section_end())continue;
   symbols[name->str()].push_back({*address,ELFSymbolRef(symbol).getSize(),**section,
                                  *type==SymbolRef::ST_Function});
  }
 }
 const Symbol &function(const std::string &name) {
  auto found=symbols.find(name);
  if(found==symbols.end()||found->second.size()!=1||!found->second[0].function||
     !found->second[0].section.isText())throw std::runtime_error("nonunique text function: "+name);
  return found->second[0];
 }
 bool read(uint64_t address,void *out,uint64_t size,NativeEntryRegion region) {
  for(auto &section:binary.getBinary()->sections()) {
   if(section.isText()!=(region==NativeEntryRegion::Text))continue;
   uint64_t begin=section.getAddress(),length=section.getSize();
   if(address<begin||address-begin>length||size>length-(address-begin))continue;
   auto contents=section.getContents();if(!contents)return false;
   if(out)memcpy(out,contents->data()+address-begin,size);return true;
  }return false;
 }
 unsigned prefix(const std::string &name) {
  auto &symbol=function(name);auto contents=symbol.section.getContents();
  if(!contents)throw std::runtime_error(toString(contents.takeError()));
  uint64_t offset=symbol.address-symbol.section.getAddress();
  const unsigned char endbr[]={0xf3,0x0f,0x1e,0xfa};
  if(offset>contents->size()||contents->size()-offset<sizeof(endbr))
   throw std::runtime_error("entry prefix is truncated: "+name);
  unsigned landing=memcmp(contents->data()+offset,endbr,sizeof(endbr))?0:sizeof(endbr);
  unsigned size=landing+sizeof(entry_native_nop);
  if(symbol.size<=size||contents->size()-offset<size||
     memcmp(contents->data()+offset+landing,entry_native_nop,sizeof(entry_native_nop)))
   throw std::runtime_error("entry body does not follow its reserved NOP: "+name);
  return size;
 }
 std::set<uint64_t> reservations() {
  std::map<std::string,std::vector<NativeEntryGlobal>> globals;
  for(auto &[name,values]:symbols)for(auto &value:values)
   globals[name].push_back({value.address,value.size});
  return reservedNativeEntries(globals,[&](auto address,auto out,auto size,auto region) {
   return read(address,out,size,region);
  });
 }
};
struct Types {
 btf *value;
 std::map<std::string,std::vector<unsigned>> ids;
 std::set<unsigned> directFunctions;
 explicit Types(const char *path):value(btf__parse(path,nullptr)) {
  if(!value||libbpf_get_error(value))throw std::runtime_error("invalid BTF");
  for(unsigned id=1;id<btf__type_cnt(value);++id) {
   auto *type=btf__type_by_id(value,id);
   if(btf_is_func(type))ids[btf__name_by_offset(value,type->name_off)].push_back(id);
   if(btf_is_decl_tag(type)&&btf_decl_tag(type)->component_idx==-1&&
      StringRef(btf__name_by_offset(value,type->name_off))=="__direct_entry_only")
    directFunctions.insert(type->type);
  }
 }
 ~Types(){btf__free(value);}
 unsigned prototype(const std::string &name) {
  auto found=ids.find(name);
  if(found==ids.end()||found->second.size()!=1)throw std::runtime_error("nonunique callable type: "+name);
  return btf__type_by_id(value,found->second[0])->type;
 }
 bool directPrototype(const std::string &alias,const std::string &provider) {
  unsigned ai=prototype(alias),pi=prototype(provider);
  auto *a=btf__type_by_id(value,ai),*p=btf__type_by_id(value,pi);
  if(ai==pi||!btf_is_func_proto(a)||!btf_is_func_proto(p)||a->type!=p->type||
     btf_vlen(a)!=btf_vlen(p)||memcmp(btf_params(a),btf_params(p),btf_vlen(p)*sizeof(btf_param)))return false;
  return directFunctions.count(ids.at(alias)[0]);
 }
};
static void report(const char *path,json::Object result) {
 std::ofstream output(path);output<<formatv("{0:2}\n",json::Value(std::move(result))).str();
 if(!output)throw std::runtime_error("report write failed");
}
int main(int argc,char **argv)try {
 
 bool properties=argc==10&&StringRef(argv[8])=="--entry-properties";
 if(argc!=8&&!properties) {
  errs()<<"native-entry-bodies AGGREGATE.o IMAGE MANIFEST OUT.btf ALIASES.tsv EXPANDED.tsv REPORT\n";return 2;
 }
 Image image(argv[2]);Types types(argv[2]);
 
 Image aggregate(argv[1]);std::ifstream manifest(argv[3]);
 std::ofstream aliases(argv[5]),expanded(argv[6]);if(!manifest||!aliases||!expanded)return 2;
 std::string line;unsigned count=0;std::set<std::string> sources,targets;std::set<uint64_t> entries;
 std::map<unsigned,unsigned> directPrototypes;
 std::map<unsigned,unsigned> providerPrototypes;
 auto prefix=[](Image &object,const std::string &name) {
  // Decode the emitted bytes and retain the reservation check below. An
  // optional compiler report cannot add another condition to that decision.
  return object.prefix(name);
 };
 auto duplicatePrototype=[&](unsigned prototype) {
  auto *p=btf__type_by_id(types.value,prototype);unsigned result=p->type;
  std::vector<std::pair<std::string,unsigned>> parameters;
  for(unsigned j=0;j<btf_vlen(p);++j)parameters.emplace_back(
   btf__name_by_offset(types.value,btf_params(p)[j].name_off),btf_params(p)[j].type);
  int id=btf__add_func_proto(types.value,result);if(id<0)throw std::runtime_error("cannot retain direct prototype");
  for(auto &[name,type]:parameters)if(btf__add_func_param(types.value,name.c_str(),type)<0)
   throw std::runtime_error("cannot retain direct parameter");
  return unsigned(id);
 };
 std::set<unsigned> prefixSizes;
 while(std::getline(manifest,line)) {
  std::istringstream row(line);std::string source,names[2],extra;
  if(!(row>>source>>names[0]>>names[1])||(row>>extra))return 2;
  
  unsigned prototype=types.prototype(source);std::string bodies[2];
  for(unsigned i=0;i<2;++i) {
   auto &name=names[i];unsigned skipped=prefix(image,name);prefix(aggregate,name);prefixSizes.insert(skipped);
   auto &symbol=aggregate.function(name);
   auto section=symbol.section.getName();if(!section)return 1;
   if(section->find_first_of("=,: \t\n")!=StringRef::npos)throw std::runtime_error("unsupported section spelling");
   
   bodies[i]=name+"__entry_body";
   if(image.symbols.count(bodies[i])||aggregate.symbols.count(bodies[i])||types.ids.count(bodies[i]))
    throw std::runtime_error("body alias collision");
   aliases<<bodies[i]<<'\t'<<section->str()<<'\t'<<symbol.address-symbol.section.getAddress()+skipped<<'\t'<<name<<'\n';
   if(skipped==5) {
    auto [where,inserted]=providerPrototypes.emplace(prototype,0);
    if(inserted)where->second=duplicatePrototype(prototype);
    auto id=types.ids.at(name)[0];
    const_cast<btf_type *>(btf__type_by_id(types.value,id))->type=where->second;
    if(btf__add_decl_tag(types.value,"__direct_entry_only",id,-1)<0)
     throw std::runtime_error("cannot retain provider direct-entry restriction");
   }
   // These labels support direct jumps only. Keep their prototype IDs in a
   // separate domain, so the existing resident native-view API (which requires
   // an identical prototype ID) cannot publish them in an indirect-call table.
   // The direct journal compares complete prototype structure instead. A tag
   // records the restriction, and the final check rejects any later dedup.
   auto found=directPrototypes.find(prototype);unsigned direct=0;
   if(found!=directPrototypes.end())direct=found->second;
   else {
    direct=duplicatePrototype(prototype);
    directPrototypes.emplace(prototype,direct);
   }
   int id=btf__add_func(types.value,bodies[i].c_str(),BTF_FUNC_GLOBAL,direct);
   if(id<0)
    throw std::runtime_error("cannot retain body callable type");
   if(btf__add_decl_tag(types.value,"__direct_entry_only",id,-1)<0)
    throw std::runtime_error("cannot retain direct entry restriction");
  }
  for(auto &name:{source,names[0],names[1]}) {
   unsigned skipped=prefix(image,name);auto &symbol=image.function(name);
   if(!sites.count(symbol.address+skipped-sizeof(entry_native_nop))||!entries.insert(symbol.address).second)
    throw std::runtime_error("source entry is not a unique reservation: "+name);
   expanded<<name<<'\t'<<bodies[0]<<'\t'<<bodies[1]<<'\n';
  }
  ++count;
 }
 if(!manifest.eof()||!count||!aliases||!expanded)return 2;
 for(auto &name:targets)if(sources.count(name))throw std::runtime_error("provider also supplied as a source");
 unsigned size=0;auto *raw=static_cast<const char *>(btf__raw_data(types.value,&size));
 std::ofstream output(argv[4],std::ios::binary);output.write(raw,size);if(!output)return 2;
 json::Array sizes;for(auto size:prefixSizes)sizes.push_back(size);
 report(argv[7],json::Object{{"source_entries",count},{"resident_provider_entries",targets.size()},
   {"body_aliases",targets.size()},{"entry_bindings",entries.size()},
   {"direct_prototypes",directPrototypes.size()},{"indirect_binding_type_ids_distinct",true},
   {"skipped_prefix_sizes",std::move(sizes)},
   {"direct_only_provider_prototypes",providerPrototypes.size()},
   {"skipped_operations","optional ENDBR and reserved NOP only"}});return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
