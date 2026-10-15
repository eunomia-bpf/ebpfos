// SPDX-License-Identifier: GPL-2.0-only
// Mutate only test-image argument descriptions. No registered kernel BTF is
// changed; the production importer must refuse unsafe contract drift.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstring>
#include <fstream>
#include <iostream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  auto *btf=btf__parse(argv[1],nullptr);if(libbpf_get_error(btf))return 2;
  bool ordinary=!strcmp(argv[2],"ordinary"),missing=!strcmp(argv[2],"missing"),ignored=!strcmp(argv[2],"ignored");
  bool exception=!strcmp(argv[2],"exception"),fixedSize=!strcmp(argv[2],"fixed-size"),
    fixedPointer=!strcmp(argv[2],"fixed-pointer"),fixedSigned=!strcmp(argv[2],"fixed-signed"),
    fixedIgnored=!strcmp(argv[2],"fixed-ignored"),fixedOffset=!strcmp(argv[2],"fixed-offset");
  if(!ordinary && !missing && !ignored && !exception && !fixedSize && !fixedPointer &&
     !fixedSigned && !fixedIgnored && !fixedOffset)return 2;
  bool fixed=fixedSize || fixedPointer || fixedSigned || fixedIgnored || fixedOffset;
  if(exception) {
    // Test metadata only: the actual importer still requires this stock
    // kfunc in a real registered image before any admission can be claimed.
    int word=btf__add_int(btf,"unsigned long long",8,0),prototype=btf__add_func_proto(btf,0);
    if(word<0 || prototype<0 || btf__add_func_param(btf,"cookie",word)<0)return 2;
    int function=btf__add_func(btf,"bpf_throw",BTF_FUNC_GLOBAL,prototype);
    if(function<0 || btf__add_decl_tag(btf,"bpf_kfunc",function,-1)<0)return 2;
  }
  int signedWord=fixedSigned ? btf__add_int(btf,"long long",8,BTF_INT_SIGNED) : 0;
  int pointerWord=fixedPointer ? btf__add_ptr(btf,0) : 0;
  int pointer=btf__add_str(btf,ordinary ? "scratch" : "buffer__ign"),
    size=btf__add_str(btf,ordinary ? "count__sz" : "bytes");
  if(pointer<0 || size<0)return 2;unsigned changed=0;
  for(unsigned id=1;id<btf__type_cnt(btf);++id) {
    auto *type=const_cast<btf_type *>(btf__type_by_id(btf,id));
    if(fixed && btf_is_struct(type) && btf_vlen(type) &&
       !strncmp(btf__name_by_offset(btf,type->name_off),"__ebpfos_checked_scalar_packet_",31)) {
      if(fixedSize || fixedOffset)type->size+=8;
      if(fixedPointer || fixedSigned)btf_members(type)[btf_vlen(type)-1].type=fixedPointer ? pointerWord : signedWord;
      if(fixedOffset)for(unsigned i=0;i<btf_vlen(type);++i)btf_members(type)[i].offset+=64;
      if(!fixedIgnored)++changed;
    }
    if(!btf_is_func_proto(type) || btf_vlen(type)<2)continue;
    unsigned count=btf_vlen(type);auto *parameters=btf_params(type);
    if(fixed) {
      if(fixedIgnored && !strcmp(btf__name_by_offset(btf,parameters[count-1].name_off),"packet")) {
        parameters[count-1].name_off=pointer;++changed;
      }
      continue;
    }
    if(strcmp(btf__name_by_offset(btf,parameters[count-2].name_off),"packet") ||
       strcmp(btf__name_by_offset(btf,parameters[count-1].name_off),"packet__sz"))continue;
    if(ordinary || ignored)parameters[count-2].name_off=pointer;
    if(ordinary || missing)parameters[count-1].name_off=size;
    ++changed;
  }
  if(exception)changed=1;
  if(!changed)return 1;
  // Standalone DWARF emission can repeat otherwise identical native types;
  // finalize this test image as the real image builder does before imports.
  if((exception || fixed) && btf__dedup(btf,nullptr))return 1;
  __u32 bytes=0;auto *raw=btf__raw_data(btf,&bytes);if(!raw)return 1;
  std::ofstream output(argv[3],std::ios::binary);output.write((const char *)raw,bytes);if(!output)return 1;
  std::cout<<"{\"changed_prototypes\":"<<changed<<"}\n";btf__free(btf);
}
