// SPDX-License-Identifier: GPL-2.0-only
// Test-only BTF variants: duplicate a tag or change its declared field offset.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv) {
  if (argc!=4) return 2;
  struct btf *input=btf__parse(argv[1],0);
  if (!input || libbpf_get_error(input)) return 1;
  int id=btf__find_by_name_kind(input,"alpha",BTF_KIND_STRUCT);
  const struct btf_type *source=id>0?btf__type_by_id(input,id):0;
  if (!source || btf_vlen(source)!=2) return 1;
  struct btf_member fields[2]={btf_members(source)[0],btf_members(source)[1]};
  unsigned size=source->size;
  if (btf__add_struct(input,"alpha",size)<0) return 1;
  for (unsigned i=0;i<2;++i) {
    unsigned offset=fields[i].offset;
    if (!strcmp(argv[2],"wrong-offset") && i==1) offset-=8;
    if (btf__add_field(input,i?"count":"value",fields[i].type,offset,0)<0) return 1;
  }
  // Duplicate mode retains both exact records. Wrong-offset mode instead
  // changes the original tag spelling, leaving only the mismatched alpha.
  if (!strcmp(argv[2],"wrong-offset")) {
    const struct btf_type *original=btf__type_by_id(input,id);
    int name=btf__add_str(input,"alpha_original");if (name<0) return 1;
    original=btf__type_by_id(input,id);
    ((struct btf_type *)original)->name_off=name;
  } else if (strcmp(argv[2],"duplicate")) return 2;
  unsigned bytes;const void *data=btf__raw_data(input,&bytes);
  FILE *out=fopen(argv[3],"wb");if (!data || !out) return 1;
  int okay=fwrite(data,1,bytes,out)==bytes;okay=fclose(out)==0 && okay;
  btf__free(input);return okay?0:1;
}
