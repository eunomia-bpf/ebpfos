// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Support/JSON.h"
#include <algorithm>
#include <cstdint>
#include <map>
#include <set>
#include <string>

namespace ebpfos::effects {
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
// Only ordinary store values may be abstracted. Destinations, object/argument
// identities, layouts, read dependencies, calls, atomics, CFG and protocol
// order remain exact. This checks source effect envelopes, not algorithms,
// memory safety, termination or runtime fault rollback.
inline llvm::json::Object compare(const llvm::json::Value &old,const llvm::json::Value &candidate,
                                 const llvm::json::Value &extensions=nullptr) {
  using namespace llvm;
  auto *a=old.getAsObject();auto *b=candidate.getAsObject();
  auto refuse=[](StringRef reason){return json::Object{{"allowed",false},{"reason",reason},{"differences",json::Array{}}};};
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
  StringRef reason=!allowed ? "source_effects_differ" : check.extended ? "source_effects_extended" :
      check.contained ? "source_effects_within_contract" : "source_effects_equal";
  return json::Object{{"allowed",allowed},{"reason",reason},{"differences",std::move(check.differences)},
      {"checked_write_ranges",check.checked},{"extension_used",allowed && check.extended}};
}
} // namespace ebpfos::effects
