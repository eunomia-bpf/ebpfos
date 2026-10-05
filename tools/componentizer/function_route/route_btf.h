// SPDX-License-Identifier: GPL-2.0-only
#ifndef EBPFOS_ROUTE_BTF_H
#define EBPFOS_ROUTE_BTF_H
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include "llvm/Support/JSON.h"
#include "llvm/Support/SHA256.h"
#include "llvm/ADT/StringExtras.h"
#include <map>
#include <set>
#include <string>
#include <vector>

namespace ebpfos {
struct Signature {
  std::string result, error;
  std::vector<std::string> args;
  std::vector<unsigned> ids;
  std::set<unsigned> tagged;
  unsigned resultId = 0;
  explicit operator bool() const { return error.empty(); }
};
inline bool identifier(llvm::StringRef s) {
  if (s.empty() || !(llvm::isAlpha(s.front()) || s.front() == '_')) return false;
  for (char c : s) if (!llvm::isAlnum(c) && c != '_') return false;
  return true;
}
inline std::string digest(llvm::StringRef text) {
  llvm::SHA256 hash; hash.update(text);
  return llvm::toHex(hash.final(), true).substr(0,12);
}
inline bool pointer(llvm::StringRef s) { return s.contains('*'); }
struct BTF {
  struct btf *data = nullptr;
  std::string error;
  std::set<std::string> declarations;
  std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> index;
  explicit BTF(const char *path) {
    data = btf__parse(path, nullptr);
    long err = libbpf_get_error(data);
    if (err) { data = nullptr; error = "cannot parse matching image BTF: " + std::to_string(err); }
    else for(unsigned i=1;i<btf__type_cnt(data);i++)index[{btf_kind(type(i)),name(i)}].push_back(i);
  }
  ~BTF() { btf__free(data); }
  const btf_type *type(unsigned id) const { return btf__type_by_id(data,id); }
  std::string name(unsigned id) const {
    auto *t = type(id); return t ? btf__name_by_offset(data,t->name_off) : "";
  }
  unsigned strip(unsigned id, bool tags = true) const {
    std::set<unsigned> seen;
    while (id && seen.insert(id).second) {
      auto *t = type(id); if (!t) return 0;
      unsigned k = btf_kind(t);
      if (k != BTF_KIND_TYPEDEF && k != BTF_KIND_CONST && k != BTF_KIND_VOLATILE &&
          k != BTF_KIND_RESTRICT && (!tags || k != BTF_KIND_TYPE_TAG)) break;
      id = t->type;
    }
    return id;
  }
  std::vector<unsigned> find(unsigned kind, llvm::StringRef spelling) const {
    auto found=index.find({kind,spelling.str()});
    return found==index.end() ? std::vector<unsigned>{} : found->second;
  }

  int scalarSize(unsigned id) const {
    id=strip(id); auto *t=type(id); if (!id || !t) return 0;
    unsigned k=btf_kind(t);
    return k==BTF_KIND_INT || k==BTF_KIND_ENUM || k==BTF_KIND_ENUM64 ? t->size : 0;
  }
  unsigned singleton(unsigned id) const {
    std::set<unsigned> seen;
    while (id && seen.insert(id).second) {
      unsigned next=strip(id); if (next!=id) {id=next;continue;}
      auto *t=type(id);
      if (t && btf_is_array(t) && btf_array(t)->nelems==1) {id=btf_array(t)->type;continue;}
      break;
    }
    return id;
  }
  std::string integerRecord(unsigned id) const {
    auto *t=type(id); unsigned size=t->size;
    if (!(size==1 || size==2 || size==4 || size==8) || !btf_vlen(t)) return "";
    std::vector<std::pair<unsigned,unsigned>> spans; unsigned storageEnd=0;
    auto *members=btf_members(t);
    for(unsigned i=0;i<btf_vlen(t);i++) {
      unsigned member=strip(members[i].type); auto *mt=type(member);
      unsigned width=scalarSize(member)*8;
      if (!mt || !(width==8 || width==16 || width==32 || width==64)) return "";
      if (btf_is_int(mt) && (btf_int_offset(mt) || btf_int_bits(mt)!=width)) return "";
      unsigned offset=btf_member_bit_offset(t,i), bits=btf_member_bitfield_size(t,i);
      if(!bits) { if(offset%width)return ""; bits=width; }
      if(bits>width || offset+bits>size*8)return "";
      for(auto span:spans) if(offset<span.second && span.first<offset+bits)return "";
      spans.emplace_back(offset,offset+bits);
      storageEnd=std::max(storageEnd,((offset+bits+width-1)/width)*width);
    }
    return storageEnd==size*8 ? "u"+std::to_string(size*8) : "";
  }
  std::string spelling(unsigned id, std::string &failure, bool pointee=false,
                       std::set<unsigned> seen={}) {
    if(!id)return "void";
    if(!seen.insert(id).second) {failure="cyclic BTF type "+std::to_string(id);return "";}
    auto *t=type(id); if(!t){failure="missing BTF type";return "";}
    unsigned kind=btf_kind(t); auto n=name(id);
    if(kind==BTF_KIND_TYPE_TAG) {
      auto wrapped=spelling(t->type,failure,pointee,seen);
      return pointee || pointer(wrapped) ? (pointee ? "void" : "void *") : wrapped;
    }
    if(kind==BTF_KIND_TYPEDEF || kind==BTF_KIND_CONST || kind==BTF_KIND_VOLATILE || kind==BTF_KIND_RESTRICT)
      return spelling(t->type,failure,pointee,seen);
    if(kind==BTF_KIND_PTR)return spelling(t->type,failure,true,seen)+" *";
    if(pointee && (kind==BTF_KIND_FUNC_PROTO || kind==BTF_KIND_FWD))return "void";
    if(pointee && (kind==BTF_KIND_STRUCT || kind==BTF_KIND_UNION)) {
      if(!identifier(n))return "void";
      auto r=(kind==BTF_KIND_STRUCT ? "struct " : "union ")+n;
      declarations.insert(r+";"); return r;
    }
    if(kind==BTF_KIND_UNION && t->size==8 && btf_vlen(t)) {
      bool all=true;
      for(unsigned i=0;i<btf_vlen(t);i++)
        all &= !btf_member_bit_offset(t,i) && pointer(spelling(btf_members(t)[i].type,failure));
      if(all)return "void *";
    }
    if(kind==BTF_KIND_STRUCT) {
      auto *m=btf_members(t); auto count=btf_vlen(t); auto size=t->size;
      if((size==1 || size==2 || size==4 || size==8) && count==1 && !btf_member_bit_offset(t,0)) {
        auto field=spelling(singleton(m[0].type),failure);
        if(field=="u"+std::to_string(size*8) || field=="s"+std::to_string(size*8))return field;
        if(size==8 && pointer(field))return "void *";
        failure.clear();
      }
      if(size==16 && count==2 && !btf_member_bit_offset(t,0) && btf_member_bit_offset(t,1)==64) {
        auto a=spelling(m[0].type,failure), b=spelling(m[1].type,failure);
        if((a=="u64" || a=="s64") && (b=="u64" || b=="s64"))return "struct ebpfos_route_pair64";
        failure.clear();
      }
      auto scalar=integerRecord(id); if(!scalar.empty())return scalar;
    }
    if(kind!=BTF_KIND_INT && kind!=BTF_KIND_ENUM && kind!=BTF_KIND_ENUM64) {
      failure="unsupported BTF type "+std::to_string(id)+": "+std::to_string(kind); return "";
    }
    unsigned size=t->size;
    if(!(size==1 || size==2 || size==4 || size==8)){failure="unsupported integer size";return "";}
    bool sign=kind==BTF_KIND_INT ? btf_int_encoding(t)&BTF_INT_SIGNED : btf_kflag(t);
    return (sign ? "s" : "u")+std::to_string(size*8);
  }
  Signature signature(llvm::StringRef symbol) {
    Signature result;
    auto funcs=find(BTF_KIND_FUNC,symbol);
    if(funcs.size()!=1) {result.error="expected one BTF FUNC, found "+std::to_string(funcs.size());return result;}
    auto *proto=type(type(funcs[0])->type);
    if(!proto || !btf_is_func_proto(proto)){result.error="unsupported BTF prototype";return result;}
    result.resultId=proto->type;
    result.result=spelling(proto->type,result.error);
    for(unsigned i=0;i<btf_vlen(proto);i++) {
      unsigned id=btf_params(proto)[i].type;
      auto s=spelling(id,result.error); bool tagged=false;
      for(unsigned cur=id,steps=0;cur && steps<btf__type_cnt(data);steps++) {
        auto *t=type(cur); unsigned k=btf_kind(t); tagged|=k==BTF_KIND_TYPE_TAG;
        if(k!=BTF_KIND_PTR && k!=BTF_KIND_TYPEDEF && k!=BTF_KIND_CONST &&
           k!=BTF_KIND_VOLATILE && k!=BTF_KIND_RESTRICT && k!=BTF_KIND_TYPE_TAG)break;
        cur=t->type;
      }
      if(tagged && pointer(s))result.tagged.insert(result.args.size());
      if(s=="struct ebpfos_route_pair64") {
        result.args.insert(result.args.end(),{"u64","u64"}); result.ids.insert(result.ids.end(),{id,id});
      } else {result.args.push_back(s);result.ids.push_back(id);}
    }
    if(result.args.size()>(result.result=="struct ebpfos_route_pair64" ? 10u : 11u))result.error="unsupported BTF prototype";
    return result;
  }
};
}
#endif
