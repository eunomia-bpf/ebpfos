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

extern "C" __u64 native_step(shared_state *, hold_control *, observations *, unsigned, __u64, __u64);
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
 stages<<"mode,policy,trial,phase,word0,word1,sum,calls,version,reached,release,done,timeouts,caller_done\n";
 reports<<"mode,policy,trial,actor,operation,execution_cpu,returned,version_seen,claims,claim_previous,claim_won,copies,publish_previous,access_previous,access_won,access_released,write_offset,retry_attempts,retry_expected,retry_previous,retry_won,reserved_version,selected_version,writes,write_before,write_return,reads,read_value,read_return,deferred,release_calls\n";
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,following_delta,bias,held_tag,held_caller_done,migration_claim_return,migration_claim_won,migration_copy_return,published_word0,published_word1,published_tag,published_caller_done,writer_return,writer_before,writer_offset,writer_tag,writer_access_previous,writer_access_won,writer_access_released,writer_retry_attempts,writer_retry_expected,writer_retry_previous,writer_retry_won,writer_reserved_version,writer_selected_version,before_read_value,before_read_return,following_write_before,following_write_return,final_read_value,final_read_return,final_counter,final_marker,final_sum,final_calls,final_tag,claims,copies,writes,reads,releases,deferred,reached,release,done,timeouts,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0;const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","retry_saved_layout","retry_current_layout"};
 for(unsigned policy=0;policy<3;policy++)for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];__u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next=delta+2,bias=delta+13;
  shared_state storage={initial,marker,0,0,ORIGINAL};hold_control held={};observations result[2]={};
  std::atomic<unsigned> entries{0};std::atomic<bool> caller_done{false};
  bpf_object *base=nullptr;int target=-1,state=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned key=0;if(bpf_map_update_elem(state,&key,&storage,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0,__u64 flags=0) {
   unsigned cpu=actor?1:2;if(!pin(cpu))return false;entries.fetch_add(1);
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=actor;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result[actor],actor))return false;
   }else {auto &r=result[actor];r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&storage,&held,&r,op,arg,flags);}
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg=0,__u64 flags=0) {bool okay=false;std::thread t([&]{okay=invoke(1,op,arg,flags);});t.join();return okay;};
  auto refresh=[&]() {return !compiled || (read_map(state,&storage) && read_map(hold,&held));};
  auto word=[](__u64 *p) {return __atomic_load_n(p,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase) {
   if(!refresh())return false;stages<<mode<<','<<label<<','<<trial<<','<<phase;
   for(auto v:{word(&storage.word0),word(&storage.word1),word(&storage.sum),word(&storage.calls),word(&storage.version),word(&held.reached),word(&held.release),word(&held.done),word(&held.timeouts),__u64(caller_done.load())})stages<<','<<v;
   stages<<'\n';stages.flush();return true;
  };
  if(!snapshot("initialized") || !pin(0))return 5;
  bool worker_ok=false;unsigned flags=RESERVE_ACCESS|HOLD_ACCESS|(policy==1?RETRY_KEEP_LAYOUT:policy==2?RETRY_SELECT_LAYOUT:0);
  std::thread worker([&]{worker_ok=invoke(0,WRITE,delta,flags);caller_done.store(true);});
  auto finish=[&]() {if(!worker.joinable())return true;bool okay=visitor(RELEASE,1);worker.join();return okay && worker_ok;};
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);bool reached=false;
  while(std::chrono::steady_clock::now()<deadline) {if(!refresh())break;if(word(&held.reached)==1 && !word(&held.done) && !caller_done.load()) {reached=true;break;}std::this_thread::yield();}
  if(!reached || !snapshot("access_held")) {finish();return 6;}
  __u64 held_tag=word(&storage.version),held_done=caller_done.load();observations claim={},before={},following={};__u64 copied=0;
  if(policy) {if(!visitor(CLAIM)) {finish();return 7;}claim=result[1];}
  if(!snapshot("migration_claimed")) {finish();return 8;}
  if(policy) {if(!visitor(COPY)) {finish();return 9;}copied=result[1].returned;}
  if(!snapshot("migration_published")) {finish();return 8;}
  __u64 pub0=word(&storage.word0),pub1=word(&storage.word1),pubtag=word(&storage.version),pubdone=caller_done.load();
  if(!finish() || !snapshot("access_returned") || !visitor(READ,bias) || !snapshot("following_read"))return 10;
  before=result[1];if(!visitor(WRITE,next,RESERVE_ACCESS) || !snapshot("following_write"))return 11;following=result[1];
  if(!visitor(READ,bias) || !snapshot("final_read"))return 12;
  if(compiled && (!read_map(report,&result[0],0) || !read_map(report,&result[1],1)))return 13;
  auto &owner=result[0];auto &reader=result[1];bool wrong=policy==1;__u64 c1=initial+delta,final=(wrong?initial:c1)+next;
  __u64 final_counter=policy?storage.word1:storage.word0,final_marker=policy?storage.word0:storage.word1;
  bool bad=held_tag || held_done || claim.returned || claim.claim_won!=unsigned(policy!=0) || copied!=unsigned(policy!=0) || pub0!=(policy?marker:initial) || pub1!=(policy?initial:marker) || pubtag!=(policy?2u:0) || pubdone;
  bad|=owner.returned!=(wrong?marker+delta:c1) || owner.write_before!=(wrong?marker:initial) || owner.write_offset!=(policy==2?8u:0) || owner.version_seen || owner.access_previous!=(policy?2u:0) || owner.access_won!=unsigned(!policy) || owner.access_released!=1;
  bad|=owner.retry_attempts!=unsigned(policy!=0) || owner.retry_expected!=(policy?2u:0) || owner.retry_previous!=(policy?2u:0) || owner.retry_won!=unsigned(policy!=0) || owner.reserved_version!=(policy?2u:0) || owner.selected_version!=(policy==2?2u:0);
  bad|=before.read_value!=(wrong?initial:c1) || before.read_return!=(wrong?initial:c1)+bias || following.write_before!=(wrong?initial:c1) || following.write_return!=final || reader.read_value!=final || reader.read_return!=final+bias;
  bad|=final_counter!=final || final_marker!=(wrong?marker+delta:marker) || storage.sum!=(wrong?marker+delta:c1)+final || storage.calls!=2 || storage.version!=(policy?2u:0);
  bad|=reader.claims!=unsigned(policy!=0) || reader.copies!=unsigned(policy!=0) || owner.writes+reader.writes!=2 || reader.reads!=2 || reader.release_calls!=1 || owner.deferred+reader.deferred || held.reached!=1 || held.release!=1 || held.done!=1 || held.timeouts || entries.load()!=(policy?7u:5u);
  failures+=bad;total_entries+=entries.load();printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,next,bias,held_tag,held_done,claim.returned,claim.claim_won,copied,pub0,pub1,pubtag,pubdone,owner.returned,owner.write_before,owner.write_offset,owner.version_seen,owner.access_previous,owner.access_won,owner.access_released,owner.retry_attempts,owner.retry_expected,owner.retry_previous,owner.retry_won,owner.reserved_version,owner.selected_version,before.read_value,before.read_return,following.write_before,following.write_return,reader.read_value,reader.read_return,final_counter,final_marker,storage.sum,storage.calls,storage.version,reader.claims,reader.copies,owner.writes+reader.writes,reader.reads,reader.release_calls,owner.deferred+reader.deferred,held.reached,held.release,held.done,held.timeouts,entries.load(),bad};
  for(unsigned i=0;i<row.size();i++)printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  for(unsigned actor=0;actor<2;actor++) {
   auto &r=result[actor];reports<<mode<<','<<label<<','<<trial<<','<<actor;
   for(auto v:{r.operation,r.execution_cpu,r.returned,r.version_seen,r.claims,r.claim_previous,r.claim_won,r.copies,r.publish_previous,r.access_previous,r.access_won,r.access_released,r.write_offset,r.retry_attempts,r.retry_expected,r.retry_previous,r.retry_won,r.reserved_version,r.selected_version,r.writes,r.write_before,r.write_return,r.reads,r.read_value,r.read_return,r.deferred,r.release_calls})reports<<','<<v;
   reports<<'\n';
  }
  reports.flush();if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 14;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';return failures||recursion?15:0;
}
