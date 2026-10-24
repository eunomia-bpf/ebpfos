// SPDX-License-Identifier: GPL-2.0-only
// Exercise a checked read with absent/present map values through stock test_run.
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
static char log_data[4<<20];
int main(int argc,char **argv) {
 int terminal=argc==3 && !strcmp(argv[2],"--expect-terminal-refusal");
 if(argc!=2 && !terminal)return 2;
 struct bpf_object_open_opts open_opts={.sz=sizeof(open_opts),
  .kernel_log_buf=log_data,.kernel_log_size=sizeof(log_data),.kernel_log_level=2};
 struct bpf_object *object=bpf_object__open_file(argv[1],&open_opts);
 if(libbpf_get_error(object))return 3;
 struct bpf_program *program=bpf_object__next_program(object,NULL);
 bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 int rc=bpf_object__load(object);printf("load,%d\n",rc);fputs(log_data,stderr);
 if(rc){bpf_object__close(object);return 1;}
 int fd=bpf_program__fd(program),key=0;unsigned long value=37;
 for(int present=0;present<2;++present) {
  if(present && bpf_map_update_elem(bpf_object__find_map_fd_by_name(object,"values"),
        &key,&value,BPF_ANY))return 4;
  struct bpf_test_run_opts run={.sz=sizeof(run)};
  errno=0;rc=bpf_prog_test_run_opts(fd,&run);
  printf("run,%d,%d,%d,%u\n",present,rc,errno,run.retval);
  if(terminal) {if(rc!=-1 || errno!=EPERM)return 5;}
  else if(rc || run.retval!=(present ? 37u:(unsigned)-14))return 5;
 }
 bpf_object__close(object);return 0;
}
