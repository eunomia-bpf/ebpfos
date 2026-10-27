// SPDX-License-Identifier: GPL-2.0-only
// Cold descriptors from the actual fixed-address ELF, BTF and source layouts.
#include "nominal_population.h"
#include "../native_set/native_data.h"
#include "../native_set/source_static_variables.h"
#include "llvm/Object/ELFObjectFile.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <sstream>
using namespace llvm;
struct Symbol {uint64_t address,size;unsigned type;std::string section;};
struct Image {
 std::map<std::string,std::vector<Symbol>> symbols;
 std::unique_ptr<btf,decltype(&btf__free)> types{nullptr,btf__free};
 std::map<std::string,std::vector<unsigned>> functions;
 explicit Image(const char *name) {
  auto binary=object::ObjectFile::createObjectFile(name);if(!binary)throw std::runtime_error(toString(binary.takeError()));
  auto *elf=dyn_cast<object::ELFObjectFileBase>(binary->getBinary());
  if(!elf||elf->getEType()!=ELF::ET_EXEC||elf->getEMachine()!=ELF::EM_X86_64||!elf->isLittleEndian())throw std::runtime_error("fixed x86-64 image required");
  for(auto symbol:elf->symbols()) {
   auto label=symbol.getName();auto section=symbol.getSection();auto address=symbol.getAddress();
   if(!label||!section||!address)throw std::runtime_error("invalid ELF symbol");
   if(*section==elf->section_end())continue;
   auto area=(**section).getName();if(!area)throw std::runtime_error("invalid ELF section");
   object::ELFSymbolRef native(symbol);symbols[label->str()].push_back({*address,native.getSize(),native.getELFType(),area->str()});
  }
  auto *parsed=btf__parse(name,nullptr);if(!parsed||libbpf_get_error(parsed))throw std::runtime_error("invalid image BTF");types.reset(parsed);
  for(unsigned id=1;id<btf__type_cnt(types.get());++id) {
   auto *type=btf__type_by_id(types.get(),id);
   if(btf_is_func(type))functions[btf__name_by_offset(types.get(),type->name_off)].push_back(id);
  }
 }
 const Symbol &symbol(const std::string &name,unsigned kind) {
  auto &entries=symbols[name];if(entries.size()!=1||entries[0].type!=kind||!entries[0].size)throw std::runtime_error("nonunique ELF allocation: "+name);return entries[0];
 }
 unsigned function(const std::string &name) {
  auto &ids=functions[name];if(ids.size()!=1)throw std::runtime_error("nonunique callable BTF: "+name);return ids.front();
 }
 uint64_t entry(const std::string &name) {
  auto &entries=symbols[name];if(entries.size()!=1||entries[0].type!=ELF::STT_FUNC)throw std::runtime_error("nonunique entry address: "+name);return entries[0].address;
 }
};
static json::Object readJSON(const char *name) {
 auto bytes=MemoryBuffer::getFile(name);if(!bytes)throw std::runtime_error("JSON unavailable");
 auto value=json::parse((*bytes)->getBuffer());if(!value)throw std::runtime_error(toString(value.takeError()));
 auto *object=value->getAsObject();if(!object)throw std::runtime_error("JSON object required");return std::move(*object);
}
static std::string hex(uint64_t value) {std::ostringstream out;out<<"0x"<<std::hex<<value<<"UL";return out.str();}
int main(int argc,char **argv)try {
 if(argc!=9){errs()<<"epoch-metadata OLD.bc NEW.bc PACKAGE.json IMAGE MANIFEST.tsv HEADER.h REPORT.json oracle|epoch\n";return 2;}
 bool oracle=StringRef(argv[8])=="oracle";if(!oracle&&StringRef(argv[8])!="epoch")throw std::runtime_error("select oracle or epoch");
 LLVMContext context;SMDiagnostic diagnostic;auto old=parseIRFile(argv[1],diagnostic,context),next=parseIRFile(argv[2],diagnostic,context);
 if(!old||!next)throw std::runtime_error("source unavailable");
 auto package=readJSON(argv[3]);auto *population=package.getObject("original_population");auto *records=population?population->getArray("records"):nullptr;
 if(!records||records->size()!=1)throw std::runtime_error("one type per epoch required");
 Image image(argv[4]);ebpfos::native_set::StaticDataIdentities allocations(argv[4]);ebpfos::native_set::SourceStaticVariables storage(argv[4],allocations);
 std::ofstream out(argv[6]);if(!out)throw std::runtime_error("header unavailable");
 out<<"/* Actual linked-image descriptors, cold use only. */\n#pragma once\n"
  "#ifdef CONFIG_RANDOMIZE_BASE\n#error This fixed-image diagnostic requires CONFIG_RANDOMIZE_BASE disabled\n#endif\n"
  "struct epoch_field { unsigned int old_offset,new_offset,bytes; unsigned long long seed; };\n"
  "struct epoch_getter { unsigned long old,first,second; unsigned int field,object; bool signed_format; const char *name; };\n";
 json::Array objects,fields,getters,ranges;std::vector<GlobalVariable *> globals;std::map<std::string,unsigned> fieldIndex;
 auto &record=*records->front().getAsObject();auto *items=record.getArray("objects");if(!items||items->empty())throw std::runtime_error("no live objects");
 unsigned bytes=0,alignment=1;
 out<<"static void *const epoch_objects[] = {\n";
 for(auto &item:*items) {
  auto name=item.getAsObject()->getString("symbol");auto *global=name?old->getGlobalVariable(*name,true):nullptr;
  if(!global)throw std::runtime_error("source object unavailable");
  auto found=storage.find(*global);if(!found)throw std::runtime_error("source object has no unique native allocation");
  auto &native=image.symbol(*found,ELF::STT_OBJECT);auto size=old->getDataLayout().getTypeAllocSize(global->getValueType()).getFixedValue();
  if(native.size!=size||(bytes&&bytes!=size))throw std::runtime_error("native object extent differs");
  bytes=size;alignment=std::max<unsigned>(alignment,old->getDataLayout().getABITypeAlign(global->getValueType()).value());globals.push_back(global);
  out<<"(void *)"<<hex(native.address)<<",\n";objects.push_back(json::Object{{"source",name->str()},{"symbol",*found},{"address",native.address},{"bytes",native.size}});
 }
 out<<"};\n#define EPOCH_BYTES "<<bytes<<"\n#define EPOCH_ALIGNMENT "<<alignment<<"\n";
 auto *original=globals.front();auto *candidate=next->getGlobalVariable(original->getName(),true);
 auto *a=ebpfos::native_set::nativeDataSource(*original),*b=candidate?ebpfos::native_set::nativeDataSource(*candidate):nullptr;
 auto *from=a?dyn_cast_or_null<DICompositeType>(ebpfos::migrate::unqualified(a->getType())):nullptr;
 auto *to=b?dyn_cast_or_null<DICompositeType>(ebpfos::migrate::unqualified(b->getType())):nullptr;
 if(!from||!to)throw std::runtime_error("missing migration field layouts");
 out<<"static const struct epoch_field epoch_fields[] = {\n";
 for(auto *element:from->getElements()) {
  auto *field=dyn_cast<DIDerivedType>(element);if(!field||field->isBitField()||field->getOffsetInBits()%8||field->getSizeInBits()%8)throw std::runtime_error("unsupported migration field");
  auto extent=field->getSizeInBits()/8;if(extent!=1&&extent!=2&&extent!=4&&extent!=8)throw std::runtime_error("unsupported scalar width");
  DIDerivedType *match=nullptr;
  for(auto *other:to->getElements())if(auto *value=dyn_cast<DIDerivedType>(other))if(value->getName()==field->getName()){if(match)throw std::runtime_error("ambiguous migration field");match=value;}
  if(!match||field->getSizeInBits()!=match->getSizeInBits()||match->getOffsetInBits()%8)throw std::runtime_error("changed migration field width");
  auto *basic=dyn_cast_or_null<DIBasicType>(ebpfos::migrate::unqualified(field->getBaseType()));if(!basic)throw std::runtime_error("plain scalar field required");
  unsigned index=fields.size();uint64_t seed=basic->getEncoding()==dwarf::DW_ATE_boolean?index%2:11+7*index;
  if(extent<8)seed&=(uint64_t(1)<<(extent*8))-1;
  fieldIndex[field->getName().str()]=index;out<<"{"<<field->getOffsetInBits()/8<<","<<match->getOffsetInBits()/8<<","<<extent<<","<<seed<<"ULL},\n";
  fields.push_back(json::Object{{"name",field->getName().str()},{"old_offset",field->getOffsetInBits()/8},{"new_offset",match->getOffsetInBits()/8},{"bytes",extent},{"seed",seed}});
 }
 out<<"};\nstatic const struct epoch_getter epoch_getters[] = {\n";
 for(auto &value:*package.getArray("getters")) {
  auto &getter=*value.getAsObject();auto name=getter.getString("function"),first=getter.getString("first"),second=getter.getString("second"),field=getter.getString("field");
  if(!name||!first||!second||!field||!fieldIndex.count(field->str()))throw std::runtime_error("invalid getter");
  auto source=image.symbol(name->str(),ELF::STT_FUNC).address;
  auto one=oracle?0:image.symbol(first->str(),ELF::STT_FUNC).address,two=oracle?0:image.symbol(second->str(),ELF::STT_FUNC).address;
  // Calls to these actual entry addresses are indirect. A direct body alias
  // lacks the landing pad and is deliberately never used for observation.
  auto binary=object::ObjectFile::createObjectFile(argv[4]);if(!binary)throw std::runtime_error("ELF unavailable");
  for(auto address:{source,one,two})if(address) {
   bool endbr=false;
   for(auto section:binary->getBinary()->sections())if(address>=section.getAddress()&&address-section.getAddress()+4<=section.getSize()) {
    auto data=section.getContents();if(!data)throw std::runtime_error("entry unavailable");
    static const char bytes[]={char(0xf3),char(0x0f),char(0x1e),char(0xfa)};
    endbr=data->substr(address-section.getAddress(),4)==StringRef(bytes,4);break;
   }
   if(!endbr)throw std::runtime_error("getter has no indirect landing pad");
  }
  auto object=getter.getString("object"),format=getter.getString("format");
  unsigned objectIndex=0;
  while(objectIndex<globals.size()&&(!object||globals[objectIndex]->getName()!=*object))++objectIndex;
  if(objectIndex==globals.size()||!format||(*format!="%u\n"&&*format!="%d\n"))throw std::runtime_error("invalid observer storage or format");
  out<<"{"<<hex(source)<<","<<hex(one)<<","<<hex(two)<<","<<fieldIndex[field->str()]<<","<<objectIndex<<","<<(*format=="%d\n"?"true":"false")<<",\""<<name->str()<<"\"},\n";
  getters.push_back(json::Object{{"name",name->str()},{"old",source},{"first",one},{"second",two},{"field",field->str()}});
 }
 if(getters.empty())throw std::runtime_error("no source-proved scalar observers");
 out<<"};\n";
 std::ifstream manifest(argv[5]);std::string line;std::vector<std::tuple<unsigned,unsigned,unsigned>> links;std::set<std::string> sourceNames;
 json::Array text;
 while(std::getline(manifest,line)) {
  if(line.empty())continue;std::istringstream row(line);std::string source,first,second,extra;
  if(!(row>>source)||(row>>first&&(!(row>>second)||(row>>extra))))throw std::runtime_error("invalid manifest");
  if(!sourceNames.insert(source).second)throw std::runtime_error("duplicate source range");
  auto &symbol=image.symbol(source,ELF::STT_FUNC);
  if(StringRef(symbol.section).starts_with(".init")){if(oracle)continue;throw std::runtime_error("retired init range");}
  ranges.push_back(json::Object{{"name",source},{"start",symbol.address},{"end",symbol.address+symbol.size}});
  if(!oracle){
   if(first.empty())throw std::runtime_error("epoch needs all three bindings");
   links.emplace_back(image.function(source),image.function(first),image.function(second));
   auto binary=object::ObjectFile::createObjectFile(argv[4]);if(!binary)throw std::runtime_error("image unavailable");
   bool found=false;
   for(auto section:binary->getBinary()->sections())if(symbol.address>=section.getAddress()&&symbol.address-section.getAddress()+9<=section.getSize()) {
    auto contents=section.getContents();if(!contents)throw std::runtime_error("text unavailable");
    auto bytes=contents->substr(symbol.address-section.getAddress(),9);
    static const char endbr[]={char(0xf3),char(0x0f),char(0x1e),char(0xfa)};
    unsigned offset=bytes.take_front(4)==StringRef(endbr,4)?4:0;
    json::Array original;for(unsigned i=0;i<5;++i)original.push_back(unsigned(uint8_t(bytes[offset+i])));
    text.push_back(json::Object{{"address",symbol.address+offset},{"first",image.entry(first)},
     {"second",image.entry(second)},{"original",std::move(original)}});found=true;break;
   }
   if(!found)throw std::runtime_error("entry bytes unavailable");
  }
 }
 if(!manifest.eof()||ranges.empty())throw std::runtime_error("empty source ranges");
 out<<"static const struct ebpfos_code_range epoch_ranges[] = {\n";
 for(auto &value:ranges){auto &range=*value.getAsObject();out<<"{"<<hex(*range.get("start")->getAsUINT64())<<","<<hex(*range.get("end")->getAsUINT64())<<"},\n";}
 out<<"};\n";
 if(!oracle){
  out<<"static const struct ebpfos_function_link epoch_links[] = {\n";for(auto [source,first,second]:links)out<<"{"<<source<<",0,"<<first<<","<<second<<"},\n";out<<"};\n";
  out<<"static const struct { unsigned long address,first,second; unsigned char original[5]; } epoch_text[] = {\n";
  for(auto &value:text){auto &row=*value.getAsObject();out<<"{"<<hex(*row.get("address")->getAsUINT64())<<","<<hex(*row.get("first")->getAsUINT64())<<","<<hex(*row.get("second")->getAsUINT64())<<",{";
   for(auto &byte:*row.getArray("original"))out<<*byte.getAsInteger()<<",";out<<"}},\n";}
  out<<"};\n";
 }
 out.close();if(!out)throw std::runtime_error("header write failed");
 std::error_code error;raw_fd_ostream receipt(argv[7],error);if(error)throw std::runtime_error(error.message());
 receipt<<json::Value(json::Object{{"objects",std::move(objects)},{"fields",std::move(fields)},{"getters",std::move(getters)},
  {"ranges",std::move(ranges)},{"bindings",links.size()},{"oracle",oracle},{"scope","fixed-image cold experiment; native source observers, not verifier admissions"}})<<'\n';return 0;
}catch(const std::exception &error){errs()<<error.what()<<'\n';return 1;}
