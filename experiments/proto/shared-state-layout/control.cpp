// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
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

extern "C" __u64 native_original(void *, observations *, __u64);
extern "C" __u64 native_compatible(void *, observations *, __u64);
extern "C" __u64 native_reordered(void *, observations *, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o); int id=btf__find_by_name_kind(b,"shared_state",BTF_KIND_STRUCT); if(id<=0) return false;
 auto *t=btf__type_by_id(b,id); auto *members=btf_members(t);
 for(unsigned i=0;i<btf_vlen(t);i++) layouts<<name<<','<<btf__name_by_offset(b,members[i].name_off)<<','<<t->size<<','<<btf_member_bit_offset(t,i)/8<<','<<btf__resolve_size(b,members[i].type)<<'\n';
 layouts.flush(); return btf_vlen(t)==4 && t->size==32;
}
static bpf_object *load(const char *path,const std::string &name,int target=-1,int state=-1,int report=-1) {
 static char log[2<<20]; log[0]=0;
 bpf_object_open_opts opts={}; opts.sz=sizeof(opts); opts.kernel_log_buf=log; opts.kernel_log_size=sizeof(log); opts.kernel_log_level=2;
 auto *o=bpf_object__open_file(path,&opts); if(libbpf_get_error(o)) return nullptr;
 if(!layout(o,name)) { bpf_object__close(o); return nullptr; }
 auto *p=bpf_object__next_program(o,nullptr);
 int attach=target>=0?bpf_program__set_attach_target(p,target,"version_count"):0;
 int sr=state>=0?bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"state"),state):0;
 int rr=report>=0?bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"report"),report):0;
 int error=attach?attach:sr?sr:rr?rr:bpf_object__load(o);
 std::ofstream("/output/"+name+"-verifier.log")<<log;
 std::ofstream("/output/"+name+"-admission.csv")<<"error,attach_target_error,state_reuse_error,report_reuse_error\n"<<error<<','<<attach<<','<<sr<<','<<rr<<'\n';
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
static bool write_map(int fd,const void *value) { unsigned key=0; return bpf_map_update_elem(fd,&key,value,BPF_ANY)==0; }
static bool read_map(int fd,void *value) { unsigned key=0; return bpf_map_lookup_elem(fd,&key,value)==0; }
static __u32 map_id(int fd) { bpf_map_info info={}; __u32 size=sizeof(info); return bpf_map_get_info_by_fd(fd,&info,&size)?0:info.id; }
static wire_state reordered(wire_state s) { return {s.second,s.first,s.sum,s.calls}; }
int main(int argc,char **argv) {
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 if(!pin(2)) return 2;
 layouts.open("/output/layouts.csv"); layouts<<"program,member,record_bytes,offset,member_bytes\n";
 bpf_object *base=nullptr; int target=-1,state=-1,report=-1;
 if(compiled) {
  base=load("/component.o","base"); if(!base) return 3;
  target=bpf_program__fd(bpf_object__next_program(base,nullptr));
  state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
  if(!machine(target,"base")) return 4;
 }
 printf("mode,policy,trial,original_delta,candidate_delta,following_delta,initial_counter,initial_marker,original_return,candidate_before,candidate_return,candidate_counter,candidate_marker,candidate_sum,candidate_calls,original_counter_after_candidate,original_marker_after_candidate,following_before,following_return,final_counter,final_marker,final_sum,final_calls,marker_changed,counter_shortfall,errors\n");
 std::ofstream stages("/output/stages.csv"),bindings("/output/bindings.csv");
 stages<<"mode,policy,trial,phase,original_counter,original_marker,original_sum,original_calls,candidate_counter,candidate_marker,candidate_sum,candidate_calls,before,after,returned,helper_calls,generation\n";
 bindings<<"mode,policy,trial,attach_error,close_error,original_map_id,candidate_map_id,shared_state_map\n";
 unsigned failures=0; const __u64 deltas[]={1,3,7,19};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *mode=compiled?"compiled":"native",*label=policy==0?"no_replacement":policy==1?"compatible_shared":policy==2?"reordered_shared":"reordered_separate";
  bool published=policy!=0,swapped=policy>=2,separate=policy==3;
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next_delta=delta+2,last_delta=delta+4;
  wire_state original={initial,marker,0,0},own={}; observations results={};
  if(compiled && (!write_map(state,&original) || !write_map(report,&results))) return 5;
  bpf_object *candidate=nullptr; bpf_link *link=nullptr; int candidate_map=state,ae=0,ce=0;
  bool bound=false;
  auto invoke=[&](__u64 amount) {
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.cb[0]=amount; ctx.cb[1]=amount>>32;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    return bpf_prog_test_run_opts(target,&opts)==0 && opts.retval==0;
   }
   auto fn=bound?(swapped?native_reordered:native_compatible):native_original;
   results.returned=fn(separate && bound?&own:&original,&results,amount); return true;
  };
  auto snapshot=[&](const char *phase) {
   if(compiled && (!read_map(state,&original) || !read_map(report,&results) || (separate && bound && !read_map(candidate_map,&own)))) return false;
   wire_state selected=separate && candidate?reordered(own):swapped && candidate?reordered(original):original;
   if(!compiled) selected=separate && (bound || candidate_map==-2)?reordered(own):swapped && (bound || candidate_map==-2)?reordered(original):original;
   stages<<mode<<','<<label<<','<<trial<<','<<phase;
   for(auto v:{original.first,original.second,original.sum,original.calls,selected.first,selected.second,selected.sum,selected.calls,results.before,results.after,results.returned,results.helper_calls,results.generation}) stages<<','<<v;
   stages<<'\n'; stages.flush(); return true;
  };
  if(!snapshot("initialized") || !invoke(delta) || !snapshot("original_returned")) return 6;
  __u64 original_return=results.returned;
  if(published) {
   if(compiled) {
    std::string suffix=std::to_string(policy)+"-"+std::to_string(trial);
    candidate=load(swapped?"/reordered.o":"/compatible.o",suffix,target,separate?-1:state,report); if(!candidate) return 7;
    candidate_map=bpf_map__fd(bpf_object__find_map_by_name(candidate,"state"));
    if(!machine(bpf_program__fd(bpf_object__next_program(candidate,nullptr)),suffix)) return 8;
    if(separate) { own=reordered(original); if(!write_map(candidate_map,&own)) return 9; }
    ae=attach(candidate,target,"version_count",&link); if(ae) return 10;
   } else { candidate_map=-2; if(separate) own=reordered(original); }
   bound=true;
  }
  if(!snapshot("candidate_published") || !invoke(next_delta) || !snapshot("candidate_returned")) return 11;
  observations middle=results; wire_state old_middle=original;
  wire_state middle_state=separate?reordered(own):swapped?reordered(original):original;
  if(published) {
   if(compiled) { ce=bpf_link__destroy(link); if(ce) return 12; }
   bound=false;
   if(separate) { original=reordered(own); if(compiled && !write_map(state,&original)) return 13; }
  }
  if(!snapshot("original_restored") || !invoke(last_delta) || !snapshot("following_returned")) return 14;
  __u64 logical=initial+delta+next_delta+last_delta;
  __u64 expected_sum=(initial+delta)+(initial+delta+next_delta)+logical;
  bool bad=original_return!=initial+delta || results.helper_calls!=3 || results.generation || results.returned!=original.first || original.calls!=3;
  bad|=middle.helper_calls!=2 || middle.generation!=unsigned(published) || middle.returned!=middle_state.first || middle_state.calls!=2;
  if(policy==2) bad|=original.first!=initial+delta+last_delta || original.second!=marker+next_delta || middle.before!=marker || original.sum!=(initial+delta)+(marker+next_delta)+(initial+delta+last_delta);
  else bad|=original.first!=logical || original.second!=marker || original.sum!=expected_sum || middle.before!=initial+delta;
  failures+=bad;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={delta,next_delta,last_delta,initial,marker,original_return,middle.before,middle.returned,middle_state.first,middle_state.second,middle_state.sum,middle_state.calls,old_middle.first,old_middle.second,results.before,results.returned,original.first,original.second,original.sum,original.calls,original.second!=marker,logical-original.first,bad};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  bindings<<mode<<','<<label<<','<<trial<<',';
  if(compiled && published) bindings<<ae<<','<<ce<<','<<map_id(state)<<','<<map_id(candidate_map)<<','<<(state>=0 && map_id(state)==map_id(candidate_map)); else bindings<<",,,,";
  bindings<<'\n'; bindings.flush();
  if(candidate) bpf_object__close(candidate);
 }
 bpf_prog_info info={}; __u32 size=sizeof(info);
 if(compiled && bpf_prog_get_info_by_fd(target,&info,&size)) return 15;
 failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(base) bpf_object__close(base); return failures?16:0;
}
