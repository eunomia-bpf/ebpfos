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
 if(!pin(2))return 2;int device=open("/dev/entry-object-reference",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr,*late_base=nullptr;bpf_link *entry=nullptr;int target=-1,map=-1,early_target=-1,early_map=-1,late_target=-1,late_map=-1;
 if(compiled){
  auto *bad=load("/bad-ref.o","leaked-reference");if(bad){bpf_object__close(bad);return 21;}
  base=load("/component.o","base-early");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(publication_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  /* The stock TC test-run API supplies the actual JIT entry. */
  if(!machine(target,"base-early"))return 7;early_target=target;early_map=map;
  late_base=load("/late-component.o","base-late");if(!late_base)return 4;late_target=bpf_program__fd(bpf_object__next_program(late_base,nullptr));
  auto *lm=bpf_object__next_map(late_base,nullptr);while(lm&&bpf_map__value_size(lm)!=sizeof(publication_answer))lm=bpf_object__next_map(late_base,lm);if(!lm)return 5;late_map=bpf_map__fd(lm);
  if(!machine(late_target,"base-late"))return 7;
 }
 auto invoke=[&](unsigned operation,__u64 seed=0,unsigned pause=0){
  if(compiled){
   unsigned char packet[64]={};packet[12]=8;struct __sk_buff ctx={};ctx.mark=operation;ctx.priority=pause;ctx.cb[0]=seed;ctx.cb[1]=seed>>32;
   bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
   return bpf_prog_test_run_opts(target,&opts)==0&&opts.retval==0;
  }
  gate_request r={};r.seed=seed;r.operation=operation;r.pause=pause;return ioctl(device,GATE_RUN,&r)==0;
 };
 auto observe=[&](gate_observation &o){
  if(ioctl(device,GATE_OBSERVE,&o))return false;
  if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&o.answer))return false;}return true;
 };
 printf("mode,policy,acquire_timing,trial,seed,state_before_release,sample_before_release,acquires_before_release,active_before_release,caller_done_before_release,waiting_sample,waiting_first,waiting_second,waiting_a_generation,waiting_b_generation,waiting_stale_state,fresh_sample,fresh_first,fresh_second,fresh_a_generation,fresh_b_generation,fresh_stale_state,final_state,final_reads,final_attempts,final_admitted,final_calls,final_helper_calls,final_new_a,final_new_b,final_denied_closed,final_denied_contended,final_cas_attempts,final_close_calls,final_open_calls,final_open_errors,final_gate,local_errors,timeouts,errors,waiting_id,fresh_id,object_errors,owner_removed_id,owner_removed_value\n");
 std::ofstream stages("/output/stages.csv");stages<<"mode,policy,acquire_timing,trial,phase,gate,seen_gate,cas_observed,cas_attempts,attempts,admitted,calls,helper_calls,new_a,new_b,denied_closed,denied_contended,close_calls,open_calls,open_errors,version_state,sampled_state,object_acquires,first,second,local_errors,timeouts\n";
 std::ofstream bindings("/output/bindings.csv");bindings<<"mode,policy,acquire_timing,trial,a_attach,b_attach,a_close,b_close\n";
 std::ofstream lifetimes("/output/lifetimes.csv");lifetimes<<"mode,policy,acquire_timing,trial,phase,old_acquires,new_acquires,old_drop_two,old_drop_one,new_drop_two,new_drop_one,old_final,new_final,old_final_before_release,new_final_before_release,missed\n";
 unsigned failures=0;
 for(unsigned late=0;late<2;late++){
  if(compiled){target=late?late_target:early_target;map=late?late_map:early_map;}
 for(unsigned policy=0;policy<2;policy++)for(unsigned trial=0;trial<16;trial++){
  const char *label=policy?"closed_then_reopened":"unchanged_open",*timing=late?"after_permit":"before_permit";
  unsigned operation=late?ED_CALL_LATE:ED_CALL;
  __u64 seed=0xffd000+trial;bpf_object *a=nullptr,*b=nullptr;bpf_link *al=nullptr,*bl=nullptr;
  int a_attach=0,b_attach=0,a_close=0,b_close=0;
  if(compiled){
   std::string prefix=std::to_string(policy)+"-"+std::to_string(late)+"-"+std::to_string(trial);
   a=load("/candidate-a.o",("a-"+prefix).c_str(),target,"version_a",map);
   b=load("/candidate-b.o",("b-"+prefix).c_str(),target,"version_b",map);if(!a||!b)return 8;
   if(!machine(bpf_program__fd(bpf_object__next_program(a,nullptr)),("a-"+prefix).c_str())||!machine(bpf_program__fd(bpf_object__next_program(b,nullptr)),("b-"+prefix).c_str()))return 7;
   unsigned key=0;publication_answer empty={};if(bpf_map_update_elem(map,&key,&empty,BPF_ANY))return 9;
  }else if(ioctl(device,GATE_NATIVE_SET,0)||ioctl(device,GATE_RESET))return 9;
  if(ioctl(device,GATE_ARM)||ioctl(device,GATE_WATCH_ARM)||!invoke(ED_INIT))return 10;
  std::atomic<bool> caller_done{false};int worker_error=-1;
  std::thread worker([&](){if(pin(0))worker_error=invoke(operation,seed,1)?0:-1;caller_done.store(true);});
  auto finish=[&](){if(worker.joinable()){ioctl(device,GATE_RELEASE);worker.join();}return worker_error==0;};
  unsigned ready=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(30);
  while(!ready&&std::chrono::steady_clock::now()<deadline){if(ioctl(device,GATE_POLL,&ready))break;std::this_thread::yield();}
  if(!ready){finish();return 11;}
  auto snapshot=[&](const char *phase,gate_observation &o){
   if(!observe(o))return false;const auto &s=o.answer;
   stages<<(compiled?"compiled":"native")<<','<<label<<','<<timing<<','<<trial<<','<<phase;
   std::vector<__u64> data={s.gate,s.seen_gate,s.cas_observed,s.cas_attempts,s.attempts,s.admitted,s.calls,s.helper_calls,s.new_a,s.new_b,s.denied_closed,s.denied_contended,s.close_calls,s.open_calls,s.open_errors,s.version_state,s.sampled_state,s.object_acquires,s.first,s.second,s.local_errors,o.timeouts};
   for(auto value:data)stages<<','<<value;stages<<'\n';stages.flush();
   const auto &w=o.lifetime;lifetimes<<(compiled?"compiled":"native")<<','<<label<<','<<timing<<','<<trial<<','<<phase;
   std::vector<__u64> life={w.old_acquires,w.new_acquires,w.old_drop_two,w.old_drop_one,w.new_drop_two,w.new_drop_one,w.old_final,w.new_final,w.old_final_before_release,w.new_final_before_release,w.missed};for(auto v:life)lifetimes<<','<<v;lifetimes<<'\n';lifetimes.flush();return true;
  };
  auto paused_check=[&](const gate_observation &o,__u64 gate,unsigned closes,unsigned opens,__u64 state){
   const auto &s=o.answer;return s.gate==gate&&s.seen_gate==0&&s.cas_attempts==0&&s.attempts==1&&s.admitted==0&&s.calls==0&&s.helper_calls==0&&s.new_a==0&&s.new_b==0&&s.denied_closed==0&&s.denied_contended==0&&s.close_calls==closes&&s.open_calls==opens&&s.open_errors==0&&s.version_state==state&&s.sampled_state==0&&s.object_acquires==unsigned(!late)&&s.local_errors==0&&s.object_errors==0&&o.timeouts==0;
  };
  bool bad=false;gate_observation read_open={};if(!snapshot("read_before_permit",read_open)){finish();return 12;}
  bad|=!paused_check(read_open,0,0,0,ED_OLD_STATE)||caller_done.load();
  if(policy){
   if(!invoke(ED_CLOSE)){finish();return 13;}
   gate_observation closed={};if(!snapshot("closed_before_publication",closed)){finish();return 12;}
   bad|=!paused_check(closed,ED_CLOSED,1,0,ED_OLD_STATE);
   if(!invoke(ED_STATE_NEW)){finish();return 13;}
   if(compiled){a_attach=attach(a,target,"version_a",&al);b_attach=attach(b,target,"version_b",&bl);if(a_attach||b_attach){finish();return 14;}}
   else if(ioctl(device,GATE_NATIVE_SET,3)){finish();return 14;}
   if(!invoke(ED_OPEN)){finish();return 15;}
  }
  __u64 current=policy?ED_NEW_STATE:ED_OLD_STATE,sampled=policy&&late?ED_NEW_STATE:ED_OLD_STATE;
  gate_observation before={};if(!snapshot("before_cas_release",before)){finish();return 12;}
  bad|=!paused_check(before,0,policy,policy,current);
  bool done_before=caller_done.load();bad|=done_before;
  if(!finish())return 16;
  gate_observation waiting={};if(!snapshot("after_cas_attempt",waiting))return 12;const auto &o=waiting.answer;
  bad|=o.seen_gate||o.cas_observed||o.cas_attempts!=1||o.gate||o.attempts!=1||o.admitted!=1||o.calls!=1||o.helper_calls!=2||o.denied_closed||o.denied_contended||o.local_errors||waiting.timeouts;
  bad|=o.version_state!=current||o.sampled_state!=sampled||o.object_acquires!=1||o.first!=step_value(seed^sampled,policy)||o.second!=step_value((seed+1)^sampled,policy)||o.new_a!=policy||o.new_b!=policy||o.sampled_id!=unsigned(policy&&late)||o.object_errors;
  if(!invoke(operation,seed+1))return 17;
  gate_observation final={};if(!snapshot("fresh_entry",final))return 12;const auto &f=final.answer;
  bad|=f.first!=step_value((seed+1)^current,policy)||f.second!=step_value((seed+2)^current,policy)||f.version_state!=current||f.sampled_state!=current||f.object_acquires!=2||f.gate||f.attempts!=2||f.admitted!=2||f.calls!=2||f.helper_calls!=4||f.new_a!=2*policy||f.new_b!=2*policy||f.denied_closed||f.denied_contended||f.cas_attempts!=2||f.close_calls!=policy||f.open_calls!=policy||f.open_errors||f.local_errors||f.sampled_id!=policy||f.object_errors||final.timeouts;
  if(!invoke(ED_CLEANUP))return 22;
  gate_observation cleaned={};if(!snapshot("after_owner_cleanup",cleaned))return 12;const auto &life=cleaned.lifetime;
  bad|=cleaned.answer.object_errors||life.missed||life.old_final!=1||life.new_final!=policy||life.old_final_before_release!=unsigned(policy&&late)||life.new_final_before_release;
  failures+=bad;
  printf("%s,%s,%s,%u,",compiled?"compiled":"native",label,timing,trial);
  std::vector<__u64> data={seed,before.answer.version_state,before.answer.sampled_state,before.answer.object_acquires,before.answer.gate&~ED_CLOSED,done_before,o.sampled_state,o.first,o.second,(o.first>>32)-1,(o.second>>32)-1,o.sampled_state!=o.version_state,f.sampled_state,f.first,f.second,(f.first>>32)-1,(f.second>>32)-1,f.sampled_state!=f.version_state,f.version_state,f.object_acquires,f.attempts,f.admitted,f.calls,f.helper_calls,f.new_a,f.new_b,f.denied_closed,f.denied_contended,f.cas_attempts,f.close_calls,f.open_calls,f.open_errors,f.gate,f.local_errors,final.timeouts,bad,o.sampled_id,f.sampled_id,f.object_errors,f.owner_removed_id,f.owner_removed_value};
  for(unsigned i=0;i<data.size();i++)printf("%s%llu",i?",":"",data[i]);printf("\n");fflush(stdout);
  if(compiled&&policy){a_close=bpf_link__destroy(al);b_close=bpf_link__destroy(bl);if(a_close||b_close)return 18;}
  bindings<<(compiled?"compiled":"native")<<','<<label<<','<<timing<<','<<trial<<',';
  if(compiled&&policy)bindings<<a_attach<<','<<b_attach<<','<<a_close<<','<<b_close;else bindings<<",,,";bindings<<'\n';bindings.flush();
  if(a)bpf_object__close(a);if(b)bpf_object__close(b);
 }
 }
 bpf_prog_info info={};__u32 size=sizeof(info);unsigned misses=0;
 if(compiled){for(int fd:{early_target,late_target}){info={};size=sizeof(info);if(bpf_prog_get_info_by_fd(fd,&info,&size))return 19;misses+=info.recursion_misses;}}
 failures+=misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,base_recursion_misses\n"<<failures<<','<<misses<<'\n';
 if(entry)bpf_link__destroy(entry);if(base)bpf_object__close(base);if(late_base)bpf_object__close(late_base);close(device);return failures?20:0;
}
