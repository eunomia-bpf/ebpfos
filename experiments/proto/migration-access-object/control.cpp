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

extern "C" __u64 native_step(shared_state *, shared_state *, hold_control *, observations *, unsigned, __u64, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o);
 for(const char *record:{"shared_state","hold_control","observations"}) {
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
 if(argc!=2)return 2;
 bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 const char *mode=compiled?"compiled":"native";
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv"),reports("/output/reports.csv");
 maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,object,word0,word1,sum,calls,version,reached,release,done,timeouts,caller_done\n";
 reports<<"mode,policy,trial,actor,operation,execution_cpu,returned,version_seen,claims,claim_previous,claim_won,copies,publish_previous,access_previous,access_won,access_released,write_offset,access_release_previous,selected_version,target_previous,target_reserved,target_release_previous,target_released,target_selected_version,target_offset,outer_first_before,outer_first_return,nested_calls,nested_before,nested_return,writes,write_before,write_return,reads,read_value,read_return,deferred,release_calls\n";
 printf("mode,policy,trial,initial_outer_counter,initial_outer_marker,initial_target_counter,initial_target_marker,outer_delta,nested_delta,following_delta,bias,held_outer_tag,held_target_tag,held_caller_done,early_close_return,early_close_won,early_late_return,early_copy_return,early_target_word0,early_target_word1,early_target_tag,early_outer_tag,early_caller_done,outer_return,outer_first_before,outer_first_return,outer_access_previous,outer_access_won,outer_release_previous,outer_access_released,target_previous,target_reserved,target_release_previous,target_released,target_selected_version,target_offset,nested_calls,nested_before,nested_return,late_close_return,late_close_won,late_writer_return,following_copy_return,before_read_value,before_read_return,following_write_before,following_write_return,final_read_value,final_read_return,final_outer_counter,final_outer_marker,final_outer_sum,final_outer_calls,final_outer_tag,final_target_counter,final_target_marker,final_target_sum,final_target_calls,final_target_tag,claims,copies,writes,reads,deferred,access_releases,releases,reached,release,done,timeouts,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0;const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","borrow_other_object","reserve_target_object","return_before_target_close"};
 for(unsigned policy=0;policy<4;policy++)for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];__u64 outer_initial=20+11*trial,outer_marker=2000+19*trial,initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],nested_delta=delta+2,next=delta+4,bias=delta+13;
  shared_state storage[2]={{outer_initial,outer_marker,0,0,ORIGINAL},{initial,marker,0,0,ORIGINAL}};hold_control held={};observations result[2]={};
  std::atomic<unsigned> entries{0};std::atomic<bool> caller_done{false};
  bpf_object *base=nullptr;int target=-1,state=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   for(unsigned key=0;key<2;key++)if(bpf_map_update_elem(state,&key,&storage[key],BPF_ANY))return 4;
   if(!machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0,__u64 flags=0) {
   unsigned cpu=actor?1:2;if(!pin(cpu))return false;entries.fetch_add(1);
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=actor;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result[actor],actor))return false;
   } else {
    auto &r=result[actor];r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&storage[0],&storage[1],&held,&r,op,arg,flags);
   }
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg=0) {bool okay=false;std::thread t([&]{okay=invoke(1,op,arg);});t.join();return okay;};
  auto refresh=[&]() {return !compiled || (read_map(state,&storage[0],0) && read_map(state,&storage[1],1) && read_map(hold,&held));};
  auto word=[](__u64 *p) {return __atomic_load_n(p,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase) {
   if(!refresh())return false;
   for(unsigned object=0;object<2;object++) {
    auto &s=storage[object];stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<object;
    for(auto v:{word(&s.word0),word(&s.word1),word(&s.sum),word(&s.calls),word(&s.version),word(&held.reached),word(&held.release),word(&held.done),word(&held.timeouts),__u64(caller_done.load())})stages<<','<<v;
    stages<<'\n';
   }
   stages.flush();return true;
  };

  if(!snapshot("initialized") || !pin(0))return 5;
  bool worker_ok=false,reserved=policy==0 || policy==2;
  std::thread worker([&]{worker_ok=invoke(0,OUTER,delta,HOLD_ACCESS|(reserved?RESERVE_TARGET:0));caller_done.store(true);});
  auto finish=[&]() {if(!worker.joinable())return true;bool okay=visitor(RELEASE,1);worker.join();return okay && worker_ok;};
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);bool reached=false;
  while(std::chrono::steady_clock::now()<deadline) {if(!refresh())break;if(word(&held.reached)==1 && !word(&held.done) && !caller_done.load()) {reached=true;break;}std::this_thread::yield();}
  if(!reached || !snapshot("outer_held")) {finish();return 6;}
  __u64 held_outer=word(&storage[0].version),held_target=word(&storage[1].version),held_done=caller_done.load();observations early={},late={},early_writer={},late_writer={},before={},following={};__u64 early_copy=0,later_copy=0;
  if(policy==1 || policy==2) {if(!visitor(CLOSE)) {finish();return 7;}early=result[1];}
  if(!snapshot("early_closed")) {finish();return 8;}
  if(policy==1 || policy==2) {if(!visitor(WRITE,99)) {finish();return 9;}early_writer=result[1];}
  if(!snapshot("early_late_call")) {finish();return 8;}
  if(policy==1 || policy==2) {if(!visitor(COPY)) {finish();return 10;}early_copy=result[1].returned;}
  if(!snapshot("early_copy")) {finish();return 8;}
  __u64 early0=word(&storage[1].word0),early1=word(&storage[1].word1),early_tag=word(&storage[1].version),early_outer=word(&storage[0].version),early_done=caller_done.load();
  if(!finish() || !snapshot("outer_returned"))return 11;
  if(policy==3) {if(!visitor(CLOSE))return 12;late=result[1];}
  if(!snapshot("late_closed"))return 8;
  if(policy==3) {if(!visitor(WRITE,99))return 13;late_writer=result[1];}
  if(!snapshot("late_call"))return 8;
  if(policy==2 || policy==3) {if(!visitor(COPY))return 14;later_copy=result[1].returned;}
  if(!snapshot("copy_finished") || !visitor(READ,bias) || !snapshot("following_read"))return 15;
  before=result[1];if(!visitor(WRITE,next) || !snapshot("following_write"))return 16;following=result[1];
  if(!visitor(READ,bias) || !snapshot("final_read"))return 17;
  if(compiled && (!read_map(report,&result[0],0) || !read_map(report,&result[1],1)))return 18;
  auto &owner=result[0];auto &reader=result[1];auto &a=storage[0];auto &b=storage[1];bool wrong=policy==1;__u64 a1=outer_initial+delta,b1=initial+nested_delta,nested_value=wrong?marker+nested_delta:b1,final=(wrong?initial:b1)+next;
  __u64 final_counter=policy?b.word1:b.word0,final_marker=policy?b.word0:b.word1;
  bool bad=held_outer!=4 || held_target!=__u64(reserved?4:0) || held_done || early.returned!=__u64(policy==2?4:0) || early.claim_won!=unsigned(policy==1 || policy==2) || early_writer.returned!=__u64(policy==1 || policy==2?16:0) || early_copy!=__u64(wrong?1:policy==2?16:0);
  bad|=early0!=(wrong?marker:initial) || early1!=(wrong?initial:marker) || early_tag!=__u64(wrong?2:policy==2?5:reserved?4:0) || early_outer!=4 || early_done;
  bad|=owner.returned!=nested_value || owner.outer_first_before!=outer_initial || owner.outer_first_return!=a1 || owner.access_previous || owner.access_won!=1 || owner.access_release_previous!=4 || owner.access_released!=1;
  bad|=owner.target_previous || owner.target_reserved!=unsigned(reserved) || owner.target_release_previous!=__u64(policy==2?5:policy==0?4:0) || owner.target_released!=unsigned(reserved) || owner.target_selected_version || owner.target_offset || owner.nested_calls!=1 || owner.nested_before!=(wrong?marker:initial) || owner.nested_return!=nested_value;
  bad|=late.returned || late.claim_won!=unsigned(policy==3) || late_writer.returned!=__u64(policy==3?16:0) || later_copy!=unsigned(policy==2 || policy==3);
  bad|=before.read_value!=(wrong?initial:b1) || before.read_return!=(wrong?initial:b1)+bias || following.write_before!=(wrong?initial:b1) || following.write_return!=final || reader.read_value!=final || reader.read_return!=final+bias;
  bad|=a.word0!=a1 || a.word1!=outer_marker || a.sum!=a1 || a.calls!=1 || a.version || final_counter!=final || final_marker!=(wrong?marker+nested_delta:marker) || b.sum!=nested_value+final || b.calls!=2 || b.version!=__u64(policy?2:0);
  bad|=reader.claims!=unsigned(policy!=0) || reader.copies!=unsigned(policy!=0) || owner.writes+reader.writes!=3 || reader.reads!=2 || owner.deferred+reader.deferred!=__u64(policy==2?2:policy?1:0) || owner.access_released+owner.target_released+reader.access_released!=__u64(reserved?3:2) || reader.release_calls!=1 || held.reached!=1 || held.release!=1 || held.done!=1 || held.timeouts || entries.load()!=unsigned(policy==2?9:policy?8:5);
  failures+=bad;total_entries+=entries.load();printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={outer_initial,outer_marker,initial,marker,delta,nested_delta,next,bias,held_outer,held_target,held_done,early.returned,early.claim_won,early_writer.returned,early_copy,early0,early1,early_tag,early_outer,early_done,owner.returned,owner.outer_first_before,owner.outer_first_return,owner.access_previous,owner.access_won,owner.access_release_previous,owner.access_released,owner.target_previous,owner.target_reserved,owner.target_release_previous,owner.target_released,owner.target_selected_version,owner.target_offset,owner.nested_calls,owner.nested_before,owner.nested_return,late.returned,late.claim_won,late_writer.returned,later_copy,before.read_value,before.read_return,following.write_before,following.write_return,reader.read_value,reader.read_return,a.word0,a.word1,a.sum,a.calls,a.version,final_counter,final_marker,b.sum,b.calls,b.version,reader.claims,reader.copies,owner.writes+reader.writes,reader.reads,owner.deferred+reader.deferred,owner.access_released+owner.target_released+reader.access_released,reader.release_calls,held.reached,held.release,held.done,held.timeouts,entries.load(),bad};
  for(unsigned i=0;i<row.size();i++)printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  for(unsigned actor=0;actor<2;actor++) {
   auto &r=result[actor];reports<<mode<<','<<label<<','<<trial<<','<<actor;
   for(auto v:{r.operation,r.execution_cpu,r.returned,r.version_seen,r.claims,r.claim_previous,r.claim_won,r.copies,r.publish_previous,r.access_previous,r.access_won,r.access_released,r.write_offset,r.access_release_previous,r.selected_version,r.target_previous,r.target_reserved,r.target_release_previous,r.target_released,r.target_selected_version,r.target_offset,r.outer_first_before,r.outer_first_return,r.nested_calls,r.nested_before,r.nested_return,r.writes,r.write_before,r.write_return,r.reads,r.read_value,r.read_return,r.deferred,r.release_calls})reports<<','<<v;
   reports<<'\n';
  }
  reports.flush();if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 19;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';return failures||recursion?20:0;
}
