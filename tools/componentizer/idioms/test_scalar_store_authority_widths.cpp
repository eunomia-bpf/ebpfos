// SPDX-License-Identifier: GPL-2.0-only
#include "scalar_store_authority_widths.h"
#include <cassert>
#include <cstdio>
using Rows=std::set<std::tuple<unsigned,uint64_t,unsigned>>;
int main(int argc,char **argv) {
  assert(argc==2);btf *data=btf__new_empty();assert(data && !libbpf_get_error(data));
  assert(!btf__set_pointer_size(data,8));
  int word=btf__add_int(data,"word",8,0),half=btf__add_int(data,"half",4,0);
  int pointer=btf__add_ptr(data,word),array=btf__add_array(data,half,half,4);
  int pair=btf__add_struct(data,"pair",8);assert(btf__add_field(data,"a",half,0,0)==0);assert(btf__add_field(data,"b",half,32,0)==0);
  int gap=btf__add_struct(data,"gap",16);assert(btf__add_field(data,"a",half,0,0)==0);assert(btf__add_field(data,"b",half,64,0)==0);
  int pointers=btf__add_struct(data,"pointers",16);assert(btf__add_field(data,"a",pointer,0,0)==0);assert(btf__add_field(data,"b",word,64,0)==0);
  int overlay=btf__add_union(data,"overlay",8);assert(btf__add_field(data,"a",word,0,0)==0);assert(btf__add_field(data,"p",pointer,0,0)==0);
  int bits=btf__add_struct(data,"bits",8);assert(btf__add_field(data,"a",word,0,16)==0);
  int alias=btf__add_typedef(data,"alias",word);
  assert(btf__add_datasec(data,".data",0)>0);
  __u32 size;const void *raw=btf__raw_data(data,&size);assert(raw);
  FILE *file=fopen(argv[1],"wb");assert(file && fwrite(raw,1,size,file)==size);fclose(file);btf__free(data);
  ebpfos::BTF image(argv[1]);assert(image.data);unsigned checks=0;
  auto expect=[&](bool value){++checks;assert(value);};
  auto derive=[&](Rows rows){ebpfos::scalarStoreAuthorityWidths(image,rows);return rows;};
  auto complete=derive({{unsigned(word),0,4},{unsigned(word),4,4}});
  expect(complete.count({unsigned(word),0,8}));expect(complete.count({unsigned(word),2,2}));
  auto partial=derive({{unsigned(word),0,2},{unsigned(word),4,4}});
  expect(!partial.count({unsigned(word),0,8}));expect(!partial.count({unsigned(word),2,1}));
  auto fields=derive({{unsigned(pair),0,4},{unsigned(pair),4,4}});
  expect(!fields.count({unsigned(pair),0,8}));expect(fields.count({unsigned(pair),4,2}));
  auto padding=derive({{unsigned(gap),0,8},{unsigned(gap),8,4}});
  expect(!padding.count({unsigned(gap),4,1}));expect(!padding.count({unsigned(gap),2,4}));
  auto pointerRows=derive({{unsigned(pointers),0,8},{unsigned(pointers),8,8}});
  expect(!pointerRows.count({unsigned(pointers),0,4}));expect(pointerRows.count({unsigned(pointers),8,4}));
  expect(derive({{unsigned(overlay),0,8}})==Rows{{unsigned(overlay),0,8}});
  expect(derive({{unsigned(bits),0,8}})==Rows{{unsigned(bits),0,8}});
  auto elements=derive({{unsigned(array),0,4},{unsigned(array),4,4}});
  expect(elements.count({unsigned(array),0,8}));expect(!elements.count({unsigned(array),4,8}));
  auto named=derive({{unsigned(alias),0,8}});expect(named.count({unsigned(alias),0,4}));
  expect(!named.count({unsigned(word),0,4}));
  auto otherFunction=derive({{unsigned(word),4,4}});expect(!otherFunction.count({unsigned(word),0,8}));
  auto edge=derive({{unsigned(word),UINT64_MAX,8}});expect(edge.size()==1);
  expect(derive({{unsigned(word),8,8}})==Rows{{unsigned(word),8,8}});
  auto repeat=complete;expect(ebpfos::scalarStoreAuthorityWidths(image,repeat)==0);
  expect(repeat==complete);
  printf("SCALAR_STORE_AUTHORITY_WIDTHS checks=%u\n",checks);
}
