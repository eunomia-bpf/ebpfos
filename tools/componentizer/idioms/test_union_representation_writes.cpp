// SPDX-License-Identifier: GPL-2.0-only
#include "union_representation_writes.h"
#include <cassert>
#include <fstream>
#include <iostream>
int main(int argc,char **argv) {
 assert(argc==2);auto *raw=btf__new_empty();assert(!libbpf_get_error(raw));btf__set_pointer_size(raw,8);
 int word=btf__add_int(raw,"word",8,0),small=btf__add_int(raw,"small",4,0),ptr=btf__add_ptr(raw,word);
 int u=btf__add_union(raw,"mixed",16);btf__add_field(raw,"scalar",small,0,0);btf__add_field(raw,"pointer",ptr,0,0);
 int outer=btf__add_struct(raw,"outer",32);btf__add_field(raw,"before",word,0,0);btf__add_field(raw,"value",u,64,0);btf__add_field(raw,"after",word,192,0);
 int array=btf__add_array(raw,small,outer,2);
 int empty=btf__add_union(raw,"empty",8);
 unsigned bytes=0;auto *data=btf__raw_data(raw,&bytes);std::ofstream(argv[1],std::ios::binary).write((const char*)data,bytes);
 ebpfos::BTF image(argv[1]);unsigned checks=0;
 auto check=[&](unsigned root,uint64_t off,unsigned n,bool expected) {
  assert(ebpfos::unionRepresentationWrite(image,root,off,n)==expected);++checks;
 };
 check(outer,8,4,true);check(outer,8,8,true);check(outer,12,4,true);check(outer,16,8,true);
 check(outer,0,8,false);check(outer,4,8,false);check(outer,20,8,false);check(outer,24,8,false);
 check(outer,32,1,false);check(outer,8,0,false);check(outer,8,9,false);check(empty,0,8,false);
 check(array,40,4,true);check(array,60,8,false);check(array,64,1,false);
 std::cout<<"UNION_REPRESENTATION_CONTROLS "<<checks<<'\n';btf__free(raw);
}
