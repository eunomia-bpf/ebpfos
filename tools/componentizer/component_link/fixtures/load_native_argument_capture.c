// SPDX-License-Identifier: GPL-2.0-only
// Load-only controls; execution uses the separate native six-argument caller.
#include <bpf/libbpf.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
static char log_data[4<<20];
int main(int argc,char **argv) {
 struct bpf_object_open_opts opts={.sz=sizeof(opts),.kernel_log_buf=log_data,
  .kernel_log_size=sizeof(log_data),.kernel_log_level=2};
 if(argc!=2)return 2;
 struct bpf_object *o=bpf_object__open_file(argv[1],&opts);
 if(libbpf_get_error(o)){printf("OPEN rc=%ld\n",libbpf_get_error(o));return 3;}
 struct bpf_program *p;bpf_object__for_each_program(p,o)bpf_program__set_flags(p,BPF_F_SLEEPABLE);
 int rc=bpf_object__load(o);printf("LOAD rc=%d errno=%d\n",rc,rc?errno:0);
 fputs(log_data,stderr);bpf_object__close(o);return rc?1:0;
}
