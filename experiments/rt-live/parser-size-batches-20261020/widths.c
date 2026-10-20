// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
static char logs[4*1024*1024];
static struct bpf_object *load(unsigned width,int wrong)
{
 char path[80];if(wrong)snprintf(path,sizeof(path),"/width-wrong.o");else snprintf(path,sizeof(path),"/width-%u.o",width);
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=logs,.kernel_log_size=sizeof(logs),.kernel_log_level=1);
 memset(logs,0,sizeof(logs));struct bpf_object *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return 0;
 int rc=bpf_object__load(object),error=errno;
 if(wrong)snprintf(path,sizeof(path),"/output/width-wrong.log");else snprintf(path,sizeof(path),"/output/width-%u.log",width);
 FILE *output=fopen(path,"w");if(!output){bpf_object__close(object);return 0;}
 fputs(logs,output);if(fclose(output)){bpf_object__close(object);return 0;}
 if(wrong){
  bpf_object__close(object);
  if(rc<0&&error==EACCES&&strstr(logs,"R1 is of type task_struct but vm_area_struct is expected"))return (void*)1;
  fprintf(stderr,"wrong rc %d errno %d\n%s",rc,error,logs);return 0;
 }
 if(rc){fprintf(stderr,"width %u rc %d errno %d\n%s",width,rc,error,logs);bpf_object__close(object);return 0;}return object;
}
int main(void)
{
 if(!load(64,1))return 10;
 puts("width,index,result_matches,wrong_type_refused");
 for(unsigned width=8;width<=64;width*=2){
  struct bpf_object *object=load(width,0);if(!object)return 11;
  int program=bpf_program__fd(bpf_object__find_program_by_name(object,"widths_test"));
  int map=bpf_map__fd(bpf_object__find_map_by_name(object,"results"));if(program<0||map<0)return 12;
  for(unsigned i=0;i<128;i++){
   unsigned key=0,result=0;LIBBPF_OPTS(bpf_test_run_opts,opts);
   if(bpf_prog_test_run_opts(program,&opts)||opts.retval||bpf_map_lookup_elem(map,&key,&result)||result!=1)return 13;
   printf("%u,%u,1,1\n",width,i);
  }
  bpf_object__close(object);
 }
 return 0;
}
