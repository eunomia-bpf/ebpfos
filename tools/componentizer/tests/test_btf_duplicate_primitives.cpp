// SPDX-License-Identifier: GPL-2.0-only
// A duplicate integer ID has the same value ABI only with identical encoding.
#include "../btf_image_types.h"
#include <llvm/IR/DIBuilder.h>
#include <fstream>
#include <unistd.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=3)return 2;bool repaired=StringRef(argv[2])=="after";
 const char *names[]={"single","identical","signed","size","offset","bits","character","qualified","record_identity"};
 for(unsigned variant=0;variant<9;++variant){
  auto *b=btf__new_empty();if(libbpf_get_error(b))return 3;
  // Raw BTF has no ELF class; retain the actual 64-bit storage witness.
  btf__add_int(b,"unsigned long",8,0);
  int first=btf__add_int(b,"unsigned int",4,0),second=first;
  if(variant&&variant!=7&&variant!=8)second=btf__add_int(b,"unsigned int",variant==3?8:4,variant==2?BTF_INT_SIGNED:variant==6?BTF_INT_CHAR:0);
  if(variant==4||variant==5){auto *t=const_cast<btf_type*>(btf__type_by_id(b,second));*reinterpret_cast<__u32*>(t+1)=variant==4?(8u<<16)|24u:24u;}
  if(variant==7)second=btf__add_const(b,first);
  if(variant==8){first=btf__add_struct(b,"object",8);second=btf__add_struct(b,"object",8);}
  __u32 bytes=0;auto *raw=btf__raw_data(b,&bytes);std::ofstream(argv[1],std::ios::binary).write((const char*)raw,bytes);btf__free(b);
  LLVMContext context;Module module("control",context);module.setDataLayout("e-p:64:64");DIBuilder debug(module);auto *source=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);debug.finalize();
  ebpfos::ImageTypes types(argv[1],module.getDataLayout());if(!types.image.data)return 4;
  bool equivalent=types.equivalent(first,second),expected=variant==0||(repaired&&variant==1);
  if(equivalent!=expected)return 5;
  bool described=types.fromDebug(source)!=0;
  bool describeExpected=variant==0||variant==2||variant==3||variant==7||(repaired&&variant==1);
  if(variant==8)describeExpected=true;
  if(described!=describeExpected)return 6;
  outs()<<names[variant]<<','<<equivalent<<','<<described<<",1\n";
 }
 unlink(argv[1]);return 0;
}
