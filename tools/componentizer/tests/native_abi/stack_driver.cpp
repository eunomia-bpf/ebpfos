// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <string>
#include <vector>
#include "stack_types.h"
#include "stack_controls.h"
#ifndef BPF_F_TRUSTED_KERNEL
#define BPF_F_TRUSTED_KERNEL (1U<<11)
#endif
#ifndef BPF_F_EBPFOS_COMPONENT
#define BPF_F_EBPFOS_COMPONENT (1U<<10)
#endif
static word expected(unsigned kind,word x)
{
 if(kind==0)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19;
 if(kind==1)return expected(0,x)+(x+7)*23+(x+8)*29+(x+9)*31;
 if(kind==2)return x*3+(x+1)*5+(x+2)*7+(x+3)*11;
 if(kind==3)return x*3+(x+1)*5+(x+2)*7+(x+3)*11+(x+4)*13+(x+5)*17+(x+6)*19+(x+7)*23;
 if(kind==5)return x*3+(x+1)*5+(x+2)*7;
 if(kind==6)return (unsigned char)x*19+(x*7+11)*23;
 return (x*3+7)*19+(x*5+11)*23+(x*13+17)*29;
}
int main(int argc,char **argv)
{
 if(argc!=3 && argc!=4)return 2;
 bool trusted=argc==4;
 const char *names[]={"scalar7","scalar10","byval24","byval_rollback","result24","pairarg16","result9"};
 unsigned errors=0;int native=open("/dev/p_native_stack",O_RDWR);
 if(native<0)return 3;
 std::puts("program,tier,load_rc,passed,comparisons,native_C_calls,errors");
 for(unsigned n=0;n<7;n++) {
  auto *object=bpf_object__open_file(argv[1],nullptr);
  if(libbpf_get_error(object))return 4;
  bpf_program *program,*selected=nullptr;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(names[n],bpf_program__name(program));
   bpf_program__set_autoload(program,match);if(match)selected=program;
  }
  if(!selected)return 5;
  if(trusted)bpf_program__set_flags(selected,bpf_program__flags(selected)|BPF_F_TRUSTED_KERNEL|BPF_F_EBPFOS_COMPONENT);
  std::vector<char> log(4<<20);
  bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
  int rc=bpf_object__load(object);
  std::string prefix=std::string(argv[2])+"/"+names[n];
  FILE *file=std::fopen((prefix+".verifier").c_str(),"w");if(!file)return 6;
  std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  unsigned comparisons=0,calls=0,failures=0;
  if(!rc) {
   bpf_prog_info info{};std::vector<unsigned char> jit(65536);unsigned size=sizeof(info);
   info.jited_prog_insns=reinterpret_cast<unsigned long>(jit.data());info.jited_prog_len=jit.size();
   if(bpf_prog_get_info_by_fd(bpf_program__fd(selected),&info,&size) || info.jited_prog_len>jit.size())return 13;
   FILE *machine=std::fopen((prefix+".jit").c_str(),"wb");if(!machine)return 14;
   std::fwrite(jit.data(),1,info.jited_prog_len,machine);std::fclose(machine);
   for(unsigned i=0;i<512;i++) {
    word x=i*0x9e3779b97f4a7c15UL ^ ((i+1UL)<<47),context[38]{};
    context[0]=x;
    stack_request request{static_cast<unsigned>(bpf_program__fd(selected)),0,x,0,0,0};
    if(ioctl(native,STACK_REQUEST_BASE+n,&request))return 10;
    if(request.tier!=static_cast<unsigned>(trusted)){
     std::fprintf(stderr,"tier mismatch %s iteration %u got %u expected %u\n",names[n],i,request.tier,trusted);return 11;
    }
    word result=n==4 ? request.result*19+request.result2*23+request.result3*29 : n==6 ? request.result*19+request.result2*23 : request.result;
    failures+=result!=expected(n,x);calls++;
    bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
    if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run) || run.retval)return 9;
    failures+=context[22]!=expected(n,x);comparisons++;

   }
  }
  bool passed=!rc && !failures;errors+=!passed;
  std::printf("%s,%s,%d,%d,%u,%u,%u\n",names[n],trusted?"trusted_kernel":"verified",rc,passed,comparisons,calls,failures);
  std::fflush(stdout);bpf_object__close(object);
 }
 close(native);if(!trusted)errors+=stack_controls(argv[2]);return errors?12:0;
}
