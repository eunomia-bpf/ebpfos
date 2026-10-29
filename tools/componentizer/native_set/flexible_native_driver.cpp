// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <string>
#include <sys/ioctl.h>
#include <unistd.h>
#include <vector>
struct observation { unsigned long address, input, result; };
int main(int argc,char **argv)
{
 if(argc!=3 && argc!=4)return 2;
 const char *symbol=argc==4?argv[3]:"init_mm";
 auto *symbols=fopen("/proc/kallsyms","r");if(!symbols)return 3;
 unsigned long address=0,value;char kind,name[256];
 while(fscanf(symbols,"%lx %c %255s\n",&value,&kind,name)==3)
  if(!strcmp(name,symbol)){address=value;break;}
 fclose(symbols);if(!address)return 4;
 int oracle=open("/dev/flexible_oracle",O_RDONLY);if(oracle<0)return 5;
 auto *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 6;
 auto *program=bpf_object__find_program_by_name(object,"flexible_storage");if(!program)return 7;
 std::vector<char> log(4<<20);bpf_program__set_log_buf(program,log.data(),log.size());
 bpf_program__set_log_level(program,2);int rc=bpf_object__load(object);
 auto *file=fopen((std::string(argv[2])+"/flexible.verifier").c_str(),"w");if(!file)return 8;
 fputs(log.data(),file);fclose(file);if(rc)return 9;
 unsigned errors=0,nonzero=0;
 unsigned static_fallbacks=strstr(log.data(),"Validating flexible_read()")?0:1;
 for(unsigned i=0;i<4096;++i){
  unsigned long context[38]{};context[0]=i;
  observation expected{address,i,0};if(ioctl(oracle,1,&expected))return 10;
  bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
  if(bpf_prog_test_run_opts(bpf_program__fd(program),&run)||run.retval)return 11;
  errors+=context[22]!=expected.result;nonzero+=expected.result!=0;
 }
 printf("program,comparisons,errors,nonzero,tier,static_fallbacks\nflexible_storage,4096,%u,%u,ordinary,%u\n",errors,nonzero,static_fallbacks);
 bpf_object__close(object);close(oracle);return errors||!nonzero?12:0;
}
