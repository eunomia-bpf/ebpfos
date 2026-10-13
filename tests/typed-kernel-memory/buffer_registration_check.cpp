// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/libbpf.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>

int main(int argc,char **argv) {
 if(argc!=3)return 2;
 bool execute=std::string(argv[2])=="syscall";
 unsigned failures=0;
 for(unsigned width:{8,16,32,64})for(const char *kind:{"load","seed","store"}) {
  std::string name="buffer_"+std::string(kind)+std::to_string(width);
  std::vector<char> log(8<<20);bpf_object_open_opts options={};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=1;
  auto *object=bpf_object__open_file(argv[1],&options);int error=libbpf_get_error(object);
  if(error)return 3;
  bpf_program *program;
  bpf_object__for_each_program(program,object)
   bpf_program__set_autoload(program,name==bpf_program__name(program));
  error=bpf_object__load(object);
  std::ofstream("/output/"+std::string(argv[2])+"-"+name+".verifier")<<log.data();
  int run=0;unsigned result=0;
  if(execute && !error) {
   program=bpf_object__find_program_by_name(object,name.c_str());
   unsigned char context[64]={};bpf_test_run_opts test={};test.sz=sizeof(test);
   test.ctx_in=context;test.ctx_size_in=sizeof(context);
   run=bpf_prog_test_run_opts(bpf_program__fd(program),&test);result=test.retval;
  }
  bool refused=std::strstr(log.data(),"calling kernel function") &&
      std::strstr(log.data(),"is not allowed");
  bool pass=execute ? error==0 && run==0 && result==0 : error!=0 && refused;
  printf("RESULT,%s,%s,%d,%d,%u,%u\n",argv[2],name.c_str(),error,run,result,pass);
  failures+=!pass;bpf_object__close(object);
 }
 printf("COMPLETED,%s,12,errors,%u\n",argv[2],failures);
 return failures ? 1 : 0;
}
