// SPDX-License-Identifier: GPL-2.0-only
// Resolve source component entries against the execution image's real BTF.
#include "../btf_image.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <set>
#include <fcntl.h>
#include <unistd.h>
#include <gelf.h>
using namespace llvm;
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
      auto record=*entry;resolved.push_back(std::move(record));
      continue;
    }
    // Only the execution image can decide import relocation and ABI
    // compatibility. This tool resolves publication targets, not loadability.
    auto record=*entry;record["source_function"]=source->str();record["target"]=target;
    record["target_btf_id"]=int64_t(ids.front());resolved.push_back(std::move(record));
  }
  std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 2;
  output<<json::Value(json::Object{{"entries",std::move(resolved)},{"unbound",std::move(unbound)}})<<'\n';
  return 0;
}
