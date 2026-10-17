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
 if(!pin(2))return 2;int device=open("/dev/entry-close-race",O_RDWR);if(device<0)return 3;
 bpf_object *base=nullptr;bpf_link *entry=nullptr;int target=-1,map=-1;
 if(compiled){
  base=load("/component.o","base");if(!base)return 4;auto *p=bpf_object__next_program(base,nullptr);target=bpf_program__fd(p);
  auto *m=bpf_object__next_map(base,nullptr);while(m&&bpf_map__value_size(m)!=sizeof(publication_answer))m=bpf_object__next_map(base,m);if(!m)return 5;map=bpf_map__fd(m);
  entry=bpf_program__attach_raw_tracepoint(p,"entry_race_tp");if(libbpf_get_error(entry))return 6;
  if(!machine(target,"base"))return 7;
 }
 auto invoke=[&](unsigned operation,__u64 seed=0,unsigned pause=0){gate_request r={};r.seed=seed;r.compiled=compiled;r.operation=operation;r.pause=pause;return ioctl(device,GATE_RUN,&r)==0;};
 auto observe=[&](gate_observation &o){
  if(ioctl(device,GATE_OBSERVE,&o))return false;
  if(compiled){unsigned key=0;if(bpf_map_lookup_elem(map,&key,&o.answer))return false;}return true;
 };
 printf("mode,policy,trial,seen_gate,gate_before_release,active_before_release,caller_done_before_release,cas_observed,old_attempts,old_admitted,old_calls,old_helper_calls,old_denied_closed,old_denied_contended,old_a_generation,old_b_generation,old_new_a,old_new_b,post_a_generation,post_b_generation,final_attempts,final_admitted,final_calls,final_helper_calls,final_new_a,final_new_b,final_denied_closed,final_denied_contended,final_cas_attempts,final_close_calls,final_open_calls,final_open_errors,final_gate,local_errors,timeouts,errors\n");
 std::ofstream stages("/output/stages.csv");stages<<"mode,policy,trial,phase,gate,seen_gate,cas_observed,cas_attempts,attempts,admitted,calls,helper_calls,new_a,new_b,denied_closed,denied_contended,close_calls,open_calls,open_errors,local_errors,timeouts\n";
 std::ofstream bindings("/output/bindings.csv");bindings<<"mode,policy,trial,a_attach,b_attach,a_close,b_close\n";
 unsigned failures=0;
 for(unsigned policy=0;policy<3;policy++)for(unsigned trial=0;trial<16;trial++){
  const char *label=policy==0?"unchanged_open":policy==1?"kept_closed":"closed_then_reopened";
  __u64 seed=0xffd000+trial;bpf_object *a=nullptr,*b=nullptr;bpf_link *al=nullptr,*bl=nullptr;
  int a_attach=0,b_attach=0,a_close=0,b_close=0;
  if(compiled){
   std::string prefix=std::to_string(policy)+"-"+std::to_string(trial);
   a=load("/candidate-a.o",("a-"+prefix).c_str(),target,"version_a",map);
   b=load("/candidate-b.o",("b-"+prefix).c_str(),target,"version_b",map);if(!a||!b)return 8;
   if(!machine(bpf_program__fd(bpf_object__next_program(a,nullptr)),("a-"+prefix).c_str())||!machine(bpf_program__fd(bpf_object__next_program(b,nullptr)),("b-"+prefix).c_str()))return 7;
   unsigned key=0;publication_answer empty={};if(bpf_map_update_elem(map,&key,&empty,BPF_ANY))return 9;
  }else if(ioctl(device,GATE_NATIVE_SET,0)||ioctl(device,GATE_RESET))return 9;
  if(ioctl(device,GATE_ARM))return 10;
  std::atomic<bool> caller_done{false};int worker_error=-1;
  std::thread worker([&](){if(pin(0))worker_error=invoke(ED_CALL,seed,1)?0:-1;caller_done.store(true);});
  auto finish=[&](){if(worker.joinable()){ioctl(device,GATE_RELEASE);worker.join();}return worker_error==0;};
  unsigned ready=0;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(8);
  while(!ready&&std::chrono::steady_clock::now()<deadline){if(ioctl(device,GATE_POLL,&ready))break;std::this_thread::yield();}
  if(!ready){finish();return 11;}
  auto snapshot=[&](const char *phase,gate_observation &o){
   if(!observe(o))return false;const auto &s=o.answer;
   stages<<(compiled?"compiled":"native")<<','<<label<<','<<trial<<','<<phase<<','<<s.gate<<','<<s.seen_gate<<','<<s.cas_observed<<','<<s.cas_attempts<<','<<s.attempts<<','<<s.admitted<<','<<s.calls<<','<<s.helper_calls<<','<<s.new_a<<','<<s.new_b<<','<<s.denied_closed<<','<<s.denied_contended<<','<<s.close_calls<<','<<s.open_calls<<','<<s.open_errors<<','<<s.local_errors<<','<<o.timeouts<<'\n';stages.flush();return true;
  };
  auto paused_check=[&](const gate_observation &o,__u64 gate,unsigned closes,unsigned opens){
   const auto &s=o.answer;return s.gate==gate&&s.seen_gate==0&&s.cas_attempts==0&&s.attempts==1&&s.admitted==0&&s.calls==0&&s.helper_calls==0&&s.new_a==0&&s.new_b==0&&s.denied_closed==0&&s.denied_contended==0&&s.close_calls==closes&&s.open_calls==opens&&s.open_errors==0&&s.local_errors==0&&o.timeouts==0;
  };
  bool bad=false;gate_observation read_open={};if(!snapshot("read_before_permit",read_open)){finish();return 12;}
  bad|=!paused_check(read_open,0,0,0)||caller_done.load();
  if(policy){
   if(!invoke(ED_CLOSE)){finish();return 13;}
   gate_observation closed={};if(!snapshot("closed_before_publication",closed)){finish();return 12;}
   bad|=!paused_check(closed,ED_CLOSED,1,0);
   if(compiled){a_attach=attach(a,target,"version_a",&al);b_attach=attach(b,target,"version_b",&bl);if(a_attach||b_attach){finish();return 14;}}
   else if(ioctl(device,GATE_NATIVE_SET,3)){finish();return 14;}
   if(policy==2&&!invoke(ED_OPEN)){finish();return 15;}
  }
  gate_observation before={};if(!snapshot("before_cas_release",before)){finish();return 12;}
  __u64 expected_gate=policy==1?ED_CLOSED:0;
  bad|=!paused_check(before,expected_gate,policy!=0,policy==2);
  bool done_before=caller_done.load();bad|=done_before;
  if(!finish())return 16;
  gate_observation old={};if(!snapshot("after_cas_attempt",old))return 12;const auto &o=old.answer;
  bool admitted=policy!=1;unsigned generation=policy==2?1:0;
  bad|=o.seen_gate!=0||o.cas_observed!=expected_gate||o.cas_attempts!=1||o.gate!=expected_gate||o.attempts!=1||o.admitted!=admitted||o.calls!=admitted||o.helper_calls!=2*admitted||o.denied_closed!=0||o.denied_contended!=!admitted||o.local_errors||old.timeouts;
  if(admitted)bad|=o.first!=step_value(seed,generation)||o.second!=step_value(seed+1,generation)||o.new_a!=generation||o.new_b!=generation;
  else bad|=o.first||o.second||o.new_a||o.new_b;
  if(policy==1&&!invoke(ED_OPEN))return 15;
  if(!invoke(ED_CALL,seed+1))return 17;
  gate_observation final={};if(!snapshot("fresh_entry",final))return 12;const auto &f=final.answer;
  unsigned post_generation=policy?1:0,new_count=policy==0?0:policy==1?1:2;
  bad|=f.first!=step_value(seed+1,post_generation)||f.second!=step_value(seed+2,post_generation)||f.gate!=0||f.attempts!=2||f.admitted!=1+admitted||f.calls!=1+admitted||f.helper_calls!=2*(1+admitted)||f.new_a!=new_count||f.new_b!=new_count||f.denied_closed!=0||f.denied_contended!=!admitted||f.cas_attempts!=2||f.close_calls!=unsigned(policy!=0)||f.open_calls!=unsigned(policy!=0)||f.open_errors||f.local_errors||final.timeouts;
  failures+=bad;
  printf("%s,%s,%u,",compiled?"compiled":"native",label,trial);
  // Stream integer columns to keep the state-word and generation fields explicit.
  std::vector<__u64> data={read_open.answer.seen_gate,before.answer.gate,before.answer.gate&~ED_CLOSED,done_before,o.cas_observed,o.attempts,o.admitted,o.calls,o.helper_calls,o.denied_closed,o.denied_contended,admitted?(o.first>>32)-1:__u64(-1),admitted?(o.second>>32)-1:__u64(-1),o.new_a,o.new_b,(f.first>>32)-1,(f.second>>32)-1,f.attempts,f.admitted,f.calls,f.helper_calls,f.new_a,f.new_b,f.denied_closed,f.denied_contended,f.cas_attempts,f.close_calls,f.open_calls,f.open_errors,f.gate,f.local_errors,final.timeouts,bad};
  for(unsigned i=0;i<data.size();i++)printf("%s%llu",i?",":"",data[i]);printf("\n");fflush(stdout);
  if(compiled&&policy){a_close=bpf_link__destroy(al);b_close=bpf_link__destroy(bl);if(a_close||b_close)return 18;}
  bindings<<(compiled?"compiled":"native")<<','<<label<<','<<trial<<',';
  if(compiled&&policy)bindings<<a_attach<<','<<b_attach<<','<<a_close<<','<<b_close;else bindings<<",,,";bindings<<'\n';bindings.flush();
  if(a)bpf_object__close(a);if(b)bpf_object__close(b);
 }
 bpf_prog_info info={};__u32 size=sizeof(info);if(compiled&&bpf_prog_get_info_by_fd(target,&info,&size))return 19;failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,base_recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(entry)bpf_link__destroy(entry);if(base)bpf_object__close(base);close(device);return failures?20:0;
}
