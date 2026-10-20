// SPDX-License-Identifier: GPL-2.0-only
// Compare an actual compiled kernel record function, including its complete data map.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <cstdarg>
struct State {unsigned long input,result,field1,field2;};
static int diagnostic(libbpf_print_level,const char *format,va_list args) {
 return std::vfprintf(stderr,format,args);
}
int main(int argc,char **argv) {
 if(argc!=4 && argc!=5)return 2;
 size_t extent=std::strtoul(argv[3],nullptr,10);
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
 if(argc==5 && !std::strcmp(argv[4],"--load-only")){bpf_object__close(object);std::puts("loaded");return 0;}
 bpf_map *map=nullptr,*candidate;unsigned matches=0;
 bpf_object__for_each_map(candidate,object)
  if(bpf_map__value_size(candidate)==sizeof(State) && std::strstr(bpf_map__name(candidate),".bss")){map=candidate;++matches;}
 if(matches!=1)return 6;
 bpf_map *data=nullptr;matches=0;
 bpf_object__for_each_map(candidate,object)
  if(bpf_map__value_size(candidate)==extent && std::strstr(bpf_map__name(candidate),".data")){data=candidate;++matches;}
 if(matches!=1)return 12;
 std::vector<unsigned char> contextBytes(extent);
 FILE *snapshots=std::fopen("/state.bin","wb");if(!snapshots)return 13;
 FILE *requests=std::fopen(argv[2],"r");if(!requests)return 7;
 unsigned long input;unsigned index=0;unsigned key=0;unsigned long context=0;
 while(std::fscanf(requests,"%lu",&input)==1) {
  State state{input,0,0,0};if(bpf_map_update_elem(bpf_map__fd(map),&key,&state,BPF_ANY))return 8;
  bpf_test_run_opts test{};test.sz=sizeof(test);test.ctx_in=&context;test.ctx_size_in=sizeof(context);
  rc=bpf_prog_test_run_opts(bpf_program__fd(program),&test);
  if(rc || test.retval){std::fprintf(stderr,"run_rc=%d retval=%u\n",rc,test.retval);return 9;}
  if(bpf_map_lookup_elem(bpf_map__fd(map),&key,&state))return 10;
  if(bpf_map_lookup_elem(bpf_map__fd(data),&key,contextBytes.data()))return 14;
  if(std::fwrite(&state,1,sizeof(state),snapshots)!=sizeof(state) ||
     std::fwrite(contextBytes.data(),1,extent,snapshots)!=extent)return 15;
  std::printf("%lu:%lu:%lu:%lu\n",input,state.result,state.field1,state.field2);++index;
 }
 std::fflush(stdout);std::fclose(snapshots);std::fclose(requests);bpf_object__close(object);
 std::fprintf(stderr,"executed=%u\n",index);return index?0:11;
}
