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

extern "C" __u64 native_step(shared_state *, migration_progress *, observations *, unsigned, __u64);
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
 if(!pin(2)) return 2;
 const char *mode=compiled?"compiled":"native";
 layouts.open("/output/layouts.csv"); layouts<<"program,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv");
 maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,actor,word0,word1,sum,calls,version,saved_counter,progress_phase,operation,execution_cpu,returned,version_seen,claim_previous,claim_won,claims,prefix_calls,prefix_applied,prefix_skipped,suffix_calls,suffix_applied,publish_previous,read_value,read_return,reads,deferred,write_before,write_return,writes\n";
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,following_delta,bias,original_return,owner_claim_previous,owner_claim_won,visitor_claim_previous,visitor_claim_won,first_prefix_return,during_read_value,during_read_return,during_deferred,reentry_return,reentry_tag_seen,reentry_phase,reentry_saved_counter,suffix_return,after_read_value,after_read_return,following_write_before,following_write_return,following_returned,final_read_value,final_read_return,final_counter,final_marker,final_sum,final_calls,final_tag,saved_counter,progress_phase,owner_claims,visitor_claims,prefix_calls,prefix_applied,prefix_skipped,suffix_calls,suffix_applied,publish_previous,reader_calls,writer_calls,source_entries,errors\n");
 unsigned failures=0,total_entries=0,recursion=0; const __u64 deltas[]={1,3,7,19};
 const char *labels[]={"no_migration","resume_suffix","restart_prefix","phase_checked_prefix"};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *label=labels[policy];
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],next=delta+2,bias=next+11;
  shared_state storage={initial,marker,0,0,ORIGINAL}; migration_progress progress={}; observations result[2]={}; unsigned entries=0;
  bpf_object *base=nullptr; int target=-1,state=-1,journal=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);
   base=load(name); if(!base) return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); journal=bpf_map__fd(bpf_object__find_map_by_name(base,"journal")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned key=0; if(bpf_map_update_elem(state,&key,&storage,BPF_ANY)) return 4;
   if(!machine(target,name)) return 4;
   describe_map(state,name,"state",maps); describe_map(journal,name,"journal",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned actor,unsigned op,__u64 arg=0) {
   unsigned cpu=actor?1:2; if(!pin(cpu)) return false; entries++;
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=op; ctx.cb[0]=arg; ctx.cb[2]=actor;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result[actor],actor)) return false;
   } else {
    auto &r=result[actor]; r.operation=op; r.execution_cpu=sched_getcpu(); r.returned=native_step(&storage,&progress,&r,op,arg);
   }
   return result[actor].execution_cpu==cpu;
  };
  auto visitor=[&](unsigned op,__u64 arg) {
   bool okay=false; std::thread worker([&]{okay=invoke(1,op,arg);}); worker.join(); return okay;
  };
  auto snapshot=[&](const char *phase) {
   if(compiled && (!read_map(state,&storage) || !read_map(journal,&progress) || !read_map(report,&result[0],0) || !read_map(report,&result[1],1))) return false;
   for(unsigned actor=0;actor<2;actor++) {
    auto &r=result[actor];
    stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<actor;
    for(auto v:{storage.word0,storage.word1,storage.sum,storage.calls,storage.version,progress.saved_counter,progress.phase,r.operation,r.execution_cpu,r.returned,r.version_seen,r.claim_previous,r.claim_won,r.claims,r.prefix_calls,r.prefix_applied,r.prefix_skipped,r.suffix_calls,r.suffix_applied,r.publish_previous,r.read_value,r.read_return,r.reads,r.deferred,r.write_before,r.write_return,r.writes}) stages<<','<<v;
    stages<<'\n';
   }
   stages.flush(); return true;
  };
  if(!snapshot("initialized") || !invoke(0,WRITE,delta) || !snapshot("original_returned")) return 5;
  __u64 original=result[0].returned;
  if(policy && !invoke(0,CLAIM,BUSY)) return 6;
  if(!snapshot("owner_claimed")) return 6;
  if(policy && !visitor(CLAIM,BUSY)) return 7;
  if(!snapshot("visitor_claimed")) return 7;
  __u64 prefix_return=0;
  if(policy) { if(!invoke(0,PREFIX,policy==3)) return 8; prefix_return=result[0].returned; }
  if(!snapshot("prefix_returned") || !visitor(READ,bias) || !snapshot("during_copy_access")) return 8;
  observations during=result[1];__u64 replay_return=0,replay_tag=0;
  if(policy>=2) { if(!invoke(0,PREFIX,policy==3)) return 9; replay_return=result[0].returned;replay_tag=result[0].version_seen; }
  if(!snapshot("prefix_reentered")) return 9;
  migration_progress repeated=progress; __u64 published=0;
  if(policy) { if(!invoke(0,SUFFIX)) return 10; published=result[0].returned; }
  if(!snapshot("suffix_returned") || !visitor(READ,bias) || !snapshot("after_copy_access")) return 10;
  observations after=result[1];
  if(!invoke(0,WRITE,next) || !snapshot("following_returned")) return 11;
  observations following=result[0];
  if(!visitor(READ,bias) || !snapshot("final_access")) return 11;
  __u64 c1=initial+delta,write_before=policy==2?marker:c1,write_return=write_before+next;
  auto &owner=result[0]; auto &reader=result[1];
  bool bad=original!=c1 || owner.claim_previous!=0 || owner.claim_won!=unsigned(policy!=0) || owner.claims!=unsigned(policy!=0) || reader.claim_previous!=unsigned(policy!=0) || reader.claim_won!=0 || reader.claims!=unsigned(policy!=0);
  bad|=prefix_return!=(policy?c1:0) || during.read_value!=(policy?0:c1) || during.read_return!=(policy?0:c1+bias) || during.returned!=during.read_return || during.deferred!=unsigned(policy!=0);
  bad|=replay_return!=(policy==2?marker:0) || replay_tag!=(policy>=2?BUSY:0) || repeated.phase!=unsigned(policy!=0) || repeated.saved_counter!=(policy==2?marker:policy?c1:0);
  bad|=published!=unsigned(policy!=0) || after.read_value!=write_before || after.read_return!=write_before+bias || after.returned!=after.read_return || reader.read_value!=write_return || reader.read_return!=write_return+bias || reader.returned!=reader.read_return || reader.reads!=3 || reader.deferred!=unsigned(policy!=0);
  bad|=following.write_before!=write_before || following.write_return!=write_return || following.returned!=write_return || owner.writes!=2 || storage.calls!=2 || storage.sum!=c1+write_return || storage.version!=(policy?READY:ORIGINAL) || (policy?storage.word1:storage.word0)!=write_return || (policy?storage.word0:storage.word1)!=marker;
  bad|=owner.prefix_calls!=(policy>=2?2u:unsigned(policy!=0)) || owner.prefix_applied!=(policy==2?2u:unsigned(policy!=0)) || owner.prefix_skipped!=unsigned(policy==3) || owner.suffix_calls!=unsigned(policy!=0) || owner.suffix_applied!=unsigned(policy!=0) || owner.publish_previous!=unsigned(policy!=0) || progress.phase!=(policy?2u:0u) || progress.saved_counter!=repeated.saved_counter;
  bad|=entries!=(policy>=2?10u:policy?9u:5u); failures+=bad;total_entries+=entries;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,next,bias,original,owner.claim_previous,owner.claim_won,reader.claim_previous,reader.claim_won,prefix_return,during.read_value,during.read_return,during.deferred,replay_return,replay_tag,repeated.phase,repeated.saved_counter,published,after.read_value,after.read_return,following.write_before,following.write_return,following.returned,reader.read_value,reader.read_return,policy?storage.word1:storage.word0,policy?storage.word0:storage.word1,storage.sum,storage.calls,storage.version,progress.saved_counter,progress.phase,owner.claims,reader.claims,owner.prefix_calls,owner.prefix_applied,owner.prefix_skipped,owner.suffix_calls,owner.suffix_applied,owner.publish_previous,reader.reads,owner.writes,entries,bad};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  if(compiled) { bpf_prog_info info={}; __u32 bytes=sizeof(info); if(bpf_prog_get_info_by_fd(target,&info,&bytes)) return 12;recursion+=info.recursion_misses;bpf_object__close(base); }
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';
 return failures || recursion?13:0;
}
