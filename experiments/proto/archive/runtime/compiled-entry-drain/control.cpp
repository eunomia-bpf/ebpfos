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
#include <vector>
#include <string>
#include <thread>
#include <chrono>
#include <atomic>
#include "abi.h"

static bpf_object *load(const char *path,const char *name,int target=-1,const char *symbol=nullptr,int shared=-1){
 static char log[2<<20];log[0]=0;
 bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log;options.kernel_log_size=sizeof(log);options.kernel_log_level=2;
 auto *object=bpf_object__open_file(path,&options);if(libbpf_get_error(object))return nullptr;
 auto *p=bpf_object__next_program(object,nullptr);
 if(target>=0&&bpf_program__set_attach_target(p,target,symbol)){bpf_object__close(object);return nullptr;}
 if(shared>=0){auto *m=bpf_object__next_map(object,nullptr);if(!m||bpf_object__next_map(object,m)||bpf_map__value_size(m)!=sizeof(publication_answer)||bpf_map__reuse_fd(m,shared)){bpf_object__close(object);return nullptr;}}
 int error=bpf_object__load(object);
 std::ofstream(std::string("/output/")+name+"-verifier.log")<<log;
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
static int attach(bpf_object *o,int target,const char *symbol,bpf_link **link){
 *link=bpf_program__attach_freplace(bpf_object__next_program(o,nullptr),target,symbol);
 int error=libbpf_get_error(*link);if(error)*link=nullptr;return error;
}
static bool pin(unsigned cpu){cpu_set_t c;CPU_ZERO(&c);CPU_SET(cpu,&c);return !sched_setaffinity(0,sizeof(c),&c);}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;
 if(!pin(2))return 2;int device=open("/dev/compiled-entry-drain",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr;bpf_link *entry=nullptr;int target=-1,map=-1;
 if(compiled){
  base=load("/component.o","base");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(publication_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  entry=bpf_program__attach_raw_tracepoint(p,"entry_drain_tp");if(libbpf_get_error(entry))return 6;
  if(!machine(target,"base"))return 7;
 }
 auto invoke=[&](unsigned operation,__u64 seed=0,unsigned pause=0){gate_request r={};r.seed=seed;r.compiled=compiled;r.operation=operation;r.pause=pause;return ioctl(device,GATE_RUN,&r)==0;};
 auto observe=[&](gate_observation &o){
  if(ioctl(device,GATE_OBSERVE,&o))return false;
  if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&o.answer))return false;}return true;
 };
 printf("mode,policy,trial,active_at_close,active_before_publication,caller_done_before_publication,second_attach_error,old_a_generation,old_b_generation,rollback_new_a,rollback_new_b,restored_a_generation,restored_b_generation,final_a_generation,final_b_generation,final_new_a,final_new_b,attempts,denied_closed,denied_contended,admitted,calls,helper_calls,local_errors,close_calls,open_calls,open_errors,gate,timeouts,errors\n");
 std::ofstream stages("/output/stages.csv");stages<<"mode,policy,trial,phase,closed,active,attempts,denied_closed,denied_contended,admitted,calls,helper_calls,new_a,new_b,close_calls,open_calls,open_errors,local_errors,timeouts\n";
 unsigned failures=0;
 for(unsigned policy=0;policy<2;policy++)for(unsigned trial=0;trial<16;trial++){
  const char *label=policy?"drain_before_patch":"close_only";__u64 seed=0xefd000+trial;
  bpf_object *a=nullptr,*b=nullptr,*incumbent=nullptr;bpf_link *al=nullptr,*bl=nullptr,*il=nullptr;
  int second_error=0;
  if(compiled){
   std::string prefix=std::to_string(policy)+"-"+std::to_string(trial);
   a=load("/candidate-a.o",("a-"+prefix).c_str(),target,"version_a",map);
   b=load("/candidate-b.o",("b-"+prefix).c_str(),target,"version_b",map);
   incumbent=load("/incumbent-b.o",("incumbent-"+prefix).c_str(),target,"version_b",map);
   if(!a||!b||!incumbent)return 8;
   for(auto pair:std::vector<std::pair<bpf_object *,std::string>>{{a,"a-"+prefix},{b,"b-"+prefix},{incumbent,"incumbent-"+prefix}})
    if(!machine(bpf_program__fd(bpf_object__next_program(pair.first,nullptr)),pair.second.c_str()))return 7;
   if(attach(incumbent,target,"version_b",&il))return 9;
   unsigned key=0;publication_answer empty={};if(bpf_map_update_elem(map,&key,&empty,BPF_ANY))return 10;
  }else if(ioctl(device,GATE_NATIVE_SET,0)||ioctl(device,GATE_RESET))return 10;
  if(ioctl(device,GATE_ARM))return 11;
  std::atomic<bool> caller_done{false};int worker_error=-1;
  std::thread worker([&](){if(pin(0))worker_error=invoke(ED_CALL,seed,1)?0:-1;caller_done.store(true);});
  unsigned ready=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(8);
  while(!ready&&std::chrono::steady_clock::now()<deadline){if(ioctl(device,GATE_POLL,&ready))break;std::this_thread::yield();}
  if(!ready){ioctl(device,GATE_RELEASE);worker.join();return 12;}
  /* Every error with a held worker releases and joins it before leaving. */
  auto finish_worker=[&](){if(worker.joinable()){ioctl(device,GATE_RELEASE);worker.join();}return worker_error==0;};
  unsigned late_total=0;bool bad=false;
  auto snapshot=[&](const char *phase,gate_observation &o){
   if(!observe(o))return false;const auto &s=o.answer;
   stages<<(compiled?"compiled":"native")<<','<<label<<','<<trial<<','<<phase<<','<<bool(s.gate&ED_CLOSED)<<','<<(s.gate&~ED_CLOSED)<<','<<s.attempts<<','<<s.denied_closed<<','<<s.denied_contended<<','<<s.admitted<<','<<s.calls<<','<<s.helper_calls<<','<<s.new_a<<','<<s.new_b<<','<<s.close_calls<<','<<s.open_calls<<','<<s.open_errors<<','<<s.local_errors<<','<<o.timeouts<<'\n';stages.flush();return true;
  };
  auto late=[&](){
   bool ok=false;std::thread t([&](){if(!pin(1))return;for(unsigned i=0;i<16;i++)if(!invoke(ED_CALL,seed+0x100+i))return;ok=true;});t.join();late_total+=16;return ok;
  };
  auto closed_check=[&](const gate_observation &o,unsigned active,unsigned calls,unsigned new_a){
   const auto &s=o.answer;return s.gate==(ED_CLOSED|active)&&s.attempts==1+late_total&&s.denied_closed==late_total&&s.denied_contended==0&&s.admitted==1&&s.calls==calls&&s.helper_calls==2*calls&&s.new_a==new_a&&s.new_b==0&&s.local_errors==0&&s.close_calls==1&&s.open_calls==0&&s.open_errors==0&&o.timeouts==0;
  };
  if(!invoke(ED_CLOSE)){finish_worker();return 13;}
  gate_observation at_close={};if(!snapshot("closed_with_old_caller",at_close)){finish_worker();return 14;}
  bad|=!closed_check(at_close,1,0,0)||caller_done.load();
  if(!late()){finish_worker();return 15;}
  gate_observation before_drain={};if(!snapshot("late_before_publication",before_drain)){finish_worker();return 14;}
  bad|=!closed_check(before_drain,1,0,0);
  if(policy&&!finish_worker())return 16;
  gate_observation before_patch={};if(!snapshot("before_publication",before_patch)){finish_worker();return 14;}
  bad|=!closed_check(before_patch,policy?0:1,policy?1:0,0);
  bool done_before_patch=caller_done.load();bad|=done_before_patch!=bool(policy);
  if(compiled){
   if(attach(a,target,"version_a",&al)){finish_worker();return 17;}
   second_error=attach(b,target,"version_b",&bl);
   if(second_error!=-EBUSY){finish_worker();return 18;}
  }else if(ioctl(device,GATE_NATIVE_SET,1)){finish_worker();return 17;}
  if(!late()){finish_worker();return 15;}
  gate_observation partial={};if(!snapshot("second_attachment_rejected",partial)){finish_worker();return 14;}
  bad|=!closed_check(partial,policy?0:1,policy?1:0,0);
  if(!finish_worker())return 16;
  gate_observation old={};if(!snapshot("old_caller_returned",old))return 14;
  unsigned old_a=policy?0:1;
  bad|=!closed_check(old,0,1,old_a)||old.answer.first!=step_value(seed,old_a)||old.answer.second!=step_value(seed+1,0);
  if(compiled){if(bpf_link__destroy(al))return 19;al=nullptr;}
  else if(ioctl(device,GATE_NATIVE_SET,0))return 19;
  if(!late())return 15;
  gate_observation rollback={};if(!snapshot("rollback_still_closed",rollback))return 14;
  bad|=!closed_check(rollback,0,1,old_a);
  if(!invoke(ED_OPEN)||!invoke(ED_CALL,seed+1))return 20;
  gate_observation restored={};if(!snapshot("restored_entry",restored))return 14;
  bad|=restored.answer.first!=step_value(seed+1,0)||restored.answer.second!=step_value(seed+2,0)||restored.answer.calls!=2||restored.answer.helper_calls!=4||restored.answer.new_a!=old_a||restored.answer.new_b!=0||restored.answer.gate!=0;
  /* A separate successful publication control starts with no active caller. */
  if(!invoke(ED_CLOSE))return 13;
  gate_observation successful={};if(!snapshot("success_before_publication",successful))return 14;
  bad|=successful.answer.gate!=ED_CLOSED;
  if(compiled){
   if(bpf_link__destroy(il))return 21;il=nullptr;
   if(attach(a,target,"version_a",&al)||attach(b,target,"version_b",&bl))return 22;
  }else if(ioctl(device,GATE_NATIVE_SET,3))return 22;
  if(!invoke(ED_OPEN)||!invoke(ED_CALL,seed+2))return 20;
  gate_observation final={};if(!snapshot("new_entry",final))return 14;const auto &f=final.answer;
  bad|=f.first!=step_value(seed+2,1)||f.second!=step_value(seed+3,1)||f.calls!=3||f.helper_calls!=6||f.new_a!=old_a+1||f.new_b!=1||f.gate!=0||f.attempts!=51||f.denied_closed!=48||f.denied_contended!=0||f.admitted!=3||f.close_calls!=2||f.open_calls!=2||f.open_errors||f.local_errors||final.timeouts;
  failures+=bad;
  printf("%s,%s,%u,%llu,%llu,%u,",compiled?"compiled":"native",label,trial,at_close.answer.gate&~ED_CLOSED,before_patch.answer.gate&~ED_CLOSED,done_before_patch);
  if(compiled)printf("%d",second_error);
  printf(",%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u\n",(old.answer.first>>32)-1,(old.answer.second>>32)-1,rollback.answer.new_a,rollback.answer.new_b,(restored.answer.first>>32)-1,(restored.answer.second>>32)-1,(f.first>>32)-1,(f.second>>32)-1,f.new_a,f.new_b,f.attempts,f.denied_closed,f.denied_contended,f.admitted,f.calls,f.helper_calls,f.local_errors,f.close_calls,f.open_calls,f.open_errors,f.gate,final.timeouts,bad);fflush(stdout);
  if(compiled){if(bpf_link__destroy(al)||bpf_link__destroy(bl))return 23;bpf_object__close(a);bpf_object__close(b);bpf_object__close(incumbent);}
 }
 bpf_prog_info info={};__u32 size=sizeof(info);if(compiled&&bpf_prog_get_info_by_fd(target,&info,&size))return 24;failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,base_recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(entry)bpf_link__destroy(entry);if(base)bpf_object__close(base);close(device);return failures?25:0;
}
