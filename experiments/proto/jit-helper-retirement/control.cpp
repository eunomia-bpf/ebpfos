// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <thread>
#include <chrono>
#include <vector>
#include <string>
#include <atomic>
#include "abi.h"
static bool pin(unsigned cpu){cpu_set_t c;CPU_ZERO(&c);CPU_SET(cpu,&c);return !sched_setaffinity(0,sizeof(c),&c);}
static bpf_object *load(const char *path,const char *name,int target=-1,int shared_map=-1){
 static char log[2<<20];log[0]=0;bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return nullptr;
 auto *p=bpf_object__next_program(object,nullptr);
 if(target>=0&&bpf_program__set_attach_target(p,target,"version_step"))return nullptr;
 if(shared_map>=0){auto *m=bpf_object__next_map(object,nullptr);if(!m||bpf_object__next_map(object,m)||bpf_map__value_size(m)!=sizeof(rebind_answer)||bpf_map__reuse_fd(m,shared_map))return nullptr;}
 int error=bpf_object__load(object);std::ofstream(std::string("/output/")+name+"-verifier.log")<<log;
 std::ofstream(std::string("/output/")+name+"-admission.csv")<<"error\n"<<error<<'\n';
 if(error){bpf_object__close(object);return nullptr;}return object;
}
static bool machine(int fd,const char *name){
 bpf_prog_info initial={};__u32 size=sizeof(initial);if(bpf_prog_get_info_by_fd(fd,&initial,&size))return false;
 std::vector<unsigned char>x(initial.xlated_prog_len),j(initial.jited_prog_len);std::vector<__u32> lengths(initial.nr_jited_func_lens);
 bpf_prog_info info={};info.xlated_prog_len=x.size();info.xlated_prog_insns=(unsigned long)x.data();info.jited_prog_len=j.size();info.jited_prog_insns=(unsigned long)j.data();info.nr_jited_func_lens=lengths.size();info.jited_func_lens=(unsigned long)lengths.data();size=sizeof(info);
 if(bpf_prog_get_info_by_fd(fd,&info,&size))return false;
 std::string base=std::string("/output/")+name;std::ofstream xf(base+"-translated.bin",std::ios::binary),jf(base+"-jit.bin",std::ios::binary),lf(base+"-lengths.csv");
 xf.write((char *)x.data(),x.size());jf.write((char *)j.data(),j.size());lf<<"function,bytes\n";for(unsigned i=0;i<lengths.size();i++)lf<<i<<','<<lengths[i]<<'\n';
 std::ofstream(base+"-program.csv")<<"instructions,jit_bytes,functions\n"<<initial.xlated_prog_len/8<<','<<initial.jited_prog_len<<','<<lengths.size()<<'\n';return xf&&jf&&lf;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;if(!pin(2))return 2;
 int device=open("/dev/jit-helper-retirement",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr;bpf_link *target_link=nullptr;
 int target=-1,map=-1;
 if(compiled){
  base=load("/component.o","base");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(rebind_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  target_link=bpf_program__attach_raw_tracepoint(p,"jit_retire_tp");if(libbpf_get_error(target_link))return 6;
  if(!machine(target,"base"))return 8;
 }
 auto answer=[&](const rebind_request &r,rebind_answer &a){
  a=r.answer;if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&a))return false;}return true;
 };
 auto clear=[&](){if(!compiled)return true;unsigned key=0;rebind_answer a={};return bpf_map_update_elem(map,&key,&a,BPF_ANY)==0;};
 auto id_present=[](__u32 id){__u32 next=0;int rc=bpf_prog_get_next_id(id-1,&next);return rc?(rc==-ENOENT?0:-1):int(next==id);};
 std::ofstream retirement("/output/retirement.csv");retirement<<"mode,policy,trial,hold_ms,code,pre_entered,pre_returned,pre_caller_return_ns,entered,returned,entered_before_release,entered_before_caller_return,caller_return_ns,free_enter_ns,free_return_ns,block_bytes,missed,free_timeout,errors\n";
 printf("mode,policy,trial,close_before_release,caller_done_at_close,id_before_release,id_after_close,first_generation,second_generation,post_first_generation,post_second_generation,calls,post_calls,helper_calls,post_helper_calls,local_errors,helper_errors,timeouts,close_error,close_ns,errors\n");unsigned failures=0;
 for(unsigned policy=0;policy<2;policy++){
  for(unsigned trial=0;trial<16;trial++){
   bpf_object *extension=nullptr;bpf_link *replacement_link=nullptr;__u32 extension_id=0;__u64 code=0;
   if(compiled){
    std::string name="extension-"+std::to_string(policy)+"-"+std::to_string(trial);
    extension=load("/replacement.o",name.c_str(),target,map);if(!extension)return 7;
    auto *ext=bpf_object__next_program(extension,nullptr);int fd=bpf_program__fd(ext);
    bpf_prog_info info={};__u32 size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size)||!machine(fd,name.c_str()))return 8;extension_id=info.id;
    if(info.nr_jited_ksyms!=1)return 8;info={};info.nr_jited_ksyms=1;info.jited_ksyms=(unsigned long)&code;size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size)||!code)return 8;
    replacement_link=bpf_program__attach_freplace(ext,target,"version_step");if(libbpf_get_error(replacement_link))return 9;
   }else if(ioctl(device,REBIND_NATIVE_SET,1))return 9;
   if(ioctl(device,RETIRE_ARM,&code)||!clear())return 10;rebind_request r={};r.seed=0xabc000+trial;r.compiled=compiled;r.pause=1;int worker_rc=-1;
   std::atomic<bool> caller_done{false},close_done{false},close_started{false};int close_error=0,done_at_close=-1;long long close_ns=0;
   std::thread worker([&](){if(pin(0))worker_rc=ioctl(device,REBIND_RUN,&r);caller_done.store(true);});
   unsigned ready=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);
   while(!ready&&std::chrono::steady_clock::now()<deadline){if(ioctl(device,REBIND_POLL,&ready))break;std::this_thread::yield();}
   if(!ready){ioctl(device,REBIND_RELEASE);worker.join();return 11;}
   if(policy==1){if(ioctl(device,REBIND_RELEASE)){worker.join();return 12;}worker.join();}
   std::thread closer([&](){
    if(!pin(1)){close_error=-EINVAL;close_started.store(true);close_done.store(true);return;}
    close_started.store(true);auto start=std::chrono::steady_clock::now();
    if(compiled){close_error=bpf_link__destroy(replacement_link);replacement_link=nullptr;bpf_object__close(extension);extension=nullptr;}
    else if(ioctl(device,REBIND_NATIVE_SET,0))close_error=-errno;
    close_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
    done_at_close=caller_done.load();close_done.store(true);
   });
   while(!close_started.load())std::this_thread::yield();
   deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
   while(!close_done.load()&&std::chrono::steady_clock::now()<deadline)std::this_thread::yield();
   bool closed_before_release=policy==0&&close_done.load();
   int before_id=compiled&&closed_before_release?id_present(extension_id):-2;
   const unsigned intervals[]={1,5,20,50};unsigned hold_ms=intervals[trial%4];std::this_thread::sleep_for(std::chrono::milliseconds(hold_ms));
   retirement_watch before={};if(ioctl(device,RETIRE_POLL,&before)){if(policy==0){ioctl(device,REBIND_RELEASE);worker.join();}closer.join();return 18;}
   if(policy==0){if(ioctl(device,REBIND_RELEASE)){worker.join();closer.join();return 12;}worker.join();}
   closer.join();int after_id=compiled?id_present(extension_id):-2;
   rebind_answer a={};if(worker_rc||!answer(r,a))return 13;
   if(close_error){fprintf(stderr,"close error %d\n",close_error);return 14;}
   retirement_watch after={};deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
   do {if(ioctl(device,RETIRE_POLL,&after))return 18;if(!compiled||after.returned)break;std::this_thread::sleep_for(std::chrono::milliseconds(1));}while(std::chrono::steady_clock::now()<deadline);
   bool free_timeout=compiled&&!after.returned;
   bool retirement_bad=after.missed||!after.caller_return_ns||(policy==0&&(before.entered||before.returned||before.caller_return_ns));
   if(compiled)retirement_bad|=free_timeout||after.entered!=1||after.returned!=1||after.entered_before_caller_return||after.entered_before_release||after.free_enter_ns<after.caller_return_ns||after.free_return_ns<after.free_enter_ns;
   else retirement_bad|=after.entered||after.returned;
   failures+=retirement_bad;
   retirement<< (compiled?"compiled":"native")<<','<<(policy?"after_return":"active_helper")<<','<<trial<<','<<hold_ms<<','<<code<<','<<before.entered<<','<<before.returned<<','<<before.caller_return_ns<<','<<after.entered<<','<<after.returned<<','<<after.entered_before_release<<','<<after.entered_before_caller_return<<','<<after.caller_return_ns<<','<<after.free_enter_ns<<','<<after.free_return_ns<<','<<after.block_bytes<<','<<after.missed<<','<<free_timeout<<','<<retirement_bad<<'\n';retirement.flush();
   if(!clear())return 10;rebind_request post={};post.seed=r.seed;post.compiled=compiled;
   if(ioctl(device,REBIND_RUN,&post))return 15;rebind_answer b={};if(!answer(post,b))return 15;
   unsigned second=policy==1?1:closed_before_release?0:unsigned((a.second>>32)-1);
   bool bad=second>1||a.first!=step_value(r.seed,1)||a.second!=step_value(r.seed+1,second)||a.calls!=1||a.helper_calls!=2||a.local_errors||a.helper_errors||r.timeouts||b.first!=step_value(r.seed,0)||b.second!=step_value(r.seed+1,0)||b.calls!=1||b.helper_calls!=2||b.local_errors||b.helper_errors||post.timeouts;
   failures+=bad;printf("%s,%s,%u,%u,%d,%d,%d,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%d,%lld,%u\n",compiled?"compiled":"native",policy?"after_return":"active_helper",trial,closed_before_release,done_at_close,before_id,after_id,(a.first>>32)-1,(a.second>>32)-1,(b.first>>32)-1,(b.second>>32)-1,a.calls,b.calls,a.helper_calls,b.helper_calls,a.local_errors+b.local_errors,a.helper_errors+b.helper_errors,r.timeouts+post.timeouts,close_error,close_ns,bad);fflush(stdout);
  }
 }
 bpf_prog_info info={};__u32 size=sizeof(info);if(target>=0&&bpf_prog_get_info_by_fd(target,&info,&size))return 16;failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,base_recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(target_link)bpf_link__destroy(target_link);if(base)bpf_object__close(base);close(device);return failures?17:0;
}
