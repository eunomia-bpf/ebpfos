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
#include "../../../tools/componentizer/effects/contract.h"

/* A session retains global and every published view's source effects. Closing
 * a descriptor or changing selection does not retire an object's contract.
 * A named owner may retire only after its code's last kernel lease is gone.
 * Native bodies remain trusted; this is no BPF admission or algorithm proof. */
class RtSourceCompatibility {
 struct Resident {llvm::json::Value effects;std::string owner;};
 std::map<std::string,std::vector<Resident>> resident;
public:
 enum class Domain { Function, ClosedSyscall };
 struct Member {std::string function;llvm::json::Value effects;llvm::json::Value extensions=nullptr;};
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
 const llvm::json::Value &original(const std::string &function)const{
  auto found=resident.find(function);if(found==resident.end()||found->second.empty())throw std::runtime_error("missing original source effects");
  return found->second.front().effects;
 }
 void baseline(Member member){
  auto &entries=resident[member.function];
  if(!entries.empty()){
   auto &old=entries.front().effects;
   if(old!=member.effects &&
      (!ebpfos::effects::compare(old,member.effects).getBoolean("allowed").value_or(false) ||
       !ebpfos::effects::compare(member.effects,old).getBoolean("allowed").value_or(false)))
    throw std::runtime_error("running global source contract differs");
   return;
  }
  entries.push_back({std::move(member.effects),{}});
 }
 llvm::json::Value snapshot()const{
  llvm::json::Array rows;
  for(auto &function:resident)for(auto &entry:function.second)
   rows.push_back(llvm::json::Object{{"function",function.first},{"owner",entry.owner},{"effects",entry.effects}});
  return rows;
 }
 void restore(const llvm::json::Value &value){
  auto *rows=value.getAsArray();if(!rows)throw std::runtime_error("invalid source registry contracts");
  decltype(resident) restored;
  for(auto &row:*rows){auto *entry=row.getAsObject();
   if(!entry || !entry->getString("function") || !entry->getString("owner") || !entry->get("effects"))
    throw std::runtime_error("invalid source registry contract");
   auto name=entry->getString("function")->str(),owner=entry->getString("owner")->str();
   if(restored[name].empty()&&!owner.empty())throw std::runtime_error("source registry lost global contract");
   restored[name].push_back({*entry->get("effects"),owner});
  }
  resident=std::move(restored);
 }
 int check(const std::vector<Member> &members,std::string &reason,unsigned &compared,Domain domain=Domain::Function)const{
  compared=0;std::set<std::string> functions;bool narrowed=false,extended=false;
  if(members.empty()){reason="empty_batch";return -EINVAL;}
  for(auto &member:members){
   if(!functions.insert(member.function).second){reason="duplicate_function";return -EINVAL;}
   auto found=resident.find(member.function);
   if(found==resident.end()){reason="missing_global_source";return -ENOENT;}
   auto *candidate=member.effects.getAsObject();
   bool differential=candidate && candidate->getInteger("format")==2;
   // A differential unit is resolved against each actual resident below.
   // Individual completeness is deliberately not its admission condition.
   if(!differential && !complete(member.effects)){reason="unresolved_source_effects";return -EOPNOTSUPP;}
   for(auto &entry:found->second){
    auto &old=entry.effects;
    ++compared;
    bool removal=false;
    if(auto *extension=member.extensions.getAsObject())removal=extension->getBoolean("closed_syscall_no_effects").value_or(false);
    if(!differential && !(removal && domain==Domain::ClosedSyscall) && !complete(old)){reason="unresolved_running_source";return -EOPNOTSUPP;}
    auto comparison=removal && domain==Domain::ClosedSyscall ?
      ebpfos::effects::closedSyscallNoEffects(old,member.effects,member.extensions) :
      ebpfos::effects::compare(old,member.effects,member.extensions);
    if(!comparison.getBoolean("allowed").value_or(false)){
     reason=comparison.getString("reason").value_or("source_effects_differ").str();return -EPROTOTYPE;
    }
    narrowed|=comparison.getString("reason")=="source_effects_within_contract" ||
      (differential && (comparison.getInteger("affected_old_effects").value_or(0)>0 || comparison.getInteger("affected_new_effects").value_or(0)>0));
    extended|=comparison.getBoolean("extension_used").value_or(false);
   }
  }
  reason=extended ? "shared_state_effects_extended" : narrowed ? "shared_state_effects_within_contract" : "shared_state_effects_equal";return 0;
 }
 void published(std::vector<Member> members,const std::string &owner={}){
  for(auto &member:members)resident[member.function].push_back({std::move(member.effects),owner});
 }
 unsigned retire(const std::string &owner){
  if(owner.empty())return 0; // Global and untracked native code stay resident.
  unsigned removed=0;
  for(auto &function:resident){
   auto &entries=function.second;
   for(auto it=entries.begin();it!=entries.end();){
    if(it->owner==owner){it=entries.erase(it);++removed;}else ++it;
   }
  }
  return removed;
 }
};
#endif
