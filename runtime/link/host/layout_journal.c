// SPDX-License-Identifier: GPL-2.0-only
/* Cold diagnostic controller for the existing journal's stopped epoch. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include "native_btf.h"
#include "../../../tests/layout-transaction/journal.h"
int main(int argc,char **argv)
{
 if(argc!=2)return 2;
 struct bpf_object *policy=bpf_object__open_file(argv[1],NULL);
 if(libbpf_get_error(policy))return 2;
 struct bpf_program *program=bpf_object__find_program_by_name(policy,"manage");
 bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 if(bpf_object__load(policy))return 2;
 struct btf *base=btf__load_vmlinux_btf();
 struct btf *module;
 struct epoch_journal_request request={};
 int descriptor=-1,device,error;
 if(libbpf_get_error(base))return 2;
 module=rt_module_btf_open("epoch_transaction",base,&descriptor);
 if(!module){perror("module-btf");return 2;}
 const char *sources[]={"epoch_read_old","epoch_write_old"};
 const char *targets[]={"epoch_read_new","epoch_write_new"};
 request.btf_fd=descriptor;
 request.journal_fd=-1;
 for(unsigned i=0;i<2;++i){
  int source=btf__find_by_name_kind(module,sources[i],BTF_KIND_FUNC);
  int target=btf__find_by_name_kind(module,targets[i],BTF_KIND_FUNC);
  if(source<=0||target<=0)return 2;
  request.sources[i]=source;request.targets[i]=target;
 }
 device=open("/dev/epoch-journal",O_RDWR|O_CLOEXEC);
 if(device<0){perror("epoch-device");return 2;}
 error=ioctl(device,EPOCH_JOURNAL_OPEN,&request);
 if(error)perror("epoch-run");
 if(!error){
  for(unsigned stage=0;stage<2;++stage){
   __u32 key=0;
   int map=bpf_object__find_map_fd_by_name(policy,"requests");
   struct epoch_journal_policy test={.fd=request.journal_fd,.from=0,.to=1};
   LIBBPF_OPTS(bpf_test_run_opts,options);
   if(bpf_map_update_elem(map,&key,&test,BPF_ANY) ||
      bpf_prog_test_run_opts(bpf_program__fd(program),&options) || options.retval ||
      bpf_map_lookup_elem(map,&key,&test))return 2;
   printf("journal-policy,text-only-switch-stage-%u,%d,%d\n",stage,test.result,-EOPNOTSUPP);
   printf("journal-policy,unchanged-state-stage-%u,%d,0\n",stage,test.state);
   if(test.result!=-EOPNOTSUPP || test.state!=0)return 2;
   if(!stage){error=ioctl(device,EPOCH_JOURNAL_RUN,0);if(error){perror("epoch-run");return 2;}}
  }
  error=ioctl(device,EPOCH_JOURNAL_FORWARD,0);
  if(error)perror("epoch-forward-before-close");
 }
 if(request.journal_fd>=0)close(request.journal_fd);
 if(!error){error=ioctl(device,EPOCH_JOURNAL_READ,0);if(error)perror("epoch-after-close");}
 close(device);close(descriptor);btf__free(module);btf__free(base);
 bpf_object__close(policy);
 if(!error){
  errno=0;int result=syscall(SYS_delete_module,"epoch_transaction",O_NONBLOCK);int failure=errno;
  printf("journal-policy,active-module-retained,%d,1\n",result<0 && (failure==EWOULDBLOCK || failure==EBUSY));
  if(result==0 || (failure!=EWOULDBLOCK && failure!=EBUSY))error=-1;
 }
 return error?2:0;
}
