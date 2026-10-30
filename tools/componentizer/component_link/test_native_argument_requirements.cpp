// SPDX-License-Identifier: GPL-2.0-only
// Real BTF declarations compared with the existing kernel cold matcher.
#include "native_argument_requirements.h"
#include <cassert>
#include <cstdio>
#include <vector>
#include <utility>
#include <string>
using u32=unsigned;
#define btf_type_by_id btf__type_by_id
#define btf_name_by_offset btf__name_by_offset
#define btf_type_is_func btf_is_func
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_vlen btf_vlen
#ifndef EBPFOS_NATIVE_ARGUMENTS_HEADER
#define EBPFOS_NATIVE_ARGUMENTS_HEADER "../../../kernel/kernel/ebpfos/function_arguments.h"
#endif
#include EBPFOS_NATIVE_ARGUMENTS_HEADER
#undef btf_type_by_id
#undef btf_name_by_offset
#undef btf_type_is_func
#undef btf_type_is_func_proto
#undef btf_type_vlen
using Tags=std::vector<std::pair<int,std::string>>;
struct Declaration {
 btf *types;unsigned function;
 Declaration(unsigned count,const Tags &tags,bool nullableName=false) {
  types=btf__new_empty();assert(types);
  int word=btf__add_int(types,"unsigned long",8,0);assert(word>0);
  int prototype=btf__add_func_proto(types,word);assert(prototype>0);
  for(unsigned i=0;i<count;++i)
   assert(!btf__add_func_param(types,nullableName && !i ? "input__nullable":"input",word));
  int id=btf__add_func(types,"entry",BTF_FUNC_GLOBAL,prototype);assert(id>0);function=id;
  for(auto &[index,name]:tags)assert(btf__add_decl_tag(types,name.c_str(),function,index)>0);
 }
 ~Declaration(){btf__free(types);}
};
int main() {
 unsigned checks=0;
 auto check=[&](const Tags &native,const Tags &compiled,bool expected,
                bool nullableName=false,unsigned compiledCount=2) {
  Declaration n(2,native,nullableName),c(compiledCount,compiled);
  bool kernel=cell_argument_requirements(n.types,btf__type_by_id(n.types,n.function),
   btf__type_by_id(n.types,btf__type_by_id(n.types,n.function)->type),c.types,c.function);
  auto refusal=ebpfos::component_link::entryArgumentRefusal(n.types,n.function,c.types,c.function);
  assert(kernel==expected);assert(refusal.empty()==kernel);++checks;
 };
 check({}, {},true);
 for(auto tag:{"arg:nullable","arg:untrusted","arg:readonly","arg:trusted","arg:nonnull"})
  check({},{{0,tag}},true);
 check({{0,"arg:untrusted"}},{{0,"arg:trusted"}},false);
 check({},{{0,"arg:trusted"}},false,true);
 check({},{{0,"arg:trusted"},{0,"arg:nullable"}},true,true);
 check({{0,"arg:nullable"}},{{0,"arg:nonnull"}},false);
 check({{0,"arg:nullable"}},{{0,"arg:nonnull"},{0,"arg:nullable"}},true);
 check({},{{1,"arg:max:65535"}},false); // Actual maximum_alignment refusal.
 check({{1,"arg:max:65535"}},{{1,"arg:max:65535"}},true);
 check({{1,"arg:max:65534"}},{{1,"arg:max:65535"}},false);
 check({},{{0,"arg:sz:1"}},false);
 check({{0,"arg:sz:1"}},{{0,"arg:sz:1"}},true);
 for(auto tag:{"arg:ctx","arg:arena"})check({{0,tag}},{{0,tag}},false);
 check({},{{0,"arg:future"}},false);
 check({{0,"arg:future"}},{{0,"arg:future"}},true);
 check({},{{2,"arg:readonly"}},false);
 check({},{{-1,"arg:ctx"}},true);
 check({}, {},true,false,1);
 check({},{{1,"arg:untrusted"}},false,false,1);
 // A field prototype without a FUNC grants none of that function's tags.
 for(auto tag:{"arg:readonly","arg:sz:1","arg:max:65535","arg:ctx","arg:future"}) {
  Declaration n(2,{{0,tag}}),c(2,{{0,tag}});
  auto *np=btf__type_by_id(n.types,btf__type_by_id(n.types,n.function)->type);
  assert(cell_argument_requirements(n.types,nullptr,np,c.types,c.function)==
         (std::string(tag)=="arg:readonly"));
 }
 std::printf("native argument requirements: %u host/kernel parity controls\n",checks);
}
