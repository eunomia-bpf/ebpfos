// SPDX-License-Identifier: GPL-2.0-only
#include "native_storage_inputs.h"
#include "../btf/btf_debug_types.h"
#include "../btf/btf_object_layout.h"
#include <cassert>
#include <fstream>
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==2);auto *data=btf__new_empty();assert(!libbpf_get_error(data));
 unsigned word=btf__add_int(data,"long unsigned int",8,0);
 unsigned child=btf__add_struct(data,"child",8);assert(btf__add_field(data,"word",word,0,0)==0);
 unsigned array=btf__add_array(data,word,child,2);
 unsigned parent=btf__add_struct(data,"parent",32);
 assert(btf__add_field(data,"prefix",word,0,0)==0);
 assert(btf__add_field(data,"child",child,64,0)==0);
 assert(btf__add_field(data,"array",array,128,0)==0);
 auto variable=[&](const char *name,unsigned type,unsigned bytes,const char *section) {
  unsigned id=btf__add_var(data,name,BTF_VAR_GLOBAL_ALLOCATED,type);assert(id);
  if(section){assert(btf__add_datasec(data,section,bytes)>0);assert(btf__add_datasec_var_info(data,id,0,bytes)==0);}
 };
 variable("object",parent,32,".data.object");variable("array",array,16,".data.array");
 variable("cpu_object",parent,32,nullptr);
 unsigned constant=btf__add_const(data,child),tag=btf__add_type_tag(data,"rcu",child),pointer=btf__add_ptr(data,child);
 unsigned variant=btf__add_union(data,"variant",8);assert(btf__add_field(data,"child",child,0,0)==0);
 auto wrapper=[&](const char *name,unsigned member,unsigned bytes,unsigned offset) {
  unsigned id=btf__add_struct(data,name,bytes);assert(btf__add_field(data,"child",member,0,0)==0);
  variable(name,id,bytes,(std::string(".data.")+name).c_str());return id;
 };
 unsigned readonly=wrapper("readonly",constant,8,0),qualified=wrapper("qualified",tag,8,0),indirect=wrapper("indirect",pointer,8,0),alternate=wrapper("alternate",variant,8,0);
 unsigned crossing=wrapper("crossing",child,8,64),unaligned=wrapper("unaligned",child,16,1);
 unsigned empty=btf__add_array(data,word,child,0);variable("empty",empty,0,nullptr);
 unsigned flexible=wrapper("flexible",empty,8,64);
 unsigned area=btf__add_struct(data,"__percpu_layout",40);assert(btf__add_field(data,"cpu_object",parent,64,0)==0);
 unsigned storage=btf__add_var(data,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,area);
 assert(btf__add_datasec(data,".data..percpu",40)>0);assert(btf__add_datasec_var_info(data,storage,0,40)==0);
 __u32 size=0;auto *raw=btf__raw_data(data,&size);assert(raw);std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(raw),size);btf__free(data);
 ebpfos::BTF image(argv[1]);assert(image.data);
 // libbpf refuses these invalid layouts while constructing BTF. Mutate the
 // private control image only to check defensive offset rejection as well.
 const_cast<btf_member *>(btf_members(image.type(crossing)))[0].offset=64;
 const_cast<btf_member *>(btf_members(image.type(unaligned)))[0].offset=1;
 assert(ebpfos::nativeStorageMemberOffset(image,parent,child)==8);
 assert(ebpfos::nativeStorageMemberOffset(image,array,child)==0);
 for(unsigned type:{readonly,qualified,indirect,alternate,crossing,unaligned,flexible,empty})assert(!ebpfos::nativeStorageMemberOffset(image,type,child));
 auto members=ebpfos::nativeStorageMembers(image,child);assert(members.size()==3);
 for(auto &m:members){assert(m.offset==(m.storage.name=="array"?0:8));assert(m.storage.perCpu==(m.storage.name=="cpu_object"));}
 // Use the existing BTF importer for the allocation, not the child's debug
 // description at the allocation's symbol. Check the resulting full layout.
 LLVMContext context;Module module("members",context);module.setDataLayout("e-p:64:64");
 DIBuilder debug(module);auto *file=debug.createFile("members.c","/");debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",false,"",0);
 ebpfos::ImageTypes types(argv[1],module.getDataLayout());ebpfos::DebugTypes description(types,debug,file,true);
 auto *type=description.get(parent);assert(description.supported && type);
 assert(ebpfos::objectParameterLayout(types,parent,type));debug.finalize();
 std::printf("NATIVE_STORAGE_MEMBERS paths=3 exclusions=8 full_parent_layout=1\n");
}
