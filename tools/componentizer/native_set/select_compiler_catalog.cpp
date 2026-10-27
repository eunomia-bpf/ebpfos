// SPDX-License-Identifier: GPL-2.0-only
// Registration can retain several exports; compiler source lookup is unique.
#include "declarations.h"
#include "failed_native_selection.h"
#include "llvm/Support/MemoryBuffer.h"
#include <fstream>
#include "llvm/ADT/SmallVector.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
using namespace ebpfos::native_set;
using Contracts=std::set<std::pair<std::string,std::vector<std::string>>>;
// These stock flags add obligations to a call; none grants pointer trust or
// manufactures a reference. Keep every previous flag, including unknown ones.
// Compare tokens rather than substrings, and conservatively refuse a changed
// numeric spelling instead of guessing which effects its bits represent.
static bool strongerChecks(llvm::StringRef before,llvm::StringRef after,bool &added) {
  auto tokens=[](llvm::StringRef text) {
    std::set<std::string> result;
    llvm::SmallVector<llvm::StringRef,8> parts;text.split(parts,'|');
    for(auto part:parts) {
      part=part.trim();
      if(part.empty() || part.find_first_of(" \t\n\r")!=llvm::StringRef::npos)return std::set<std::string>{};
      if(part!="0")result.insert(part.str());
    }
    result.insert("0");return result;
  };
  auto old=tokens(before),now=tokens(after);if(old.empty() || now.empty())return false;
  for(auto &flag:old)if(!now.count(flag))return false;
  added=false;
  for(auto &flag:now)if(!old.count(flag)) {
    if(flag!="KF_SLEEPABLE" && flag!="KF_RCU_PROTECTED" && flag!="KF_RELEASE")return false;
    added=true;
  }
  return true;
}
static Contracts contracts(const List &list,const std::string &name) {
  Contracts result;
  for(auto &row:list.contracts)if(row.arguments[0]==name)
    result.insert({row.macro,row.arguments});
  return result;
}
static void emit(llvm::raw_ostream &out,const Row &row) {
  out<<row.macro<<'(';
  for(unsigned i=0;i<row.arguments.size();++i) {
    if(i)out<<", ";out<<'"';
    for(char c:row.arguments[i]){if(c=='"'||c=='\\')out<<'\\';out<<c;}
    out<<'"';
  }
  out<<")\n";
}
// The source graph includes code values as well as calls. These dependency
// counts are a compilation plan, not direct-call, closure or admission proof.
static bool failureCallers(const char *graphPath,const char *frozenPath,
    const std::map<std::string,bool> &compiled,const std::set<std::string> &failed,
    const List &selected,llvm::json::Object &report) {
  std::ifstream graph(graphPath);std::string line;
  if(!graph || !std::getline(graph,line))return false;
  llvm::SmallVector<llvm::StringRef,8> header;llvm::StringRef(line).split(header,'\t');
  unsigned function=header.size(),callees=header.size(),native=header.size();
  for(unsigned i=0;i<header.size();++i) {
    if(header[i]=="function")function=i;
    if(header[i]=="callees")callees=i;
    if(header[i]=="native_callees")native=i;
  }
  if(function==header.size() || callees==header.size())return false;
  std::set<std::string> seen,compiledCallers,selectedCallers,checkedCallers;
  unsigned checkedEdges=0;
  llvm::json::Array callers;
  while(std::getline(graph,line)) {
    if(llvm::StringRef(line).trim().empty())continue;
    llvm::SmallVector<llvm::StringRef,8> fields;llvm::StringRef(line).split(fields,'\t');
    if(fields.size()<header.size())return false;
    std::string name=fields[function].str();
    if(!compiled.count(name) || !seen.insert(name).second)return false;
    std::set<std::string> alreadyNative;
    llvm::SmallVector<llvm::StringRef,16> targets;
    if(native<header.size()) {
      fields[native].split(targets,',',-1,false);
      for(auto target:targets)alreadyNative.insert(target.str());
    }
    if(compiled.at(name))for(const auto &target:alreadyNative)if(failed.count(target)) {
      ++checkedEdges;checkedCallers.insert(name);
    }
    targets.clear();fields[callees].split(targets,',',-1,false);
    std::set<std::string> missing,chosen;
    for(auto target:targets)if(failed.count(target.str())) {
      missing.insert(target.str());
      if(selected.sources.count(target.str()))chosen.insert(target.str());
    }
    if(missing.empty())continue;
    if(compiled.at(name)) {
      compiledCallers.insert(name);
      if(!chosen.empty())selectedCallers.insert(name);
    }
    llvm::json::Array missingNames,selectedNames,nativeNames;
    for(const auto &target:alreadyNative)if(failed.count(target))nativeNames.push_back(target);
    for(const auto &target:missing)missingNames.push_back(target);
    for(const auto &target:chosen)selectedNames.push_back(target);
    callers.push_back(llvm::json::Object{{"function",name},{"compiled",compiled.at(name)},
      {"failed_dependencies",std::move(missingNames)},{"native_candidate_dependencies",std::move(selectedNames)},
      {"checked_native_call_targets",std::move(nativeNames)},
      {"remaining_failed_dependencies",missing.size()-chosen.size()}});
  }
  if(!graph.eof() || seen.size()!=compiled.size())return false;
  auto bytes=llvm::MemoryBuffer::getFile(frozenPath);if(!bytes)return false;
  auto parsed=llvm::json::parse((*bytes)->getBuffer());
  if(!parsed){llvm::consumeError(parsed.takeError());return false;}
  auto *cohorts=parsed->getAsObject();if(!cohorts)return false;
  llvm::json::Array frozen;
  for(const auto &[label,value]:*cohorts) {
    auto *names=value.getAsArray();if(!names)return false;
    unsigned present=0,count=0,nativeCount=0,callerCount=0,checkedCount=0;
    for(const auto &entry:*names) {
      auto name=entry.getAsString();if(!name)return false;
      auto found=compiled.find(name->str());
      if(found==compiled.end())continue;
      ++present;count+=found->second;nativeCount+=selected.sources.count(name->str());
      callerCount+=selectedCallers.count(name->str());checkedCount+=checkedCallers.count(name->str());
    }
    frozen.push_back(llvm::json::Object{{"cohort",label.str()},{"names",names->size()},
      {"present",present},{"compiled_before",count},{"compiled_after",count},{"compile_losses",0},
      {"declared_native_candidates",nativeCount},{"compiled_functions_with_native_candidates",callerCount},
      {"compiled_functions_with_checked_native_calls",checkedCount},
      {"verifier_replayed",false},{"entry_bindings_replayed",false}});
  }
  report["compiled_functions_with_failed_dependencies"]=compiledCallers.size();
  report["compiled_functions_with_native_candidates"]=selectedCallers.size();
  report["checked_native_call_edges_from_compiled_functions"]=checkedEdges;
  report["compiled_functions_with_checked_native_calls"]=checkedCallers.size();
  report["dependency_users"]=std::move(callers);report["frozen"]=std::move(frozen);
  return true;
}
// Failure records come from a completed compiler run, not assembly text.
// Missing catalog entries remain explicit; selection never invents an import.
static int failedFunctions(llvm::StringRef selectedStage,const char *records,const char *catalogPath,const char *outputPath,
                           const char *graphPath=nullptr,const char *frozenPath=nullptr) {
  auto catalog=read(catalogPath);
  std::ifstream input(records);
  if(!input){llvm::errs()<<"cannot read terminal compiler rows\n";return 1;}
  struct Terminal { std::string function,stage;bool compiled; };
  std::vector<Terminal> terminals;
  std::set<std::string> names,failed,stageFailures;std::map<std::string,unsigned> classes;
  std::string line;
  while(std::getline(input,line)) {
    if(llvm::StringRef(line).trim().empty())continue;
    auto parsed=llvm::json::parse(line);
    if(!parsed){llvm::errs()<<llvm::toString(parsed.takeError())<<'\n';return 2;}
    auto *row=parsed->getAsObject();
    auto name=row?row->getString("function"):std::nullopt;
    auto compiled=row?row->getBoolean("compiled"):std::nullopt;
    auto stage=row?row->getString("compiler_stage"):std::nullopt;
    if(!name || name->empty() || !compiled || !stage || stage->empty() ||
       !names.insert(name->str()).second) {
      llvm::errs()<<"invalid or duplicate terminal compiler function\n";return 2;
    }
    terminals.push_back({name->str(),stage->str(),*compiled});
    if(!*compiled){failed.insert(name->str());++classes[stage->str()];
      if(*stage==selectedStage)stageFailures.insert(name->str());}
  }
  if(!input.eof() || terminals.empty()) {
    llvm::errs()<<"missing complete terminal compiler records\n";return 2;
  }
  auto selected=selectFailedNativeFunctions(catalog,stageFailures);
  llvm::json::Array functions,ranking;
  for(const auto &row:terminals) {
    auto found=selected.sources.find(row.function);
    functions.push_back(llvm::json::Object{{"function",row.function},{"compiler_stage",row.stage},
      {"compiled",row.compiled},{"status",row.compiled?"keep_compiled":
        found!=selected.sources.end()?"declared_native_candidate":
        row.stage==selectedStage?"native_declaration_missing":"other_failure_class"},
      {"native",found==selected.sources.end()?"":found->second}});
  }
  std::vector<std::pair<std::string,unsigned>> ordered(classes.begin(),classes.end());
  llvm::sort(ordered,[](const auto &a,const auto &b){return a.second!=b.second?a.second>b.second:a.first<b.first;});
  for(const auto &[stage,count]:ordered)ranking.push_back(llvm::json::Object{{"compiler_stage",stage},{"functions",count}});
  llvm::json::Object report{{"terminal_functions",terminals.size()},
    {"compiler_failures",failed.size()},{"selected_failure_stage",selectedStage},
    {"selected_class_functions",stageFailures.size()},{"declared_native_candidates",selected.sources.size()},
    {"distinct_native_entries",selected.entries.size()},
    {"missing_native_declarations",stageFailures.size()-selected.sources.size()},
    {"new_function_bodies",0},{"per_site_stubs",0},{"registrations_added",0},
    {"ABI_checked",false},{"admission_measured",false},
    {"failure_classes",std::move(ranking)},{"functions",std::move(functions)}};
  if(graphPath) {
    std::map<std::string,bool> compiled;
    for(const auto &row:terminals)compiled.emplace(row.function,row.compiled);
    if(!failureCallers(graphPath,frozenPath,compiled,failed,selected,report)) {
      llvm::errs()<<"invalid or incomplete caller graph/frozen lists\n";return 2;
    }
  }
  std::error_code ec;llvm::raw_fd_ostream out(outputPath,ec);if(ec)return 1;
  std::set<std::string> primary;
  for(const auto &[name,row]:selected.entries){emit(out,row);primary.insert(row.arguments[0]);}
  for(const auto &[source,native]:selected.sources)if(!primary.count(source))
    emit(out,Row{"NATIVE_ALIAS",{source,native}});
  for(const auto &row:selected.contracts)emit(out,row);
  for(const auto &row:selected.directives)emit(out,row);
  out.close();if(out.has_error())return 1;
  auto actual=read(outputPath);
  if(actual.sources!=selected.sources || actual.entries.size()!=selected.entries.size())return 3;
  llvm::outs()<<llvm::json::Value(std::move(report))<<'\n';
  return 0;
}
int main(int argc,char **argv) {
  if((argc==6 || argc==8) && llvm::StringRef(argv[1])=="--failed-functions")
    return failedFunctions(argv[2],argv[3],argv[4],argv[5],argc==8?argv[6]:nullptr,argc==8?argv[7]:nullptr);
  if(argc!=4){llvm::errs()<<"usage: select-compiler-catalog SELECTED_DEF REGISTRATION_DEF OUTPUT_DEF | --failed-functions COMPILER_STAGE TERMINAL_JSONL SELECTED_DEF OUTPUT_DEF [CALL_GRAPH_TSV FROZEN_JSON]\n";return 2;}
  auto previous=read(argv[1]),catalog=read(argv[2],false);
  auto entries=previous.entries;auto sources=previous.sources;
  llvm::json::Array strengthened;
  // The existing explicit compiler selection is authoritative. Registration
  // order and generated symbol spellings cannot choose a different ABI.
  for(auto &[name,row]:entries) {
    auto it=catalog.entries.find(name);
    bool ordinary=it!=catalog.entries.end() &&
      (row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION") &&
      (it->second.macro=="NATIVE_FUNCTION" || it->second.macro=="NATIVE_INLINE_FUNCTION");
    if(it==catalog.entries.end() || (!ordinary && row.macro!=it->second.macro) ||
       std::vector<std::string>(row.arguments.begin()+1,row.arguments.end()-1)!=
       std::vector<std::string>(it->second.arguments.begin()+1,it->second.arguments.end()-1) ||
       contracts(previous,name)!=contracts(catalog,name)) {
      llvm::errs()<<"selected registration/effects/contracts changed: "<<name<<'\n';return 3;
    }
    if(row.arguments.back()!=it->second.arguments.back()) {
      bool added=false;
      if(!strongerChecks(row.arguments.back(),it->second.arguments.back(),added)) {
        llvm::errs()<<"selected registration/effects/contracts changed: "<<name<<'\n';return 3;
      }
      bool wasInline=added && row.macro=="NATIVE_INLINE_FUNCTION";
      if(added)strengthened.push_back(llvm::json::Object{{"function",name},
        {"previous_flags",row.arguments.back()},{"required_flags",it->second.arguments.back()},
        {"requires_native_call",wasInline}});
      row.arguments.back()=it->second.arguments.back();
      // Inlining must not erase a newly required ownership/context check.
      // The existing checked native import retains the original direct ABI.
      if(wasInline)row.macro="NATIVE_FUNCTION";
    }
    // Otherwise inline matching remains a compiler choice. Keep the previous
    // kind and source ABI; a registry-only inline template need not have a
    // complete source frame in this image.
  }
  std::map<std::string,std::set<std::string>> candidates;
  for(auto &[name,row]:catalog.entries)candidates[row.arguments[0]].insert(name);
  for(auto &row:catalog.directives)if(row.macro=="NATIVE_ALIAS")
    candidates[row.arguments[0]].insert(row.arguments[1]);
  for(auto &[source,targets]:candidates) {
    if(sources.count(source))continue;
    if(targets.size()!=1){llvm::errs()<<"new source needs explicit compiler selection: "<<source<<'\n';return 4;}
    sources[source]=*targets.begin();
  }
  for(auto &[source,name]:sources)if(!entries.count(name)) {
    auto row=catalog.entries.at(name);row.arguments[0]=source;
    if(row.macro=="NATIVE_INLINE_FUNCTION" && source!=name) {
      llvm::errs()<<"inline source identity differs: "<<source<<'\n';return 5;
    }
    entries.emplace(name,std::move(row));
  }
  std::error_code ec;llvm::raw_fd_ostream out(argv[3],ec);if(ec)return 1;
  std::set<std::string> emitted;
  for(auto &[name,row]:entries){emit(out,row);emitted.insert(row.arguments[0]);}
  for(auto &[source,name]:sources)if(!emitted.count(source))
    emit(out,Row{"NATIVE_ALIAS",{source,name}});
  for(auto &row:catalog.contracts)if(entries.count(row.arguments[0]))emit(out,row);
  std::set<std::vector<std::string>> prototypes;
  for(auto &row:catalog.directives)if(row.macro=="NATIVE_PROTOTYPE" && prototypes.insert(row.arguments).second)emit(out,row);
  out.close();auto selected=read(argv[3]);
  if(selected.sources!=sources || selected.entries.size()!=entries.size())return 6;
  llvm::json::Array encodedEntries,encodedContracts,encodedSources;
  auto encode=[](const Row &row) {
    llvm::json::Array arguments;for(auto &arg:row.arguments)arguments.push_back(arg);
    return llvm::json::Object{{"macro",row.macro},{"arguments",std::move(arguments)}};
  };
  for(auto &[name,row]:selected.entries)encodedEntries.push_back(encode(row));
  for(auto &row:selected.contracts)encodedContracts.push_back(encode(row));
  for(auto &[source,native]:selected.sources)
    encodedSources.push_back(llvm::json::Object{{"source",source},{"native",native}});
  llvm::outs()<<llvm::formatv("{0}\n",llvm::json::Value(llvm::json::Object{
    {"registered",int64_t(catalog.entries.size())},{"previous_selected",int64_t(previous.entries.size())},
    {"selected",int64_t(selected.entries.size())},{"source_bindings",int64_t(sources.size())},
    {"registry_only",int64_t(catalog.entries.size()-selected.entries.size())},
    {"strengthened_checks",std::move(strengthened)},
    {"entries",std::move(encodedEntries)},{"contracts",std::move(encodedContracts)},
    {"sources",std::move(encodedSources)}}));
}
