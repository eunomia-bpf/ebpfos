// SPDX-License-Identifier: GPL-2.0-only
// Registration can retain several exports; compiler source lookup is unique.
#include "declarations.h"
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
int main(int argc,char **argv) {
  if(argc!=4){llvm::errs()<<"usage: select-compiler-catalog SELECTED_DEF REGISTRATION_DEF OUTPUT_DEF\n";return 2;}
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
