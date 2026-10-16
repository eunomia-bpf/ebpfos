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
#include <tuple>
#include <type_traits>
#include <array>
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
  void wide_energy_case(void *,file *,int,unsigned long,unsigned long);
  void wide_switch_case(void *,bool,file *,file *,unsigned);
  long four_pointer_case(file *,file *,long *,long *,int);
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
// This host driver has no capability model. The real L1 effect split and
// verifier privilege gate are checked separately; reuse only its type oracle.
extern "C" bool ebpfos_checked_function_destructive(unsigned long target,unsigned long witness) {
  return ebpfos_checked_function(target,witness);
}
static bool statusMode;
static unsigned long lastStatus,statusFailures;
template<class R,class... Args> static R invoke(void *entry,unsigned long target,Args... args) {
  if(!statusMode)return ((R(*)(Args...,unsigned long))entry)(args...,target);
  constexpr unsigned pointers=(unsigned(std::is_pointer_v<Args>)+...+0U);
  std::array<unsigned long,sizeof...(Args)-pointers+2> words{};unsigned n=0;
  auto scalar=[&](auto value){if constexpr(!std::is_pointer_v<decltype(value)>)words[n++]=static_cast<unsigned long>(value);};
  (scalar(args),...);words[n++]=target;words[n]=1;
  auto pointer=[](auto value){if constexpr(std::is_pointer_v<decltype(value)>)return std::make_tuple(value);else return std::tuple<>();};
  auto actuals=std::tuple_cat(pointer(args)...);
  auto call=[&](auto... ptrs)->R{
    if constexpr(pointers==4)return ((R(*)(decltype(ptrs)...,unsigned long *))entry)(ptrs...,words.data());
    else return ((R(*)(decltype(ptrs)...,unsigned long *,unsigned))entry)(ptrs...,words.data(),sizeof(words));
  };
  if constexpr(std::is_void_v<R>){std::apply(call,actuals);lastStatus=words[n];statusFailures+=bool(lastStatus);return;}
  else {R value=std::apply(call,actuals);lastStatus=words[n];statusFailures+=bool(lastStatus);return value;}
}
int main(int argc,char **argv) {
  if(argc!=3 && argc!=4)return 2;
  statusMode=argc==4 && !strcmp(argv[3],"status");if(argc==4 && !statusMode)return 2;
  image=btf__parse(argv[0],nullptr);assert(image && !libbpf_get_error(image));
  std::ifstream input(argv[1]);std::string line;std::getline(input,line);std::vector<void *> entries;
  while(std::getline(input,line)) {auto symbol=line.substr(line.rfind(',')+1);auto *entry=dlsym(RTLD_DEFAULT,symbol.c_str());assert(entry);entries.push_back(entry);}
  assert(entries.size()==(statusMode?11:10));bool checked=!strcmp(argv[2],"checked");
  auto reference=(unsigned long(*)())dlsym(RTLD_DEFAULT,"__ebpfos_function_ref_scalar_case");
  assert(reference && reference()==(unsigned long)&scalar_case);
  if(!strcmp(argv[2],"negative")) {
    if(statusMode) {
      unsigned long targets[]={0,(unsigned long)&read_case+1,(unsigned long)&effects,(unsigned long)&scalar_case,(unsigned long)&unlisted_read};
      for(unsigned i=0;i<5;++i) {
        file f{5};char data[8]{};long pos=0;auto before=effects;
        auto result=invoke<long>(entries[0],targets[i],&f,data,4L,&pos);
        bool pass=lastStatus==1 && result==0 && f.value==5 && pos==0 && effects==before;
        printf("negative,%u,%d\n",i,pass);assert(pass);
      }
      for(unsigned i=0;i<2;++i) {
        file prev{5},next{7};unsigned long data=0;auto before=effects;
        if(!i)invoke<void>(entries[8],(unsigned long)&scalar_case,(void *)&data,&prev,1,3UL,5UL);
        else invoke<void>(entries[9],(unsigned long)&scalar_case,(void *)&data,false,&prev,&next,1U);
        bool pass=lastStatus==1 && !data && prev.value==5 && next.value==7 && effects==before;
        printf("negative,%u,%d\n",i+5,pass);assert(pass);
      }
      for(unsigned i=0;i<4;++i) {
        file prev{5},next{7};unsigned long data=0;auto before=effects;
        unsigned long energy[]={1,3,5,(unsigned long)&wide_energy_case,1};
        unsigned long switching[]={1,0xffffffff,(unsigned long)&wide_switch_case,1};
        if(i<2)((void(*)(void *,file *,unsigned long *,unsigned))entries[8])(
          &data,&prev,i==0?nullptr:energy,i==0?0:32);
        else ((void(*)(void *,file *,file *,unsigned long *,unsigned))entries[9])(
          &data,&prev,&next,i==2?nullptr:switching,i==2?0:24);
        bool pass=energy[4]==1 && switching[3]==1 && !data && prev.value==5 && next.value==7 && effects==before;
        printf("negative,%u,%d\n",i+7,pass);assert(pass);
      }
      file first{5},second{7};long in=11,out=13;auto before=effects;
      auto wrong=invoke<long>(entries[10],(unsigned long)&scalar_case,&first,&second,&in,&out,-5);
      bool refused=lastStatus==1 && wrong==0 && first.value==5 && second.value==7 && in==11 && out==13 && effects==before;
      printf("negative,11,%d\n",refused);assert(refused);
      auto nullPacket=((long(*)(file *,file *,long *,long *,void *))entries[10])(&first,&second,&in,&out,nullptr);
      refused=nullPacket==0 && first.value==5 && second.value==7 && in==11 && out==13 && effects==before;
      printf("negative,12,%d\n",refused);assert(refused);
      return 0;
    }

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
    for(unsigned i=0;i<6;++i) {
      auto pid=fork();assert(pid>=0);
      if(!pid) {
        file prev{5},next{7};unsigned long data=0;
        unsigned long energy[]={~0UL,3,5,(unsigned long)&scalar_case};
        unsigned long switching[]={1,0xffffffff,(unsigned long)&scalar_case};
        if(i<3)((void(*)(void *,file *,const unsigned long *,unsigned))entries[8])(
          &data,&prev,i==2?energy:nullptr,i==0?0:i==1?40:32);
        else ((void(*)(void *,file *,file *,const unsigned long *,unsigned))entries[9])(
          &data,&prev,&next,i==5?switching:nullptr,i==3?0:i==4?32:24);
        _exit(9);
      }
      int status=0;assert(waitpid(pid,&status,0)==pid);
      bool pass=WIFSIGNALED(status) && WTERMSIG(status)==SIGILL;
      printf("negative,%u,%d\n",i+5,pass);assert(pass);
    }
    return 0;
  }
  puts("input,read_result,read_sum,read_position,write_result,write_position,registration,trace,notifier,scalar,effects,pointer_same,energy_data,energy_value,switch_data,switch_prev,switch_next,four_result,four_output,four_second");
  for(long value=0;value<64;++value) {
    file f{value};char data[8]{};long pos=value,other=3;
    long read=checked?invoke<long>(entries[0],(unsigned long)&read_case,&f,data,8L,&pos):read_case(&f,data,8,&pos);
    long sum=0;for(auto byte:data)sum+=(unsigned char)byte;long readPosition=pos;
    long written=checked?invoke<long>(entries[1],(unsigned long)&write_case,&f,data,8L,&pos):write_case(&f,data,8,&pos);
    int registered=checked?invoke<int>(entries[2],(unsigned long)&register_case,(void *)&scalar_case):register_case((void *)&scalar_case);
    if(checked)invoke<void>(entries[3],(unsigned long)&trace_case,(void *)&other,int(value));else trace_case(&other,int(value));
    int notified=checked?invoke<int>(entries[4],(unsigned long)&notifier_case,(void *)&f.value,value,(void *)&other):notifier_case(&f.value,value,&other);
    long scalar=checked?invoke<long>(entries[5],(unsigned long)&scalar_case,value):scalar_case(value);
    if(checked)invoke<void>(entries[6],(unsigned long)&void_case);else void_case();
    auto *pointer=checked?invoke<file *>(entries[7],(unsigned long)&pointer_case,&f):pointer_case(&f);
    unsigned long wideData=(unsigned long)other,energy=~((unsigned long)value<<32),maximum=(1UL<<63)|value;
    unsigned long energyPacket[]={(unsigned long)(unsigned int)-int(value),energy,maximum,(unsigned long)&wide_energy_case};
    alignas(8) unsigned char energyStorage[sizeof(energyPacket)+1];memcpy(energyStorage+1,energyPacket,sizeof(energyPacket));
    if(checked && statusMode)invoke<void>(entries[8],(unsigned long)&wide_energy_case,(void *)&wideData,&f,-int(value),energy,maximum);
    else if(checked)((void(*)(void *,file *,const unsigned long *,unsigned))entries[8])(&wideData,&f,(const unsigned long *)(energyStorage+1),sizeof(energyPacket));
    else wide_energy_case(&wideData,&f,-int(value),energy,maximum);
    auto energyData=wideData;long energyValue=f.value;file next{value*7};
    unsigned state=0x80000000U|unsigned(value);bool preempt=value&1;
    unsigned long switchPacket[]={unsigned(preempt),state,(unsigned long)&wide_switch_case};
    alignas(8) unsigned char switchStorage[sizeof(switchPacket)+1];memcpy(switchStorage+1,switchPacket,sizeof(switchPacket));
    if(checked && statusMode)invoke<void>(entries[9],(unsigned long)&wide_switch_case,(void *)&wideData,preempt,&f,&next,state);
    else if(checked)((void(*)(void *,file *,file *,const unsigned long *,unsigned))entries[9])(&wideData,&f,&next,(const unsigned long *)(switchStorage+1),sizeof(switchPacket));
    else wide_switch_case(&wideData,preempt,&f,&next,state);
    long fourInput=value*13,fourOutput=value*17,fourResult=0;file fourFirst{value},fourSecond{value*3};
    if(statusMode)fourResult=checked?invoke<long>(entries[10],(unsigned long)&four_pointer_case,&fourFirst,&fourSecond,&fourInput,&fourOutput,-int(value)):
      four_pointer_case(&fourFirst,&fourSecond,&fourInput,&fourOutput,-int(value));
    printf("%ld,%ld,%ld,%ld,%ld,%ld,%d,%ld,%d,%ld,%ld,%d,%lu,%ld,%lu,%ld,%ld,%ld,%ld,%ld\n",value,read,sum,readPosition,written,pos,registered,other,notified,scalar,effects,pointer==&f,energyData,energyValue,wideData,f.value,next.value,fourResult,fourOutput,fourSecond.value);
  }
  assert(!statusFailures);btf__free(image);
}
