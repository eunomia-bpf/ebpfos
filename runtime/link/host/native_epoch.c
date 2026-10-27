// SPDX-License-Identifier: GPL-2.0-only
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include "native_btf.h"
#include "native_epoch.h"
#include "../../../tests/layout-transaction/journal.h"
static int policy(struct bpf_object *object,unsigned int fd,unsigned int state)
{
 struct bpf_program *program=bpf_object__find_program_by_name(object,"manage");
 int map=bpf_object__find_map_fd_by_name(object,"requests");
 __u32 key=0;
 struct epoch_journal_policy request={.fd=fd,.from=state,.to=state?0:1};
 LIBBPF_OPTS(bpf_test_run_opts,options);
 if(bpf_map_update_elem(map,&key,&request,BPF_ANY)||
    bpf_prog_test_run_opts(bpf_program__fd(program),&options)||options.retval||
    bpf_map_lookup_elem(map,&key,&request))return -1;
 printf("native-epoch-policy,switch-refused,%d,%d\n",request.result,-EOPNOTSUPP);
 printf("native-epoch-policy,state,%d,%u\n",request.state,state);
 return request.result!=-EOPNOTSUPP||request.state!=state;
}
int main(int argc,char **argv)
{
 if(argc!=2&&argc!=3)return 2;
 unsigned long cycles=1;
 if(argc==3){char *end;cycles=strtoul(argv[2],&end,10);if(*end||!cycles||argv[2][0]=='-')return 2;}
 struct bpf_object *object=bpf_object__open_file(argv[1],NULL);
 if(libbpf_get_error(object))return 2;
 struct bpf_program *program=bpf_object__find_program_by_name(object,"manage");
 if(!program)return 2;
 bpf_program__set_flags(program,BPF_F_SLEEPABLE);
 if(bpf_object__load(object))return 2;
 int device=open("/dev/native-epoch",O_RDWR|O_CLOEXEC),error=0;
 struct native_epoch_request request={.fd=-1};
 if(device<0){perror("device");return 2;}
 if(ioctl(device,NATIVE_EPOCH_OPEN,&request)||ioctl(device,NATIVE_EPOCH_READERS,0))error=1;
 for(unsigned long cycle=0;cycle<cycles&&!error;++cycle){
  if(policy(object,request.fd,0)||ioctl(device,NATIVE_EPOCH_TEST,0)||policy(object,request.fd,1))error=1;
  if(!error){request.from=1;request.to=2;if(ioctl(device,NATIVE_EPOCH_STEP,&request))error=1;}
  if(!error){request.from=2;request.to=0;if(ioctl(device,NATIVE_EPOCH_STEP,&request))error=1;}
 }
 if(ioctl(device,NATIVE_EPOCH_READERS_STOP,0))error=1;
 if(error)perror("native-epoch");
 if(request.fd>=0)close(request.fd);
 close(device);bpf_object__close(object);return error?2:0;
}
