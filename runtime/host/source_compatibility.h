/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_SOURCE_COMPATIBILITY_H
#define RT_SOURCE_COMPATIBILITY_H
#include <fstream>
#include <map>
#include <set>
#include <string>
#include <stdexcept>
#include <vector>
#include <llvm/Support/JSON.h>

/* A session retains global and every published view's source effects until
 * every process tree drains. Conservatively keep old contracts after an owner
 * changes selection: an existing object's file reference may still use them.
 * Native bodies remain trusted; this is no BPF admission or algorithm proof. */
class RtSourceCompatibility {
 std::map<std::string,std::vector<llvm::json::Value>> resident;
public:
 struct Member {std::string function;llvm::json::Value effects;};
 static llvm::json::Value read(const std::string &path){
  std::ifstream input(path);if(!input)throw std::runtime_error("open source effects: "+path);
  std::string bytes((std::istreambuf_iterator<char>(input)),{});
  auto parsed=llvm::json::parse(bytes);if(!parsed){llvm::consumeError(parsed.takeError());throw std::runtime_error("parse source effects: "+path);}
  return std::move(*parsed);
 }
 static bool complete(const llvm::json::Value &value){
  auto *object=value.getAsObject();
  return object && object->getInteger("format")==1 && object->getBoolean("complete").value_or(false) &&
   object->getString("comparison")=="shared-state" && object->getString("function")=="$entry";
 }
 void baseline(Member member){resident[member.function].push_back(std::move(member.effects));}
 int check(const std::vector<Member> &members,std::string &reason,unsigned &compared)const{
  compared=0;std::set<std::string> functions;
  if(members.empty()){reason="empty_batch";return -EINVAL;}
  for(auto &member:members){
   if(!functions.insert(member.function).second){reason="duplicate_function";return -EINVAL;}
   auto found=resident.find(member.function);
   if(found==resident.end()){reason="missing_global_source";return -ENOENT;}
   if(!complete(member.effects)){reason="unresolved_source_effects";return -EOPNOTSUPP;}
   for(auto &old:found->second){
    ++compared;
    if(!complete(old)){reason="unresolved_running_source";return -EOPNOTSUPP;}
    if(old!=member.effects){reason="shared_state_effects_differ";return -EPROTOTYPE;}
   }
  }
  reason="shared_state_effects_equal";return 0;
 }
 void published(std::vector<Member> members){
  for(auto &member:members)resident[member.function].push_back(std::move(member.effects));
 }
};
#endif
