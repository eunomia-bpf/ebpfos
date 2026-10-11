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

extern "C" __u64 native_step(shared_state *, continuation *, hold_control *, observations *, unsigned, __u64, __u64, unsigned);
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
 out<<name<<','<<kind<<','<<info.id<<','<<info.type<<','<<info.key_size<<','<<info.value_size<<','<<info.max_entries<<','<<info.map_flags<<'\n'; out.flush();
}

static int native_binding=-1,native_payload=-1;
static continuation native_pool[2];
static std::atomic<unsigned> adapter_errors{0};
// Native entries retain pointers into shared C slots. Maps record the same
// publications and claims for guest snapshots; no detached entry copy is used.
extern "C" long record_publish(unsigned key,const continuation *c,__u64 flags) {
 if(key>=2)return -E2BIG;
 if(bpf_map_update_elem(native_payload,&key,c,BPF_ANY))return -errno;
 __atomic_store_n(&native_pool[key].offset,c->offset,__ATOMIC_SEQ_CST);
 __atomic_store_n(&native_pool[key].delta,c->delta,__ATOMIC_SEQ_CST);
 __atomic_store_n(&native_pool[key].active,c->active,__ATOMIC_SEQ_CST);
 unsigned binding_key=flags?1:0;return bpf_map_update_elem(native_binding,&binding_key,&key,flags)?-errno:0;
}
extern "C" long record_restore(unsigned key,const continuation *c,__u64 flags) {
 if(key>=2)return -E2BIG;
 if(bpf_map_update_elem(native_payload,&key,c,flags))return -errno;
 __atomic_store_n(&native_pool[key].offset,c->offset,__ATOMIC_SEQ_CST);
 __atomic_store_n(&native_pool[key].delta,c->delta,__ATOMIC_SEQ_CST);
 __atomic_store_n(&native_pool[key].active,c->active,__ATOMIC_SEQ_CST);return 0;
}
extern "C" void record_claim(unsigned key,const continuation *c) {if(bpf_map_update_elem(native_payload,&key,c,BPF_ANY))adapter_errors.fetch_add(1);}
static void fields(std::ostream &out,const observations &o) {
 for(auto v:{o.operation,o.execution_cpu,o.entry_slot,o.returned,o.previous,o.acquired,o.released,o.deferred,o.writes,o.remaining_previous,o.selected_offset,o.observed_delta,o.count_release_previous,o.enrolled,o.enrollment_previous,o.active_observed,o.published,o.publication_attempted,o.cleanup_previous,o.cleanup_remaining,o.publication_slot,o.payload_claim_previous,o.payload_claimed,o.restore_refused})out<<','<<v;
 out<<','<<o.restoration_attempted<<','<<o.payload_release_previous<<','<<o.payload_released<<','<<o.restoration_status<<','<<o.map_status;
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 const char *mode=compiled?"compiled":"native";
 const char *labels[]={"ignore_restore_failure","retain_claim_on_failure","successful_restore"};
 const char *report_header="operation,execution_cpu,entry_slot,returned,previous,acquired,released,deferred,writes,remaining_previous,selected_offset,observed_delta,count_release_previous,enrolled,enrollment_previous,active_observed,published,publication_attempted,cleanup_previous,cleanup_remaining,publication_slot,payload_claim_previous,payload_claimed,restore_refused,restoration_attempted,payload_release_previous,payload_released,restoration_status,map_status";
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv"),reports("/output/reports.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries,map_flags\n";
 stages<<"mode,policy,trial,phase,executed,key,arg,flags,"<<report_header<<",word0,word1,version,remaining,reservation_active,binding_present,bound_slot,spare_binding_present,spare_slot,offset0,delta0,active0,offset1,delta1,active1,reached,release,done,timeouts,producer_done\n";
 reports<<"mode,policy,trial,actor,"<<report_header<<'\n';
 printf("mode,policy,trial,initial_counter,initial_marker,parent_delta,accepted_delta,prepared_delta,bias,parent_return,during_return,during_previous,during_writes,producer_return,map_status,payload_claim_previous,payload_claimed,restoration_attempted,restoration_status,restore_refused,payload_release_previous,payload_released,cleanup_previous,cleanup_remaining,cleanup_released,after_return,after_previous,after_observed_delta,after_writes,after_remaining_previous,after_released,before_cleanup_copy,final_copy,replay_return,replay_previous,replay_writes,final_counter,final_marker,final_version,final_remaining,final_active,final_read,reservations,releases,source_entries,errors\n");
 unsigned failures=0,total=0,recursion=0;
 for(unsigned policy=0;policy<3;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),bias=delta+13;
  shared_state s={initial,marker,0,0,0};continuation c[2]={};bool binding_present=false,spare_present=false;unsigned bound_slot=2,spare_slot=2;for(auto &v:native_pool)v={};hold_control h={};observations r[2]={};std::atomic<bool> producer_done{false};std::atomic<unsigned> entries{0};unsigned reservations=0,releases=0;
  bpf_object *base=nullptr;int target=-1,state=-1,binding=-1,payload=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));binding=bpf_map__fd(bpf_object__find_map_by_name(base,"binding"));payload=bpf_map__fd(bpf_object__find_map_by_name(base,"payload"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  } else {
   bpf_map_create_opts opts={};opts.sz=sizeof(opts);binding=bpf_map_create(BPF_MAP_TYPE_HASH,"binding",4,4,1,&opts);payload=bpf_map_create(BPF_MAP_TYPE_ARRAY,"payload",4,sizeof(continuation),2,&opts);if(binding<0 || payload<0)return 4;native_binding=binding;native_payload=payload;
  }
  describe_map(binding,"base-"+std::to_string(policy)+"-"+std::to_string(trial),"binding",maps);describe_map(payload,"base-"+std::to_string(policy)+"-"+std::to_string(trial),"payload",maps);
  auto invoke=[&](unsigned actor,unsigned op,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   if(!pin(actor?1:2))return false;entries.fetch_add(1);r[actor]={};
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=actor;ctx.cb[3]=key;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r[actor],actor))return false;
   } else {
    unsigned selected=2;bool exists=read_map(binding,&selected);if(!exists && errno!=ENOENT)return false;if(exists && selected>=2)return false;
    r[actor].operation=op;r[actor].entry_slot=selected;r[actor].execution_cpu=sched_getcpu();r[actor].returned=native_step(&s,exists?&native_pool[selected]:nullptr,&h,&r[actor],op,arg,flags,selected);
   }
   return r[actor].execution_cpu==unsigned(actor?1:2);
  };
  auto refresh=[&]() {
   if(compiled && (!read_map(state,&s) || !read_map(hold,&h)))return false;
   bound_slot=2;binding_present=read_map(binding,&bound_slot);if(!binding_present && errno!=ENOENT)return false;
   spare_slot=2;spare_present=read_map(binding,&spare_slot,1);if(!spare_present && errno!=ENOENT)return false;
   for(unsigned key=0;key<2;key++)if(!read_map(payload,&c[key],key))return false;
   return true;
  };
  auto word=[](__u64 *v) {return __atomic_load_n(v,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase,unsigned op=0,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   if(!refresh())return false;observations o=op?r[1]:observations{};
   stages<<mode<<','<<labels[policy]<<','<<trial<<','<<phase<<','<<bool(op)<<','<<key<<','<<arg<<','<<flags;fields(stages,o);
   for(auto v:{word(&s.word0),word(&s.word1),word(&s.version),word(&s.remaining),word(&s.reservation_active),__u64(binding_present),__u64(bound_slot),__u64(spare_present),__u64(spare_slot),c[0].offset,c[0].delta,c[0].active,c[1].offset,c[1].delta,c[1].active,word(&h.reached),word(&h.release),word(&h.done),word(&h.timeouts),__u64(producer_done.load())})stages<<','<<v;
   stages<<'\n';stages.flush();return true;
  };
  auto action=[&](const char *phase,unsigned op=0,unsigned key=0,__u64 arg=0,__u64 flags=0) {if(op && !invoke(1,op,key,arg,flags))return false;if(op) {reservations+=r[1].acquired;releases+=r[1].released;}return snapshot(phase,op,key,arg,flags);};
  if(!action("initialized") || !action("parent_returned",PARENT,0,delta))return 5;__u64 parent_return=r[1].returned;
  if(!action("closed",CLOSE) || !action("initial_copy",COPY))return 5;
  if(!pin(0))return 5;bool worker_ok=false;
  bool held=true;unsigned destination=0;
  __u64 publication_flags=(policy!=2?FAIL_RESTORE:0)|(policy==1?CHECK_RESTORE:0);
  std::thread worker([&]{worker_ok=invoke(0,ENROLL,0,destination,publication_flags);producer_done.store(true);});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);bool reached=false;
  while(std::chrono::steady_clock::now()<deadline) {
   if(!refresh())break;
   if(held?(word(&h.reached)==1 && !word(&h.done) && !producer_done.load()):producer_done.load()) {reached=true;break;}
   std::this_thread::yield();
  }
  observations release_report={};
  auto finish=[&]() {if(!worker.joinable())return true;bool okay=invoke(1,RELEASE,0,1);release_report=r[1];worker.join();reservations+=r[0].acquired;releases+=r[0].released;return okay && worker_ok;};
  if(!reached || !action("producer_ready")) {finish();return 6;}
  if(!action("before_consume_copy",COPY)) {finish();return 7;}
  if(!action("during_preparation",CONTINUE)) {finish();return 7;}observations accepted=r[1];
  if(!action("before_cleanup_copy",COPY)) {finish();return 7;}__u64 before_cleanup_copy=r[1].returned;
  if(!finish() || !action("producer_returned"))return 8;observations failed=r[0];
  if(!action("after_cleanup",CONTINUE))return 8;observations after=r[1];
  if(!action("final_copy",COPY))return 8;__u64 final_copy=r[1].returned;
  if(!action("replayed_after_copy",CONTINUE))return 8;observations replay=r[1];
  if(!action("final_read",READ,0,bias))return 8;
  bool blocked=policy==1;__u64 consumed_delta=delta+(policy==0?4:2),counter=initial+delta+(blocked?0:consumed_delta);
  __u64 final_counter=s.version==2?s.word1:s.word0,final_marker=s.version==2?s.word0:s.word1;
  bool bad=parent_return!=initial+delta || accepted.returned!=125 || accepted.previous!=2 || accepted.writes || failed.returned!=unsigned(blocked?17:7) || failed.map_status!=-7 || failed.published || failed.payload_claim_previous!=1 || !failed.payload_claimed || !failed.restoration_attempted || failed.restoration_status!=(policy!=2?-17:0) || failed.restore_refused!=unsigned(blocked) || failed.payload_release_previous!=unsigned(blocked?0:2) || failed.payload_released!=unsigned(!blocked) || failed.cleanup_previous!=2 || failed.cleanup_remaining!=1 || failed.released || after.returned!=(blocked?125:counter) || after.previous!=unsigned(blocked?2:1) || after.observed_delta!=(blocked?0:consumed_delta) || after.writes!=unsigned(!blocked) || after.remaining_previous!=unsigned(!blocked) || after.released!=unsigned(!blocked) || before_cleanup_copy!=16 || final_copy!=unsigned(blocked?16:1) || replay.returned!=125 || replay.previous!=unsigned(blocked?2:0) || replay.writes || final_counter!=counter || final_marker!=marker || s.version!=unsigned(blocked?5:2) || s.remaining!=unsigned(blocked) || s.reservation_active!=unsigned(blocked) || !binding_present || bound_slot || spare_present || c[0].active!=unsigned(blocked?2:0) || c[0].delta!=delta+(policy==2?2:4) || c[1].active || h.timeouts || r[1].returned!=(blocked?16:counter+bias) || entries.load()!=12 || reservations!=1 || releases!=unsigned(!blocked) || adapter_errors.load();
  failures+=bad;total+=entries.load();
  std::cout<<mode<<','<<labels[policy]<<','<<trial;
  for(auto v:{initial,marker,delta,delta+2,delta+4,bias,parent_return,accepted.returned,accepted.previous,accepted.writes,failed.returned})std::cout<<','<<v;
  std::cout<<','<<failed.map_status;
  for(auto v:{failed.payload_claim_previous,failed.payload_claimed,failed.restoration_attempted})std::cout<<','<<v;
  std::cout<<','<<failed.restoration_status;
  for(auto v:{failed.restore_refused,failed.payload_release_previous,failed.payload_released,failed.cleanup_previous,failed.cleanup_remaining,failed.released,after.returned,after.previous,after.observed_delta,after.writes,after.remaining_previous,after.released,before_cleanup_copy,final_copy,replay.returned,replay.previous,replay.writes,final_counter,final_marker,s.version,s.remaining,s.reservation_active,r[1].returned,__u64(reservations),__u64(releases),__u64(entries.load()),__u64(bad)})std::cout<<','<<v;
  std::cout<<'\n'<<std::flush;
  unsigned actor=0;for(const auto &o:{r[0],release_report}) {reports<<mode<<','<<labels[policy]<<','<<trial<<','<<actor++;fields(reports,o);reports<<'\n';}reports.flush();
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 9;recursion+=info.recursion_misses;bpf_object__close(base);}else {close(binding);close(payload);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total<<'\n';return failures || recursion?10:0;
}
