// SPDX-License-Identifier: GPL-2.0-only
// Ordinary libbpf load/test-run and complete private-record readback.
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <cstdarg>
static int diagnostic(libbpf_print_level,const char *format,va_list args) {
  return std::vfprintf(stderr,format,args);
}
int main(int argc,char **argv) {
  if(argc!=4 && argc!=5)return 2;
  std::vector<unsigned long> extents;unsigned long storage=0;
  const char *next=argv[3];
  do {
    char *end=nullptr;unsigned long extent=std::strtoul(next,&end,10);
    if(!extent || extent>1024*1024 || (*end && *end!=','))return 3;
    storage+=(extent+7)&~7UL;if(storage>1024*1024)return 3;
    extents.push_back(extent);next=*end ? end+1 : nullptr;
  } while(next);
  std::vector<char> log(16*1024*1024);libbpf_set_print(diagnostic);
  bpf_object_open_opts options{};options.sz=sizeof(options);
  options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  bpf_object *object=bpf_object__open_file(argv[1],&options);
  if(libbpf_get_error(object))return 4;
  auto *program=bpf_object__find_program_by_name(object,"packet");if(!program)return 5;
  bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);
  int rc=bpf_object__load(object);FILE *trace=std::fopen("/verifier.log","w");
  if(trace){std::fwrite(log.data(),1,strnlen(log.data(),log.size()),trace);std::fclose(trace);}
  if(rc){std::fprintf(stderr,"load_rc=%d\n",rc);return 6;}
  if(argc==5 && !std::strcmp(argv[4],"--load-only")){bpf_object__close(object);return 0;}
  bpf_map *map=nullptr,*candidate;
  bpf_object__for_each_map(candidate,object)
    if(bpf_map__value_size(candidate)==48+storage && std::strstr(bpf_map__name(candidate),".bss.wkio"))map=candidate;
  if(!map)return 7;
  FILE *requests=std::fopen(argv[2],"r");if(!requests)return 8;
  std::vector<unsigned long> state((48+storage)/8);
  unsigned key=0,count=0;unsigned long context=0;
  while(std::fscanf(requests,"%lu %lu %lu %lu %lu",&state[0],&state[1],&state[2],&state[3],&state[4])==5) {
    state[5]=0;
    // A repeated integer pattern supplies arbitrary object representations;
    // the test supplies no dereferenceable pointer fields or native identity.
    unsigned long offset=0;
    for(unsigned object=0;object<extents.size();++object) {
      unsigned long words=(extents[object]+7)/8;
      for(unsigned long i=0;i<words;++i)state[6+offset+i]=state[0]^(0x9e3779b97f4a7c15UL*object);
      offset+=words;
    }
    if(bpf_map_update_elem(bpf_map__fd(map),&key,state.data(),BPF_ANY))return 9;
    bpf_test_run_opts test{};test.sz=sizeof(test);test.ctx_in=&context;test.ctx_size_in=sizeof(context);
    rc=bpf_prog_test_run_opts(bpf_program__fd(program),&test);
    if(rc || test.retval){std::fprintf(stderr,"run_rc=%d retval=%u\n",rc,test.retval);return 10;}
    if(bpf_map_lookup_elem(bpf_map__fd(map),&key,state.data()))return 11;
    std::printf("%u:%lu:",count,state[5]);
    auto *bytes=reinterpret_cast<unsigned char *>(state.data()+6);
    offset=0;for(unsigned long extent:extents) {
      for(unsigned long i=0;i<extent;++i)std::printf("%02x",bytes[offset+i]);
      offset+=(extent+7)&~7UL;
    }
    std::putchar('\n');++count;
  }
  std::fflush(stdout);std::fclose(requests);bpf_object__close(object);std::fprintf(stderr,"executed=%u\n",count);
  return count ? 0 : 12;
}
