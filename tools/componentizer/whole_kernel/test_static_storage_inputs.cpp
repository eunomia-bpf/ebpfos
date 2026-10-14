// SPDX-License-Identifier: GPL-2.0-only
#include "native_storage_inputs.h"
#include <cassert>
#include <fstream>
#include <cstdio>
#include <set>
int main(int argc,char **argv) {
 assert(argc==3);auto *data=btf__new_empty();assert(!libbpf_get_error(data));
 unsigned word=btf__add_int(data,"long unsigned int",8,0);
 unsigned record=btf__add_struct(data,"record",8);assert(btf__add_field(data,"value",word,0,0)==0);
 auto variable=[&](const char *name,unsigned type,unsigned linkage,const char *section,unsigned bytes=8) {
  unsigned id=btf__add_var(data,name,linkage,type);assert(id);
  if(section){assert(btf__add_datasec(data,section,bytes)>0);assert(btf__add_datasec_var_info(data,id,0,bytes)==0);}
 };
 variable("public_record",record,BTF_VAR_GLOBAL_ALLOCATED,".data.public");
 variable("private_record",record,BTF_VAR_STATIC,".data.private");
 variable("private_cpu",record,BTF_VAR_STATIC,nullptr);
 variable("private_init",record,BTF_VAR_STATIC,".init.data");
 variable("private_exit",record,BTF_VAR_STATIC,".exit.data");
 variable("private_const",btf__add_const(data,record),BTF_VAR_STATIC,".rodata");
 variable("private_ro_after",record,BTF_VAR_STATIC,".data..ro_after_init");
 variable("private_missing",record,BTF_VAR_STATIC,nullptr);
 unsigned pointer=btf__add_ptr(data,record);variable("private_pointer",pointer,BTF_VAR_STATIC,".data.pointer");
 variable("duplicate_record",record,BTF_VAR_STATIC,".data.duplicate");variable("duplicate_record",record,BTF_VAR_STATIC,nullptr);
 variable("global_but_btf_static",record,BTF_VAR_STATIC,".data.global");
 unsigned large=btf__add_struct(data,"large",16);assert(btf__add_field(data,"value",word,0,0)==0);
 variable("wrong_extent",large,BTF_VAR_STATIC,".data.extent",16);
 unsigned area=btf__add_struct(data,"__percpu_layout",16);assert(btf__add_field(data,"private_cpu",record,64,0)==0);
 variable("__percpu_area",area,BTF_VAR_GLOBAL_ALLOCATED,".data..percpu",16);
 __u32 size=0;auto *raw=btf__raw_data(data,&size);assert(raw);std::ofstream(argv[2],std::ios::binary).write(static_cast<const char *>(raw),size);btf__free(data);
 ebpfos::BTF image(argv[2]);assert(image.data);ebpfos::native_set::StaticDataIdentities identities(argv[1]);
 auto legacy=ebpfos::nativeStorageInputs(image,record);assert(legacy.size()==1 && legacy[0].name=="public_record");
 auto inputs=ebpfos::nativeStorageInputs(image,record,&identities);std::set<std::string> names;
 assert(inputs.size()==3 && inputs[0].name=="public_record");
 for(auto &input:inputs){names.insert(input.name);assert(input.perCpu==(input.name=="private_cpu"));}
 assert((names==std::set<std::string>{"public_record","private_record","private_cpu"}));
 assert(ebpfos::nativeStorageInputs(image,large,&identities).empty());
 assert(ebpfos::nativeStorageInputs(image,pointer,&identities).empty());
 std::printf("STATIC_STORAGE paths=3 exclusions=9 public_preferred=1 legacy_public=1\n");
}
