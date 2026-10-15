// SPDX-License-Identifier: GPL-2.0-only
#include "global_storage_views.h"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
  btf *image=btf__new_empty();assert(image);
  int word=btf__add_int(image,"long",8,BTF_INT_SIGNED);
  int record=btf__add_struct(image,"lock",8);
  assert(btf__add_field(image,"state",word,0,0)>=0);
  int alias=btf__add_typedef(image,"lock_t",record);
  int twice=btf__add_typedef(image,"another_lock_t",alias);
  int tagged=btf__add_typedef(image,"checked_lock_t",record);
  assert(btf__add_decl_tag(image,"object:checked",tagged,-1)>0);
  int nestedTagged=btf__add_typedef(image,"nested_checked_t",tagged);
  std::vector<unsigned> sources={unsigned(record),unsigned(alias),unsigned(twice),
      unsigned(btf__add_const(image,alias)),unsigned(btf__add_volatile(image,alias)),
      unsigned(btf__add_restrict(image,alias)),unsigned(btf__add_type_tag(image,"rcu",alias)),
      unsigned(tagged),unsigned(nestedTagged)};
  int qualified=btf__add_typedef(image,"qualified_t",sources[3]);
  sources.push_back(qualified);
  int scalar=btf__add_typedef(image,"word_t",word);
  sources.push_back(scalar);
  std::vector<unsigned> variables;
  for(unsigned i=0;i<sources.size();++i)
    variables.push_back(btf__add_var(image,("object"+std::to_string(i)).c_str(),
        BTF_VAR_GLOBAL_ALLOCATED,sources[i]));
  int local=btf__add_var(image,"local_lock",BTF_VAR_STATIC,twice);
  int external=btf__add_var(image,"external_lock",BTF_VAR_GLOBAL_EXTERN,alias);
  int cpu=btf__add_var(image,"cpu_lock",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int init=btf__add_var(image,"init_lock",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int exit=btf__add_var(image,"exit_lock",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int tls=btf__add_var(image,"tls_lock",BTF_VAR_GLOBAL_ALLOCATED,alias);
  int pointer=btf__add_ptr(image,alias);
  int signature=btf__add_func_proto(image,pointer);
  assert(btf__add_func_param(image,"object",pointer)>=0);
  int function=btf__add_func(image,"native",BTF_FUNC_GLOBAL,signature);
  btf__add_datasec(image,".data",(variables.size()+2)*8);
  unsigned offset=0;
  for(unsigned id:variables) {
    assert(btf__add_datasec_var_info(image,id,offset,8)>=0);offset+=8;
  }
  assert(btf__add_datasec_var_info(image,local,offset,8)>=0);
  assert(btf__add_datasec_var_info(image,external,offset+8,8)>=0);
  for(auto section:std::vector<std::pair<const char *,unsigned>>{
      {".data..percpu",unsigned(cpu)},{".init.data",unsigned(init)},
      {".exit.data",unsigned(exit)},{".tdata",unsigned(tls)}}) {
    assert(btf__add_datasec(image,section.first,8)>0);
    assert(btf__add_datasec_var_info(image,section.second,0,8)>=0);
  }
  unsigned oldCount=btf__type_cnt(image);
  assert(ebpfos::native_set::describeGlobalStorageViews(image)==4);
  assert(btf__type_cnt(image)==oldCount+1); // Only the scalar storage view.
  for(unsigned i=0;i<variables.size();++i) {
    unsigned value=btf__type_by_id(image,variables[i])->type;
    if(i==1 || i==2)assert(value==unsigned(record));
    else if(i==10)assert(ebpfos::native_set::globalStorageValue(image,value)==unsigned(scalar));
    else assert(value==sources[i]);
  }
  assert(btf__type_by_id(image,local)->type==unsigned(record));
  for(unsigned id:{unsigned(external),unsigned(cpu),unsigned(init),unsigned(exit),unsigned(tls)})
    assert(btf__type_by_id(image,id)->type==unsigned(alias));
  assert(btf__type_by_id(image,alias)->type==unsigned(record));
  assert(btf__type_by_id(image,twice)->type==unsigned(alias));
  assert(btf__type_by_id(image,pointer)->type==unsigned(alias));
  assert(btf__type_by_id(image,function)->type==unsigned(signature));
  assert(btf__type_by_id(image,signature)->type==unsigned(pointer));
  assert(btf_params(btf__type_by_id(image,signature))[0].type==unsigned(pointer));
  assert(ebpfos::native_set::describeGlobalStorageViews(image)==0);
  btf__free(image);
  std::puts("GLOBAL_STORAGE_RECORDS cases=17 alias_records=3 preserved_contracts_and_spaces=13 scalar_view=1");
}
