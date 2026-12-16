// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int main(int argc,char **argv)
{
 static char log[4<<20];puts("policy,case,loaded,tier,return_value,load_error,elapsed_ns");
 /* Compare admission independently. Only safe programs may execute. */
 for(int safe=0;safe<=1;safe++) for(int i=1;i<argc;i++) {
  const char *policy=safe?"safe":"livepatch";
  struct bpf_object_open_opts open={.sz=sizeof(open),.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2};
  struct timespec before,after;clock_gettime(CLOCK_MONOTONIC,&before);
  struct bpf_object *obj=bpf_object__open_file(argv[i],&open);int rc=libbpf_get_error(obj),fd=-1;
  struct bpf_prog_info info={};unsigned bytes=sizeof(info),answer=0;int number=atoi(argv[i]+6);
  if(!rc) {
   struct bpf_program *p=bpf_object__next_program(obj,NULL);
   unsigned flags=bpf_program__flags(p)|BPF_F_EBPFOS_COMPONENT;
   if(bpf_program__set_flags(p,flags|(safe?BPF_F_SAFETY_POLICY:0)))
    return 2;
   rc=bpf_object__load(obj);
   if(!rc){fd=bpf_program__fd(p);if(bpf_prog_get_info_by_fd(fd,&info,&bytes))return 2;}
  }
  char path[128];snprintf(path,sizeof(path),"/output/%s-%d.verifier",policy,number);FILE *file=fopen(path,"w");
  if(!file)return 3;fputs(log,file);fclose(file);
  if(fd>=0 && (info.safety_policy!=(safe?BPF_POLICY_SAFE:BPF_POLICY_LIVEPATCH) ||
               info.tier!=BPF_PROG_TIER_VERIFIED || !info.verified_insns))return 4;
  /* Never run a negative control, even if it unexpectedly loads. */
  if(safe && fd>=0 && (number<4 || number==6 || number==7 || number==12 ||
                       number==14 || number==15 || number==19)) {
   for(unsigned long input=0;input<4;input++) {
    struct bpf_test_run_opts run={.sz=sizeof(run),.ctx_in=&input,.ctx_size_in=sizeof(input)};
    if(bpf_prog_test_run_opts(fd,&run))return 5;answer=run.retval;
    unsigned expected=number==1 || number==2 || number==15?0:number==14?1:number==3?((input==0 || input==3)?17:23):number==7?23:number==12?1:17;
    if(answer!=expected)return 6;
   }
  }
  clock_gettime(CLOCK_MONOTONIC,&after);long long elapsed=(long long)(after.tv_sec-before.tv_sec)*1000000000LL+after.tv_nsec-before.tv_nsec;
  printf("%s,%d,",policy,number);
  if(fd>=0 && safe)printf("1,%u,%u,%d,%lld\n",info.tier,answer,rc,elapsed);
  else if(fd>=0)printf("1,%u,,%d,%lld\n",info.tier,rc,elapsed);
  else printf("0,,,%d,%lld\n",rc,elapsed);
  fflush(stdout);if(!libbpf_get_error(obj))bpf_object__close(obj);log[0]=0;
 }
 return 0;
}
