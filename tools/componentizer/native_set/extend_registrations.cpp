// SPDX-License-Identifier: GPL-2.0-only
// Append an ABI export plan to the complete registration catalog. Compiler
// source aliases are a subset; never rebuild registration from that subset.
#include "declarations.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
using namespace ebpfos::native_set;
static void emit(llvm::raw_ostream &out,const Row &row) {
 out<<row.macro<<'(';
 for(unsigned i=0;i<row.arguments.size();++i) {
  if(i)out<<", ";auto &s=row.arguments[i];bool quoted=s.empty() ||
      ((row.macro=="NATIVE_ARG"||row.macro=="NATIVE_POINTEE_TAG")&&i==2);
  for(unsigned char c:s)quoted|=!(std::isalnum(c)||c=='_'||c=='|'||std::isspace(c));
  if(!quoted){out<<s;continue;}out<<'"';for(char c:s){if(c=='"'||c=='\\')out<<'\\';out<<c;}out<<'"';
 }
 out<<")\n";
}
int main(int argc,char **argv) {
 if(argc!=5){llvm::errs()<<"usage: extend-registrations OLD_COMPILER_DEF NEW_COMPILER_DEF REGISTRY_DEF OUTPUT_DEF\n";return 2;}
 auto before=read(argv[1]),after=read(argv[2]),catalog=read(argv[3],false);
 std::map<std::string,std::string> changed;
 if(before.sources.size()>after.sources.size())llvm::report_fatal_error("export lost source selection");
 for(auto &[source,native]:before.sources) {
  auto found=after.sources.find(source);if(found==after.sources.end())llvm::report_fatal_error("export lost source alias");
  if(found->second==native)continue;
  auto &old=before.entries.at(native),&next=after.entries.at(found->second);
  auto registered=catalog.entries.find(native);
  if(old.macro!="NATIVE_FUNCTION" || next.macro!="NATIVE_FUNCTION" ||
      registered==catalog.entries.end() || registered->second.macro!="NATIVE_FUNCTION" ||
      old.arguments.back()!=next.arguments.back() || old.arguments.back()!=registered->second.arguments.back())
    llvm::report_fatal_error("export changed registration kind/effects");
  auto [at,unique]=changed.emplace(native,found->second);
  if(!unique && at->second!=found->second)llvm::report_fatal_error("source aliases disagree on native export");
  std::set<std::pair<std::string,std::vector<std::string>>> previous,current;
  for(auto row:before.contracts)if(row.arguments[0]==native){row.arguments[0]=found->second;previous.insert({row.macro,row.arguments});}
  for(auto row:after.contracts)if(row.arguments[0]==found->second)current.insert({row.macro,row.arguments});
  if(previous!=current)llvm::report_fatal_error("registration remap requires identical projected contracts");
  // The compiler can omit providers, but cannot omit a contract from an
  // entry it does select. Compare the actual catalog before remapping it.
  std::set<std::pair<std::string,std::vector<std::string>>> registeredContracts;
  for(auto row:catalog.contracts)if(row.arguments[0]==native){row.arguments[0]=found->second;registeredContracts.insert({row.macro,row.arguments});}
  if(previous!=registeredContracts)llvm::report_fatal_error("compiler omitted registration contracts");
 }
 for(auto &[source,native]:before.sources)
  if(auto it=changed.find(native);it!=changed.end() && after.sources.at(source)!=it->second)
    llvm::report_fatal_error("source aliases disagree on native export");
 // New live-code exports can add a previously unavailable source boundary.
 // They extend the complete registry; they never replace its old entries.
 std::set<std::string> additions;
 for(auto &[source,native]:after.sources)if(!before.sources.count(source)) {
  const auto &entry=after.entries.at(native);
  if(entry.macro!="NATIVE_FUNCTION" || entry.arguments[0]!=source)
    llvm::report_fatal_error("new source requires its own ordinary function export");
  additions.insert(native);
 }
 std::error_code ec;llvm::raw_fd_ostream out(argv[4],ec);if(ec)return 1;
 auto raw=llvm::MemoryBuffer::getFile(argv[3]);if(!raw)return 1;
 out<<(*raw)->getBuffer();if(!(*raw)->getBuffer().ends_with("\n"))out<<'\n';
 unsigned added=0;
 std::set<std::string> targets=additions;
 for(auto &[old,native]:changed)targets.insert(native);
 for(const auto &native:targets) {
  auto &entry=after.entries.at(native);auto existing=catalog.entries.find(native);
  std::set<std::pair<std::string,std::vector<std::string>>> expected,present;
  for(auto row:after.contracts)if(row.arguments[0]==native)expected.insert({row.macro,row.arguments});
  for(auto row:catalog.contracts)if(row.arguments[0]==native)present.insert({row.macro,row.arguments});
  if(existing!=catalog.entries.end()) {
   if(existing->second.macro!="NATIVE_FUNCTION" || existing->second.arguments.back()!=entry.arguments.back() || expected!=present)
    llvm::report_fatal_error("existing export registration has different effects/contracts");
   continue;
  }
  emit(out,Row{"NATIVE_FUNCTION",{native,native,entry.arguments.back()}});
  for(auto row:after.contracts)if(row.arguments[0]==native)emit(out,row);
  ++added;
 }
 out.close();auto result=read(argv[4],false);
 if(result.entries.size()!=catalog.entries.size()+added)llvm::report_fatal_error("registration entry count differs from complete catalog plus exports");
 llvm::outs()<<"registrations="<<result.entries.size()<<" added="<<added<<'\n';
}
