// SPDX-License-Identifier: GPL-2.0-only
#include "scalar_write_region.h"
#include <cstdio>
#include <cstdlib>
using namespace ebpfos;
int main(int argc,char **argv) {
  if(argc!=2)return 1;
  auto *data=btf__new_empty();if(!data)return 1;
  int u8=btf__add_int(data,"u8",1,0),u16=btf__add_int(data,"u16",2,0);
  int u32=btf__add_int(data,"u32",4,0),u64=btf__add_int(data,"u64",8,0);
  int pointer=btf__add_ptr(data,u64);
  int bytes=btf__add_struct(data,"bytes",2);
  btf__add_field(data,"a",u8,0,0);btf__add_field(data,"b",u8,8,0);
  int overlay=btf__add_union(data,"overlay",2);
  btf__add_field(data,"parts",bytes,0,0);btf__add_field(data,"all",u16,0,0);
  int pointerOverlay=btf__add_union(data,"pointer_overlay",8);
  btf__add_field(data,"bits",u64,0,0);btf__add_field(data,"pointer",pointer,0,0);
  int nested=btf__add_struct(data,"nested",16);
  btf__add_field(data,"value",u64,0,0);btf__add_field(data,"alias",pointerOverlay,64,0);
  int nestedOverlay=btf__add_union(data,"nested_overlay",16);
  btf__add_field(data,"nested",nested,0,0);btf__add_field(data,"all",u64,0,0);
  int full=btf__add_struct(data,"full",4);
  btf__add_field(data,"a",u32,0,3);btf__add_field(data,"b",u32,3,5);
  int hole=btf__add_struct(data,"hole",4);
  btf__add_field(data,"a",u32,0,3);btf__add_field(data,"b",u32,3,4);
  int halves=btf__add_struct(data,"halves",8);
  btf__add_field(data,"a",u32,0,0);btf__add_field(data,"b",u32,32,0);
  int array=btf__add_array(data,u32,overlay,2);
  int empty=btf__add_union(data,"empty",8);
  int scalarBytes=btf__add_array(data,u32,u8,16);
  int innerBytes=btf__add_array(data,u32,u8,4);
  int matrix=btf__add_array(data,u32,innerBytes,4);
  int shorts=btf__add_array(data,u32,u16,8);
  int pointers=btf__add_array(data,u32,pointer,2);
  int padded=btf__add_struct(data,"padded",8);
  btf__add_field(data,"a",u8,0,0);btf__add_field(data,"b",u32,32,0);
  int records=btf__add_array(data,u32,padded,2);
  int packet=btf__add_struct(data,"packet",24);
  btf__add_field(data,"bytes",scalarBytes,0,0);btf__add_field(data,"pointer",pointer,128,0);
  int scalarArrayUnion=btf__add_union(data,"scalar_array_union",16);
  btf__add_field(data,"bytes",scalarBytes,0,0);
  int pointerArrayUnion=btf__add_union(data,"pointer_array_union",16);
  btf__add_field(data,"bytes",scalarBytes,0,0);btf__add_field(data,"pointer",pointer,0,0);
  int scalarHead=btf__add_struct(data,"scalar_head",16);
  btf__add_field(data,"head",u64,0,0);btf__add_field(data,"pointer",pointer,64,0);
  int scalarHeadAlias=btf__add_struct(data,"scalar_head_alias",16);
  btf__add_field(data,"head",u64,0,0);btf__add_field(data,"tail",u64,64,0);
  int commonHead=btf__add_union(data,"common_head",16);
  btf__add_field(data,"one",scalarHead,0,0);btf__add_field(data,"two",scalarHeadAlias,0,0);
  int shortAlternative=btf__add_union(data,"short_alternative",16);
  btf__add_field(data,"one",scalarHead,0,0);btf__add_field(data,"short",u32,0,0);
  int paddedAlternative=btf__add_union(data,"padded_alternative",16);
  btf__add_field(data,"one",scalarHead,0,0);btf__add_field(data,"padded",padded,0,0);
  int nestedCommon=btf__add_struct(data,"nested_common",24);
  btf__add_field(data,"prefix",u64,0,0);btf__add_field(data,"nested",commonHead,64,0);
  int commonTailRecord=btf__add_struct(data,"common_tail_record",16);
  btf__add_field(data,"pointer",pointer,0,0);btf__add_field(data,"tail",u64,64,0);
  int commonTail=btf__add_union(data,"common_tail",16);
  btf__add_field(data,"one",commonTailRecord,0,0);btf__add_field(data,"two",scalarHeadAlias,0,0);
  __u32 size=0;const void *raw=btf__raw_data(data,&size);
  auto *output=std::fopen(argv[1],"wb");if(!output || std::fwrite(raw,1,size,output)!=size)return 1;
  std::fclose(output);btf__free(data);BTF image(argv[1]);if(!image.data)return 1;
  unsigned cases=0;
  auto check=[&](unsigned type,uint64_t offset,unsigned width,bool expected,bool arraySpans=false,bool unionSpans=false) {
    std::set<unsigned> active;bool actual=scalarWriteRegion(image,type,offset,width,active,arraySpans,unionSpans);
    if(actual!=expected || !active.empty()) {
      std::fprintf(stderr,"region type=%u offset=%llu width=%u actual=%d expected=%d\n",
          type,(unsigned long long)offset,width,actual,expected);std::exit(2);
    }
    ++cases;
  };
  check(overlay,0,1,true);check(overlay,1,1,true);check(overlay,0,2,true);
  check(overlay,1,2,false);check(overlay,0,4,false);
  check(pointerOverlay,0,8,false);check(pointerOverlay,0,1,false);
  check(nestedOverlay,0,8,false);check(nestedOverlay,0,1,false);
  check(nested,0,8,true);check(nested,8,8,false);
  check(full,0,1,false);check(full,1,1,false);check(full,0,4,false);
  check(hole,0,1,false);check(halves,0,4,true);check(halves,4,4,true);
  check(halves,0,8,false);check(array,0,2,true);check(array,2,2,true);
  check(array,1,2,false);check(pointer,0,8,false);check(u64,0,8,true);
  check(u64,0,0,false);check(u64,0,9,false);check(empty,0,1,false);
  check(scalarBytes,0,8,false);check(scalarBytes,0,8,true,true);
  check(scalarBytes,3,8,true,true);check(scalarBytes,9,8,false,true);
  check(scalarBytes,15,1,true,true);check(scalarBytes,16,1,false,true);
  check(scalarBytes,0,0,false,true);check(scalarBytes,0,9,false,true);
  check(shorts,1,8,false);check(shorts,1,8,true,true);
  check(shorts,9,8,false,true);check(matrix,3,8,false);
  check(matrix,3,8,true,true);check(matrix,8,8,true,true);
  check(matrix,9,8,false,true);check(pointers,4,8,false,true);
  check(pointers,0,4,false,true);check(pointers,0,8,false,true);
  check(records,0,8,false,true);check(records,7,4,false,true);
  check(packet,0,8,true,true);check(packet,3,8,true,true);
  check(packet,12,8,false,true);check(packet,16,8,false,true);
  check(halves,0,8,false,true);check(full,0,1,false,true);
  check(hole,0,1,false,true);check(scalarArrayUnion,0,8,false,true);
  check(pointerArrayUnion,0,8,false,true);
  check(pointerOverlay,0,8,false,true);check(nestedOverlay,0,8,false,true);
  check(commonHead,0,8,false,true);check(commonHead,0,8,true,true,true);
  check(commonHead,1,1,true,true,true);check(commonHead,2,4,true,true,true);
  check(commonHead,8,8,false,true,true);check(commonHead,4,8,false,true,true);
  check(commonHead,15,2,false,true,true);check(commonHead,0,9,false,true,true);
  check(shortAlternative,0,8,false,true,true);check(shortAlternative,0,4,true,true,true);
  check(paddedAlternative,0,8,false,true,true);check(paddedAlternative,0,1,true,true,true);
  check(paddedAlternative,1,1,false,true,true);check(empty,0,1,false,true,true);
  check(pointerArrayUnion,0,8,false,true,true);check(pointerOverlay,0,8,false,true,true);
  check(nestedCommon,8,8,true,true,true);check(nestedCommon,16,8,false,true,true);
  check(commonTail,8,8,true,true,true);check(commonTail,0,8,false,true,true);
  std::printf("SCALAR_WRITE_REGION cases=%u pointer_overlays_refused=1 padding_refused=1\n",cases);
}
