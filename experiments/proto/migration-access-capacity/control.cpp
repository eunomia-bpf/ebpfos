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

extern "C" __u64 native_step(shared_state *, continuation *, observations *, unsigned, __u64, __u64);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o);
 for(const char *record:{"shared_state","continuation","observations"}) {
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
 const char *mode=compiled?"compiled":"native";if(!pin(1))return 2;
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),events("/output/events.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 events<<"mode,policy,trial,step,operation,key,arg,flags,returned,previous,acquired,released,deferred,writes,execution_cpu,word0,word1,version,offset,delta,active\n";
 printf("mode,policy,trial,initial_counter,initial_marker,base_delta,bias,parents_attempted,parents_admitted,overflow_rejections,reserved_word,active_records_at_boundary,closed_return,early_copy_return,early_word0,early_word1,early_version,late_copy_return,continuations_completed,final_counter,final_marker,final_version,final_read,reservations,releases,source_entries,errors\n");
 const char *labels[]={"no_copy","wrap_copy","reject_full","drain_first"};unsigned failures=0,total=0,recursion=0;
 for(unsigned policy=0;policy<4;policy++)for(unsigned trial=0;trial<4;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*trial,bias=delta+13;
  shared_state s={initial,marker,0};continuation c[64]={};observations r={};unsigned entries=0,admitted=0,rejected=0,reservations=0,releases=0,completed=0;
  bpf_object *base=nullptr;int target=-1,state=-1,pending=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));pending=bpf_map__fd(bpf_object__find_map_by_name(base,"pending"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(pending,name,"pending",maps);describe_map(report,name,"report",maps);
  }
  auto invoke=[&](unsigned op,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   entries++;r={};
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=key;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r) || !read_map(state,&s) || !read_map(pending,&c[key],key))return false;
   } else {r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&s,&c[key],&r,op,arg,flags);}
   if(r.execution_cpu!=1)return false;
   reservations+=r.acquired;releases+=r.released;completed+=op==CONTINUE && r.writes;
   events<<mode<<','<<labels[policy]<<','<<trial<<','<<entries;
   for(auto v:{__u64(op),__u64(key),arg,flags,r.returned,r.previous,r.acquired,r.released,r.deferred,r.writes,r.execution_cpu,s.word0,s.word1,s.version,c[key].offset,c[key].delta,c[key].active})events<<','<<v;
   events<<'\n';events.flush();return true;
  };
  for(unsigned key=0;key<64;key++) {if(!invoke(PARENT,key,delta+key%4,policy==2?GUARD_CAPACITY:0))return 5;admitted+=r.acquired;rejected+=r.returned==75;}
  __u64 reserved=s.version;unsigned active=0;for(auto &record:c)active+=record.active;
  auto drain=[&]() {for(unsigned key=0;key<admitted;key++)if(!invoke(CONTINUE,key))return false;return true;};
  __u64 closed=0,early_copy=0,late_copy=0;
  if(policy==3 && !drain())return 6;
  if(policy) {if(!invoke(CLOSE))return 7;closed=r.returned;}
  if(policy==1 || policy==2) {if(!invoke(COPY))return 8;early_copy=r.returned;}
  __u64 early0=s.word0,early1=s.word1,early_version=s.version;
  if(policy!=3 && !drain())return 9;
  if(policy==2 || policy==3) {if(!invoke(COPY))return 10;late_copy=r.returned;}
  if(!invoke(READ,0,bias))return 11;
  __u64 first=0,second=0;for(unsigned key=0;key<admitted;key++) {first+=delta+key%4;second+=delta+key%4+2;}
  __u64 counter=policy?s.word1:s.word0,final_marker=policy?s.word0:s.word1;
  bool bad=admitted!=unsigned(policy==2?63:64) || rejected!=unsigned(policy==2) || reserved!=__u64(policy==2?252:0) || active!=admitted || closed!=__u64(policy==2?252:0) || early_copy!=__u64(policy==1?1:policy==2?16:0) || late_copy!=unsigned(policy==2 || policy==3) || completed!=admitted || counter!=initial+first+(policy==1?0:second) || final_marker!=marker+(policy==1?second:0) || s.version!=__u64(policy?2:0) || r.returned!=counter+bias || reservations!=admitted || releases!=admitted || entries!=unsigned(policy==0?129:131);
  failures+=bad;total+=entries;
  printf("%s,%s,%u,",mode,labels[policy],trial);
  std::vector<__u64> row={initial,marker,delta,bias,64,admitted,rejected,reserved,active,closed,early_copy,early0,early1,early_version,late_copy,completed,counter,final_marker,s.version,r.returned,reservations,releases,entries,unsigned(bad)};
  for(unsigned i=0;i<row.size();i++)printf("%s%llu",i?",":"",row[i]);printf("\n");fflush(stdout);
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 12;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total<<'\n';return failures || recursion?13:0;
}
