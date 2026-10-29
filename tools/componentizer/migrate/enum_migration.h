// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallString.h"
#include <map>
#include <stdexcept>
static llvm::cl::list<std::string> fieldEnums("field-enum",
  llvm::cl::desc("Declared enum correspondence: FIELD=OLD_NAME:NEW_NAME,...; all names required"));
namespace enum_migration {
struct Value {llvm::APInt before,after;std::string beforeName,afterName;};
inline std::string bits(const llvm::APInt &value) {
 llvm::SmallString<24> text;value.toString(text,10,false);return text.str().str();
}
inline std::map<std::string,llvm::APInt> values(e2::BtfModel &model,const e2::Field &field) {
 unsigned id=field.id;while(btf_is_typedef(model.type(id)))id=model.type(id)->type;
 auto *type=model.type(id);auto width=field.size;
 if((!btf_is_enum(type)&&!btf_is_enum64(type)) ||
    (width!=8&&width!=16&&width!=32&&width!=64) || type->size*8!=width || !btf_vlen(type))
  throw std::runtime_error("enum migration requires a complete unqualified 1/2/4/8-byte enum: "+field.name);
 std::map<std::string,llvm::APInt> result;
 for(unsigned i=0;i<btf_vlen(type);++i) {
  uint64_t raw;
  if(btf_is_enum64(type)) {
   const auto &value=btf_enum64(type)[i];
   raw=(uint64_t(value.val_hi32)<<32)|value.val_lo32;
  } else {
   const auto &value=btf_enum(type)[i];
   raw=btf_kflag(type)?uint64_t(int64_t(value.val)):uint64_t(uint32_t(value.val));
  }
  llvm::APInt value(64,raw),narrow=value.zextOrTrunc(width);
  if((btf_kflag(type)?narrow.sextOrTrunc(64):narrow.zextOrTrunc(64))!=value)
   throw std::runtime_error("enum constant outside its BTF representation: "+field.name);
  auto name=model.enumeratorName(id,i);
  if(name.empty()||!result.emplace(name,narrow).second)
   throw std::runtime_error("ambiguous enum constant: "+field.name);
 }
 return result;
}
inline std::vector<Value> mapping(e2::BtfModel &old,const e2::Field &a,
 e2::BtfModel &next,const e2::Field &z,llvm::StringRef declaration) {
 auto before=values(old,a),after=values(next,z);
 std::set<std::string> usedBefore,usedAfter;std::vector<Value> result;
 if(declaration.ends_with(","))throw std::runtime_error("trailing enum mapping separator: "+a.name);
 while(!declaration.empty()) {
  auto split=declaration.split(',');auto pair=split.first.split(':');
  auto from=before.find(pair.first.str()),to=after.find(pair.second.str());
  if(from==before.end()||to==after.end()||!usedBefore.insert(from->first).second||
     !usedAfter.insert(to->first).second)
   throw std::runtime_error("enum mapping needs unique declared names: "+a.name);
  for(auto &previous:result) {
   if((previous.before==from->second)!=(previous.after==to->second))
    throw std::runtime_error("enum values require a reversible correspondence: "+a.name);
  }
  result.push_back({from->second,to->second,from->first,to->first});declaration=split.second;
 }
 if(usedBefore.size()!=before.size()||usedAfter.size()!=after.size())
  throw std::runtime_error("enum mapping must cover every named value in both layouts: "+a.name);
 return result;
}
}
