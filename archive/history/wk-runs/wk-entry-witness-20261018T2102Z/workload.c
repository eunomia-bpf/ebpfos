/* Ordinary perf/BTF/program-load clients; no function-address invocation. */
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <linux/btf.h>
#include <linux/perf_event.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int perf_groups(void)
{
 unsigned opened=0;
 for(unsigned round=0;round<64;round++){
  int fds[4];
  for(unsigned member=0;member<4;member++){
   struct perf_event_attr attr={0};
   attr.type=PERF_TYPE_SOFTWARE;attr.config=PERF_COUNT_SW_CPU_CLOCK;
   attr.size=sizeof(attr);attr.disabled=1;attr.exclude_hv=1;
   attr.read_format=PERF_FORMAT_GROUP|PERF_FORMAT_TOTAL_TIME_ENABLED|
                    PERF_FORMAT_TOTAL_TIME_RUNNING|PERF_FORMAT_ID;
   fds[member]=syscall(__NR_perf_event_open,&attr,0,-1,member?fds[0]:-1,PERF_FLAG_FD_CLOEXEC);
   if(fds[member]<0){fprintf(stderr,"perf round=%u member=%u errno=%d\n",round,member,errno);return 10;}
   opened++;
  }
  for(int i=3;i>=0;i--)if(close(fds[i]))return 11;
 }
 printf("perf_groups,64,256,%u,0\n",opened);return 0;
}

static int btf_programs(void)
{
 for(unsigned round=0;round<64;round++){
  struct btf *btf=btf__new_empty();
  if(!btf)return 20;
  int integer=btf__add_int(btf,"int",4,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(btf,0);
  int prototype=btf__add_func_proto(btf,integer);
  if(integer<0||pointer<0||prototype<0||btf__add_func_param(btf,"ctx",pointer)<0)return 21;
  int function=btf__add_func(btf,"socket_test",BTF_FUNC_GLOBAL,prototype);
  if(function<0||btf__load_into_kernel(btf)){fprintf(stderr,"BTF load round=%u errno=%d\n",round,errno);return 22;}
  struct bpf_insn insns[2]={{.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=0},
                             {.code=BPF_JMP|BPF_EXIT}};
  struct bpf_func_info info={.insn_off=0,.type_id=function};char log[65536]={0};
  LIBBPF_OPTS(bpf_prog_load_opts,opts,.prog_btf_fd=btf__fd(btf),
              .func_info=&info,.func_info_cnt=1,.func_info_rec_size=sizeof(info),
              .log_buf=log,.log_size=sizeof(log),.log_level=1,.prog_flags=BPF_F_SLEEPABLE);
  int fd=bpf_prog_load(BPF_PROG_TYPE_SYSCALL,"wk_witness","GPL",insns,2,&opts);
  if(fd<0){fprintf(stderr,"program load round=%u errno=%d log=%s\n",round,errno,log);return 23;}
  if(close(fd))return 24;
  btf__free(btf);
 }
 puts("btf_programs,64,64,64,0");return 0;
}

static int perf_read_limit(void)
{
 int fds[700],opened=0,stopped=0;
 for(unsigned member=0;member<700;member++){
  struct perf_event_attr attr={0};
  attr.type=PERF_TYPE_SOFTWARE;attr.config=PERF_COUNT_SW_CPU_CLOCK;
  attr.size=sizeof(attr);attr.disabled=1;attr.exclude_hv=1;
  /* Put the larger read-format member deep in the sibling list. New
   * low-format members must still validate that existing member's size. */
  if(member==512)attr.read_format=PERF_FORMAT_GROUP|PERF_FORMAT_ID|PERF_FORMAT_LOST;
  int fd=syscall(__NR_perf_event_open,&attr,0,-1,member?fds[0]:-1,PERF_FLAG_FD_CLOEXEC);
  if(fd<0){
   stopped=errno;
   if(errno!=E2BIG||member<=512){fprintf(stderr,"perf limit member=%u errno=%d\n",member,errno);stopped=-1;}
   break;
  }
  fds[opened++]=fd;
 }
 for(int i=opened-1;i>=0;i--)if(close(fds[i]))return 31;
 if(stopped!=E2BIG)return 32;
 printf("perf_limit,%d,%d,0\n",opened,stopped);return 0;
}

int main(int argc,char **argv)
{
 if(argc==2&&!strcmp(argv[1],"limit"))return perf_read_limit();
 if(argc!=1)return 1;
 int rc=perf_groups();if(rc)return rc;
 return btf_programs();
}
