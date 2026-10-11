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
#include <cerrno>
#include "abi.h"

extern "C" __u64 native_step(shared_state *, continuation *, hold_control *, observations *, unsigned, __u64, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o);
 for(const char *record:{"shared_state","continuation","hold_control","observations"}) {
  int id=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT); if(id<=0) return false;
  auto *t=btf__type_by_id(b,id); auto *members=btf_members(t);
  for(unsigned i=0;i<btf_vlen(t);i++) layouts<<name<<','<<record<<','<<btf__name_by_offset(b,members[i].name_off)<<','<<t->size<<','<<btf_member_bit_offset(t,i)/8<<','<<btf__resolve_size(b,members[i].type)<<'\n';
 }
 layouts.flush(); return true;
}

static bpf_object *load(const std::string &name) {
 static char log[16<<20]; log[0]=0;
 bpf_object_open_opts opts={}; opts.sz=sizeof(opts); opts.kernel_log_buf=log; opts.kernel_log_size=sizeof(log); opts.kernel_log_level=2;
 auto *o=bpf_object__open_file("/component.o",&opts); if(libbpf_get_error(o)) return nullptr;
 if(!layout(o,name)) { bpf_object__close(o); return nullptr; }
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
static bool read_map(int fd,void *value,unsigned key=0) { return bpf_map_lookup_elem(fd,&key,value)==0; }
static void describe_map(int fd,const std::string &name,const char *kind,std::ofstream &out) {
 bpf_map_info info={}; __u32 bytes=sizeof(info);
 if(bpf_map_get_info_by_fd(fd,&info,&bytes)) return;
 out<<name<<','<<kind<<','<<info.id<<','<<info.type<<','<<info.key_size<<','<<info.value_size<<','<<info.max_entries<<'\n'; out.flush();
}

int main(int argc,char **argv) {
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 const char *mode=compiled?"compiled":"native";
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv"),reports("/output/reports.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,executed,operation,arg,execution_cpu,returned,previous,acquired,released,deferred,writes,running_claimed,cancel_won,count_release_previous,selected_offset,word0,word1,version,offset,delta,continuation_phase,completed,reached,release,done,timeouts,parent_done,caller_done\n";
 reports<<"mode,policy,trial,actor,operation,execution_cpu,returned,previous,acquired,released,deferred,writes,running_claimed,cancel_won,count_release_previous,selected_offset\n";
 printf("mode,policy,trial,initial_counter,initial_marker,delta,continuation_delta,following_delta,bias,parent_return,continuation_return,continuation_completed,final_counter,final_marker,final_version,final_read,source_entries,errors\n");
 const char *labels[]={"no_cancel","cancel_without_running_claim","claim_running","cancel_before_start"};unsigned errors=0,total=0,recursion=0;
 for(unsigned policy=0;policy<4;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),following=delta+4,bias=delta+13;
  shared_state s={initial,marker,0};continuation c={};hold_control h={};observations r[2]={};bool parent_done=false;std::atomic<bool> caller_done{false};std::atomic<unsigned> entries{0};
  bpf_object *base=nullptr;int target=-1,state=-1,pending=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));pending=bpf_map__fd(bpf_object__find_map_by_name(base,"pending"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(pending,name,"pending",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0,__u64 flags=0) {
   if(!pin(actor?1:2))return false;entries.fetch_add(1);r[actor]={};
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=actor;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r[actor],actor))return false;
   } else {r[actor].operation=op;r[actor].execution_cpu=sched_getcpu();r[actor].returned=native_step(&s,&c,&h,&r[actor],op,arg,flags);}
   return r[actor].execution_cpu==unsigned(actor?1:2);
  };
  auto refresh=[&]() {return !compiled || (read_map(state,&s) && read_map(pending,&c) && read_map(hold,&h));};
  auto word=[](__u64 *p) {return __atomic_load_n(p,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase,unsigned op=0,__u64 arg=0) {
   if(!refresh())return false;observations observation=op?r[1]:observations{};
   stages<<mode<<','<<labels[policy]<<','<<trial<<','<<phase;
   for(auto v:{__u64(bool(op)),__u64(op),arg,observation.execution_cpu,observation.returned,observation.previous,observation.acquired,observation.released,observation.deferred,observation.writes,observation.running_claimed,observation.cancel_won,observation.count_release_previous,observation.selected_offset,word(&s.word0),word(&s.word1),word(&s.version),word(&c.offset),word(&c.delta),word(&c.phase),word(&c.completed),word(&h.reached),word(&h.release),word(&h.done),word(&h.timeouts),__u64(parent_done),__u64(caller_done.load())})stages<<','<<v;
   stages<<'\n';stages.flush();return true;
  };
  auto action=[&](const char *phase,unsigned op=0,__u64 arg=0) {if(op && !invoke(1,op,arg))return false;if(op==PARENT)parent_done=true;return snapshot(phase,op,arg);};
  if(!action("initialized") || !action("parent_returned",PARENT,delta))return 5;parent_done=true;__u64 parent_return=r[1].returned;
  // Record parent return before starting any other entry.
  if(!pin(0))return 5;bool worker_ok=false;std::thread worker;
  if(policy!=3) {
   worker=std::thread([&]{worker_ok=invoke(0,CONTINUE,0,HOLD_ACCESS|(policy==1?0:CLAIM_RUNNING));caller_done.store(true);});
   auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);bool reached=false;
   while(std::chrono::steady_clock::now()<deadline) {if(!refresh())break;if(word(&h.reached)==1 && !word(&h.done) && !caller_done.load()) {reached=true;break;}std::this_thread::yield();}
   if(!reached) {invoke(1,RELEASE,1);worker.join();return 6;}
  }
  auto finish=[&]() {if(!worker.joinable())return true;bool okay=invoke(1,RELEASE,1);worker.join();return okay && worker_ok;};
  if(!action("continuation_held") || !action("closed",policy?CLOSE:0) || !action("cancelled",policy?CANCEL:0) || !action("late_write",policy?WRITE:0,99) || !action("early_copy",policy?COPY:0)) {finish();return 7;}
  if(policy==3) {worker_ok=invoke(0,CONTINUE,0,CLAIM_RUNNING);caller_done.store(true);if(!worker_ok)return 8;}
  if(!finish() || !action("continuation_returned") || !action("copy_finished",policy==2?COPY:0) || !action("following_read",READ,bias) || !action("following_write",WRITE,following) || !action("final_read",READ,bias))return 8;
  if(compiled && !read_map(report,&r[0],0))return 8;
  __u64 expected=initial+delta+((policy==0 || policy==2)?delta+2:0)+following,counter=policy?s.word1:s.word0,final_marker=policy?s.word0:s.word1;
  bool bad=parent_return!=initial+delta || r[0].returned!=(policy==1?marker+delta+2:policy==3?125:initial+2*delta+2) || c.completed!=__u64(policy==0 || policy==2) || counter!=expected || final_marker!=(policy==1?marker+delta+2:marker) || s.version!=__u64(policy?2:0) || r[1].returned!=expected+bias || h.timeouts || entries.load()!=unsigned(policy==0?6:policy==1?10:policy==2?11:9);
  errors+=bad;total+=entries.load();
  printf("%s,%s,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u\n",mode,labels[policy],trial,initial,marker,delta,delta+2,following,bias,parent_return,r[0].returned,c.completed,counter,final_marker,s.version,r[1].returned,entries.load(),unsigned(bad));fflush(stdout);
  for(unsigned actor=0;actor<2;actor++) {auto &o=r[actor];reports<<mode<<','<<labels[policy]<<','<<trial<<','<<actor;for(auto v:{o.operation,o.execution_cpu,o.returned,o.previous,o.acquired,o.released,o.deferred,o.writes,o.running_claimed,o.cancel_won,o.count_release_previous,o.selected_offset})reports<<','<<v;reports<<'\n';}reports.flush();
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 9;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<errors<<','<<recursion<<','<<total<<'\n';return errors || recursion?10:0;
}
