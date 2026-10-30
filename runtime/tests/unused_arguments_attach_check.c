// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
static void require(int ok,const char *what){if(!ok){fprintf(stderr,"FAIL %s\n",what);exit(3);}}
static void verdict(struct bpf_program *program,unsigned value){
 struct bpf_prog_info info={};unsigned size=sizeof(info);struct bpf_test_run_opts run={.sz=sizeof(run)};
 require(!bpf_prog_get_info_by_fd(bpf_program__fd(program),&info,&size),"info");
 require(info.tier==0&&info.verified_insns,"verified tier");
 /* SOCKET_FILTER needs packet input even when its source body ignores it. */
 char packet[64]={};run.data_in=packet;run.data_size_in=sizeof(packet);
 require(!bpf_prog_test_run_opts(bpf_program__fd(program),&run),"execute");require(run.retval==value,"result");
}
int main(void){
 char *log=calloc(1,8<<20);require(log!=NULL,"log allocation");
 struct bpf_object_open_opts opts={.sz=sizeof(opts),.kernel_log_buf=log,.kernel_log_size=8<<20,.kernel_log_level=2};
 struct bpf_object *base=bpf_object__open_file("/attach-0.o",&opts);require(!libbpf_get_error(base),"base open");
 struct bpf_program *target=bpf_object__next_program(base,NULL);
 int error=bpf_object__load(base);FILE *f=fopen("/output/attach-base.verifier","w");fputs(log,f);fclose(f);require(!error,"base load");verdict(target,17);
 puts("case,loaded,attached,executed,verdict");
 for(int i=1;i<=4;i++){
  char name[128];snprintf(name,sizeof(name),"/attach-%d.o",i);log[0]=0;
  struct bpf_object *object=bpf_object__open_file(name,&opts);require(!libbpf_get_error(object),"attachment open");
  struct bpf_program *p=bpf_object__next_program(object,NULL);
  require(!bpf_program__set_attach_target(p,bpf_program__fd(target),"ignored"),"set target");
  error=bpf_object__load(object);snprintf(name,sizeof(name),"/output/attach-%d.verifier",i);f=fopen(name,"w");fputs(log,f);fclose(f);
  if(i==2||i==3){require(error!=0,"unsafe attachment must reject");printf("%d,0,0,0,rejected\n",i);}
  else{
   require(!error,"safe attachment load");struct bpf_link *link=bpf_program__attach(p);require(!libbpf_get_error(link),"safe attach");
   verdict(target,i==1?23:17);bpf_link__destroy(link);verdict(target,17);printf("%d,1,1,1,accepted\n",i);
  }
  fflush(stdout);bpf_object__close(object);
 }
 bpf_object__close(base);free(log);return 0;
}
