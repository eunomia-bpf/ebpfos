// SPDX-License-Identifier: GPL-2.0-only
// Execute a finite argument-result fixture through the ordinary syscall test API.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <cstdarg>
struct State {unsigned long input;unsigned char bytes[64];unsigned long present;};
static int diagnostic(libbpf_print_level,const char *format,va_list args) {
 return std::vfprintf(stderr,format,args);
}
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 std::vector<char> log(16*1024*1024);
 libbpf_set_print(diagnostic);
 bpf_object_open_opts options{};options.sz=sizeof(options);
 options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
 bpf_object *object=bpf_object__open_file(argv[1],&options);
 if(libbpf_get_error(object))return 3;
 bpf_program *program=bpf_object__find_program_by_name(object,"packet");
 if(!program)return 4;
 bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
 int rc=bpf_object__load(object);
 FILE *trace=std::fopen("/verifier.log","w");
 if(trace){std::fwrite(log.data(),1,strnlen(log.data(),log.size()),trace);std::fclose(trace);}
 if(rc){std::fprintf(stderr,"load_rc=%d\n",rc);return 5;}
 if(argc==4 && !std::strcmp(argv[3],"--load-only")){bpf_object__close(object);std::puts("loaded");return 0;}
 bpf_map *map=nullptr,*candidate;unsigned matches=0;
 bpf_object__for_each_map(candidate,object)
  if(bpf_map__value_size(candidate)==sizeof(State) && std::strstr(bpf_map__name(candidate),".bss.wkio")){map=candidate;++matches;}
 if(matches!=1)return 6;
 FILE *requests=std::fopen(argv[2],"r");if(!requests)return 7;
 unsigned long input;unsigned index=0;unsigned key=0;unsigned long context=0;
 while(std::fscanf(requests,"%lu",&input)==1) {
  State state{};state.input=input;if(bpf_map_update_elem(bpf_map__fd(map),&key,&state,BPF_ANY))return 8;
  bpf_test_run_opts test{};test.sz=sizeof(test);test.ctx_in=&context;test.ctx_size_in=sizeof(context);
  rc=bpf_prog_test_run_opts(bpf_program__fd(program),&test);
  if(rc || test.retval){std::fprintf(stderr,"run_rc=%d retval=%u\n",rc,test.retval);return 9;}
  if(bpf_map_lookup_elem(bpf_map__fd(map),&key,&state))return 10;
  std::printf("%lu:",input);for(unsigned char byte:state.bytes)std::printf("%02x",byte);std::printf(":%lu\n",state.present);++index;
 }
 std::fflush(stdout);std::fclose(requests);bpf_object__close(object);
 std::fprintf(stderr,"executed=%u\n",index);return index?0:11;
}
