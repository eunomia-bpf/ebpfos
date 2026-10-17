// SPDX-License-Identifier: GPL-2.0-only
// Append new substrate interfaces without renumbering retained native contracts.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/btf.h>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <vector>

static std::vector<unsigned> references(const btf_type *t) {
 std::vector<unsigned> offsets;
 auto word=[&](const void *p){offsets.push_back((const char*)p-(const char*)t);};
 switch(btf_kind(t)) {
 case BTF_KIND_PTR:case BTF_KIND_TYPEDEF:case BTF_KIND_VOLATILE:
 case BTF_KIND_CONST:case BTF_KIND_RESTRICT:case BTF_KIND_FUNC:
 case BTF_KIND_TYPE_TAG:case BTF_KIND_VAR:case BTF_KIND_DECL_TAG:
  word(&t->type);break;
 case BTF_KIND_ARRAY:word(&btf_array(t)->type);word(&btf_array(t)->index_type);break;
 case BTF_KIND_STRUCT:case BTF_KIND_UNION:
  for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_members(t)[i].type);break;
 case BTF_KIND_FUNC_PROTO:
  word(&t->type);for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_params(t)[i].type);break;
 case BTF_KIND_DATASEC:
  for(unsigned i=0;i<btf_vlen(t);++i)word(&btf_var_secinfos(t)[i].type);break;
 case BTF_KIND_INT:case BTF_KIND_ENUM:case BTF_KIND_ENUM64:case BTF_KIND_FLOAT:case BTF_KIND_FWD:break;
 default:throw std::runtime_error("unsupported BTF kind");
 }
 return offsets;
}
int main(int argc,char **argv)try {
 if(argc<5)return 2;
 btf *target=btf__parse(argv[1],nullptr),*source=btf__parse(argv[2],nullptr);
 if(libbpf_get_error(target)||libbpf_get_error(source))return 3;
 unsigned before_count=btf__type_cnt(target),before_bytes=0;
 const void *raw=btf__raw_data(target,&before_bytes);
 std::vector<char> before((const char*)raw,(const char*)raw+before_bytes);
 // Split-BTF dedup leaves the base image immutable and resolves fresh
 // DWARF forward declarations in that complete type context. A global dedup
 // would renumber already registered interfaces.
 btf *extension=btf__new_empty_split(target);
 if(libbpf_get_error(extension))throw std::runtime_error("cannot prepare interface extension");
 std::map<std::pair<unsigned,std::string>,std::vector<unsigned>> records;
 for(unsigned id=1;id<before_count;++id) {
  auto *t=btf__type_by_id(target,id);
  if(btf_is_struct(t)||btf_is_union(t))
   records[{btf_kind(t),btf__name_by_offset(target,t->name_off)}].push_back(id);
 }
 unsigned completed=0;
 using Tags=std::set<std::tuple<unsigned,int,std::string>>;
 std::map<std::pair<btf*,unsigned>,Tags> tags;
 for(auto *image:{target,source})for(unsigned id=1;id<btf__type_cnt(image);++id) {
  auto *t=btf__type_by_id(image,id);if(btf_is_decl_tag(t))
   tags[{image,t->type}].insert({btf_kflag(t),btf_decl_tag(t)->component_idx,
                               btf__name_by_offset(image,t->name_off)});
 }
 std::map<unsigned,unsigned> forwards;
 for(unsigned id=1;id<btf__type_cnt(source);++id) {
  auto *t=btf__type_by_id(source,id);if(!btf_is_fwd(t))continue;
  auto found=records.find({btf_kflag(t)?BTF_KIND_UNION:BTF_KIND_STRUCT,
                         btf__name_by_offset(source,t->name_off)});
  if(found!=records.end() && found->second.size()==1 &&
     tags[{source,id}]==tags[{target,found->second.front()}])
   forwards[id]=found->second.front();
 }
 using Pair=std::tuple<btf*,unsigned,btf*,unsigned>;
 auto equal=[&](auto &self,btf *a,unsigned ai,btf *b,unsigned bi,std::set<Pair> &seen)->bool {
  if(a==source && forwards.count(ai)){ai=forwards.at(ai);a=target;}
  if(b==source && forwards.count(bi)){bi=forwards.at(bi);b=target;}
  if(!ai || !bi)return ai==bi;if(a==b && ai==bi)return true;
  auto *x=btf__type_by_id(a,ai),*y=btf__type_by_id(b,bi);
  if(!x || !y || x->info!=y->info ||
     strcmp(btf__name_by_offset(a,x->name_off),btf__name_by_offset(b,y->name_off)) ||
     tags[{a,ai}]!=tags[{b,bi}])return false;
  if(!seen.insert({a,ai,b,bi}).second)return true;
  auto child=[&](unsigned p,unsigned q){return self(self,a,p,b,q,seen);};
  auto name=[&](unsigned p,unsigned q){return !strcmp(btf__name_by_offset(a,p),btf__name_by_offset(b,q));};
  switch(btf_kind(x)) {
  case BTF_KIND_PTR:case BTF_KIND_TYPEDEF:case BTF_KIND_VOLATILE:
  case BTF_KIND_CONST:case BTF_KIND_RESTRICT:case BTF_KIND_TYPE_TAG:
   return child(x->type,y->type);
  case BTF_KIND_STRUCT:case BTF_KIND_UNION:
   if(x->size!=y->size)return false;
   for(unsigned i=0;i<btf_vlen(x);++i) {
    auto p=btf_members(x)[i],q=btf_members(y)[i];
    if(p.offset!=q.offset || !name(p.name_off,q.name_off) || !child(p.type,q.type))return false;
   }return true;
  case BTF_KIND_FUNC_PROTO:
   if(!child(x->type,y->type))return false;
   for(unsigned i=0;i<btf_vlen(x);++i)
    if(!child(btf_params(x)[i].type,btf_params(y)[i].type))return false;
   return true;
  case BTF_KIND_ARRAY: {
   auto *p=btf_array(x),*q=btf_array(y);
   return p->nelems==q->nelems && child(p->type,q->type) && child(p->index_type,q->index_type);
  }
  case BTF_KIND_INT:return x->size==y->size &&
   btf_int_encoding(x)==btf_int_encoding(y) && btf_int_offset(x)==btf_int_offset(y) &&
   btf_int_bits(x)==btf_int_bits(y);
  case BTF_KIND_FLOAT:return x->size==y->size;
  case BTF_KIND_FWD:return true;
  case BTF_KIND_ENUM:
   if(x->size!=y->size)return false;
   for(unsigned i=0;i<btf_vlen(x);++i)
    if(btf_enum(x)[i].val!=btf_enum(y)[i].val || !name(btf_enum(x)[i].name_off,btf_enum(y)[i].name_off))return false;
   return true;
  case BTF_KIND_ENUM64:
   if(x->size!=y->size)return false;
   for(unsigned i=0;i<btf_vlen(x);++i) {
    auto p=btf_enum64(x)[i],q=btf_enum64(y)[i];
    if(p.val_lo32!=q.val_lo32 || p.val_hi32!=q.val_hi32 || !name(p.name_off,q.name_off))return false;
   }return true;
  default:return false;
  }
 };
 std::map<unsigned,unsigned> ids;
 auto copy=[&](auto &self,unsigned id)->unsigned {
  if(!id)return 0;if(ids.count(id))return ids.at(id);
  const btf_type *t=btf__type_by_id(source,id);if(!t)throw std::runtime_error("missing source type");
  // An isolated interface's DWARF can omit a pointee definition. Complete
  // that declaration only from the unique existing native C tag; ambiguity
  // stays unresolved. No source field/layout is replaced by this completion.
  if(forwards.count(id)) {
   ++completed;return ids[id]=forwards.at(id);
  }
  // libbpf split dedup cannot always fold recursive definitions against an
  // immutable base. Reuse only the unique retained C record after comparing
  // its entire graph, including qualifiers and declaration annotations.
  if(btf_is_struct(t)||btf_is_union(t)) {
   auto found=records.find({btf_kind(t),btf__name_by_offset(source,t->name_off)});
   if(found!=records.end() && found->second.size()==1) {
    std::set<Pair> seen;unsigned old=found->second.front();
    if(equal(equal,source,id,target,old,seen))return ids[id]=old;
    throw std::runtime_error(std::string("conflicting retained record graph: ")+
                            btf__name_by_offset(source,t->name_off));
   }
  }
  auto offsets=references(t);int next=btf__add_type(extension,source,t);
  if(next<0)throw std::runtime_error("cannot append type");ids[id]=next;
  for(unsigned offset:offsets){
   unsigned original;std::memcpy(&original,(const char*)t+offset,sizeof(original));
   unsigned mapped=self(self,original);
   // Appending children may reallocate target's type buffer.
   char *destination=(char*)btf__type_by_id(extension,next);
   std::memcpy(destination+offset,&mapped,sizeof(mapped));
  }
  return next;
 };
 std::vector<unsigned> functions;
 for(int i=4;i<argc;++i){
  if(btf__find_by_name_kind(target,argv[i],BTF_KIND_FUNC)>0)throw std::runtime_error("existing interface collision");
  unsigned found=0;
  for(unsigned id=1;id<btf__type_cnt(source);++id){
   const auto *t=btf__type_by_id(source,id);
   if(btf_is_func(t)&&!strcmp(argv[i],btf__name_by_offset(source,t->name_off))){if(found)throw std::runtime_error("ambiguous source function");found=id;}
  }
  if(!found)throw std::runtime_error("missing source function");
  copy(copy,found);functions.push_back(found);
 }
 // Preserve actual argument/function annotations as well as their prototypes.
 for(unsigned id=1;id<btf__type_cnt(source);++id){
  const auto *t=btf__type_by_id(source,id);
  if(!btf_is_decl_tag(t))continue;
  if(ids.count(t->type))copy(copy,id);
 }
 unsigned copied=btf__type_cnt(extension)-before_count;
 if(btf__dedup(extension,nullptr))throw std::runtime_error("cannot deduplicate interface extension");
 // A changed nominal graph must not introduce a second CO-RE candidate for
 // existing entries. New annotations must not strengthen a retained type.
 for(unsigned id=before_count;id<btf__type_cnt(extension);++id) {
  auto *t=btf__type_by_id(extension,id);unsigned kind=btf_kind(t);
  const char *name=btf__name_by_offset(extension,t->name_off);
  if(*name && (btf_is_struct(t)||btf_is_union(t)||btf_is_typedef(t)||btf_is_int(t)||
      btf_is_enum(t)||btf_is_enum64(t)||btf_is_float(t)||btf_is_fwd(t)) &&
      btf__find_by_name_kind(target,name,kind)>0)
   throw std::runtime_error(std::string("conflicting retained nominal type: ")+name);
  if(btf_is_decl_tag(t) && t->type<before_count) {
   bool present=false;
   for(unsigned old=1;old<before_count;++old) {
    auto *tag=btf__type_by_id(target,old);
    present |= btf_is_decl_tag(tag) && tag->type==t->type &&
      btf_kflag(tag)==btf_kflag(t) &&
      btf_decl_tag(tag)->component_idx==btf_decl_tag(t)->component_idx &&
      !strcmp(name,btf__name_by_offset(target,tag->name_off));
   }
   if(!present)throw std::runtime_error("new annotation on retained type");
  }
 }
 for(unsigned id=before_count;id<btf__type_cnt(extension);++id)
  if(btf__add_type(target,extension,btf__type_by_id(extension,id))!=int(id))
   throw std::runtime_error("cannot flatten interface extension");
 unsigned bytes=0;raw=btf__raw_data(target,&bytes);
 const auto *a=(const btf_header*)before.data(),*b=(const btf_header*)raw;
 const char *old_base=before.data()+a->hdr_len,*new_base=(const char*)raw+b->hdr_len;
 if(memcmp(old_base+a->type_off,new_base+b->type_off,a->type_len)||
    memcmp(old_base+a->str_off,new_base+b->str_off,a->str_len))throw std::runtime_error("retained contracts changed");
 std::ofstream out(argv[3],std::ios::binary);out.write((const char*)raw,bytes);if(!out)return 4;
 std::cout<<"{\"retained_types\":"<<before_count-1<<",\"appended_types\":"<<btf__type_cnt(target)-before_count<<",\"completed_forward_declarations\":"<<completed<<",\"reused_types\":"<<copied-(btf__type_cnt(target)-before_count)<<",\"functions\":"<<functions.size()<<",\"old_contract_bytes_equal\":true}\n";
 btf__free(extension);
 btf__free(source);btf__free(target);return 0;
}catch(const std::exception &error){std::cerr<<error.what()<<'\n';return 1;}
