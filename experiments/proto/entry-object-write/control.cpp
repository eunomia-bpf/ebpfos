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
 return {s.gate,s.attempts,s.admitted,s.calls,s.helper_calls,s.local_errors,s.object_errors,s.seen_gate,s.cas_observed,s.cas_attempts,s.denied,s.close_calls,s.open_calls,s.open_errors,s.before,s.after,s.selected_id,s.first,s.second,s.new_a,s.new_b,s.acquires,s.current_id,s.current_value,s.copied_value,s.removed_id,s.removed_value};
}
int main(int argc,char **argv) {
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 if(!pin(2)) return 2;
 int device=open("/dev/entry-object-write",O_RDWR); if(device<0) return 3;
 bpf_object *base=nullptr; int target=-1,map=-1;
 if(compiled) {
  base=load("/component.o","base"); if(!base) return 4;
  target=bpf_program__fd(bpf_object__next_program(base,nullptr));
  auto *m=bpf_object__next_map(base,nullptr); while(m && bpf_map__value_size(m)!=sizeof(answer)) m=bpf_object__next_map(base,m);
  if(!m) return 5; map=bpf_map__fd(m); if(!machine(target,"base")) return 6;
 }
 auto invoke=[&](unsigned operation,__u64 delta=0,unsigned pause=0) {
  if(compiled) {
   unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=operation; ctx.priority=pause; ctx.cb[0]=delta; ctx.cb[1]=delta>>32;
   bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
   return bpf_prog_test_run_opts(target,&opts)==0 && opts.retval==0;
  }
  request r={delta,operation,pause}; return ioctl(device,WRITE_RUN,&r)==0;
 };
 auto observe=[&](observation &o,bool sample=true) {
  if(sample && !invoke(ED_SAMPLE)) return false;
  if(ioctl(device,WRITE_OBSERVE,&o)) return false;
  if(compiled) { unsigned key=0; if(bpf_map_lookup_elem(map,&key,&o.data)) return false; } return true;
 };
 printf("mode,policy,trial,waiting_delta,fresh_delta,waiting_id,waiting_before,waiting_after,waiting_first,waiting_second,waiting_generation,fresh_id,fresh_before,fresh_after,fresh_first,fresh_second,fresh_generation,copied_value,removed_value,published_after_waiting,published_final,logical_final,omitted_delta,calls,helper_calls,errors,timeouts\n");
 std::ofstream stages("/output/stages.csv"),links("/output/bindings.csv");
 stages<<"mode,policy,trial,phase,caller_done,gate,attempts,admitted,calls,helper_calls,local_errors,object_errors,seen_gate,cas_observed,cas_attempts,denied,close_calls,open_calls,open_errors,before,after,selected_id,first,second,new_a,new_b,acquires,current_id,current_value,copied_value,removed_id,removed_value,timeouts\n";
 links<<"mode,policy,trial,a_attach,b_attach,a_close,b_close\n";
 unsigned failures=0; const __u64 deltas[]={1,3,7,19};
 for(unsigned policy=0;policy<3;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *mode=compiled?"compiled":"native",*label=policy==0?"no_publication":policy==1?"permit_count_only":"join_caller_first";
  bool publication=policy!=0,joined=policy==2; __u64 delta=deltas[trial%4],fresh_delta=delta+2;
  bpf_object *a=nullptr,*b=nullptr; bpf_link *al=nullptr,*bl=nullptr; int aa=0,ba=0,ac=0,bc=0;
  if(compiled) {
   if(publication) {
    std::string suffix=std::to_string(policy)+"-"+std::to_string(trial);
    a=load("/candidate-a.o","a-"+suffix,target,"version_a",map); b=load("/candidate-b.o","b-"+suffix,target,"version_b",map);
    if(!a || !b) return 7;
    if(!machine(bpf_program__fd(bpf_object__next_program(a,nullptr)),"a-"+suffix) || !machine(bpf_program__fd(bpf_object__next_program(b,nullptr)),"b-"+suffix)) return 6;
   }
   unsigned key=0; answer zero={}; if(bpf_map_update_elem(map,&key,&zero,BPF_ANY)) return 8;
  } else if(ioctl(device,WRITE_BIND,0) || ioctl(device,WRITE_RESET)) return 8;
  if(ioctl(device,WRITE_ARM) || !invoke(ED_INIT)) return 9;
  std::atomic<bool> done{false}; int worker_error=-1;
  std::thread worker([&] { if(pin(0)) worker_error=invoke(ED_CALL,delta,1)?0:-1; done.store(true); });
  auto finish=[&] { if(worker.joinable()) { ioctl(device,WRITE_RELEASE); worker.join(); } return worker_error==0; };
  unsigned ready=0; auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(30);
  while(!ready && std::chrono::steady_clock::now()<deadline) { if(ioctl(device,WRITE_POLL,&ready)) break; std::this_thread::yield(); }
  if(!ready) { finish(); return 10; }
  auto snapshot=[&](const char *phase,observation &o,bool sample=true) {
   if(!observe(o,sample)) return false;
   stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<done.load(); for(auto v:values(o.data)) stages<<','<<v; stages<<','<<o.timeouts<<'\n'; stages.flush(); return true;
  };
  bool bad=false; observation paused={},closed={},published={},reopened={},waiting={},fresh={},cleaned={};
  if(!snapshot("paused",paused)) { finish(); return 11; }
  bad|=done.load() || paused.data.gate || paused.data.calls || paused.data.acquires!=1 || paused.data.current_value!=ED_INITIAL || paused.timeouts;
  if(joined && !finish()) return 12;
  if(publication && !invoke(ED_CLOSE)) { finish(); return 12; }
  if(!snapshot("before_publication",closed)) { finish(); return 11; }
  bad|=closed.data.gate!=(publication?ED_CLOSED:0) || done.load()!=joined || closed.data.current_value!=ED_INITIAL+(joined?delta:0) || closed.data.calls!=unsigned(joined);
  if(publication) {
   if(!invoke(ED_COPY)) { finish(); return 13; }
   if(compiled) { aa=attach(a,target,"version_a",&al); ba=attach(b,target,"version_b",&bl); if(aa || ba) { finish(); return 14; } }
   else if(ioctl(device,WRITE_BIND,1)) { finish(); return 14; }
  }
  if(!snapshot("after_publication",published)) { finish(); return 11; }
  bad|=published.data.copied_value!=ED_INITIAL+(joined?delta:0) || published.data.current_value!=ED_INITIAL+(joined?delta:0) || published.data.current_id!=unsigned(publication) || published.data.removed_value!=(publication?ED_INITIAL+(joined?delta:0):0);
  if(publication && !invoke(ED_OPEN)) { finish(); return 15; }
  if(!snapshot("before_release",reopened)) { finish(); return 11; }
  bad|=reopened.data.gate || done.load()!=joined || reopened.timeouts;
  if(!finish() || !snapshot("waiting_returned",waiting)) return 16;
  const auto &w=waiting.data; unsigned waiting_generation=policy==1;
  bad|=w.before!=ED_INITIAL || w.after!=ED_INITIAL+delta || w.selected_id || w.first!=helper_value(w.after,waiting_generation) || w.second!=helper_value(w.after+1,waiting_generation) || w.calls!=1 || w.helper_calls!=2 || w.acquires!=1 || w.admitted!=1 || w.attempts!=1 || w.gate || w.denied || w.local_errors || w.object_errors || w.cas_observed || w.seen_gate || waiting.timeouts;
  bad|=w.current_value!=ED_INITIAL+(policy==1?0:delta);
  if(!invoke(ED_CALL,fresh_delta) || !snapshot("fresh_returned",fresh)) return 17;
  const auto &f=fresh.data; __u64 fresh_before=ED_INITIAL+(policy==1?0:delta),logical=ED_INITIAL+delta+fresh_delta;
  bad|=f.before!=fresh_before || f.after!=fresh_before+fresh_delta || f.selected_id!=unsigned(publication) || f.current_value!=f.after || f.first!=helper_value(f.after,publication) || f.second!=helper_value(f.after+1,publication) || f.calls!=2 || f.helper_calls!=4 || f.acquires!=2 || f.admitted!=2 || f.attempts!=2 || f.new_a!=unsigned(waiting_generation)+unsigned(publication) || f.new_b!=f.new_a || f.gate || f.denied || f.local_errors || f.object_errors || f.close_calls!=unsigned(publication) || f.open_calls!=unsigned(publication) || f.open_errors || f.cas_attempts!=2 || fresh.timeouts;
  if(!invoke(ED_CLEANUP) || !snapshot("cleaned",cleaned,false)) return 18;
  bad|=cleaned.data.object_errors;
  failures+=bad;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={delta,fresh_delta,w.selected_id,w.before,w.after,w.first,w.second,waiting_generation,f.selected_id,f.before,f.after,f.first,f.second,publication,f.copied_value,f.removed_value,w.current_value,f.current_value,logical,logical-f.current_value,f.calls,f.helper_calls,bad,fresh.timeouts};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  if(compiled && publication) { ac=bpf_link__destroy(al); bc=bpf_link__destroy(bl); if(ac || bc) return 19; }
  links<<mode<<','<<label<<','<<trial<<','; if(compiled && publication) links<<aa<<','<<ba<<','<<ac<<','<<bc; else links<<",,,"; links<<'\n'; links.flush();
  if(a) bpf_object__close(a); if(b) bpf_object__close(b);
 }
 bpf_prog_info info={}; __u32 size=sizeof(info);
 if(compiled && bpf_prog_get_info_by_fd(target,&info,&size)) return 21;
 failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(base) bpf_object__close(base); close(device); return failures?20:0;
}
