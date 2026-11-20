// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_model.h"
#include <algorithm>
#include <ostream>
#include <stdexcept>
namespace value_layout {
// The allocation owner retains one cell per object and conversion generation.
// Initialize on object birth, keep across rollback/reapply, release with owner.
// No address-keyed cache or invocation-time lookup is introduced.
inline std::string stateValueType(const std::string &record,const std::string &field) {
 return "__typeof__(((struct "+record+" *)0)->"+field+")";
}
inline void stateDeclaration(std::ostream &out,const std::string &record,
 const std::string &field,const std::string &value) {
 out<<"struct rt_migration_state { "<<stateValueType(record,field)<<" value; };\n"
    <<"void rt_migration_state_init(struct rt_migration_state *state) { state->value="<<value<<"ULL; }\n";
}
inline void stateWrappers(std::ostream &out,const std::string &before,
 const std::string &after,const std::string &value) {
 out<<"int rt_migrate_forward(const struct "<<before<<" *source,struct "<<after<<" *target) { return rt_migrate_forward_copy(source,target,"<<value<<"ULL); }\n"
    <<"int rt_migrate_reverse(const struct "<<after<<" *source,struct "<<before<<" *target) { struct rt_migration_state discarded; return rt_migrate_reverse_copy(source,target,&discarded.value); }\n"
    <<"int rt_migrate_forward_state(const struct "<<before<<" *source,struct "<<after<<" *target,const struct rt_migration_state *state) { return rt_migrate_forward_copy(source,target,state->value); }\n"
    <<"int rt_migrate_reverse_state(const struct "<<after<<" *source,struct "<<before<<" *target,struct rt_migration_state *state) { return rt_migrate_reverse_copy(source,target,&state->value); }\n";
}
struct Leaf { std::string path; uint64_t before,after,bytes; };
struct Pair { unsigned before,after; };
struct Plan { std::vector<Leaf> leaves;std::map<unsigned,unsigned> records; };
inline void match(e2::BtfModel &old,unsigned a,e2::BtfModel &next,unsigned z,
 uint64_t ao,uint64_t zo,const std::string &path,Plan &plan,const std::string &addition={},std::set<unsigned> seen={}) {
 a=old.resolve(a);z=next.resolve(z);auto *at=old.type(a),*zt=next.type(z);
 if(!seen.insert(a).second)throw std::runtime_error("recursive value layout");
 if(btf_is_int(at) && btf_is_int(zt)) {
  plan.leaves.push_back({path,ao,zo,at->size});return;
 }
 if(btf_is_array(at) && btf_is_array(zt)) {
  auto *aa=btf_array(at),*za=btf_array(zt);
  if(aa->nelems!=za->nelems || !aa->nelems)throw std::runtime_error("array shape changed");
  auto as=old.size(aa->type),zs=next.size(za->type);
  if(as<=0 || zs<=0)throw std::runtime_error("unknown array element extent");
  for(unsigned i=0;i<aa->nelems;++i)match(old,aa->type,next,za->type,ao+i*as,zo+i*zs,path+"["+std::to_string(i)+"]",plan,{},seen);
  return;
 }
 if(btf_is_struct(at) && btf_is_struct(zt)) {
  plan.records.emplace(a,z);
  // BtfModel exposes resolved named layouts, preserving source member names.
  auto &al=old.oneLayout(old.name(a));auto &zl=next.oneLayout(next.name(z));
  for(auto &af:al.fields) {
   auto found=std::find_if(zl.fields.begin(),zl.fields.end(),[&](auto &zf){return zf.name==af.name;});
   if(found==zl.fields.end())throw std::runtime_error("missing retained member: "+af.name);
   match(old,af.id,next,found->id,ao+af.bits/8,zo+found->bits/8,path+"."+af.name,plan,{},seen);
  }
  return;
 }
 throw std::runtime_error("requires pointer-free integer/array/record correspondence");
}
inline Plan make(e2::BtfModel &old,unsigned a,e2::BtfModel &next,unsigned z,const std::string &addition={}) {
 Plan plan;match(old,a,next,z,0,0,"",plan,addition);return plan;
}
}
