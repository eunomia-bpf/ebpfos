// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
static char log_buffer[4*1024*1024];
static struct bpf_object*load(const char*path,int bad)
{
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log_buffer,.kernel_log_size=sizeof(log_buffer),.kernel_log_level=1);
 struct bpf_object*object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return 0;
 int rc=bpf_object__load(object);int error=errno;
 FILE*log=fopen(bad?"/output/wrong-types.log":"/output/right-types.log","w");if(log){fputs(log_buffer,log);fclose(log);}
 if(bad){bpf_object__close(object);if(rc<0&&error==EACCES&&strstr(log_buffer,"R1 is of type task_struct but vm_area_struct is expected"))return (void*)1;fprintf(stderr,"wrong rc %d errno %d\n",rc,error);return 0;}
 if(rc){fprintf(stderr,"right rc %d errno %d\n",rc,error);bpf_object__close(object);return 0;}return object;
}
int main(void)
{
 if(!load("/wrong.o",1))return 10;
 struct bpf_object*object=load("/right.o",0);if(!object)return 11;
 int program=bpf_program__fd(bpf_object__find_program_by_name(object,"typed_test"));int map=bpf_map__fd(bpf_object__find_map_by_name(object,"results"));if(program<0||map<0)return 12;
 puts("index,typed_pid_matches,wrong_type_refused");
 for(unsigned i=0;i<512;i++){
  LIBBPF_OPTS(bpf_test_run_opts,opts);unsigned key=0,value=0;
  if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,&value)||value!=1)return 13;
  printf("%u,1,1\n",i);
 }
 bpf_object__close(object);return 0;
}
