// SPDX-License-Identifier: GPL-2.0-only
#include "native_storage_inputs.h"
#include <cassert>
#include <fstream>
#include <set>
#include <cstdio>
int main(int argc,char **argv) {
 assert(argc==2);
 auto *data=btf__new_empty();assert(!libbpf_get_error(data));
 unsigned word=btf__add_int(data,"word",8,0);
 unsigned record=btf__add_struct(data,"record",8);
 assert(btf__add_field(data,"word",word,0,0)==0);
 auto variable=[&](const char *name,unsigned type,unsigned linkage,const char *section) {
  unsigned id=btf__add_var(data,name,linkage,type);assert(id);
  if(section){assert(btf__add_datasec(data,section,8)>0);assert(btf__add_datasec_var_info(data,id,0,8)==0);}
  return id;
 };
 variable("ordinary",record,BTF_VAR_GLOBAL_ALLOCATED,".data");
 variable("zeroed",record,BTF_VAR_GLOBAL_ALLOCATED,".bss");
 variable("read_mostly",record,BTF_VAR_GLOBAL_ALLOCATED,".data..read_mostly");
 variable("local",record,BTF_VAR_STATIC,".data.local");
 variable("external",record,BTF_VAR_GLOBAL_EXTERN,".data.external");
 variable("construction",record,BTF_VAR_GLOBAL_ALLOCATED,".init.data");
 variable("deleted",record,BTF_VAR_GLOBAL_ALLOCATED,".exit.data");
 variable("readonly_section",record,BTF_VAR_GLOBAL_ALLOCATED,".rodata");
 variable("readonly_after_init",record,BTF_VAR_GLOBAL_ALLOCATED,".data..ro_after_init");
 variable("discarded",record,BTF_VAR_GLOBAL_ALLOCATED,".discard.addressable");
 variable("unallocated",record,BTF_VAR_GLOBAL_ALLOCATED,nullptr);
 unsigned constant=btf__add_const(data,record);
 variable("constant",constant,BTF_VAR_GLOBAL_ALLOCATED,".data.constant");
 unsigned tag=btf__add_type_tag(data,"rcu",record);
 variable("qualified",tag,BTF_VAR_GLOBAL_ALLOCATED,".data.qualified");
 unsigned pointer=btf__add_ptr(data,record);
 variable("pointer_cell",pointer,BTF_VAR_GLOBAL_ALLOCATED,".data.pointer");
 variable("ambiguous",record,BTF_VAR_GLOBAL_ALLOCATED,".data.duplicate");
 variable("ambiguous",record,BTF_VAR_GLOBAL_ALLOCATED,nullptr);
 variable("cpu_object",record,BTF_VAR_GLOBAL_ALLOCATED,nullptr);
 unsigned area=btf__add_struct(data,"__percpu_layout",16);
 assert(btf__add_field(data,"cpu_object",record,64,0)==0);
 unsigned storage=btf__add_var(data,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,area);
 assert(btf__add_datasec(data,".data..percpu",16)>0);
 assert(btf__add_datasec_var_info(data,storage,0,16)==0);
 __u32 size=0;auto *raw=btf__raw_data(data,&size);assert(raw);
 std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(raw),size);
 btf__free(data);ebpfos::BTF image(argv[1]);assert(image.data);
 auto inputs=ebpfos::nativeStorageInputs(image,record);std::set<std::string> names;
 for(auto &input:inputs) {
  assert(input.bytes==8 && input.type==record);
  assert(input.perCpu==(input.name=="cpu_object"));names.insert(input.name);
 }
 assert((names==std::set<std::string>{"ordinary","zeroed","read_mostly","cpu_object"}));
 assert(ebpfos::nativeStorageInputs(image,pointer).empty());
 std::printf("NATIVE_STORAGE_INPUTS candidates=17 accepted=4 exclusions=13 pointer_target_rejected=1\n");
}
