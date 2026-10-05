// SPDX-License-Identifier: GPL-2.0-only
// Test-only native BTF fixture: preserve all original types and FUNC IDs,
// then add a second complete record with the same spelling.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
int main(int argc,char **argv) {
  if (argc!=4) return 1;
  auto *image=btf__parse(argv[1],nullptr);
  if (libbpf_get_error(image)) return 2;
  int id=btf__find_by_name_kind(image,"node",BTF_KIND_STRUCT);
  if (id<0) return 3;
  auto *record=btf__type_by_id(image,id);
  unsigned size=record->size,count=btf_vlen(record);
  // Addition can reallocate the dictionary; copy field values first.
  struct Field {std::string name;unsigned type,offset,bits;};
  Field fields[2];
  if (count!=2) return 4;
  for (unsigned i=0;i<count;++i)
    fields[i]={btf__name_by_offset(image,btf_members(record)[i].name_off),
      btf_members(record)[i].type,btf_member_bit_offset(record,i),
      btf_member_bitfield_size(record,i)};
  if (btf__add_struct(image,"node",size)<0) return 5;
  bool conflict=!strcmp(argv[3],"conflict");
  for (unsigned i=0;i<count;++i)
    if (btf__add_field(image,fields[i].name.c_str(),fields[i].type,
        fields[i].offset+(conflict && !i ? 8 : 0),fields[i].bits)<0) return 6;
  unsigned bytes=0;auto *data=btf__raw_data(image,&bytes);
  auto *output=fopen(argv[2],"wb");
  if (!output || fwrite(data,1,bytes,output)!=bytes) return 7;
  fclose(output);btf__free(image);return 0;
}
