// SPDX-License-Identifier: GPL-2.0-only
// Host metadata fixture: a declaration is not a second allocated object.
#include "../btf_image.h"
#include <cassert>
#include <cstdio>
#include <string>
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  std::string mode=argv[1];btf *image=btf__new_empty();
  int word=btf__add_int(image,"unsigned long",8,0);
  int value=btf__add_struct(image,"cell_type",8);
  assert(btf__add_field(image,"value",word,0,0)>=0);
  int other=value;
  if(mode=="graph" || mode=="field" || mode=="type-contract") {
    other=btf__add_struct(image,"cell_type",8);
    assert(btf__add_field(image,mode=="field"?"different":"value",word,0,0)>=0);
    if(mode=="type-contract")assert(btf__add_decl_tag(image,"checked",other,0)>0);
  } else if(mode=="width")other=word;
  int first=btf__add_var(image,"cell",BTF_VAR_GLOBAL_ALLOCATED,value);
  int second=mode=="unique"?0:btf__add_var(image,"cell",
      mode=="extern"?BTF_VAR_GLOBAL_EXTERN:mode=="linkage"?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED,other);
  if(mode=="contract" || mode=="same-contract")
    assert(btf__add_decl_tag(image,"checked",second,-1)>0);
  if(mode=="same-contract")assert(btf__add_decl_tag(image,"checked",first,-1)>0);
  auto area=[&](const char *name,int variable,unsigned size=8,unsigned offset=0) {
    assert(btf__add_datasec(image,name,8)>0);
    assert(btf__add_datasec_var_info(image,variable,offset,size)>=0);
  };
  if(mode!="none")area(mode=="init"?".init.data":mode=="exit"?".exit.data":
      mode=="percpu"?".data..percpu":mode=="tls"?".tdata":mode=="tls-bss"?".tbss":".data",
      mode=="loader-unallocated"?second:first,
      mode=="extent"?4:8,mode=="outside"?8:0);
  if(mode=="two-allocations")area(".bss",second);
  if(mode=="repeated-allocation")area(".bss",first);
  if(mode=="retired-second")area(".init.data",second);
  unsigned bytes;auto *raw=btf__raw_data(image,&bytes);FILE *out=fopen(argv[2],"wb");
  assert(out && fwrite(raw,1,bytes,out)==bytes && fclose(out)==0);btf__free(image);
  ebpfos::BTF native(argv[2]);assert(native.data);
  auto ids=native.storageVariables("cell");
  bool coherent=mode=="unique" || mode=="duplicate" || mode=="graph" || mode=="same-contract";
  assert(ids.size()==(coherent?1:2));
  if(coherent)assert(ids[0]==unsigned(btf__find_by_name_kind(native.data,"cell",BTF_KIND_VAR)));
  assert(native.find(BTF_KIND_VAR,"cell").size()==(mode=="unique"?1:2));
  std::printf("%s\t%zu\t%d\n",mode.c_str(),ids.size(),first);
}
