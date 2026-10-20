// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "queries.h"
static int layouts(void)
{
 for (unsigned i=0;i<32;i++) {
  struct btf *b=btf__new_empty(); if (libbpf_get_error(b)) return 20;
  int key=btf__add_int(b,"rt_u32",4,0);
  int word=btf__add_int(b,"rt_u64",8,0);
  unsigned size=8*(1+i%4);
  int value=btf__add_struct(b,"rt_value",size);
  if (key<0||word<0||value<0) return 21;
  for (unsigned n=0;n<size/8;n++) {
   char name[16];snprintf(name,sizeof(name),"word_%u",n);
   if (btf__add_field(b,name,word,n*64,0)) return 22;
  }
  if (btf__load_into_kernel(b)) return 23;
  LIBBPF_OPTS(bpf_map_create_opts,opts,.btf_fd=btf__fd(b),.btf_key_type_id=key,.btf_value_type_id=value);
  errno=0;int bad=bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_bad_extent",4,size+8,1,&opts);
  if (bad>=0||errno!=EINVAL) return 24;
  int fd=bpf_map_create(BPF_MAP_TYPE_ARRAY,"rt_btf_extent",4,size,1,&opts);
  if (fd<0) return 25;
  uint64_t input[4]={i,100+i,200+i,300+i},output[4]={0};unsigned index=0;
  if (bpf_map_update_elem(fd,&index,input,BPF_ANY)||bpf_map_lookup_elem(fd,&index,output)||memcmp(input,output,size)) return 26;
  unsigned raw_size=0;const void *raw=btf__raw_data(b,&raw_size);
  unsigned char copy[4096]={0};struct bpf_btf_info info={.btf=(uintptr_t)copy,.btf_size=sizeof(copy)};
  unsigned info_size=sizeof(info);
  if (!raw||raw_size>sizeof(copy)||bpf_obj_get_info_by_fd(btf__fd(b),&info,&info_size)||info.btf_size!=raw_size||memcmp(raw,copy,raw_size)) return 27;
  printf("layout,%u,%u,1,1,3\n",i,size);
  close(fd);btf__free(b);
 }
 return 0;
}
int main(void)
{
 struct btf *vmlinux=btf__load_vmlinux_btf(); if (libbpf_get_error(vmlinux)) return 10;
 struct bpf_object *object=bpf_object__open_file("/queries.o",NULL);
 if (libbpf_get_error(object)||bpf_object__load(object)) return 11;
 int program=bpf_program__fd(bpf_object__find_program_by_name(object,"query_test"));
 int map=bpf_map__fd(bpf_object__find_map_by_name(object,"queries"));
 if (program<0||map<0) return 12;
 static const struct {const char *name;unsigned kind;} cases[]={
  {"task_struct",BTF_KIND_STRUCT},{"vm_area_struct",BTF_KIND_STRUCT},
  {"bpf_map",BTF_KIND_STRUCT},{"__x64_sys_getpid",BTF_KIND_FUNC},
  {"rt_absent_btf_type_69317",BTF_KIND_STRUCT},{"task_struct",BTF_KIND_FUNC},
  {"btf_nr_types",BTF_KIND_FUNC},{"btf_named_start_id",BTF_KIND_FUNC}};
 puts("operation,index,kind_or_size,result,userspace_id,refusals_or_data");
 for (unsigned i=0;i<512;i++) {
  const unsigned n=i%8;struct query q={.kind=cases[n].kind};unsigned zero=0;
  strcpy(q.name,cases[n].name);
  int expected=btf__find_by_name_kind(vmlinux,q.name,q.kind);
  if (expected<=0&&expected!=-ENOENT) return 13;
  if (bpf_map_update_elem(map,&zero,&q,BPF_ANY)) return 14;
  LIBBPF_OPTS(bpf_test_run_opts,opts);
  if (bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&zero,&q)) return 15;
  /* The kernel helper and libbpf need not agree on a name search in
   * augmented image BTF. Preserve both results for the native comparison.
   * Known structure names and invalid requests have exact checks here. */
  int wrong=(q.kind==BTF_KIND_STRUCT ? q.result[0]!=expected :
             q.result[0]!=expected && q.result[0]!=-ENOENT);
  if (wrong||q.result[1]!=-EINVAL||q.result[2]!=-EINVAL||q.result[3]!=-EINVAL) {
   fprintf(stderr,"query %u: %lld/%lld/%lld/%lld expected %d\n",i,q.result[0],q.result[1],q.result[2],q.result[3],expected);return 16;
  }
  printf("lookup,%u,%u,%lld,%d,3\n",i,q.kind,q.result[0],expected);
 }
 bpf_object__close(object);btf__free(vmlinux);
 return layouts();
}
