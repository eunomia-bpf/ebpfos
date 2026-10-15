// SPDX-License-Identifier: GPL-2.0-only
// Native host differential for generated IR only. Kernel resolution, stock
// admission, pointer contracts and component publication require KVM evidence.
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <dlfcn.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <signal.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "../../../kernel/kernel/ebpfos/checked_dispatch_types.h"
struct file {long value;};
extern "C" {
  extern long effects;
  long read_case(file *,char *,long,long *);
  long write_case(file *,char *,long,long *);
  int register_case(void *);
  void trace_case(void *,int);
  int notifier_case(void *,long,void *);
  long scalar_case(long);
  void void_case();
  file *pointer_case(file *);
  long unlisted_read(file *,char *,long,long *);
  extern const unsigned long * const ebpfos_checked_native_functions;
  extern const unsigned int ebpfos_checked_native_function_count;
}
static btf *image;
static const btf_type *getType(const void *b,unsigned id) {return btf__type_by_id((const btf *)b,id);}
static const char *getName(const void *b,unsigned id) {return btf__name_by_offset((const btf *)b,id);}
static unsigned prototype(unsigned long address) {
  Dl_info info;
  if(!address || !dladdr((void *)address,&info) || info.dli_saddr!=(void *)address || !info.dli_sname)return 0;
  unsigned result=0;ebpfos_checked_types checks{image,getType,getName};
  for(unsigned id=1;id<btf__type_cnt(image);++id) {
    auto *t=btf__type_by_id(image,id);
    if(BTF_INFO_KIND(t->info)!=BTF_KIND_FUNC || strcmp(info.dli_sname,btf__name_by_offset(image,t->name_off)))continue;
    if(result && !ebpfos_checked_type_equal(&checks,result,t->type,0))return 0;
    result=t->type;
  }
  return result;
}
extern "C" bool ebpfos_checked_function(unsigned long target,unsigned long witness) {
  bool registered=false;
  for(unsigned i=0;i<ebpfos_checked_native_function_count;++i)
    registered |= target==ebpfos_checked_native_functions[i];
  if(!registered)return false;
  auto a=prototype(target),b=prototype(witness);ebpfos_checked_types checks{image,getType,getName};
  return a && b && ebpfos_checked_type_equal(&checks,a,b,0);
}
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  image=btf__parse(argv[0],nullptr);assert(image && !libbpf_get_error(image));
  std::ifstream input(argv[1]);std::string line;std::getline(input,line);std::vector<void *> entries;
  while(std::getline(input,line)) {auto symbol=line.substr(line.rfind(',')+1);auto *entry=dlsym(RTLD_DEFAULT,symbol.c_str());assert(entry);entries.push_back(entry);}
  assert(entries.size()==8);bool checked=!strcmp(argv[2],"checked");
  auto reference=(unsigned long(*)())dlsym(RTLD_DEFAULT,"__ebpfos_function_ref_scalar_case");
  assert(reference && reference()==(unsigned long)&scalar_case);
  if(!strcmp(argv[2],"negative")) {
    rlimit limit{0,0};assert(!setrlimit(RLIMIT_CORE,&limit));
    unsigned long targets[]={0,(unsigned long)&read_case+1,(unsigned long)&effects,(unsigned long)&scalar_case,(unsigned long)&unlisted_read};
    // The excluded definition has a real matching BTF prototype. Its missing
    // machine-ABI catalog entry is independently necessary for refusal.
    ebpfos_checked_types checks{image,getType,getName};
    assert(ebpfos_checked_type_equal(&checks,prototype((unsigned long)&read_case),prototype((unsigned long)&unlisted_read),0));
    for(unsigned i=0;i<5;++i) {
      auto pid=fork();assert(pid>=0);
      if(!pid) {file f{5};char data[8]{};long pos=0;
        ((long(*)(file *,char *,long,long *,unsigned long))entries[0])(&f,data,4,&pos,targets[i]);_exit(9);}
      int status=0;assert(waitpid(pid,&status,0)==pid);bool pass=WIFSIGNALED(status) && WTERMSIG(status)==SIGILL;
      printf("negative,%u,%d\n",i,pass);assert(pass);
    }
    return 0;
  }
  puts("input,read_result,read_sum,read_position,write_result,write_position,registration,trace,notifier,scalar,effects,pointer_same");
  for(long value=0;value<64;++value) {
    file f{value};char data[8]{};long pos=value,other=3;
    long read=checked?((long(*)(file *,char *,long,long *,unsigned long))entries[0])(&f,data,8,&pos,(unsigned long)&read_case):read_case(&f,data,8,&pos);
    long sum=0;for(auto byte:data)sum+=(unsigned char)byte;long readPosition=pos;
    long written=checked?((long(*)(file *,char *,long,long *,unsigned long))entries[1])(&f,data,8,&pos,(unsigned long)&write_case):write_case(&f,data,8,&pos);
    int registered=checked?((int(*)(void *,unsigned long))entries[2])((void *)&scalar_case,(unsigned long)&register_case):register_case((void *)&scalar_case);
    if(checked)((void(*)(void *,int,unsigned long))entries[3])(&other,int(value),(unsigned long)&trace_case);else trace_case(&other,int(value));
    int notified=checked?((int(*)(void *,long,void *,unsigned long))entries[4])(&f.value,value,&other,(unsigned long)&notifier_case):notifier_case(&f.value,value,&other);
    long scalar=checked?((long(*)(long,unsigned long))entries[5])(value,(unsigned long)&scalar_case):scalar_case(value);
    if(checked)((void(*)(unsigned long))entries[6])((unsigned long)&void_case);else void_case();
    auto *pointer=checked?((file *(*)(file *,unsigned long))entries[7])(&f,(unsigned long)&pointer_case):pointer_case(&f);
    printf("%ld,%ld,%ld,%ld,%ld,%ld,%d,%ld,%d,%ld,%ld,%d\n",value,read,sum,readPosition,written,pos,registered,other,notified,scalar,effects,pointer==&f);
  }
  btf__free(image);
}
