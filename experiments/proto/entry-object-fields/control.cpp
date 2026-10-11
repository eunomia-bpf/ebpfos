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

static bpf_object *load(const char *path, const std::string &name, int target=-1, const char *symbol=nullptr, int shared=-1) {
 static char log[2<<20]; log[0]=0;
 bpf_object_open_opts opts={}; opts.sz=sizeof(opts); opts.kernel_log_buf=log; opts.kernel_log_size=sizeof(log); opts.kernel_log_level=2;
 auto *o=bpf_object__open_file(path,&opts); if(libbpf_get_error(o)) return nullptr;
 auto *p=bpf_object__next_program(o,nullptr);
 if(target>=0 && bpf_program__set_attach_target(p,target,symbol)) { bpf_object__close(o); return nullptr; }
 if(shared>=0) {
  auto *m=bpf_object__next_map(o,nullptr);
  if(!m || bpf_object__next_map(o,m) || bpf_map__value_size(m)!=sizeof(answer) || bpf_map__reuse_fd(m,shared)) { bpf_object__close(o); return nullptr; }
 }
 int error=bpf_object__load(o);
 std::ofstream("/output/"+name+"-verifier.log")<<log;
 std::ofstream("/output/"+name+"-admission.csv")<<"error\n"<<error<<'\n';
 if(error) { bpf_object__close(o); return nullptr; } return o;
}
static bool machine(int fd,const std::string &name) {
 bpf_prog_info initial={}; __u32 size=sizeof(initial); if(bpf_prog_get_info_by_fd(fd,&initial,&size)) return false;
 std::vector<unsigned char> x(initial.xlated_prog_len),j(initial.jited_prog_len); std::vector<__u32> lengths(initial.nr_jited_func_lens);
 bpf_prog_info info={}; info.xlated_prog_len=x.size(); info.xlated_prog_insns=(unsigned long)x.data(); info.jited_prog_len=j.size(); info.jited_prog_insns=(unsigned long)j.data(); info.nr_jited_func_lens=lengths.size(); info.jited_func_lens=(unsigned long)lengths.data(); size=sizeof(info);
 if(bpf_prog_get_info_by_fd(fd,&info,&size)) return false;
 std::string base="/output/"+name; std::ofstream xf(base+"-translated.bin",std::ios::binary),jf(base+"-jit.bin",std::ios::binary),lf(base+"-lengths.csv");
 xf.write((char *)x.data(),x.size()); jf.write((char *)j.data(),j.size()); lf<<"function,bytes\n"; for(unsigned i=0;i<lengths.size();i++) lf<<i<<','<<lengths[i]<<'\n';
 std::ofstream(base+"-program.csv")<<"instructions,jit_bytes,functions\n"<<initial.xlated_prog_len/8<<','<<initial.jited_prog_len<<','<<lengths.size()<<'\n'; return xf&&jf&&lf;
}
static bool pin(unsigned cpu) { cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu,&set); return !sched_setaffinity(0,sizeof(set),&set); }
static int attach(bpf_object *o,int target,const char *symbol,bpf_link **link) {
 *link=bpf_program__attach_freplace(bpf_object__next_program(o,nullptr),target,symbol);
 int error=libbpf_get_error(*link); if(error) *link=nullptr; return error;
}
static std::vector<__u64> values(const answer &s) {
 return {s.gate,s.attempts,s.admitted,s.calls,s.helper_calls,s.local_errors,s.object_errors,s.seen_gate,s.cas_observed,s.cas_attempts,s.denied,s.close_calls,s.open_calls,s.open_errors,s.left,s.right,s.selected_id,s.first,s.second,s.new_a,s.new_b,s.acquires,s.removed_id,s.removed_left_before,s.removed_right_before,s.removed_left_after,s.removed_right_after};
}
int main(int argc,char **argv) {
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 if(!pin(2)) return 2;
 int device=open("/dev/entry-object-fields",O_RDWR); if(device<0) return 3;
 bpf_object *base=nullptr; int target=-1,map=-1;
 if(compiled) {
  base=load("/component.o","base"); if(!base) return 4;
  target=bpf_program__fd(bpf_object__next_program(base,nullptr));
  auto *m=bpf_object__next_map(base,nullptr); while(m && bpf_map__value_size(m)!=sizeof(answer)) m=bpf_object__next_map(base,m);
  if(!m) return 5; map=bpf_map__fd(m); if(!machine(target,"base")) return 6;
 }
 auto invoke=[&](unsigned operation,__u64 seed=0,unsigned pause=0) {
  if(compiled) {
   unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=operation; ctx.priority=pause; ctx.cb[0]=seed; ctx.cb[1]=seed>>32;
   bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
   return bpf_prog_test_run_opts(target,&opts)==0 && opts.retval==0;
  }
  request r={seed,operation,pause}; return ioctl(device,FIELD_RUN,&r)==0;
 };
 auto observe=[&](observation &o) {
  if(ioctl(device,FIELD_OBSERVE,&o)) return false;
  if(compiled) { unsigned key=0; if(bpf_map_lookup_elem(map,&key,&o.data)) return false; } return true;
 };
 printf("mode,policy,read_order,trial,seed,waiting_id,waiting_left,waiting_right,waiting_pair_valid,waiting_first,waiting_second,fresh_id,fresh_left,fresh_right,fresh_pair_valid,fresh_first,fresh_second,calls,helper_calls,errors,timeouts\n");
 std::ofstream stages("/output/stages.csv"),links("/output/bindings.csv");
 stages<<"mode,policy,read_order,trial,phase,gate,attempts,admitted,calls,helper_calls,local_errors,object_errors,seen_gate,cas_observed,cas_attempts,denied,close_calls,open_calls,open_errors,left,right,selected_id,first,second,new_a,new_b,acquires,removed_id,removed_left_before,removed_right_before,removed_left_after,removed_right_after,timeouts\n";
 links<<"mode,policy,read_order,trial,a_attach,b_attach,a_close,b_close\n";
 unsigned failures=0;
 for(unsigned split=0;split<2;split++) for(unsigned mutate=0;mutate<2;mutate++) for(unsigned trial=0;trial<16;trial++) {
  const char *mode=compiled?"compiled":"native",*policy=mutate?"replace_and_mutate_old":"replace_only",*order=split?"across_pause":"after_pause";
  unsigned operation=split?ED_CALL_SPLIT:ED_CALL_AFTER; __u64 seed=0xee0000+trial;
  bpf_object *a=nullptr,*b=nullptr; bpf_link *al=nullptr,*bl=nullptr; int aa=0,ba=0,ac=0,bc=0;
  if(compiled) {
   std::string suffix=std::to_string(split)+"-"+std::to_string(mutate)+"-"+std::to_string(trial);
   a=load("/candidate-a.o","a-"+suffix,target,"version_a",map); b=load("/candidate-b.o","b-"+suffix,target,"version_b",map);
   if(!a || !b) return 7;
   if(!machine(bpf_program__fd(bpf_object__next_program(a,nullptr)),"a-"+suffix) || !machine(bpf_program__fd(bpf_object__next_program(b,nullptr)),"b-"+suffix)) return 6;
   unsigned key=0; answer zero={}; if(bpf_map_update_elem(map,&key,&zero,BPF_ANY)) return 8;
  } else if(ioctl(device,FIELD_BIND,0) || ioctl(device,FIELD_RESET)) return 8;
  if(ioctl(device,FIELD_ARM) || !invoke(ED_INIT)) return 9;
  std::atomic<bool> done{false}; int worker_error=-1;
  std::thread worker([&] { if(pin(0)) worker_error=invoke(operation,seed,1)?0:-1; done.store(true); });
  auto finish=[&] { if(worker.joinable()) { ioctl(device,FIELD_RELEASE); worker.join(); } return worker_error==0; };
  unsigned ready=0; auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(30);
  while(!ready && std::chrono::steady_clock::now()<deadline) { if(ioctl(device,FIELD_POLL,&ready)) break; std::this_thread::yield(); }
  if(!ready) { finish(); return 10; }
  auto snapshot=[&](const char *phase,observation &o) {
   if(!observe(o)) return false;
   stages<<mode<<','<<policy<<','<<order<<','<<trial<<','<<phase; for(auto v:values(o.data)) stages<<','<<v; stages<<','<<o.timeouts<<'\n'; stages.flush(); return true;
  };
  bool bad=false; observation paused={},closed={},published={},reopened={},waiting={},fresh={},cleaned={};
  if(!snapshot("paused",paused)) { finish(); return 11; }
  bad|=done.load() || paused.data.gate || paused.data.calls || paused.data.acquires!=1 || paused.data.left!=(split?ED_OLD:0) || paused.data.right || paused.timeouts;
  if(!invoke(ED_CLOSE) || !snapshot("closed",closed)) { finish(); return 12; }
  bad|=closed.data.gate!=ED_CLOSED || closed.data.admitted;
  if(!invoke(mutate?ED_REPLACE_MUTATE:ED_REPLACE) || !snapshot("published_closed",published)) { finish(); return 12; }
  bad|=published.data.gate!=ED_CLOSED || published.data.removed_id || published.data.removed_left_before!=ED_OLD || published.data.removed_right_before!=(ED_OLD^ED_PAIR_MASK) || published.data.removed_left_after!=(mutate?ED_MUTATED:ED_OLD) || published.data.removed_right_after!=((mutate?ED_MUTATED:ED_OLD)^ED_PAIR_MASK) || published.data.object_errors;
  if(compiled) { aa=attach(a,target,"version_a",&al); ba=attach(b,target,"version_b",&bl); if(aa || ba) { finish(); return 13; } }
  else if(ioctl(device,FIELD_BIND,1)) { finish(); return 13; }
  if(!invoke(ED_OPEN) || !snapshot("reopened",reopened)) { finish(); return 14; }
  bad|=done.load() || reopened.data.gate || reopened.data.cas_attempts || reopened.data.calls || reopened.timeouts;
  if(!finish() || !snapshot("waiting_returned",waiting)) return 15;
  __u64 left=mutate&&!split?ED_MUTATED:ED_OLD,right=(mutate?ED_MUTATED:ED_OLD)^ED_PAIR_MASK;
  const auto &w=waiting.data;
  bad|=w.left!=left || w.right!=right || w.selected_id || w.first!=helper_value(seed^left,1) || w.second!=helper_value((seed+1)^right,1) || w.calls!=1 || w.helper_calls!=2 || w.acquires!=1 || w.admitted!=1 || w.attempts!=1 || w.gate || w.denied || w.local_errors || w.object_errors || w.cas_observed || w.seen_gate || waiting.timeouts;
  if(!invoke(operation,seed+1) || !snapshot("fresh_returned",fresh)) return 16;
  const auto &f=fresh.data;
  bad|=f.left!=ED_NEW || f.right!=(ED_NEW^ED_PAIR_MASK) || f.selected_id!=1 || f.first!=helper_value((seed+1)^ED_NEW,1) || f.second!=helper_value((seed+2)^(ED_NEW^ED_PAIR_MASK),1) || f.calls!=2 || f.helper_calls!=4 || f.acquires!=2 || f.admitted!=2 || f.attempts!=2 || f.new_a!=2 || f.new_b!=2 || f.gate || f.denied || f.local_errors || f.object_errors || f.close_calls!=1 || f.open_calls!=1 || f.open_errors || f.cas_attempts!=2 || fresh.timeouts;
  if(!invoke(ED_CLEANUP) || !snapshot("cleaned",cleaned)) return 17;
  bad|=cleaned.data.object_errors;
  failures+=bad;
  printf("%s,%s,%s,%u,",mode,policy,order,trial);
  std::vector<__u64> row={seed,w.selected_id,w.left,w.right,(w.left^w.right)==ED_PAIR_MASK,w.first,w.second,f.selected_id,f.left,f.right,(f.left^f.right)==ED_PAIR_MASK,f.first,f.second,f.calls,f.helper_calls,bad,fresh.timeouts};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  if(compiled) { ac=bpf_link__destroy(al); bc=bpf_link__destroy(bl); if(ac || bc) return 18; }
  links<<mode<<','<<policy<<','<<order<<','<<trial<<','; if(compiled) links<<aa<<','<<ba<<','<<ac<<','<<bc; else links<<",,,"; links<<'\n'; links.flush();
  if(a) bpf_object__close(a); if(b) bpf_object__close(b);
 }
 bpf_prog_info info={}; __u32 size=sizeof(info);
 if(compiled && bpf_prog_get_info_by_fd(target,&info,&size)) return 19;
 failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(base) bpf_object__close(base); close(device); return failures?20:0;
}
