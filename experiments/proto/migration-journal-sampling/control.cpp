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

extern "C" __u64 native_step(shared_state *, journal_state *, hold_control *, observations *, unsigned, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o);
 for(const char *record:{"shared_state","journal_state","hold_control","observations"}) {
  int id=btf__find_by_name_kind(b,record,BTF_KIND_STRUCT); if(id<=0) return false;
  auto *t=btf__type_by_id(b,id); auto *members=btf_members(t);
  for(unsigned i=0;i<btf_vlen(t);i++) layouts<<name<<','<<record<<','<<btf__name_by_offset(b,members[i].name_off)<<','<<t->size<<','<<btf_member_bit_offset(t,i)/8<<','<<btf__resolve_size(b,members[i].type)<<'\n';
 }
 layouts.flush(); return true;
}

static bpf_object *load(const std::string &name) {
 static char log[2<<20]; log[0]=0;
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
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 const char *mode=compiled?"compiled":"native";
 layouts.open("/output/layouts.csv"); layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv"),reports("/output/reports.csv");
 maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,word0,word1,sum,calls,version,saved_counter,saved_valid,ownership,reached,release,done,timeouts,caller_done\n";
 reports<<"mode,policy,trial,actor,operation,execution_cpu,returned,version_seen,claim_previous,claim_won,claims,prefix_calls,prefix_stores,prefix_failures,store_claim_previous,abort_calls,abort_rejected,abort_word_previous,undo_valid_seen,undo_value,undo_applied,release_calls,reads,deferred,read_value,read_return,writes,write_before,write_return,owned_word,compared_word,undo_claim_won\n";
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,following_delta,bias,original_return,first_prefix_return,held_counter,held_ownership,held_valid,held_caller_done,first_recovery_return,first_recovery_undo_applied,after_read_value,after_read_return,following_write_before,following_write_return,second_prefix_return,reuse_saved_counter,reuse_ownership,reuse_valid,reuse_caller_done,delayed_return,delayed_owned_word,delayed_compared_word,delayed_word_previous,delayed_claim_won,delayed_undo_value,delayed_undo_applied,delayed_rejected,returned_counter,returned_ownership,returned_valid,returned_tag,second_recovery_return,second_recovery_undo_applied,final_read_value,final_read_return,final_counter,final_marker,final_sum,final_calls,final_tag,saved_counter,saved_valid,ownership,claims,prefix_calls,prefix_stores,prefix_failures,abort_calls,abort_rejected,undo_applied,release_calls,reader_calls,deferred,writer_calls,reached,release,done,timeouts,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0; const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","journal_before_attempt","attempt_before_journal","return_before_reuse"};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next=delta+2,bias=delta+13;
  shared_state storage={initial,marker,0,0,ORIGINAL}; journal_state log={0,0,ATTEMPT_UNIT}; hold_control held={}; observations result[2]={};
  std::atomic<unsigned> entries{0}; std::atomic<bool> caller_done{true};
  bpf_object *base=nullptr; int target=-1,state=-1,journal=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial); base=load(name); if(!base) return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); journal=bpf_map__fd(bpf_object__find_map_by_name(base,"journal")); hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned key=0; if(bpf_map_update_elem(state,&key,&storage,BPF_ANY) || bpf_map_update_elem(journal,&key,&log,BPF_ANY) || !machine(target,name)) return 4;
   describe_map(state,name,"state",maps); describe_map(journal,name,"journal",maps); describe_map(hold,name,"hold",maps); describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0) {
   unsigned cpu=actor?1:2; if(!pin(cpu)) return false; entries.fetch_add(1);
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=op; ctx.cb[0]=arg; ctx.cb[2]=actor;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result[actor],actor)) return false;
   } else {
    auto &r=result[actor]; r.operation=op; r.execution_cpu=sched_getcpu(); r.returned=native_step(&storage,&log,&held,&r,op,arg);
   }
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg=0) { bool okay=false; std::thread t([&]{okay=invoke(1,op,arg);}); t.join(); return okay; };
  auto refresh=[&]() { return !compiled || (read_map(state,&storage) && read_map(journal,&log) && read_map(hold,&held)); };
  auto word=[](__u64 *p) { return __atomic_load_n(p,__ATOMIC_SEQ_CST); };
  auto snapshot=[&](const char *phase) {
   if(!refresh()) return false; stages<<mode<<','<<label<<','<<trial<<','<<phase;
   for(auto v:{word(&storage.word0),word(&storage.word1),word(&storage.sum),word(&storage.calls),word(&storage.version),word(&log.saved_counter),word(&log.saved_valid),word(&log.ownership),word(&held.reached),word(&held.release),word(&held.done),word(&held.timeouts),__u64(caller_done.load())}) stages<<','<<v;
   stages<<'\n'; stages.flush(); return true;
  };
  bool worker_ok=true;std::thread worker;
  auto finish=[&]() { if(worker.joinable()) { bool released=visitor(RELEASE,1);worker.join();return released && worker_ok; } return true; };
  auto wait_claim=[&]() {
   auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
   while(std::chrono::steady_clock::now()<deadline) { if(!refresh()) return false;if(word(&held.reached)==1 && !word(&held.done) && !caller_done.load()) return true;std::this_thread::yield(); }
   return false;
  };
  if(!snapshot("initialized") || !invoke(0,WRITE,delta) || !snapshot("original_returned")) return 5;
  __u64 original=result[0].returned,first_prefix=0;
  if(policy && !invoke(0,CLAIM)) return 6;
  if(!snapshot("first_claimed")) return 6;
  if(policy) { if(!invoke(0,PREFIX)) return 7;first_prefix=result[0].returned; }
  if(!snapshot("first_prefix_returned")) return 7;
  unsigned flags=policy==2?OWNERSHIP_FIRST:0;
  if(policy) {
   caller_done.store(false);if(!pin(0)) return 8;
   worker=std::thread([&]{worker_ok=invoke(0,ABORT,flags|HOLD_BETWEEN_SAMPLES);caller_done.store(true);});
   if(!wait_claim()) {finish();return 9;}
  }
  if(!snapshot("undo_held")) {finish();return 10;}
  __u64 held_counter=word(&storage.word0),held_word=word(&log.ownership),held_valid=word(&log.saved_valid),held_done=caller_done.load();
  observations first_recovery={},after={},following={};__u64 second_prefix=0;
  if(policy==3 && !finish()) return 11;
  if(policy) { if(!visitor(ABORT,OWNERSHIP_FIRST)) {finish();return 11;}first_recovery=result[1]; }
  if(!snapshot("first_recovered")) {finish();return 10;}
  if(!visitor(READ,bias)) {finish();return 11;}after=result[1];
  if(!visitor(WRITE,next)) {finish();return 11;}following=result[1];
  if(!snapshot("normal_access")) {finish();return 10;}
  if(policy && !visitor(CLAIM)) {finish();return 11;}
  if(!snapshot("second_claimed")) {finish();return 10;}
  if(policy) { if(!visitor(PREFIX)) {finish();return 11;}second_prefix=result[1].returned; }
  if(!snapshot("second_prefix_returned")) {finish();return 10;}
  __u64 reuse_counter=word(&log.saved_counter),reuse_word=word(&log.ownership),reuse_valid=word(&log.saved_valid),reuse_done=caller_done.load();
  if(!finish()) return 12;
  __u64 delayed_return=policy?result[0].returned:0;
  if(!snapshot("delayed_returned")) return 10;
  __u64 returned_counter=word(&storage.word0),returned_word=word(&log.ownership),returned_valid=word(&log.saved_valid),returned_tag=word(&storage.version);
  __u64 undo_before=result[1].undo_applied,second_recovery_return=0,second_recovery_applied=0;
  if(policy) { if(!visitor(ABORT,OWNERSHIP_FIRST)) return 13;second_recovery_return=result[1].returned;second_recovery_applied=result[1].undo_applied-undo_before; }
  if(!snapshot("second_recovered") || !visitor(READ,bias) || !snapshot("final_access")) return 14;
  if(compiled && (!read_map(report,&result[0],0) || !read_map(report,&result[1],1))) return 15;
  auto &owner=result[0];auto &reader=result[1];__u64 c1=initial+delta,c2=c1+next,final=policy==1?c1:c2;
  bool bad=original!=c1 || first_prefix!=(policy?5u:0) || held_counter!=(policy?marker:c1) || held_word!=(policy?22u:16u) || held_valid!=unsigned(policy!=0) || held_done!=__u64(!policy);
  bad|=first_recovery.returned!=unsigned(policy==1 || policy==2) || first_recovery.undo_applied!=unsigned(policy==1 || policy==2) || after.read_value!=c1 || after.read_return!=c1+bias || following.write_before!=c1 || following.write_return!=c2;
  bad|=second_prefix!=(policy?5u:0) || reuse_counter!=(policy?c2:0) || reuse_word!=(policy?38u:16u) || reuse_valid!=unsigned(policy!=0) || reuse_done!=unsigned(policy==0 || policy==3);
  bad|=delayed_return!=(policy==2?125u:policy?1u:0) || owner.owned_word!=(policy==1?38u:policy?22u:0) || owner.compared_word!=(policy==1?38u:policy?22u:0) || owner.abort_word_previous!=(policy==1 || policy==2?38u:policy?22u:0) || owner.undo_claim_won!=unsigned(policy==1 || policy==3) || owner.undo_value!=(policy==2?c2:policy?c1:0) || owner.undo_applied!=unsigned(policy==1 || policy==3) || owner.abort_rejected!=unsigned(policy==2);
  bad|=returned_counter!=(policy==1?c1:policy?marker:c2) || returned_word!=(policy==1?48u:policy?38u:16u) || returned_valid!=unsigned(policy==2 || policy==3) || returned_tag!=unsigned(policy==2 || policy==3);
  bad|=second_recovery_return!=unsigned(policy==2 || policy==3) || second_recovery_applied!=unsigned(policy==2 || policy==3) || reader.read_value!=final || reader.read_return!=final+bias || storage.word0!=final || storage.word1!=marker || storage.sum!=c1+c2 || storage.calls!=2 || storage.version || log.saved_counter!=(policy?c2:0) || log.saved_valid || log.ownership!=(policy?48u:16u);
  bad|=owner.claims+reader.claims!=(policy?2u:0) || owner.prefix_calls+reader.prefix_calls!=(policy?2u:0) || owner.prefix_stores+reader.prefix_stores!=(policy?2u:0) || owner.prefix_failures+reader.prefix_failures!=(policy?2u:0) || owner.abort_calls+reader.abort_calls!=(policy?3u:0) || owner.undo_applied+reader.undo_applied!=(policy?2u:0) || reader.release_calls!=unsigned(policy!=0) || reader.reads!=2 || reader.deferred || owner.writes+reader.writes!=2 || held.reached!=unsigned(policy!=0) || held.release!=unsigned(policy!=0) || held.done!=unsigned(policy!=0) || held.timeouts || entries.load()!=(policy?12u:4u);
  failures+=bad;total_entries+=entries.load();printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,next,bias,original,first_prefix,held_counter,held_word,held_valid,held_done,first_recovery.returned,first_recovery.undo_applied,after.read_value,after.read_return,following.write_before,following.write_return,second_prefix,reuse_counter,reuse_word,reuse_valid,reuse_done,delayed_return,owner.owned_word,owner.compared_word,owner.abort_word_previous,owner.undo_claim_won,owner.undo_value,owner.undo_applied,owner.abort_rejected,returned_counter,returned_word,returned_valid,returned_tag,second_recovery_return,second_recovery_applied,reader.read_value,reader.read_return,storage.word0,storage.word1,storage.sum,storage.calls,storage.version,log.saved_counter,log.saved_valid,log.ownership,owner.claims+reader.claims,owner.prefix_calls+reader.prefix_calls,owner.prefix_stores+reader.prefix_stores,owner.prefix_failures+reader.prefix_failures,owner.abort_calls+reader.abort_calls,owner.abort_rejected+reader.abort_rejected,owner.undo_applied+reader.undo_applied,reader.release_calls,reader.reads,reader.deferred,owner.writes+reader.writes,held.reached,held.release,held.done,held.timeouts,entries.load(),bad};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  for(unsigned actor=0;actor<2;actor++) {
   auto &r=result[actor];reports<<mode<<','<<label<<','<<trial<<','<<actor;
   for(auto v:{r.operation,r.execution_cpu,r.returned,r.version_seen,r.claim_previous,r.claim_won,r.claims,r.prefix_calls,r.prefix_stores,r.prefix_failures,r.store_claim_previous,r.abort_calls,r.abort_rejected,r.abort_word_previous,r.undo_valid_seen,r.undo_value,r.undo_applied,r.release_calls,r.reads,r.deferred,r.read_value,r.read_return,r.writes,r.write_before,r.write_return,r.owned_word,r.compared_word,r.undo_claim_won}) reports<<','<<v;
   reports<<'\n';
  }
  reports.flush();
  if(compiled) { bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 16;recursion+=info.recursion_misses;bpf_object__close(base); }
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';return failures||recursion?17:0;
}
