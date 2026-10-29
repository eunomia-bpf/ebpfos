// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
using word=unsigned long;
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 const char *symbols[]={"_text","_etext","__start_rodata","__end_rodata"};word addresses[4]{};
 FILE *input=std::fopen("/proc/kallsyms","r");if(!input)return 3;
 char line[1024],name[256],kind;word address;
 while(std::fgets(line,sizeof(line),input))if(std::sscanf(line,"%lx %c %255s",&address,&kind,name)==3)
  for(unsigned n=0;n<4;++n)if(!std::strcmp(symbols[n],name))addresses[n]=address;
 std::fclose(input);for(word value:addresses)if(!value)return 4;
 const char *names[]={"label_address","label_delta","label_store","label_call","bad_label_read","bad_label_write","bad_label_call"};
 unsigned failures=0;std::puts("program,load_rc,expected_admission,passed,comparisons,errors,tier");
 for(unsigned n=0;n<7;++n) {
  bpf_object *object=bpf_object__open_file(argv[1],nullptr);if(libbpf_get_error(object))return 5;
  bpf_program *program,*selected=nullptr;
  bpf_object__for_each_program(program,object) {
   bool yes=!std::strcmp(names[n],bpf_program__name(program));bpf_program__set_autoload(program,yes);if(yes)selected=program;
  }
  if(!selected)return 6;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
  int rc=bpf_object__load(object);unsigned comparisons=0,errors=0;
  FILE *file=std::fopen((std::string(argv[2])+"/"+names[n]+".verifier").c_str(),"w");if(!file)return 7;
  std::fputs(log.data(),file);std::fclose(file);
  if(!rc&&n<4)for(unsigned i=0;i<512;++i) {
   word x=i*0x9e3779b97f4a7c15UL,context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run)||run.retval)return 8;
   word expected=n==0?addresses[0]+(x&63):n==1?addresses[1]-addresses[0]+x:n==2?addresses[3]:addresses[2]^(x*7+0x83a594b2c1d0e6f7UL);
   errors+=context[22]!=expected;++comparisons;
  }
  std::string tier;
  for(char option='A';option<='F';++option)if(std::strstr(log.data(),(std::string("relies on verifier option ")+option).c_str())) {if(!tier.empty())tier+="+";tier+=option;}
  if(tier.empty())tier=rc?"rejected":"ordinary";
  bool passed=(rc==0)==(n<4)&&!errors&&!std::strstr(log.data(),"verifier bug");failures+=!passed;
  std::printf("%s,%d,%u,%u,%u,%u,%s\n",names[n],rc,n<4,passed,comparisons,errors,tier.c_str());std::fflush(stdout);
  bpf_object__close(object);
 }
 return failures?9:0;
}
