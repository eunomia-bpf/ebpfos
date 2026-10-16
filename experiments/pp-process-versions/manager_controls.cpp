// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/btf.h>
#include "manager_client.h"
static int clear_sleepable(bpf_program *,bpf_prog_load_opts *options,long)
{options->prog_flags&=~BPF_F_SLEEPABLE;return 0;}
static int context(const char *path,unsigned flags,const char *tag)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 int handler=-1;
 if(!strcmp(tag,"not-sleepable")){
  /* libbpf adds SEC_SLEEPABLE after set_flags(). Override its prepare hook
   * so this negative test submits the intended non-sleepable syscall type. */
  LIBBPF_OPTS(libbpf_prog_handler_opts,h,.prog_prepare_load_fn=clear_sleepable);
  handler=libbpf_register_prog_handler("syscall",BPF_PROG_TYPE_SYSCALL,static_cast<bpf_attach_type>(0),&h);
  if(handler<0)return 1;
 }
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(path,&options);int error=libbpf_get_error(object);
 if(!error){bpf_program__set_flags(bpf_object__next_program(object,nullptr),flags);error=bpf_object__load(object);}
 std::ofstream(std::string("/output/")+tag+".verifier")<<log;
 if(!libbpf_get_error(object))bpf_object__close(object);
 if(handler>=0)libbpf_unregister_prog_handler(handler);
 printf("%s,admission,%d,0\n",tag,error);return error<0?0:1;
}
int main()
{
 printf("case,stage,result,published\n");
 if(context("/view-manager-raw.o",0,"wrong-context") || context("/view-manager.o",0,"not-sleepable"))return 2;
 auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(types))return 3;
 auto *object=bpf_object__open_file("/deny.o",nullptr);if(libbpf_get_error(object)||bpf_object__load(object))return 4;
 pp_select source{bpf_program__fd(bpf_object__next_program(object,nullptr)),unsigned(btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC)),unsigned(btf__find_by_name_kind(bpf_object__btf(object),"special_mapping_split",BTF_KIND_FUNC)),0};
 for(unsigned test=0;test<4;test++){
  const char *names[]={"empty-request","partial-record","oversize-request","wrong-program-type"};
  unsigned count=test==0?0:1,bytes=test==1?13:test==2?25:0;
  errno=0;int descriptor=pp_manager_publish(&source,count,bytes,test==3?BPF_PROG_TYPE_SOCKET_FILTER:BPF_PROG_TYPE_RAW_TRACEPOINT);int error=errno;
  printf("%s,%s,%d,%d\n",names[test],test==2?"manager":"service",descriptor<0?-error:0,descriptor>=0);
  if(descriptor>=0){close(descriptor);return 5;}
  if(error!=EINVAL)return 6;
 }
 bpf_object__close(object);btf__free(types);return 0;
}
