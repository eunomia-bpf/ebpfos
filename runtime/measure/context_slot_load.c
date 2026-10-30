// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

struct observation { uint64_t calls,mismatches,snapshot; };
struct load_context { unsigned type,attach,flags; };
static int observe_load(struct bpf_program *program,struct bpf_prog_load_opts *opts,long cookie)
{
 struct load_context *context=(void *)cookie;
 *context=(struct load_context){bpf_program__type(program),opts->expected_attach_type,opts->prog_flags};
 return 0;
}

int main(int argc,char **argv)
{
 if(argc<3)return 2;
 unsigned long width=strtoul(argv[1],0,10);int execute=width!=0;
 printf("case,loaded,error,calls,mismatches,type,attach,flags\n");
 for(int index=2;index<argc;++index) {
  char log[262144]={0},path[96];
  struct bpf_object_open_opts opts={.sz=sizeof(opts),.kernel_log_buf=log,
   .kernel_log_size=sizeof(log),.kernel_log_level=2};
  struct bpf_object *object=bpf_object__open_file(argv[index],&opts);
  long error=libbpf_get_error(object);struct observation result={0};struct load_context context={0};
  struct bpf_program *program=error?NULL:bpf_object__find_program_by_name(object,"observe");
  if(!error && !program)error=-ENOENT;
  if(!error)error=bpf_program__set_prepare_load_fn(program,observe_load,(long)&context);
  if(!error)error=bpf_object__load(object);
  struct bpf_link *link=0;
  if(!error && execute) {
   link=bpf_program__attach_trace(program);error=libbpf_get_error(link);
   if(error)link=0;
   else {
    struct stat st;for(unsigned i=0;i<8;++i)if(stat("/proc/self",&st)){error=-errno;break;}
    uint32_t key=0;int fd=bpf_object__find_map_fd_by_name(object,"observations");
    if(!error && bpf_map_lookup_elem(fd,&key,&result))error=-errno;
    if(!error && (!result.calls || result.mismatches || result.snapshot!=1))error=-EINVAL;

   }
  }
  snprintf(path,sizeof(path),"/output/control-%d.verifier",index-2);
  FILE *stream=fopen(path,"w");if(stream){fputs(log,stream);fclose(stream);}
  printf("%s,%d,%ld,%llu,%llu,%u,%u,%u\n",argv[index],!error,error,
   (unsigned long long)result.calls,(unsigned long long)result.mismatches,
   context.type,context.attach,context.flags);
  bpf_link__destroy(link);if(!libbpf_get_error(object))bpf_object__close(object);
 }
 return 0;
}
