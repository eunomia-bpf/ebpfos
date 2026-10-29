// SPDX-License-Identifier: GPL-2.0-only
// Resolve source component entries against the execution image's real BTF.
#include "../btf_image.h"
#include "../native_import_names.h"
#include "bpf/native_types.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
#include <fcntl.h>
#include <unistd.h>
#include <gelf.h>
// Use libbpf's own native-data compatibility rule before building the one
// image transaction. A bad import leaves its component native, not its peers.
extern "C" int __bpf_core_types_are_compat(const btf *, unsigned,
                                          const btf *, unsigned, int);
using namespace llvm;
static json::Array nativeImports(ebpfos::BTF &image,const std::string &path) {
  ebpfos::BTF local(path.c_str());
  if(!local.data)report_fatal_error(Twine(local.error));
  json::Array failures;
  std::set<std::string> configuration;
  for(unsigned id:local.find(BTF_KIND_DATASEC,".kconfig")) {
    auto *section=local.type(id);
    for(unsigned index=0;index<btf_vlen(section);++index)
      configuration.insert(local.name(btf_var_secinfos(section)[index].type));
  }
  // libbpf resolves strong undefined symbols against native BTF. Compiler
  // helper declarations are imports too; an emitted object is not sufficient
  // evidence that every helper has a native implementation in this image.
  int descriptor=open(path.c_str(),O_RDONLY);
  Elf *object=descriptor<0?nullptr:elf_begin(descriptor,ELF_C_READ,nullptr);
  if(!object)report_fatal_error("cannot read native import symbols");
  for(Elf_Scn *section=nullptr;(section=elf_nextscn(object,section));) {
    GElf_Shdr header;if(!gelf_getshdr(section,&header))report_fatal_error("invalid native import section");
    if(header.sh_type!=SHT_SYMTAB)continue;
    Elf_Data *symbols=elf_getdata(section,nullptr);
    for(size_t index=0;index<header.sh_size/header.sh_entsize;++index) {
      GElf_Sym symbol;if(!gelf_getsym(symbols,index,&symbol))report_fatal_error("invalid native import symbol");
      if(symbol.st_shndx!=SHN_UNDEF || GELF_ST_BIND(symbol.st_info)==STB_WEAK)continue;
      const char *text=elf_strptr(object,header.sh_link,symbol.st_name);
      if(!text || !*text || configuration.count(text))continue;
      std::string name(text),essential=ebpfos::nativeEssentialName(name).str();
      auto functions=image.find(BTF_KIND_FUNC,essential);
      if(image.find(BTF_KIND_VAR,name).empty() && functions.empty())
        failures.push_back(json::Object{{"symbol",name},{"reason","native BTF import missing"}});
      auto declarations=local.find(BTF_KIND_FUNC,name);
      if(!functions.empty() && !declarations.empty()) {
        unsigned source=local.type(declarations.front())->type;
        unsigned target=image.type(functions.front())->type;
        // The source loader already applies these libbpf comparisons. Resolve
        // the same whole-component binding failure here, alongside data
        // imports, so one incompatible function does not abort every holder.
        int compatible=__bpf_core_types_are_compat(local.data,source,image.data,target,32);
        if(!compatible)compatible=bpf_core_types_match(local.data,source,image.data,target);
        if(!compatible && btf_native_scalar_proto_match(local.data,source,image.data,target))
          compatible=1;
        if(!compatible) {
          auto implementation=image.find(BTF_KIND_FUNC,essential+"_impl");
          if(!implementation.empty() && btf_native_scalar_proto_match(local.data,source,
              image.data,image.type(implementation.front())->type))compatible=1;
        }
        if(compatible<=0)failures.push_back(json::Object{{"symbol",name},
            {"reason","native BTF function prototype incompatible"}});
      }
    }
  }
  elf_end(object);close(descriptor);
  for(unsigned id:local.find(BTF_KIND_DATASEC,".ksyms")) {
    auto *section=local.type(id);
    for(unsigned index=0;index<btf_vlen(section);++index) {
      unsigned variable=btf_var_secinfos(section)[index].type;
      auto *declaration=local.type(variable);
      if(!btf_is_var(declaration) || btf_var(declaration)->linkage!=BTF_VAR_GLOBAL_EXTERN)continue;
      std::string name=local.name(variable);auto targets=image.find(BTF_KIND_VAR,name);
      // Missing weak imports are valid. Leave symbol resolution to libbpf;
      // this catches the observed incompatible native-data class only.
      if(targets.empty())continue;
      int compatible=__bpf_core_types_are_compat(local.data,local.strip(declaration->type),
          image.data,image.strip(image.type(targets.front())->type),32);
      if(!compatible)
        compatible=bpf_core_types_match(local.data,declaration->type,
            image.data,image.type(targets.front())->type);
      if(!compatible && btf_native_array_storage_match(local.data,declaration->type,
            image.data,image.type(targets.front())->type))compatible=1;
      if(compatible<=0)failures.push_back(json::Object{{"symbol",name},
          {"reason","native BTF variable type incompatible"}});
    }
  }
  return failures;
}
static json::Value read(const char *path) {
  auto bytes=MemoryBuffer::getFile(path);
  if (!bytes) report_fatal_error("cannot read native target input");
  auto value=json::parse((*bytes)->getBuffer());
  if (!value) report_fatal_error("invalid native target JSON");
  return std::move(*value);
}
int main(int argc,char **argv) {
  if(argc!=5){errs()<<"native-targets IMAGE_BTF ENTRIES_JSON CATALOG_JSON OUTPUT_JSON\n";return 2;}
  ebpfos::BTF image(argv[1]);if(!image.data){errs()<<image.error<<'\n';return 2;}
  auto entries=read(argv[2]),catalog=read(argv[3]);
  auto *list=entries.getAsArray();auto *document=catalog.getAsObject();
  if(!list||!document)return 2;
  std::map<std::string,std::set<std::string>> definitions;
  if(auto *functions=document->getArray("functions"))for(auto &item:*functions) {
    auto *function=item.getAsObject();if(!function)return 2;
    auto name=function->getString("function");if(!name)return 2;
    if(auto *symbols=function->getArray("native_definitions"))for(auto &symbol:*symbols)
      if(auto text=symbol.getAsString())definitions[name->str()].insert(text->str());
  }
  json::Array resolved,unbound;
  std::map<std::string,json::Array> imports;
  for(auto &item:*list) {
    auto *entry=item.getAsObject();if(!entry)return 2;
    auto source=entry->getString("target");if(!source)return 2;
    std::string target=source->str();auto ids=image.find(BTF_KIND_FUNC,target);
    auto symbols=definitions.find(target);
    if(ids.empty() && symbols!=definitions.end() && symbols->second.size()==1) {
      target=*symbols->second.begin();ids=image.find(BTF_KIND_FUNC,target);
    }
    if(ids.size()!=1) {
      json::Array names;
      if(symbols!=definitions.end())for(auto &name:symbols->second)names.push_back(name);
      unbound.push_back(json::Object{{"source",source->str()},{"native_definitions",std::move(names)},
          {"reason",ids.empty()?"native BTF entry missing":"native BTF entry ambiguous"}});
      continue;
    }
    if(auto object=entry->getString("object")) {
      auto [import,inserted]=imports.try_emplace(object->str());
      if(inserted)import->second=nativeImports(image,object->str());
      if(!import->second.empty()) {
        unbound.push_back(json::Object{{"source",source->str()},
            {"reason","native imports refused component"},{"imports",json::Array(import->second)}});
        continue;
      }
    }
    auto record=*entry;record["source_function"]=source->str();record["target"]=target;
    record["target_btf_id"]=int64_t(ids.front());resolved.push_back(std::move(record));
  }
  bool incomplete=!unbound.empty();
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 2;
  output<<json::Value(json::Object{{"entries",std::move(resolved)},{"unbound",std::move(unbound)}})<<'\n';
  return incomplete?1:0;
}
