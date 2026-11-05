// SPDX-License-Identifier: GPL-2.0-only
#include "../../../../tools/componentizer/btf/btf_model.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <algorithm>
#include <tuple>
using namespace llvm;
static cl::opt<std::string> manifestPath("manifest",cl::Required), btfPath("btf",cl::Required);
static cl::opt<std::string> elfPath("elf"), output("out",cl::Required), summaryPath("summary",cl::Required);
static std::string text(const json::Object &o,StringRef key) {
  auto value=o.getString(key); return value ? value->str() : "";
}
static std::set<std::string> strings(const json::Object &o,StringRef key) {
  std::set<std::string> result;
  if(auto *a=o.getArray(key)) for(auto &v:*a) if(auto s=v.getAsString()) result.insert(s->str());
  return result;
}
static std::string join(const std::set<std::string> &values) {
  std::string result;
  for(auto &v:values) { if(!result.empty()) result+=','; result+=v; } return result;
}
static bool overlaps(const e2::Field &a,const e2::Field &b) {
  if(!a.size || !b.size) return false;
  if(a.bits==b.bits) return true;
  return a.size>=0 && b.size>=0 && int64_t(a.bits)<b.bits+b.size && int64_t(b.bits)<a.bits+a.size;
}
static void cell(std::ostream &out,const std::string &s) {
  if(s.find_first_of("\t\r\n\"")==std::string::npos) { out<<s; return; }
  out<<'"'; for(char c:s) { if(c=='"') out<<'"';out<<c; } out<<'"';
}
int main(int argc,char **argv) {
  cl::ParseCommandLineOptions(argc,argv);
  unsigned pointerBytes=elfPath.empty()?0:e2::elfPointerSize(elfPath);
  e2::BtfModel model(btfPath,pointerBytes); auto manifest=e2::readJson(manifestPath);
  auto *root=manifest.getAsObject(); auto *components=root?root->getArray("components"):nullptr;
  if(!components) report_fatal_error("manifest needs components");
  std::vector<std::vector<std::string>> rows;
  std::map<std::string,int64_t> counts,reasons;
  for(auto &item:*components) {
    auto *component=item.getAsObject(); if(!component) report_fatal_error("invalid component");
    auto name=text(*component,"object_type"), version=text(*component,"owned_type_version"), id=text(*component,"id");
    auto &layouts=model.layouts[name];std::set<std::string> hashes;
    for(auto &l:layouts) hashes.insert(l.version);
    bool matches=hashes==std::set<std::string>{version};
    std::map<std::string,const json::Object *> accesses;
    for(auto key:{"field_accesses","offset_accesses"})
      if(auto *fields=component->getObject(key)) for(auto &field:*fields) accesses[field.first.str()]=field.second.getAsObject();
    for(auto &access:accesses) {
      if(!access.second) report_fatal_error("invalid field access");
      std::set<std::tuple<uint32_t,uint32_t,std::string>> shapes;
      std::set<std::string> aliases,ids;
      for(auto &l:layouts) if(l.version==version) for(auto &f:l.fields) if(f.name==access.first) {
        shapes.emplace(f.bits,f.width,f.type); ids.insert(std::to_string(f.id));
        for(auto &other:l.fields) if(other.name!=f.name && overlaps(f,other)) aliases.insert(other.name);
      }
      auto writers=strings(*access.second,"writers"), sources=strings(*access.second,"writer_sources");
      std::string status="ambiguous",reason,owner;
      if(!matches) reason="type_version_mismatch";
      else if(shapes.empty()) reason="unresolved_btf_field";
      else if(shapes.size()!=1) reason="ambiguous_btf_field";
      else if(!aliases.empty()) reason="overlapping_btf_members";
      else if(!strings(*access.second,"ambiguous_type_writers").empty()) reason="ambiguous_source_type";
      else if(writers.empty()) { status="no_writer";reason="no_observed_writer"; }
      else if(sources.empty() || sources.count("<unknown>")) reason="unknown_writer_source";
      else if(sources.size()!=1) reason="multiple_writer_sources";
      else { status="single_source_candidate";reason="exact_writers_single_source";owner=id; }
      std::string offset,width,type;
      if(shapes.size()==1) { auto &s=*shapes.begin();offset=std::to_string(std::get<0>(s));
        width=std::to_string(std::get<1>(s));type=std::get<2>(s); }
      // Numeric BTF ID ordering matches the published table, not lexicographic IDs.
      std::set<unsigned> numeric;
      for(auto &s:ids) numeric.insert(std::stoul(s));
      std::string idList;for(auto n:numeric) { if(!idList.empty()) idList+=',';idList+=std::to_string(n); }
      rows.push_back({name,version,access.first,owner,status,reason,offset,width,type,idList,id,
        join(writers),join(sources),aliases.empty()?"<none>":join(aliases)});
      counts[status]++;if(status=="ambiguous") reasons[reason]++;
    }
  }
  std::sort(rows.begin(),rows.end());std::ofstream file(output);
  if(!file) report_fatal_error("cannot write ownership table");
  file<<"object_type\ttype_version\tfield\towning_component\tstatus\treason\tbits_offset\tbitfield_size\tbtf_type\tbtf_type_ids\tcandidate_component\twriter_functions\twriter_sources\toverlapping_fields\n";
  for(auto &row:rows) { for(unsigned i=0;i<row.size();i++) { if(i) file<<'\t';cell(file,row[i]); }file<<'\n'; }
  json::Object reasonCounts;
  for(auto &reason:reasons) reasonCounts[reason.first]=reason.second;
  json::Object summary{{"rows",int64_t(rows.size())},{"ambiguous_reasons",std::move(reasonCounts)},
                       {"pointer_size",pointerBytes?e2::Json(pointerBytes):e2::Json(nullptr)}};
  for(auto &count:counts) summary[count.first]=count.second;
  e2::Json summaryValue(std::move(summary));
  e2::writeJson(summaryPath,summaryValue);outs()<<e2::canonical(summaryValue)<<'\n';
}
