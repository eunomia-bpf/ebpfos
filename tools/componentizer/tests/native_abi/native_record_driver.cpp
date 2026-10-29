// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "native_record.h"
static bpf_object *open_program(const char *path,const char *name,bpf_program **selected)
{
 bpf_object *object=bpf_object__open_file(path,nullptr);
 if(libbpf_get_error(object))return nullptr;
 bpf_program *program;*selected=nullptr;
 bpf_object__for_each_program(program,object) {
  bool match=!std::strcmp(bpf_program__name(program),name);
  bpf_program__set_autoload(program,match);if(match)*selected=program;
 }
 if(!*selected){bpf_object__close(object);return nullptr;}
 return object;
}
int main(int argc,char **argv)
{
 if(argc!=3)return 2;
 unsigned failures=0;
 std::puts("program,load_rc,expected_admission,passed,comparisons,errors,tier");
 const char *names[]={"native_first","indirect_first","native_second","indirect_second","native_only","indirect_only","native_both","indirect_both","native_wide","indirect_wide","native_array","indirect_array","native_prefix","indirect_prefix","bad_native_null","bad_indirect_null","bad_native_write","bad_indirect_write","bad_native_escape"};
 for(unsigned n=0;n<sizeof(names)/sizeof(names[0]);n++) {
  bpf_program *selected;bpf_object *object=open_program(argv[1],names[n],&selected);
  if(!object)return 3;
  std::vector<char> log(4<<20);bpf_program__set_log_buf(selected,log.data(),log.size());bpf_program__set_log_level(selected,2);
  int loaded=bpf_object__load(object);bool expected=n<14;
  FILE *file=std::fopen((std::string(argv[2])+"/"+names[n]+".verifier").c_str(),"w");
  if(!file)return 4;std::fwrite(log.data(),1,strnlen(log.data(),log.size()),file);std::fclose(file);
  unsigned comparisons=0,errors=0;
  if(!loaded&&expected)for(unsigned i=0;i<512;i++) {
   word x=i*0x9e3779b97f4a7c15UL^((i+1UL)<<47),context[38]{};context[0]=x;
   bpf_test_run_opts run{};run.sz=sizeof(run);run.ctx_in=context;run.ctx_size_in=sizeof(context);
   if(bpf_prog_test_run_opts(bpf_program__fd(selected),&run)||run.retval)return 5;
   errors+=context[22]!=native_record_expected(n/2,n%2 && (x&1)?x^NATIVE_RECORD_BIAS:x);comparisons++;
  }
  bool scope=std::strstr(log.data(),"relies on verifier option A")!=nullptr;
  bool indirect=std::strstr(log.data(),"callx r")!=nullptr;
  bool passed=(loaded==0)==expected&&!errors&&(!expected||(scope && indirect==bool(n%2)))&&!std::strstr(log.data(),"verifier bug");failures+=!passed;
  std::printf("%s,%d,%u,%u,%u,%u,%s\n",names[n],loaded,expected,passed,comparisons,errors,scope?(indirect?"A+C":"A"):(indirect?"C":""));std::fflush(stdout);
  bpf_object__close(object);
 }
 return failures?15:0;
}
