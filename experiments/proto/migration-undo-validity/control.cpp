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

extern "C" __u64 native_step(shared_state *, journal_state *, observations *, unsigned, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o);
 for(const char *record:{"shared_state","journal_state","observations"}) {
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
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv");
 maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,actor,word0,word1,sum,calls,version,saved_counter,saved_valid,progress_phase,operation,execution_cpu,returned,version_seen,claims,claim_previous,claim_won,prefix_calls,prefix_failures,failpoint,phase_previous,abort_calls,undo_applied,undo_skipped,undo_valid_seen,undo_value,reads,deferred,read_value,read_return,writes,write_before,write_return\n";
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,following_delta,bias,failpoint,checked_undo,original_return,prefix_return,failed_word0,failed_saved_counter,failed_saved_valid,failed_phase,busy_read_return,abort_return,undo_valid_seen,undo_value,undo_applied,undo_skipped,after_read_value,after_read_return,following_write_before,following_write_return,final_read_value,final_read_return,final_counter,final_marker,final_sum,final_calls,final_tag,saved_counter,saved_valid,progress_phase,claims,prefix_calls,prefix_failures,abort_calls,reader_calls,deferred,writer_calls,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0; const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","blind_before_save","valid_before_save","blind_after_save","valid_after_save","blind_after_store","valid_after_store"};
 for(unsigned policy=0;policy<7;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];
  unsigned point=policy?(policy+1)/2:0; bool checked=policy && policy%2==0;
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next=delta+2,bias=delta+13;
  shared_state storage={initial,marker,0,0,ORIGINAL}; journal_state log={}; observations result[2]={}; unsigned entries=0;
  bpf_object *base=nullptr; int target=-1,state=-1,journal=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);
   base=load(name); if(!base) return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); journal=bpf_map__fd(bpf_object__find_map_by_name(base,"journal")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned key=0; if(bpf_map_update_elem(state,&key,&storage,BPF_ANY)) return 4;
   if(!machine(target,name)) return 4;
   describe_map(state,name,"state",maps); describe_map(journal,name,"journal",maps); describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0) {
   unsigned cpu=actor?1:2; if(!pin(cpu)) return false; entries++;
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=op; ctx.cb[0]=arg; ctx.cb[2]=actor;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result[actor],actor)) return false;
   } else {
    auto &r=result[actor]; r.operation=op; r.execution_cpu=sched_getcpu(); r.returned=native_step(&storage,&log,&r,op,arg);
   }
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg) {
   bool okay=false; std::thread worker([&]{okay=invoke(1,op,arg);}); worker.join(); return okay;
  };
  auto snapshot=[&](const char *phase) {
   if(compiled && (!read_map(state,&storage) || !read_map(journal,&log) || !read_map(report,&result[0],0) || !read_map(report,&result[1],1))) return false;
   for(unsigned actor=0;actor<2;actor++) {
    auto &r=result[actor]; stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<actor;
    for(auto v:{storage.word0,storage.word1,storage.sum,storage.calls,storage.version,log.saved_counter,log.saved_valid,log.phase,r.operation,r.execution_cpu,r.returned,r.version_seen,r.claims,r.claim_previous,r.claim_won,r.prefix_calls,r.prefix_failures,r.failpoint,r.phase_previous,r.abort_calls,r.undo_applied,r.undo_skipped,r.undo_valid_seen,r.undo_value,r.reads,r.deferred,r.read_value,r.read_return,r.writes,r.write_before,r.write_return}) stages<<','<<v;
    stages<<'\n';
   }
   stages.flush(); return true;
  };
  if(!snapshot("initialized") || !invoke(0,WRITE,delta) || !snapshot("original_returned")) return 5;
  __u64 original=result[0].returned;
  if(policy && !invoke(0,CLAIM)) return 6;
  if(!snapshot("owner_claimed")) return 6;
  __u64 prefix_return=0;
  if(policy) { if(!invoke(0,PREFIX,point)) return 7; prefix_return=result[0].returned; }
  if(!snapshot("prefix_failed")) return 7;
  shared_state failed_storage=storage; journal_state failed_log=log;
  if(!visitor(READ,bias) || !snapshot("busy_access")) return 8;
  __u64 busy_return=result[1].returned,abort_return=0;
  if(policy) { if(!invoke(0,ABORT,checked)) return 9; abort_return=result[0].returned; }
  if(!snapshot("abort_returned") || !visitor(READ,bias) || !snapshot("after_abort_access")) return 9;
  observations after=result[1];
  if(!invoke(0,WRITE,next) || !snapshot("following_returned")) return 10;
  if(!visitor(READ,bias) || !snapshot("final_access")) return 10;
  __u64 c1=initial+delta,restored=policy==1?0:c1,final=restored+next;
  auto &owner=result[0]; auto &reader=result[1];
  bool bad=original!=c1 || prefix_return!=(policy?5u:0) || failed_storage.word0!=(point==AFTER_STORE?marker:c1) || failed_log.saved_counter!=(point>=AFTER_SAVE?c1:0) || failed_log.saved_valid!=unsigned(point>=AFTER_SAVE) || failed_log.phase!=(policy?COPYING:NOT_STARTED);
  bad|=busy_return!=(policy?0:c1+bias) || abort_return!=unsigned(policy!=0) || owner.undo_valid_seen!=unsigned(point>=AFTER_SAVE) || owner.undo_value!=(point>=AFTER_SAVE?c1:0) || owner.undo_applied!=unsigned(policy && !(checked && point==BEFORE_SAVE)) || owner.undo_skipped!=unsigned(checked && point==BEFORE_SAVE);
  bad|=after.read_value!=restored || after.read_return!=restored+bias || after.returned!=restored+bias || reader.read_value!=final || reader.read_return!=final+bias || reader.returned!=final+bias;
  bad|=owner.claims!=unsigned(policy!=0) || owner.claim_previous || owner.claim_won!=unsigned(policy!=0) || owner.prefix_calls!=unsigned(policy!=0) || owner.prefix_failures!=unsigned(policy!=0) || owner.abort_calls!=unsigned(policy!=0) || reader.reads!=3 || reader.deferred!=unsigned(policy!=0) || owner.writes!=2 || owner.write_before!=restored || owner.write_return!=final || owner.returned!=final;
  bad|=storage.word0!=final || storage.word1!=marker || storage.sum!=c1+final || storage.calls!=2 || storage.version || log.saved_counter!=(point>=AFTER_SAVE?c1:0) || log.saved_valid || log.phase;
  bad|=entries!=(policy?8u:5u); failures+=bad; total_entries+=entries;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,next,bias,point,checked,original,prefix_return,failed_storage.word0,failed_log.saved_counter,failed_log.saved_valid,failed_log.phase,busy_return,abort_return,owner.undo_valid_seen,owner.undo_value,owner.undo_applied,owner.undo_skipped,after.read_value,after.read_return,owner.write_before,owner.write_return,reader.read_value,reader.read_return,storage.word0,storage.word1,storage.sum,storage.calls,storage.version,log.saved_counter,log.saved_valid,log.phase,owner.claims,owner.prefix_calls,owner.prefix_failures,owner.abort_calls,reader.reads,reader.deferred,owner.writes,entries,bad};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  if(compiled) { bpf_prog_info info={}; __u32 bytes=sizeof(info); if(bpf_prog_get_info_by_fd(target,&info,&bytes)) return 12; recursion+=info.recursion_misses; bpf_object__close(base); }
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';
 return failures || recursion?13:0;
}
