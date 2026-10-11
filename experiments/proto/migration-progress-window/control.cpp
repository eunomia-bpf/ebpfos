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

extern "C" __u64 native_step(shared_state *, migration_progress *, hold_control *, observations *, unsigned, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o); int id=btf__find_by_name_kind(b,"shared_state",BTF_KIND_STRUCT); if(id<=0) return false;
 auto *t=btf__type_by_id(b,id); auto *members=btf_members(t);
 for(unsigned i=0;i<btf_vlen(t);i++) layouts<<name<<','<<btf__name_by_offset(b,members[i].name_off)<<','<<t->size<<','<<btf_member_bit_offset(t,i)/8<<','<<btf__resolve_size(b,members[i].type)<<'\n';
 layouts.flush(); return btf_vlen(t)==5 && t->size==40;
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
 layouts.open("/output/layouts.csv");layouts<<"program,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv");
 maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,word0,word1,sum,calls,version,saved_counter,progress_phase,claimed,reached,release,done,timeouts,caller_done\n";
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,following_delta,bias,original_return,claim_previous,claim_won,held_word0,held_saved_counter,held_phase,held_caller_done,window_saved_counter,window_phase,window_caller_done,owner_prefix_return,reentry_phase_seen,reentry_return,reentry_applied,reentry_skipped,reentry_cpu,suffix_return,after_read_value,after_read_return,following_write_before,following_write_return,final_read_value,final_read_return,final_counter,final_marker,final_sum,final_calls,final_tag,saved_counter,progress_phase,claimed,claims,prefix_calls,prefix_applied,prefix_skipped,suffix_applied,reader_calls,writer_calls,reached,release,done,timeouts,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0; const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","phase_after_store","reserve_before_store","join_before_reentry"};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];__u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next=delta+2,bias=next+11;
  shared_state storage={initial,marker,0,0,ORIGINAL};migration_progress progress={};hold_control held={};observations result[2]={};std::atomic<unsigned> entries{0};std::atomic<bool> caller_done{true};
  bpf_object *base=nullptr;int target=-1,state=-1,journal=-1,hold=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));journal=bpf_map__fd(bpf_object__find_map_by_name(base,"journal"));hold=bpf_map__fd(bpf_object__find_map_by_name(base,"hold"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned key=0;if(bpf_map_update_elem(state,&key,&storage,BPF_ANY)||!machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(journal,name,"journal",maps);describe_map(hold,name,"hold",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0) {
   unsigned cpu=actor?1:2;if(!pin(cpu))return false;entries.fetch_add(1);
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[2]=actor;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts)||opts.retval||!read_map(report,&result[actor],actor))return false;
   } else {
    auto &r=result[actor];r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&storage,&progress,&held,&r,op,arg);
   }
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg=0) {bool okay=false;std::thread worker([&]{okay=invoke(1,op,arg);});worker.join();return okay;};
  auto refresh=[&]() {
   if(compiled)return read_map(state,&storage)&&read_map(journal,&progress)&&read_map(hold,&held);
   return true;
  };
  auto word=[](__u64 *p){return __atomic_load_n(p,__ATOMIC_SEQ_CST);};
  auto snapshot=[&](const char *phase) {
   if(!refresh())return false;
   stages<<mode<<','<<label<<','<<trial<<','<<phase;
   for(auto v:{word(&storage.word0),word(&storage.word1),word(&storage.sum),word(&storage.calls),word(&storage.version),word(&progress.saved_counter),word(&progress.phase),word(&progress.claimed),word(&held.reached),word(&held.release),word(&held.done),word(&held.timeouts),__u64(caller_done.load())})stages<<','<<v;
   stages<<'\n';stages.flush();return true;
  };
  if(!snapshot("initialized")||!invoke(0,WRITE,delta)||!snapshot("original_returned"))return 5;
  __u64 original=result[0].returned;
  if(policy&&!invoke(0,CLAIM))return 6;
  if(!snapshot("owner_claimed"))return 6;
  unsigned flags=policy==2?RESERVE:0;bool worker_ok=true;std::thread worker;
  auto finish=[&]() {if(worker.joinable()){bool released=visitor(RELEASE);worker.join();return released&&worker_ok;}return true;};
  if(policy) {
   caller_done.store(false);if(!pin(0))return 7;
   worker=std::thread([&]{worker_ok=invoke(0,PREFIX,HOLD|flags);caller_done.store(true);});
   bool reached=false;auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(2);
   while(std::chrono::steady_clock::now()<deadline) {if(!refresh())break;if(word(&held.reached)){reached=true;break;}std::this_thread::yield();}
   if(!reached||word(&held.done)||caller_done.load()){finish();return 8;}
  }
  if(!snapshot("prefix_held")){finish();return 9;}
  __u64 held_word=word(&storage.word0),held_saved=word(&progress.saved_counter),held_phase=word(&progress.phase);bool held_done=caller_done.load();
  observations reentry={};
  if(policy==1||policy==2){if(!visitor(PREFIX,flags)){finish();return 10;}reentry=result[1];}
  if(!snapshot("reentry_window")){finish();return 9;}
  __u64 window_saved=word(&progress.saved_counter),window_phase=word(&progress.phase);bool window_done=caller_done.load();
  if(!finish())return 11;
  __u64 owner_return=policy?result[0].returned:0;
  if(!snapshot("prefix_returned"))return 9;
  if(policy==3){if(!visitor(PREFIX,flags))return 10;reentry=result[1];}
  if(!snapshot("reentry_finished"))return 9;
  __u64 published=0;
  if(policy){if(!invoke(0,SUFFIX))return 12;published=result[0].returned;}
  if(!snapshot("suffix_returned")||!visitor(READ,bias)||!snapshot("after_copy_access"))return 12;
  observations after=result[1];
  if(!invoke(0,WRITE,next)||!snapshot("following_returned"))return 13;
  observations following=result[0];
  if(!visitor(READ,bias)||!snapshot("final_access"))return 13;
  if(compiled&&(!read_map(report,&result[0],0)||!read_map(report,&result[1],1)))return 14;
  __u64 c1=initial+delta,start=policy==1?marker:c1,final=start+next;auto &owner=result[0];auto &reader=result[1];
  bool bad=original!=c1||owner.claim_previous!=0||owner.claim_won!=unsigned(policy!=0)||owner.claims!=unsigned(policy!=0);
  bad|=held_word!=(policy?marker:c1)||held_saved!=(policy?c1:0)||held_phase!=(policy==2?COPYING:0)||held_done!=bool(!policy);
  bad|=window_saved!=(policy==1?marker:policy?c1:0)||window_phase!=(policy==1?PREFIX_DONE:policy==2?COPYING:0)||window_done!=bool(!policy);
  bad|=owner_return!=(policy?start:0)||reentry.phase_seen!=(policy==2?COPYING:policy==3?PREFIX_DONE:0)||reentry.returned!=(policy==1?marker:0)||reentry.prefix_applied!=unsigned(policy==1)||reentry.prefix_skipped!=unsigned(policy>=2)||reentry.execution_cpu!=(policy?1u:0u);
  bad|=published!=unsigned(policy!=0)||after.read_value!=start||after.read_return!=start+bias||after.returned!=after.read_return||following.write_before!=start||following.write_return!=final||following.returned!=final||reader.read_value!=final||reader.read_return!=final+bias||reader.returned!=reader.read_return||reader.reads!=2||owner.writes!=2;
  bad|=(policy?storage.word1:storage.word0)!=final||(policy?storage.word0:storage.word1)!=marker||storage.sum!=c1+final||storage.calls!=2||storage.version!=(policy?READY:ORIGINAL)||progress.saved_counter!=(policy?start:0)||progress.phase!=(policy?FINISHED:0)||progress.claimed!=unsigned(policy!=0);
  bad|=owner.prefix_applied!=unsigned(policy!=0)||owner.prefix_skipped||reader.prefix_applied!=unsigned(policy==1)||reader.prefix_skipped!=unsigned(policy>=2)||owner.suffix_applied!=unsigned(policy!=0)||held.reached!=unsigned(policy!=0)||held.release!=unsigned(policy!=0)||held.done!=unsigned(policy!=0)||held.timeouts||entries.load()!=(policy?9u:4u);
  failures+=bad;total_entries+=entries.load();printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,next,bias,original,owner.claim_previous,owner.claim_won,held_word,held_saved,held_phase,held_done,window_saved,window_phase,window_done,owner_return,reentry.phase_seen,reentry.returned,reentry.prefix_applied,reentry.prefix_skipped,reentry.execution_cpu,published,after.read_value,after.read_return,following.write_before,following.write_return,reader.read_value,reader.read_return,policy?storage.word1:storage.word0,policy?storage.word0:storage.word1,storage.sum,storage.calls,storage.version,progress.saved_counter,progress.phase,progress.claimed,owner.claims,owner.prefix_calls+reader.prefix_calls,owner.prefix_applied+reader.prefix_applied,owner.prefix_skipped+reader.prefix_skipped,owner.suffix_applied,reader.reads,owner.writes,held.reached,held.release,held.done,held.timeouts,entries.load(),bad};
  for(unsigned i=0;i<row.size();i++)printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  if(compiled){bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 15;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';return failures||recursion?16:0;
}
