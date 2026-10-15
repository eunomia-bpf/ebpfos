// SPDX-License-Identifier: GPL-2.0-only
#include "global_storage_views.h"
#include <cassert>
#include <cstdio>
#include <vector>
int main() {
  btf *image=btf__new_empty();assert(image);
  int word=btf__add_int(image,"long",8,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(image,word),constant=btf__add_const(image,word);
  int array=btf__add_array(image,word,word,4);
  int record=btf__add_struct(image,"node",16);
  assert(btf__add_field(image,"value",word,0,0)>=0);
  assert(btf__add_field(image,"next",pointer,64,0)>=0);
  int overlay=btf__add_union(image,"overlay",8);
  assert(btf__add_field(image,"bits",word,0,0)>=0);
  assert(btf__add_field(image,"pointer",pointer,0,0)>=0);
  int empty=btf__add_array(image,word,word,0);
  std::vector<unsigned> values={unsigned(word),unsigned(pointer),unsigned(array),
      unsigned(overlay),unsigned(constant),unsigned(record),unsigned(empty)};
  std::vector<unsigned> variables;
  for(unsigned i=0;i<values.size();++i)
    variables.push_back(btf__add_var(image,("value"+std::to_string(i)).c_str(),
        BTF_VAR_GLOBAL_ALLOCATED,values[i]));
  int otherPointer=btf__add_var(image,"other_pointer",BTF_VAR_STATIC,pointer);
  int cpu=btf__add_var(image,"cpu_pointer",BTF_VAR_GLOBAL_ALLOCATED,pointer);
  int init=btf__add_var(image,"init_pointer",BTF_VAR_GLOBAL_ALLOCATED,pointer);
  int tls=btf__add_var(image,"tls_pointer",BTF_VAR_GLOBAL_ALLOCATED,pointer);
  int external=btf__add_var(image,"external_pointer",BTF_VAR_GLOBAL_EXTERN,pointer);
  int proto=btf__add_func_proto(image,pointer);
  assert(btf__add_func_param(image,"object",record)>=0);
  int function=btf__add_func(image,"native_function",BTF_FUNC_GLOBAL,proto);
  int section=btf__add_datasec(image,".data",128);
  unsigned offset=0;
  for(unsigned i=0;i<variables.size();++i) {
    unsigned bytes=btf__resolve_size(image,values[i]);
    assert(btf__add_datasec_var_info(image,variables[i],offset,bytes)>=0);offset+=bytes;
  }
  assert(btf__add_datasec_var_info(image,otherPointer,112,8)>=0);
  assert(btf__add_datasec_var_info(image,external,120,8)>=0);
  btf__add_datasec(image,".data..percpu",8);btf__add_datasec_var_info(image,cpu,0,8);
  btf__add_datasec(image,".init.data",8);btf__add_datasec_var_info(image,init,0,8);
  btf__add_datasec(image,".tdata",8);btf__add_datasec_var_info(image,tls,0,8);
  auto oldCount=btf__type_cnt(image);
  assert(ebpfos::native_set::describeGlobalStorageViews(image)==6);
  // Five value representations, one shared pointer representation, no new
  // payload, pointee/function type, qualifier or declaration tag.
  assert(btf__type_cnt(image)==oldCount+5);
  for(unsigned i=0;i<5;++i) {
    auto view=btf__type_by_id(image,variables[i])->type;
    assert(ebpfos::native_set::globalStorageValue(image,view)==values[i]);
    assert(btf__resolve_size(image,view)==btf__resolve_size(image,values[i]));
  }
  assert(btf__type_by_id(image,variables[1])->type==btf__type_by_id(image,otherPointer)->type);
  for(unsigned i=5;i<values.size();++i)assert(btf__type_by_id(image,variables[i])->type==values[i]);
  for(unsigned id:{unsigned(cpu),unsigned(init),unsigned(tls),unsigned(external)})
    assert(btf__type_by_id(image,id)->type==unsigned(pointer));
  assert(btf__type_by_id(image,function)->type==unsigned(proto));
  assert(btf__type_by_id(image,proto)->type==unsigned(pointer));
  assert(btf__type_by_id(image,proto+0) && btf_params(btf__type_by_id(image,proto))[0].type==unsigned(record));
  assert(btf__type_by_id(image,section)->size==128);
  assert(ebpfos::native_set::describeGlobalStorageViews(image)==0);
  assert(!ebpfos::native_set::globalStorageValue(image,record));
  btf__free(image);std::puts("GLOBAL_STORAGE_VIEWS representations=5 preserved_and_excluded=7");
}
