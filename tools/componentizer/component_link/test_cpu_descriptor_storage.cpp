// SPDX-License-Identifier: GPL-2.0-only
#include "cpu_descriptor_storage.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <unistd.h>
using namespace llvm;
using namespace ebpfos::component_link;
struct Shape {
 bool perCpu=true,changed=false,fieldTag=false,external=false,callback=false;
 const char *parameter="pointer__trusted";
};
void fixture(const std::string &path,Shape shape,unsigned padding) {
 btf *image=btf__new_empty();btf__set_pointer_size(image,8);
 for(unsigned i=0;i<padding;++i)btf__add_int(image,("padding"+std::to_string(i)).c_str(),1,0);
 int word=btf__add_int(image,"unsigned long",8,0);
 int proto=btf__add_func_proto(image,word);btf__add_func_param(image,shape.parameter,word);
 int callback=btf__add_ptr(image,proto);
 int cell=btf__add_struct(image,"cell",16);
 btf__add_field(image,"first",word,0,0);
 btf__add_field(image,shape.changed ? "changed":"second",shape.callback ? callback:word,64,0);
 int target=shape.perCpu ? btf__add_type_tag(image,"percpu",cell):cell;
 int pointer=btf__add_ptr(image,target);
 int owner=btf__add_struct(image,"owner",24);
 btf__add_field(image,"prefix",word,0,0);btf__add_field(image,"pointer",pointer,64,0);
 btf__add_field(image,"tail",word,128,0);
 if(shape.fieldTag)btf__add_decl_tag(image,"changed_contract",owner,1);
 int variable=btf__add_var(image,"owner",shape.external ? BTF_VAR_GLOBAL_EXTERN:BTF_VAR_GLOBAL_ALLOCATED,owner);
 btf__add_datasec(image,".data",24);btf__add_datasec_var_info(image,variable,0,24);
 unsigned size=0;const void *raw=btf__raw_data(image,&size);
 std::ofstream(path,std::ios::binary).write(static_cast<const char *>(raw),size);btf__free(image);
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 char name[]="/tmp/cpu-descriptor-XXXXXX";if(!mkdtemp(name))return 2;
 std::string directory=name,oldPath=directory+"/old",newPath=directory+"/new";
 std::ofstream csv(argv[1]);csv<<"case,expected,accepted,passed\n";unsigned failures=0;
 struct Case {const char *name;Shape before,after;unsigned displacement=0,offset=0,cell=8;const char *mode="load";bool expected=true;};
 Shape ordinary;ordinary.perCpu=false;Shape changed;changed.changed=true;
 Shape tagged;tagged.fieldTag=true;Shape external;external.external=true;
 Shape callback;callback.callback=true;Shape otherCallback=callback;otherCallback.parameter="pointer__untrusted";
 for(const Case &test:std::vector<Case>{
   {"loaded_percpu_pointer",{},{}},
   {"relative_member_offset",{},{},0,8},
   {"interior_pointer",{},{},8},
   {"one_byte_past_end",{},{},0,9,8,"load",false},
   {"combined_offset_overrun",{},{},8,8,8,"load",false},
   {"scalar_cell_is_not_pointer",{},{},0,0,0,"load",false},
   {"ordinary_pointer_is_not_percpu",ordinary,ordinary,0,0,8,"load",false},
   {"lost_percpu_qualification",{},ordinary,0,0,8,"load",false},
   {"changed_pointee_member",{},changed,0,0,8,"load",false},
   {"changed_field_contract",{},tagged,0,0,8,"load",false},
   {"unallocated_target",{},external,0,0,8,"load",false},
   {"unknown_global",{},{},0,0,8,"unknown",false},
   {"formal_is_not_source_allocation",{},{},0,0,8,"formal",false},
   {"selected_cpu_instance_is_not_template",{},{},0,0,8,"instance",false},
   {"atomic_pointer_load_refuses",{},{},0,0,8,"atomic",false},
   {"unchanged_callback_contract",callback,callback},
   {"changed_callback_contract",callback,otherCallback,0,0,8,"load",false}}) {
  fixture(oldPath,test.before,0);fixture(newPath,test.after,3);
  ebpfos::BTF old(oldPath.c_str()),next(newPath.c_str());int first=btf__add_btf(old.data,next.data);
  if(first<1)return 3;unsigned delta=first-1;
  for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+delta]=tags;
  Relocations types(old,next,delta);LLVMContext context;SMDiagnostic error;
  std::string mode=test.mode;
  std::string ir="target datalayout=\"e-p:64:64-i64:64-n32:64\"\n@owner=external global {i64,ptr,i64}\n@unknown=external global {i64,ptr,i64}\ndeclare ptr @select_cpu(ptr)\ndefine void @probe(ptr %p) {\n";
  ir+="%slot=getelementptr i8,ptr @"+std::string(mode=="unknown" ? "unknown":"owner")+",i64 "+std::to_string(test.cell)+"\n";
  ir+=mode=="instance" ? "%loaded=call ptr @select_cpu(ptr @owner)\n":
      mode=="atomic" ? "%loaded=load atomic ptr,ptr %slot monotonic,align 8\n":
      "%loaded=load volatile ptr,ptr "+std::string(mode=="formal" ? "%p":"%slot")+",align 8\n";
  ir+="%address=getelementptr i8,ptr %loaded,i64 "+std::to_string(test.displacement)+"\nret void\n}\n";
  auto module=parseAssemblyString(ir,error,context);if(!module){error.print(test.name,errs());return 4;}
  Value *address=nullptr;for(Instruction &i:module->getFunction("probe")->getEntryBlock())
   if(i.getName()=="address")address=&i;
  bool accepted=relativeCpuDescriptor(types,address,test.offset,8,module->getDataLayout());
  bool pass=accepted==test.expected;failures+=!pass;
  csv<<test.name<<','<<test.expected<<','<<accepted<<','<<pass<<'\n';
 }
 std::filesystem::remove_all(directory);std::cout<<"cases=17 errors="<<failures<<'\n';return failures ? 1:0;
}
