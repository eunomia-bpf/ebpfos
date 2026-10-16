// SPDX-License-Identifier: GPL-2.0-only
#include "embedded_writer_fields.h"
#include <cassert>
#include <cstdio>
#include <fstream>
int main(int argc,char **argv) {
  assert(argc==2);auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  unsigned word=btf__add_int(data,"long unsigned int",8,0);
  auto record=[&](const char *name,unsigned size) {auto id=btf__add_struct(data,name,size);assert(id>0);return unsigned(id);};
  auto field=[&](const char *name,unsigned type,unsigned bits,unsigned width=0) {assert(!btf__add_field(data,name,type,bits,width));};
  unsigned inner=record("inner",16);field("a",word,0);field("b",word,64);
  unsigned other=record("other",16);field("a",word,0);field("b",word,64);
  unsigned outer=record("outer",32);field("prefix",word,0);field("member",inner,64);field("tail",word,192);
  unsigned first=record("first",24);field("member",inner,0);field("tail",word,128);
  unsigned array=btf__add_array(data,word,inner,2);
  unsigned nested=record("nested",40);field("array",array,64);
  unsigned flexArray=btf__add_array(data,word,inner,0);
  unsigned flex=record("flex",8);field("prefix",word,0);field("array",flexArray,64);
  unsigned mixed=btf__add_union(data,"mixed",16);field("inner",inner,0);field("other",other,0);
  unsigned overlap=record("overlap",16);field("a",inner,0);field("b",other,0);
  unsigned bits=record("bits",16);field("bad",inner,0,32);
  unsigned unaligned=record("unaligned",24);field("bad",inner,0);
  btf_members(const_cast<btf_type *>(btf__type_by_id(data,unaligned)))[0].offset=1;
  unsigned outside=record("outside",16);field("bad",inner,0);
  const_cast<btf_type *>(btf__type_by_id(data,outside))->size=8;
  unsigned pointer=btf__add_ptr(data,inner);
  unsigned holder=record("holder",8);field("pointer",pointer,0);
  __u32 bytes=0;auto *raw=btf__raw_data(data,&bytes);assert(raw);
  {std::ofstream out(argv[1],std::ios::binary);out.write(static_cast<const char *>(raw),bytes);}
  btf__free(data);ebpfos::BTF image(argv[1]);assert(image.data);
  unsigned controls=0;
  auto check=[&](const char *name,unsigned root,unsigned member,uint64_t offset,bool expected) {
    bool actual=ebpfos::embeddedWriterObjectAt(image,root,member,offset);
    std::printf("%s,%u,%u\n",name,unsigned(actual),unsigned(expected));assert(actual==expected);++controls;
  };
  std::puts("case,matched,expected");
  check("whole",inner,inner,0,true);check("member",outer,inner,8,true);
  check("first_member",first,inner,0,true);check("array_first",nested,inner,8,true);
  check("array_second",nested,inner,24,true);check("array_past",nested,inner,40,false);
  check("nominal_mismatch",outer,other,8,false);check("interior",outer,inner,9,false);
  check("scalar_overlay",outer,inner,0,false);check("tail",outer,inner,24,false);
  check("union",mixed,inner,0,false);check("overlap",overlap,inner,0,false);
  check("bitfield",bits,inner,0,false);check("unaligned",unaligned,inner,0,false);
  check("outside_record",outside,inner,0,false);check("flexible_array",flex,inner,8,false);
  check("pointer_cell",holder,inner,0,false);check("missing_type",0,inner,0,false);
  std::fprintf(stderr,"controls=%u\n",controls);
}
