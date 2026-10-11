// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <sys/ioctl.h>
#include <sched.h>
#include <fcntl.h>
#include <unistd.h>
#include <cstdio>
#include <iostream>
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

static int native_pending=-1;
extern "C" long record_publish(unsigned key,const continuation *c) {return bpf_map_update_elem(native_pending,&key,c,BPF_ANY)?-errno:0;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 const char *mode=compiled?"compiled":"native";
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv"),reports("/output/reports.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,executed,operation,key,arg,flags,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,retry_previous,retry_observed,reservation_refused,retry_attempted,map_status,word0,word1,version,remaining,reservation_active,record0_present,offset0,delta0,active0,record1_present,offset1,delta1,active1,record2_present,offset2,delta2,active2,reached,release,done,timeouts,caller_done\n";
 reports<<"mode,policy,trial,actor,operation,execution_cpu,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,retry_previous,retry_observed,reservation_refused,retry_attempted,map_status\n";
 printf("mode,policy,trial,initial_counter,initial_marker,parent_delta,first_delta,held_delta,competing_delta,bias,parent_return,held_submission_return,competing_submission_return,publication_attempted,published,retry_previous,retry_observed,reservation_refused,retry_attempted,first_return,competing_return,held_return,pre_retry_copy_return,post_retry_copy_return,final_copy_return,final_counter,final_marker,final_version,final_remaining,final_active,final_read,reservations,releases,source_entries,errors\n");
 const char *labels[]={"retry_zero","refuse_zero_retry","retry_positive"};unsigned failures=0,total=0,recursion=0;
 for(unsigned policy=0;policy<3;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),bias=delta+13;
  shared_state s={initial,marker,0,0,0};continuation c[3]={};bool present[3]={};hold_control h={};observations r[2]={};std::atomic<bool> caller_done{false};std::atomic<unsigned> entries{0};unsigned reservations=0,releases=0;
  bpf_object *base=nullptr;int target=-1,state=-1,pending=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));pending=bpf_map__fd(bpf_object__find_map_by_name(base,"pending"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  } else {
   bpf_map_create_opts opts={};opts.sz=sizeof(opts);pending=bpf_map_create(BPF_MAP_TYPE_HASH,"pending",4,sizeof(continuation),3,&opts);if(pending<0)return 4;native_pending=pending;
  }
  describe_map(pending,"base-"+std::to_string(policy)+"-"+std::to_string(trial),"pending",maps);
  auto invoke=[&](unsigned actor,unsigned op,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   if(!pin(actor?1:2))return false;entries.fetch_add(1);r[actor]={};
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=actor;ctx.cb[3]=key;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r[actor],actor))return false;
   } else {
    continuation local={};bool exists=read_map(pending,&local,key);if(!exists && errno!=ENOENT)return false;
    r[actor].operation=op;r[actor].execution_cpu=sched_getcpu();r[actor].returned=native_step(&s,exists?&local:nullptr,&h,&r[actor],op,arg,flags);
    // Reflect the native field body's record change in its real kernel map.
    if(op==CONTINUE && exists && bpf_map_update_elem(pending,&key,&local,BPF_ANY))return false;
   }
   return r[actor].execution_cpu==unsigned(actor?1:2);
  };
  auto refresh=[&]() {
   if(compiled && (!read_map(state,&s) || !read_map(hold,&h)))return false;
   for(unsigned key=0;key<3;key++) {c[key]={};int status=bpf_map_lookup_elem(pending,&key,&c[key]);present[key]=!status;if(status && errno!=ENOENT)return false;}
   return true;
  };
  auto word=[](__u64 *v) {return __atomic_load_n(v,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase,unsigned op=0,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   if(!refresh())return false;observations o=op?r[1]:observations{};
   stages<<mode<<','<<labels[policy]<<','<<trial<<','<<phase;
   for(auto v:{__u64(bool(op)),__u64(op),__u64(key),arg,flags,o.execution_cpu,o.returned,o.previous,o.acquired,o.released,o.deferred,o.writes,o.remaining_previous,o.selected_offset,o.count_release_previous,o.enrolled,o.enrollment_previous,o.active_observed,o.published,o.publication_attempted,o.retry_previous,o.retry_observed,o.reservation_refused,o.retry_attempted})stages<<','<<v;
   stages<<','<<o.map_status;
   for(auto v:{word(&s.word0),word(&s.word1),word(&s.version),word(&s.remaining),word(&s.reservation_active),__u64(present[0]),c[0].offset,c[0].delta,c[0].active,__u64(present[1]),c[1].offset,c[1].delta,c[1].active,__u64(present[2]),c[2].offset,c[2].delta,c[2].active,word(&h.reached),word(&h.release),word(&h.done),word(&h.timeouts),__u64(caller_done.load())})stages<<','<<v;
   stages<<'\n';stages.flush();return true;
  };
  auto action=[&](const char *phase,unsigned op=0,unsigned key=0,__u64 arg=0,__u64 flags=0) {if(op && !invoke(1,op,key,arg,flags))return false;if(op) {reservations+=r[1].acquired;releases+=r[1].released;}return snapshot(phase,op,key,arg,flags);};
  if(!action("initialized") || !action("parent_returned",PARENT,0,delta))return 5;__u64 parent_return=r[1].returned;
  if(!action("closed",CLOSE) || !action("initial_copy",COPY))return 5;
  if(!pin(0))return 5;bool worker_ok=false;
  std::thread worker([&]{worker_ok=invoke(0,ENROLL,0,1,HOLD_RESERVATION|(policy?REQUIRE_NONZERO_RETRY:0));caller_done.store(true);});
  auto wait_stage=[&](unsigned stage) {
   auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
   while(std::chrono::steady_clock::now()<deadline) {
    if(!refresh())break;
    if(word(&h.reached)==stage && !word(&h.done) && !caller_done.load())return true;
    std::this_thread::yield();
   }
   return false;
  };
  observations release_report={};
  auto finish=[&]() {if(!worker.joinable())return true;bool okay=invoke(1,RELEASE,0,2);release_report=r[1];worker.join();reservations+=r[0].acquired;releases+=r[0].released;return okay && worker_ok;};
  if(!wait_stage(1) || !action("producer_held")) {finish();return 6;}
  if(!action("competing_submission",ENROLL,0,2)) {finish();return 7;}__u64 competing_submission_return=r[1].returned;
  if(!invoke(1,RELEASE,0,1) || !wait_stage(2) || !snapshot("first_release",RELEASE,0,1) || !action("retry_held")) {finish();return 7;}
  if(!action("competing_continuation",CONTINUE,2)) {finish();return 7;}__u64 competing_return=r[1].returned;
  if(!action("pre_retry_first_continuation",policy==2?0:CONTINUE,0)) {finish();return 7;}__u64 first_return=policy==2?0:r[1].returned;
  if(!action("pre_retry_copy",COPY)) {finish();return 7;}__u64 pre_retry_copy=r[1].returned;
  if(!finish() || !action("producer_returned"))return 8;__u64 held_submission_return=r[0].returned;
  if(!action("post_retry_first_continuation",policy==2?CONTINUE:0,0))return 8;if(policy==2)first_return=r[1].returned;
  if(!action("post_retry_copy",COPY))return 8;__u64 post_retry_copy=r[1].returned;
  if(!action("held_continuation",CONTINUE,1))return 8;__u64 held_return=r[1].returned;
  if(!action("final_copy",COPY))return 8;__u64 final_copy=r[1].returned;
  if(!action("final_read",READ,0,bias))return 8;
  __u64 counter=s.word1,final_marker=s.word0,expected=initial+3*delta+8+(policy==2?delta+4:0);
  bool bad=parent_return!=initial+delta || held_submission_return!=__u64(policy==1?125:(policy==2?2:1)) || competing_submission_return!=2 || r[0].map_status || r[0].published!=__u64(policy!=1) || r[0].publication_attempted!=__u64(policy!=1) || r[0].previous!=2 || r[0].enrollment_previous!=1 || r[0].enrolled!=__u64(policy!=1) || r[0].retry_previous!=__u64(policy==2?1:0) || r[0].retry_observed!=__u64(policy==2?1:0) || r[0].reservation_refused!=1 || r[0].retry_attempted!=__u64(policy!=1) || first_return!=initial+3*delta+8 || competing_return!=initial+2*delta+6 || held_return!=__u64(policy==1?125:(policy==0?marker+delta+4:expected)) || pre_retry_copy!=__u64(policy==2?16:1) || post_retry_copy!=16 || final_copy!=__u64(policy==2?1:16) || counter!=expected || final_marker!=marker+__u64(policy==0?delta+4:0) || s.version!=2 || s.remaining || s.reservation_active || !present[0] || c[0].active || present[1]!=(policy!=1) || c[1].active || !present[2] || c[2].active || h.timeouts || r[1].returned!=expected+bias || entries.load()!=14 || reservations!=1 || releases!=1;
  failures+=bad;total+=entries.load();
  std::cout<<mode<<','<<labels[policy]<<','<<trial;
  for(auto v:{initial,marker,delta,delta+2,delta+4,delta+6,bias,parent_return,held_submission_return,competing_submission_return,r[0].publication_attempted,r[0].published,r[0].retry_previous,r[0].retry_observed,r[0].reservation_refused,r[0].retry_attempted,first_return,competing_return,held_return,pre_retry_copy,post_retry_copy,final_copy,counter,final_marker,s.version,s.remaining,s.reservation_active,r[1].returned,__u64(reservations),__u64(releases),__u64(entries.load()),__u64(bad)})std::cout<<','<<v;
  std::cout<<'\n'<<std::flush;
  unsigned actor=0;for(const auto &o:{r[0],release_report}) {reports<<mode<<','<<labels[policy]<<','<<trial<<','<<actor++;for(auto v:{o.operation,o.execution_cpu,o.returned,o.previous,o.acquired,o.released,o.deferred,o.writes,o.remaining_previous,o.selected_offset,o.count_release_previous,o.enrolled,o.enrollment_previous,o.active_observed,o.published,o.publication_attempted,o.retry_previous,o.retry_observed,o.reservation_refused,o.retry_attempted})reports<<','<<v;reports<<','<<o.map_status<<'\n';}reports.flush();
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 9;recursion+=info.recursion_misses;bpf_object__close(base);}else close(pending);
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total<<'\n';return failures || recursion?10:0;
}
