// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Support/JSON.h"
#include "llvm/Support/raw_ostream.h"
#include <algorithm>
#include <cstdint>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace ebpfos::effects {
namespace differential {
inline llvm::json::Object compare(const llvm::json::Value &,const llvm::json::Value &,const llvm::json::Value &);
}
struct WriteRange {unsigned bits;uint64_t minimum,maximum;};
inline bool range(const llvm::json::Value *value,WriteRange &out) {
  auto *object=value ? value->getAsObject() : nullptr;if(!object)return false;
  auto bits=object->getInteger("bits");auto lo=object->getString("minimum"),hi=object->getString("maximum");
  if(!bits || *bits<1 || *bits>64 || !lo || !hi || lo->getAsInteger(10,out.minimum) ||
      hi->getAsInteger(10,out.maximum) || out.minimum>out.maximum)return false;
  out.bits=*bits;
  return out.bits==64 || out.maximum<=(uint64_t(1)<<out.bits)-1;
}
inline bool contains(const WriteRange &old,const WriteRange &candidate) {
  return old.bits==candidate.bits && old.minimum<=candidate.minimum && candidate.maximum<=old.maximum;
}
inline std::string pointerKey(llvm::StringRef key) {
  std::string result;
  for(char c:key)result+=c=='~' ? "~0" : c=='/' ? "~1" : std::string(1,c);
  return result;
}
struct ContractComparison {
  llvm::json::Array differences;
  std::map<std::string,WriteRange> extensions;
  bool shared=false,contained=false,extended=false;
  unsigned checked=0;
  void difference(const std::string &path,const llvm::json::Value &old,const llvm::json::Value &candidate) {
    differences.push_back(llvm::json::Object{{"path",path},{"old",old},{"new",candidate}});
  }
  bool declarations(const llvm::json::Value &value) {
    if(value.getAsNull())return true;
    auto *object=value.getAsObject();if(!object || object->getInteger("format")!=1)return false;
    auto *items=object->getArray("write_ranges");if(!items || object->size()!=2)return false;
    for(auto &item:*items) {
      auto *record=item.getAsObject();if(!record || record->size()!=4)return false;
      auto path=record->getString("path");WriteRange bounds;
      if(!path || path->empty() || path->front()!='/' || !range(&item,bounds) ||
          !extensions.emplace(path->str(),bounds).second)return false;
    }
    return true;
  }
  void compare(const llvm::json::Value &old,const llvm::json::Value &candidate,const std::string &path="") {
    if(old==candidate)return;
    auto *a=old.getAsObject();auto *b=candidate.getAsObject();
    if(a && b) {
      WriteRange before{},after{};bool writeRange=false;
      if(shared && a->getString("kind")=="write" && b->getString("kind")=="write" &&
          a->getString("order").value_or("").starts_with("0:scope=") &&
          b->getString("order").value_or("").starts_with("0:scope=")) {
        auto *ar=a->getObject("value_range"),*br=b->getObject("value_range");
        writeRange=ar && br && ar->getString("interpretation")=="unsigned_new_word" &&
            br->getString("interpretation")=="unsigned_new_word" &&
            range(a->get("value_range"),before) && range(b->get("value_range"),after);
        if(writeRange)writeRange=a->getBoolean("range_independent")==true && b->getBoolean("range_independent")==true;
        if(writeRange)writeRange=!a->getBoolean("overlapping").value_or(false) && !b->getBoolean("overlapping").value_or(false);
      }
      if(writeRange) {
        ++checked;bool allowed=contains(before,after);
        auto extension=extensions.find(path);
        if(!allowed && extension!=extensions.end() && contains(extension->second,before) &&
            contains(extension->second,after)) {allowed=true;extended=true;}
        if(allowed)contained=true;
        else difference(path+"/value_range",*a->get("value_range"),*b->get("value_range"));
      }
      std::set<std::string> keys;
      for(auto &entry:*a)keys.insert(entry.first.str());
      for(auto &entry:*b)keys.insert(entry.first.str());
      for(auto &key:keys) {
        if(shared && a->getString("kind")=="write" && b->getString("kind")=="write" && key=="range_independent")continue;
        if(writeRange && (key=="value" || key=="value_range"))continue;
        auto *left=a->get(key),*right=b->get(key);
        auto where=path+"/"+pointerKey(key);
        if(!left || !right)difference(where,left ? *left : llvm::json::Value(nullptr),right ? *right : llvm::json::Value(nullptr));
        else compare(*left,*right,where);
      }
      return;
    }
    auto *aa=old.getAsArray();auto *bb=candidate.getAsArray();
    if(aa && bb) {
      if(aa->size()!=bb->size())difference(path+"/length",int64_t(aa->size()),int64_t(bb->size()));
      for(size_t i=0;i<std::min(aa->size(),bb->size());++i)compare((*aa)[i],(*bb)[i],path+"/"+std::to_string(i));
    } else difference(path,old,candidate);
  }
};

// A guard may skip an entire ordinary update. Every terminating path must
// retain the original sequence or perform no memory effects. Refuse loops,
// partial updates, volatile/atomic accesses and any call or protocol event.
// This compares source effects only; it proves neither the guard's intent nor
// memory safety or termination of the executable replacement.
inline bool guardedUpdate(const llvm::json::Value &old,const llvm::json::Value &candidate,
                          ContractComparison &check) {
  using namespace llvm;
  auto *a=old.getAsObject(),*b=candidate.getAsObject();
  auto *ad=a->getObject("definitions"),*bd=b->getObject("definitions");
  if(!ad || !bd || ad->size()!=1 || bd->size()!=1)return false;
  auto *af=ad->getObject("$entry"),*bf=bd->getObject("$entry");
  if(!af || !bf)return false;
  auto *ab=af->getArray("blocks"),*bb=bf->getArray("blocks");
  if(!ab || !bb || ab->size()!=1 || bb->size()<2)return false;
  auto *original=(*ab)[0].getAsObject();
  if(!original || original->getString("terminator")!="ret" || original->get("return"))return false;
  auto *originalSuccessors=original->getArray("successors"),*events=original->getArray("events");
  if(!originalSuccessors || !originalSuccessors->empty() || !events || events->empty())return false;
  auto ordinary=[](const json::Value &value) {
    auto *event=value.getAsObject();if(!event || event->getBoolean("volatile")!=false)return false;
    auto kind=event->getString("kind");
    if(kind=="byte_operation")return true;
    return (kind=="read" || kind=="write") &&
        event->getString("order").value_or("").starts_with("0:scope=");
  };
  for(auto &event:*events)if(!ordinary(event))return false;
  json::Object ah=*a,bh=*b,afh=*af,bfh=*bf;
  ah.erase("definitions");bh.erase("definitions");afh.erase("blocks");bfh.erase("blocks");
  check.compare(json::Value(std::move(ah)),json::Value(std::move(bh)));
  check.compare(json::Value(std::move(afh)),json::Value(std::move(bfh)),"/definitions/$entry");
  if(!check.differences.empty())return false;
  std::vector<std::vector<unsigned>> successors(bb->size());
  std::vector<unsigned> incoming(bb->size());
  std::vector<const json::Array *> blockEvents;
  for(unsigned i=0;i<bb->size();++i) {
    auto *block=(*bb)[i].getAsObject();if(!block || block->get("return"))return false;
    for(auto &entry:*block)
      if(entry.first!="events" && entry.first!="successors" && entry.first!="terminator" && entry.first!="condition")return false;
    auto *body=block->getArray("events"),*edges=block->getArray("successors");
    if(!body || !edges)return false;
    blockEvents.push_back(body);
    auto terminator=block->getString("terminator");
    if(terminator=="ret") {
      if(!edges->empty() || block->get("condition"))return false;
    } else if(terminator=="br") {
      if(edges->size()!=1 && edges->size()!=2)return false;
      if((edges->size()==2)!=bool(block->getString("condition")))return false;
    } else return false;
    // Integer merges used only by the discarded integer entry return are
    // irrelevant to shared effects. A reference from an effect or a guard
    // remains exact and is refused by this deliberately small rule.
    if(auto condition=block->getString("condition"))
      if(condition->contains("scalar-merge("))return false;
    for(auto &event:*body) {
      auto *object=event.getAsObject();if(!object)return false;
      if(object->getString("kind")=="scalar_merge")continue;
      if(!ordinary(event))return false;
      std::string text;raw_string_ostream serialized(text);serialized<<event;
      if(StringRef(serialized.str()).contains("scalar-merge("))return false;
    }
    for(auto &edge:*edges) {
      auto next=edge.getAsInteger();if(!next || *next<0 || uint64_t(*next)>=bb->size())return false;
      successors[i].push_back(*next);++incoming[*next];
    }
  }
  if(incoming[0])return false;
  std::vector<unsigned> ready;
  for(unsigned i=0;i<incoming.size();++i)if(!incoming[i])ready.push_back(i);
  if(ready.size()!=1 || ready[0]!=0)return false;
  std::vector<std::set<unsigned>> states(bb->size());states[0].insert(0);
  bool skipped=false,retained=false;
  for(unsigned head=0;head<ready.size();++head) {
    unsigned block=ready[head];if(states[block].empty())return false;
    for(unsigned state:states[block]) {
      for(auto &event:*blockEvents[block]) {
        if(event.getAsObject()->getString("kind")=="scalar_merge")continue;
        if(state>=events->size())return false;
        ContractComparison pair;pair.shared=true;pair.extensions=check.extensions;
        pair.compare((*events)[state],event,"/definitions/$entry/blocks/0/events/"+std::to_string(state));
        if(!pair.differences.empty())return false;
        check.checked+=pair.checked;check.extended|=pair.extended;
        ++state;
      }
      if(successors[block].empty()) {
        if(state==0)skipped=true;
        else if(state==events->size())retained=true;
        else return false;
      } else for(unsigned next:successors[block])states[next].insert(state);
    }
    for(unsigned next:successors[block])if(!--incoming[next])ready.push_back(next);
  }
  if(ready.size()!=bb->size() || !skipped || !retained)return false;
  check.contained=true;
  return true;
}

// A real syscall entry has no incoming kernel lock/RCU/reference transfer:
// its caller is user mode. An explicitly declared replacement with no memory
// accesses or calls can remove all original effects at that boundary. This
// does not resolve the original effects, and is invalid for internal/object
// functions (for example a release function that owes its caller an unlock).
// The task importer must still validate the actual syscall-table slot.
inline llvm::json::Object closedSyscallNoEffects(const llvm::json::Value &old,
 const llvm::json::Value &candidate,const llvm::json::Value &extension) {
 using namespace llvm;
 auto refuse=[](StringRef reason){return json::Object{{"allowed",false},{"reason",reason},{"differences",json::Array{}}};};
 auto *e=extension.getAsObject(),*a=old.getAsObject(),*b=candidate.getAsObject();
 if(!e || e->size()!=2 || e->getInteger("format")!=1 ||
    e->getBoolean("closed_syscall_no_effects")!=true)return refuse("invalid_closed_syscall_extension");
 if(!a || !b || a->getInteger("format")!=1 || b->getInteger("format")!=1 ||
    a->getString("comparison")!="shared-state" || b->getString("comparison")!="shared-state" ||
    a->getString("function")!="$entry" || b->getString("function")!="$entry")return refuse("unsupported_effect_format");
 if(b->getBoolean("complete")!=true)return refuse("unresolved_source_effects");
 for(StringRef key:{"target","data_layout","primitive_contracts"})
  if(!a->get(key) || !b->get(key) || *a->get(key)!=*b->get(key))return refuse("source_interface_differs");
 auto *ad=a->getObject("definitions"),*bd=b->getObject("definitions");
 auto *af=ad?ad->getObject("$entry"):nullptr,*bf=bd?bd->getObject("$entry"):nullptr;
 if(!af || !bf || bd->size()!=1 || bf->getBoolean("effect_free_integer_entry")!=true)
  return refuse("replacement_has_shared_effects");
 auto *blocks=bf->getArray("blocks");
 if(!blocks || !blocks->empty())return refuse("replacement_has_shared_effects");
 for(StringRef key:{"signature","ir_signature","calling_convention"})
  if(!af->get(key) || !bf->get(key) || *af->get(key)!=*bf->get(key))return refuse("source_interface_differs");
 return json::Object{{"allowed",true},{"reason","declared_closed_syscall_effect_removal"},
  {"differences",json::Array{}},{"extension_used",true},
  {"original_effects_complete",a->getBoolean("complete").value_or(false)},
  {"unresolved_old",a->get("unresolved")?*a->get("unresolved"):json::Value(json::Array{})}};
}

// Ordinary store values may narrow; a guard may skip a complete ordinary
// update as above. Object identities, layouts, read dependencies, calls,
// atomics and protocol order remain exact. This is no algorithm, memory
// safety, termination or runtime rollback proof.
inline llvm::json::Object compare(const llvm::json::Value &old,const llvm::json::Value &candidate,
                                 const llvm::json::Value &extensions=nullptr) {
  using namespace llvm;
  auto *a=old.getAsObject();auto *b=candidate.getAsObject();
  auto refuse=[](StringRef reason){return json::Object{{"allowed",false},{"reason",reason},{"differences",json::Array{}}};};
  if((a && a->getInteger("format")==2) || (b && b->getInteger("format")==2))
    return differential::compare(old,candidate,extensions);
  if(!a || !b || a->getInteger("format")!=1 || b->getInteger("format")!=1)return refuse("unsupported_effect_format");
  if(!a->getBoolean("complete").value_or(false) || !b->getBoolean("complete").value_or(false)) {
    auto result=refuse("unresolved_source_effects");
    result["unresolved_old"]=a->get("unresolved") ? *a->get("unresolved") : json::Value(json::Array{});
    result["unresolved_new"]=b->get("unresolved") ? *b->get("unresolved") : json::Value(json::Array{});
    return result;
  }
  ContractComparison check;
  if(!check.declarations(extensions))return refuse("invalid_effect_extension");
  check.shared=a->getString("comparison")=="shared-state" && b->getString("comparison")=="shared-state";
  if(!check.shared && !check.extensions.empty())return refuse("extension_requires_shared_state");
  check.compare(old,candidate);
  bool allowed=check.differences.empty();
  bool guarded=false;
  if(!allowed && check.shared) {
    ContractComparison envelope;envelope.shared=true;envelope.extensions=check.extensions;
    if(guardedUpdate(old,candidate,envelope)) {
      check=std::move(envelope);allowed=guarded=true;
    }
  }
  StringRef reason=!allowed ? "source_effects_differ" : check.extended ? "source_effects_extended" :
      check.contained ? "source_effects_within_contract" : "source_effects_equal";
  return json::Object{{"allowed",allowed},{"reason",reason},{"differences",std::move(check.differences)},
      {"checked_write_ranges",check.checked},{"extension_used",allowed && check.extended},
      {"guarded_update",guarded}};
}
} // namespace ebpfos::effects

#include "differential.h"
