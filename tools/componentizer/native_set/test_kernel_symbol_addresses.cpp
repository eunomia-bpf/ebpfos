// SPDX-License-Identifier: GPL-2.0-only
// Host BTF fixture and standalone-header build check, not a kernel image.
#include "kernel_symbol_addresses.h"
#include <cstdio>
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  btf *types=btf__new_empty();if(libbpf_get_error(types))return 3;
  int word=btf__add_int(types,"unsigned long",8,0);
  int view=btf__add_struct(types,"__btf_global_storage_1",8);
  if(word<0 || view<0 || btf__add_field(types,"__value",word,0,0)<0)return 3;
  int variable=btf__add_var(types,"sentinel",BTF_VAR_GLOBAL_ALLOCATED,view);
  if(variable<0 || btf__add_datasec(types,".data.sentinel",8)<0 ||
      btf__add_datasec_var_info(types,variable,0,8)<0)return 3;
  int record=btf__add_struct(types,"native_record",8);
  if(record<0 || btf__add_field(types,"value",word,0,0)<0)return 3;
  int direct=btf__add_var(types,"native_record",BTF_VAR_GLOBAL_ALLOCATED,record);
  if(direct<0 || btf__add_datasec(types,".data.native_record",8)<0 ||
      btf__add_datasec_var_info(types,direct,0,8)<0)return 3;
  unsigned size;auto *raw=btf__raw_data(types,&size);FILE *file=fopen(argv[1],"wb");
  if(!file || fwrite(raw,1,size,file)!=size || fclose(file))return 4;
  btf__free(types);return 0;
}
