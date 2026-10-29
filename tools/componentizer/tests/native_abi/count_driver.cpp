// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "stack_types.h"
#include "count_calls.h"
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 const char *names[]={"global_count8","native_count8","indirect_count8","global_count7","native_count7","indirect_count7","global_count12","native_count12","indirect_count12","global_count8_null","native_count8_null","bad_global_count8","bad_native_count8","bad_indirect_count12"};
 unsigned errors=0;std::puts("program,load_rc,expected_admission,passed,comparisons,errors");
 for(unsigned n=0;n<14;n++) {
  bpf_object *object=bpf_object__open_file(argv[1],nullptr);
  if(libbpf_get_error(object))return 3;
  bpf_program *program,*selected=nullptr;
  bpf_object__for_each_program(program,object) {
   bool match=!std::strcmp(bpf_program__name(program),names[n]);
   bpf_program__set_autoload(program,match);if(match)selected=program;
  }
  if(!selected)return 4;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());
  bpf_program__set_log_level(selected,2);
  int rc=bpf_object__load(object);unsigned failures=0,comparisons=0;bool expected=n<11;
  FILE *file=std::fopen((std::string(argv[2])+"/"+names[n]+".verifier").c_str(),"w");
  if(!file)return 5;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  if(!rc&&expected)for(unsigned i=0;i<512;i++) {
   word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47),context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run)||run.retval)return 6;
   word args[10],data[]={x+21,x+22};for(unsigned j=0;j<10;j++)args[j]=x+j;
   unsigned count=n>=6&&n<9?10:n>=3&&n<6?5:6;
   word length=n>=9?0:8+((x&1)<<3);
   word value=count_value(count,args,n>=9?nullptr:data,length);
   if(n<9&&n%3==2&&(x&1))value^=COUNT_BIAS;
   failures+=context[22]!=value;comparisons++;
  }
  bool passed=(rc==0)==expected&&!failures&&!std::strstr(log.data(),"verifier bug");errors+=!passed;
  std::printf("%s,%d,%u,%u,%u,%u\n",names[n],rc,expected,passed,comparisons,failures);
  std::fflush(stdout);bpf_object__close(object);
 }
 return errors?7:0;
}
