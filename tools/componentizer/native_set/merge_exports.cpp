// SPDX-License-Identifier: GPL-2.0-only
// Redirect existing bindings to checked export fragments, retaining every
// unrelated directive, including assembly prototype retention and contracts.
#include "declarations.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"

using namespace ebpfos::native_set;
static bool entry(const Row &row) {
  return row.macro=="NATIVE_FUNCTION" || row.macro=="NATIVE_INLINE_FUNCTION" ||
      row.macro=="NATIVE_STATIC_CALL";
}
static void emit(llvm::raw_ostream &output,const Row &row) {
  output<<row.macro<<'(';
  for(unsigned i=0;i<row.arguments.size();++i) {
    if(i)output<<", ";const auto &value=row.arguments[i];
    bool quoted=value.empty() || ((row.macro=="NATIVE_ARG" ||
        row.macro=="NATIVE_POINTEE_TAG") && i==2);
    for(unsigned char c:value)
      quoted |= !(std::isalnum(c) || c=='_' || c=='|' || std::isspace(c));
    if(!quoted){output<<value;continue;}
    output<<'"';for(char c:value){if(c=='"' || c=='\\')output<<'\\';output<<c;}output<<'"';
  }
  output<<")\n";
}
int main(int argc,char **argv) {
  bool extend=argc>1 && llvm::StringRef(argv[1])=="--extend";
  if(extend){++argv;--argc;}
  if(argc<4)return 2;
  auto original=read(argv[1],!extend);std::map<std::string,Row> updates;
  std::set<std::string> originalSources,ambiguous;
  if(extend) {
    std::map<std::string,std::set<std::string>> targets;
    for(auto &row:original.directives)
      if(entry(row) || row.macro=="NATIVE_ALIAS") {
        if(!original.entries.count(row.arguments[1]))
          llvm::report_fatal_error("registered source alias has no native target");
        targets[row.arguments[0]].insert(row.arguments[1]);
      }
    for(auto &[source,names]:targets) {
      originalSources.insert(source);
      if(names.size()==1)original.sources.emplace(source,*names.begin());
      else ambiguous.insert(source);
    }
  }
  std::map<std::string,Row> additions;
  std::map<std::string,std::vector<Row>> contracts;
  for(int file=3;file<argc;++file) {
    auto fragment=read(argv[file]);
    for(auto &[name,row]:fragment.entries) {
      if(ambiguous.count(row.arguments[0]))
        llvm::report_fatal_error("export source has ambiguous registered ABIs");
      auto source=original.sources.find(row.arguments[0]);
      if(source==original.sources.end()) {
        if(!extend || row.macro!="NATIVE_FUNCTION" ||
            original.entries.count(name) || original.sources.count(name) || originalSources.count(name) ||
            !additions.emplace(row.arguments[0],row).second)
          llvm::report_fatal_error("export has no unique new function binding");
        for(auto &[other,added]:additions)
          if(other!=row.arguments[0] && added.arguments[1]==name)
            llvm::report_fatal_error("new exports share a native target");
        for(auto &contract:fragment.contracts)
          if(contract.arguments[0]==name)contracts[name].push_back(contract);
        continue;
      }
      auto old=original.entries.find(source->second);
      if(old==original.entries.end() || old->second.macro!="NATIVE_FUNCTION" ||
          row.macro!="NATIVE_FUNCTION" || row.arguments[2]!=old->second.arguments[2] ||
          !updates.emplace(source->second,row).second)
        llvm::report_fatal_error("incompatible or repeated native export");
      for(auto &contract:fragment.contracts)
        if(contract.arguments[0]==name)contracts[source->second].push_back(contract);
      std::set<std::pair<std::string,std::vector<std::string>>> before,after;
      for(auto contract:original.contracts)if(contract.arguments[0]==source->second) {
        contract.arguments[0]=name;before.insert({contract.macro,contract.arguments});
      }
      for(auto &contract:contracts[source->second])after.insert({contract.macro,contract.arguments});
      // A scalar-record export has no reason to erase buffer extents,
      // nullability or lifetime requirements on its other parameters.
      // Changed physical indices require the export's separate ABI mapping.
      if(before!=after)llvm::report_fatal_error("native export changed argument contracts");
    }
    for(auto &[source,name]:fragment.sources)
      if(fragment.entries.at(name).arguments[0]!=source)
        llvm::report_fatal_error("export aliases must retain the original alias directives");
  }
  for(auto &[source,row]:additions)
    for(auto &[old,update]:updates)
      if(row.arguments[1]==update.arguments[1])
        llvm::report_fatal_error("new export collides with a redirected target");
  std::error_code error;llvm::raw_fd_ostream output(argv[2],error,llvm::sys::fs::OF_None);
  if(error)return 1;
  for(auto row:original.directives) {
    if(entry(row)) {
      auto update=updates.find(row.arguments[1]);
      if(update!=updates.end())row.arguments[1]=update->second.arguments[1];
    } else if(row.macro=="NATIVE_ALIAS") {
      auto update=updates.find(row.arguments[1]);
      if(update!=updates.end())row.arguments[1]=update->second.arguments[1];
    } else if(row.macro!="NATIVE_PROTOTYPE" && updates.count(row.arguments[0])) {
      continue; // Exporter supplied contracts in actual physical indices.
    }
    emit(output,row);
  }
  for(auto &[source,row]:additions)emit(output,row);
  for(auto &[name,rows]:contracts)for(auto &row:rows)emit(output,row);
  output.close();read(argv[2],!extend);return 0;
}
