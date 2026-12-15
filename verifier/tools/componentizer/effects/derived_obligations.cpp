// SPDX-License-Identifier: GPL-2.0-only
// Join configured source facts across the image. This is metadata derivation,
// not a compiler/verifier admission screen and not a coverage measurement.
#include <llvm/Support/CommandLine.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/MemoryBuffer.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/raw_ostream.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <map>
#include <set>
#include <string>
#include <vector>
#include <deque>
#include "../../../../tools/componentizer/native_set/derived_resource_summary.h"
#include "derived_resource_flow.h"
#include "derived_context_certificate.h"
#include "derived_state_protocol.h"
#define EBPFOS_SOURCE_BINDING_DOMAINS_LIBRARY
#include "../../../../tools/componentizer/binding_domains.cpp"
#define EBPFOS_BTF_BINDINGS
#include "../../../../tools/componentizer/btf/source_bindings.h"
using namespace llvm;
static cl::list<std::string> Inputs("source-facts",cl::ZeroOrMore,
 cl::desc("Configured source units; supply all units in the image"));
static cl::list<std::string> Roots("source-facts-root",cl::ZeroOrMore,
 cl::desc("Read every .source-facts.json unit below a configured build directory"));
static cl::opt<std::string> Output("output",cl::Required),BTF("btf",cl::Required),
 Header("entry-header",cl::init("")),Domains("binding-domains",cl::init(""));
static json::Value read(StringRef path) {
 auto bytes=MemoryBuffer::getFile(path);if(!bytes)report_fatal_error("missing source facts: "+path);
 auto parsed=json::parse((*bytes)->getBuffer());if(!parsed)report_fatal_error(Twine(toString(parsed.takeError())));
 return std::move(*parsed);
}
using ebpfos::binding_domains::contextKind;
static void sourceFields(const json::Value &address,std::set<std::pair<std::string,std::string>> &out) {
 auto *o=address.getAsObject();if(!o)return;
 if(auto record=o->getString("record"))if(auto field=o->getString("field"))out.emplace(record->str(),field->str());
 for(auto key:{"base","operand","left","right","index_value"})if(auto *v=o->get(key))sourceFields(*v,out);
}
static std::string quoted(StringRef s) {std::string text;raw_string_ostream out(text);out<<json::Value(s);return text;}
int main(int argc,char **argv) {
 cl::ParseCommandLineOptions(argc,argv);
 std::set<std::string> paths;
 auto addInput=[&](StringRef path) {
  SmallString<256> canonical;auto error=sys::fs::real_path(path,canonical);
  if(error){errs()<<"cannot read source input "<<path<<": "<<error.message()<<'\n';return false;}
  paths.insert(canonical.str().str());return true;
 };
 for(auto &path:Inputs)if(!addInput(path))return 2;
 for(auto &root:Roots) {
  std::error_code error;
  for(sys::fs::recursive_directory_iterator it(root,error),end;it!=end && !error;it.increment(error))
   if(StringRef(it->path()).ends_with(".source-facts.json") && !addInput(it->path()))return 2;
  if(error){errs()<<"cannot read source facts directory "<<root<<": "<<error.message()<<'\n';return 2;}
 }
 if(paths.empty()){errs()<<"no configured source facts supplied\n";return 2;}
 auto *btf=btf__parse(BTF.c_str(),nullptr);
 if(libbpf_get_error(btf)){errs()<<"cannot read image BTF\n";return 2;}
 struct Guard {struct btf *value;~Guard(){btf__free(value);}} guard{btf};
 std::map<std::string,std::vector<unsigned>> nativeRecords;
 for(unsigned id=1;id<btf__type_cnt(btf);++id) {
  auto *t=btf__type_by_id(btf,id);if(btf_is_struct(t)||btf_is_union(t))nativeRecords[btf__name_by_offset(btf,t->name_off)].push_back(id);
 }
 ebpfos::binding_domains::SourceDomains domains;
 auto &functions=domains.functions;auto &unresolved=domains.unresolved;
 json::Array types,globals;
 ebpfos::BTFBindings discovery(btf);
 json::Object bindings{{"records",discovery.records()},{"storage",discovery.storage()}};
 for(auto &path:paths) {
  auto data=read(path);auto *rows=data.getAsArray();if(!rows){errs()<<"source unit must be an array\n";return 2;}
  for(auto &value:*rows) {
   auto *row=value.getAsObject();auto name=row?row->getString("function"):std::nullopt;
   if(!row || !name)return 2;
   domains.add(path,*row);
  }
  auto dataTypes=read(path+".types.json");auto *object=dataTypes.getAsObject();if(!object)return 2;
  if(auto *records=object->getArray("records"))for(auto &value:*records) {
   auto *record=value.getAsObject();if(!record)return 2;
   json::Object copy(*record);copy["unit"]=path;types.push_back(std::move(copy));
  }
  if(auto *records=object->getArray("globals"))for(auto &value:*records) {
   auto *record=value.getAsObject();if(!record)return 2;
   json::Object copy(*record);copy["unit"]=path;globals.push_back(std::move(copy));
  }
 }
 std::map<std::string,json::Array> sourceEntries;
 for(auto &f:functions)sourceEntries[f.name].push_back(json::Object{{"unit",f.unit},{"id",f.id}});
 auto entries=ebpfos::SourceBindings::mergeEntries(discovery.entries(),std::move(sourceEntries));
 auto domainFacts=Domains.empty()?json::Value(nullptr):read(Domains);
 domains.derive(entries,domainFacts.getAsObject());
 bindings["entries"]=std::move(entries);
 std::map<std::pair<std::string,std::string>,json::Array> users;
 for(auto &f:functions) {
  auto *cfg=f.source.getObject("derived_cfg");auto *blocks=cfg?cfg->getArray("blocks"):nullptr;
  if(!blocks || !cfg->getBoolean("complete").value_or(false)) {
   continue;
  }
  for(auto &b:*blocks)if(auto *block=b.getAsObject())if(auto *events=block->getArray("events"))for(auto &e:*events) {
   auto *event=e.getAsObject();if(!event)return 2;
   if(auto *address=event->get("address")) {
    std::set<std::pair<std::string,std::string>> fields;sourceFields(*address,fields);
    for(auto &field:fields)users[field].push_back(json::Object{{"function",f.id},
     {"operation",event->getString("operation").value_or("").str()},{"event",json::Object(*event)}});
   }
  }
 }
 std::vector<ebpfos::contexts::SourceResourceFunction> resourceFunctions;
 for(auto &f:functions)resourceFunctions.push_back({f.unit,f.id,&f.source,f.contexts});
 ebpfos::contexts::SourceResources resources(resourceFunctions,[&](size_t index,const json::Object &event) {
  return domains.targets(index,event);
 },ebpfos::contexts::checkedResourceFlow);
 // Derive before moving source objects into the output: the solver retains
 // references while composing source callees across translation units.
 for(size_t i=0;i<functions.size();++i)resources.derive(i);
 resources.deriveInterruptSharing();
 std::vector<std::set<size_t>> sourceCallees;for(auto &f:functions)sourceCallees.push_back(f.callees);
 bool memoryUsersComplete=ebpfos::contexts::scalarUsersComplete(resourceFunctions,types,globals);
 std::map<std::string,json::Object> protocols;
 for(auto &value:types) {
  auto &record=*value.getAsObject();auto name=record.getString("name").value_or("").str();
  if(protocols.count(name))continue;
  std::set<std::string> typeUsers;
  if(auto *fields=record.getArray("fields"))for(auto &field:*fields) {
   auto key=std::make_pair(name,field.getAsObject()->getString("name").value_or("").str());
   for(auto &user:users[key])typeUsers.insert(user.getAsObject()->getString("function").value_or("").str());
  }
  auto protocol=ebpfos::contexts::stateProtocol(name,resourceFunctions,sourceCallees,typeUsers,resources);
  protocol["memory_users_complete"]=memoryUsersComplete;
  protocols.emplace(name,std::move(protocol));
 }
 json::Array derived;
 for(size_t i=0;i<functions.size();++i) {
  auto &f=functions[i];
  json::Array contexts,callees;
  for(auto name:{"task","softirq","hardirq","nmi","boot"})if(f.contexts&contextKind(name))contexts.push_back(name);
  for(auto target:f.callees)callees.push_back(functions[target].id);
  if(!f.contexts)unresolved.push_back(json::Object{{"function",f.id},{"reason","entry context not reached from a source binding"}});
  auto &summary=resources.derive(i);
  auto resourceFacts=ebpfos::contexts::resourceSummaryJSON(summary);
  auto *sourceCFG=f.source.getObject("derived_cfg");
  resourceFacts["certificates"]=ebpfos::contexts::contextCertificates(summary,
   sourceCFG?sourceCFG->getInteger("entry").value_or(-1):unsigned(-1),f.id,f.contextStates,f.rootContextStates);
  derived.push_back(json::Object{{"id",f.id},{"name",f.name},{"contexts",std::move(contexts)},
   {"context_mask",f.contexts},{"root_context_mask",f.roots},
   {"context_states",ebpfos::binding_domains::sourceContextStatesJSON(f.contextStates)},
   {"root_context_states",ebpfos::binding_domains::sourceContextStatesJSON(f.rootContextStates)},
   {"callees",std::move(callees)},
   {"resources",std::move(resourceFacts)},{"source",std::move(f.source)}});
 }
 std::set<std::string> sourceRecords;
 for(auto &v:types) {
  auto &record=*v.getAsObject();std::string name=record.getString("name").value_or("").str();sourceRecords.insert(name);
  json::Array matches;
  for(unsigned id:nativeRecords[name]) {
   auto *t=btf__type_by_id(btf,id);
   bool equal=record.getInteger("bits").value_or(-1)==int64_t(t->size)*8;
   auto *fields=record.getArray("fields");equal &= fields && fields->size()==btf_vlen(t);
   if(equal)for(unsigned i=0;i<btf_vlen(t);++i) {
    auto *field=(*fields)[i].getAsObject();auto &m=btf_members(t)[i];
    equal &= field && field->getString("name").value_or("")==btf__name_by_offset(btf,m.name_off) &&
      field->getInteger("offset_bits").value_or(-1)==btf_member_bit_offset(t,i);
   }
   if(equal)matches.push_back(id);
  }
  record["shape_btf_ids"]=std::move(matches);
  record["derived_protocol"]=json::Object(protocols.at(name));
  if(auto *fields=record.getArray("fields"))for(auto &fieldValue:*fields) {
   auto &field=*fieldValue.getAsObject();auto key=std::make_pair(name,field.getString("name").value_or("").str());
   field["source_users"]=json::Array(users[key]);
  }
 }
 // Source-less BTF types remain explicit; no owner declaration fills the gap.
 for(unsigned id=1;id<btf__type_cnt(btf);++id) {
  auto *t=btf__type_by_id(btf,id);if(!(btf_is_struct(t)||btf_is_union(t)))continue;
  std::string name=btf__name_by_offset(btf,t->name_off);if(sourceRecords.count(name))continue;
  types.push_back(json::Object{{"name",name},{"btf_id",id},{"status","source definition unavailable"}});
 }
 std::error_code error;raw_fd_ostream out(Output,error);if(error)return 2;
 out<<json::Value(json::Object{{"format",1},{"stage","source-facts"},{"binding_points",std::move(bindings)},{"functions",std::move(derived)},
  {"types",std::move(types)},{"globals",std::move(globals)},{"unresolved",std::move(unresolved)}})<<'\n';
 if(!Header.empty()) {
  raw_fd_ostream header(Header,error);if(error)return 2;
  header<<"/* Derived from all supplied configured source units. */\n"
   "struct rt_derived_entry_context { const char *name, *source; unsigned contexts; };\n"
   "static const struct rt_derived_entry_context rt_derived_entry_contexts[] = {\n";
  for(auto &f:functions)header<<" {"<<quoted(f.name)<<","<<quoted(f.unit)<<","<<f.contexts<<"},\n";
  header<<"};\n";
 }
 return 0;
}
