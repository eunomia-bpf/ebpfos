// SPDX-License-Identifier: GPL-2.0-only
// Load-only native object tests. Never attach or execute these task writers.
#include "../../tools/componentizer/idioms/field_authority.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
static bpf_object *object;
static unsigned type,offset;
static bpf_ebpfos_field_access field;
static char log_buffer[1<<20];
static int prepare(bpf_program *,bpf_prog_load_opts *options,long) {
 ebpfos_named_field_access named{"writer",type,offset,1};__u32 count=0;
 int error=ebpfos_bind_field_authority(bpf_object__btf(object),options->func_info,
  options->func_info_cnt,options->func_info_rec_size,&named,1,&field,1,&count);
 if(error)return error;
 options->prog_flags|=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;
 options->ebpfos_field_accesses=&field;options->ebpfos_field_access_cnt=count;return 0;
}
int main() {
 btf *types=btf__load_vmlinux_btf();if(libbpf_get_error(types))return 2;
 int id=btf__find_by_name_kind(types,"task_struct",BTF_KIND_STRUCT);if(id<=0)return 2;type=id;
 const btf_type *record=btf__type_by_id(types,id);bool found=false;
 for(unsigned i=0;i<btf_vlen(record);++i)
  if(!std::strcmp(btf__name_by_offset(types,btf_members(record)[i].name_off),"comm")) {
   offset=btf_member_bit_offset(record,i)/8;found=true;
  }
 btf__free(types);if(!found)return 2;
 libbpf_prog_handler_opts options{};options.sz=sizeof(options);options.prog_prepare_load_fn=prepare;
 if(libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,(bpf_attach_type)0,&options)<0)return 2;
 std::puts("case,loaded,expected,error");
 const char *paths[]={"/plain.o","/tagged.o","/pointer.o","/bounds.o","/layout.o"};
 for(unsigned i=0;i<5;++i) {
  bool expected=i==1;
  const char *path=paths[i];std::memset(log_buffer,0,sizeof(log_buffer));
  object=bpf_object__open_file(path,nullptr);if(libbpf_get_error(object))return 2;
  auto *program=bpf_object__next_program(object,nullptr);
  bpf_program__set_log_buf(program,log_buffer,sizeof(log_buffer));bpf_program__set_log_level(program,2);
  int error=bpf_object__load(object);std::printf("%s,%d,%d,%d\n",path,!error,expected,error);std::fflush(stdout);
  char name[64];std::snprintf(name,sizeof(name),"/output/%u.verifier",i);
  FILE *log=std::fopen(name,"w");if(!log)return 2;std::fputs(log_buffer,log);std::fclose(log);
  bpf_object__close(object);if((!error)!=expected)return 3;
  if(error && !std::strstr(log_buffer,"processed "))return 4;
 }
 return 0;
}
