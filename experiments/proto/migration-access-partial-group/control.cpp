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

extern "C" __u64 native_step(shared_state *, continuation *, observations *, unsigned, unsigned, __u64, __u64);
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

static int native_pending=-1;
extern "C" long record_publish(unsigned key,const continuation *c) {return bpf_map_update_elem(native_pending,&key,c,BPF_ANY)?-errno:0;}
int main(int argc,char **argv) {
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 const char *mode=compiled?"compiled":"native";if(!pin(1))return 2;
 layouts.open("/output/layouts.csv");layouts<<"program,record,member,record_bytes,offset,member_bytes\n";
 std::ofstream maps("/output/maps.csv"),events("/output/events.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 events<<"mode,policy,trial,step,operation,key,arg,flags,returned,previous,acquired,released,deferred,writes,execution_cpu,map_status,published,remaining_previous,count_release_previous,word0,word1,version,remaining,reservation_active,record0_present,offset0,delta0,active0,record1_present,offset1,delta1,active1\n";
 printf("mode,policy,trial,initial_counter,initial_marker,delta,bias,parent_return,map_status,published,after_failure_version,after_failure_remaining,after_failure_active,early_copy_return,continuation_return,late_copy_return,final_counter,final_marker,final_version,final_remaining,final_active,final_read,reservations,releases,source_entries,errors\n");
 const char *labels[]={"one_child","keep_failed_child","release_group","drop_failed_child"};unsigned failures=0,total=0,recursion=0;
 for(unsigned policy=0;policy<4;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),bias=delta+13;
  shared_state s={initial,marker,0,0,0};continuation c[2]={};bool present[2]={};observations r={};unsigned entries=0,reservations=0,releases=0;
  bpf_object *base=nullptr;int target=-1,state=-1,pending=-1,report=-1;
  std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);
  if(compiled) {
   base=load(name);if(!base)return 3;target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));pending=bpf_map__fd(bpf_object__find_map_by_name(base,"pending"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(report,name,"report",maps);
  } else {
   bpf_map_create_opts opts={};opts.sz=sizeof(opts);pending=bpf_map_create(BPF_MAP_TYPE_HASH,"pending",4,sizeof(continuation),1,&opts);if(pending<0)return 4;native_pending=pending;
  }
  describe_map(pending,name,"pending",maps);
  auto refresh=[&]() {
   if(compiled && !read_map(state,&s))return false;
   for(unsigned key=0;key<2;key++) {c[key]={};int status=bpf_map_lookup_elem(pending,&key,&c[key]);present[key]=!status;if(status && errno!=ENOENT)return false;}
   return true;
  };
  auto invoke=[&](unsigned op,unsigned key=0,__u64 arg=0,__u64 flags=0) {
   entries++;r={};
   if(compiled) {
    unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=flags;ctx.cb[2]=key;
    bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r))return false;
   } else {
    if(!refresh())return false;r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&s,present[key]?&c[key]:nullptr,&r,op,key,arg,flags);
    // Reflect the native body's direct record store in its real kernel map.
    if(op==CONTINUE && present[key] && bpf_map_update_elem(pending,&key,&c[key],BPF_ANY))return false;
   }
   if(r.execution_cpu!=1 || !refresh())return false;reservations+=r.acquired;releases+=r.released;
   events<<mode<<','<<labels[policy]<<','<<trial<<','<<entries;
   for(auto v:{__u64(op),__u64(key),arg,flags,r.returned,r.previous,r.acquired,r.released,r.deferred,r.writes,r.execution_cpu})events<<','<<v;
   events<<','<<r.map_status;for(auto v:{r.published,r.remaining_previous,r.count_release_previous})events<<','<<v;
   for(auto v:{s.word0,s.word1,s.version,s.remaining,s.reservation_active,__u64(present[0]),c[0].offset,c[0].delta,c[0].active,__u64(present[1]),c[1].offset,c[1].delta,c[1].active})events<<','<<v;
   events<<'\n';events.flush();return true;
  };
  __u64 flags=policy==0?0:policy==1?TRY_SECOND:policy==2?TRY_SECOND|DROP_FAILED|RELEASE_GROUP:TRY_SECOND|DROP_FAILED;
  if(!invoke(PARENT,0,delta,flags))return 5;__u64 parent_return=r.returned,published=r.published;__s64 map_status=r.map_status;
  __u64 after_version=s.version,after_remaining=s.remaining,after_active=s.reservation_active;
  if(!invoke(CLOSE) || !invoke(COPY))return 6;__u64 early_copy=r.returned;
  if(!invoke(CONTINUE))return 7;__u64 continued=r.returned;
  if(!invoke(COPY))return 8;__u64 late_copy=r.returned;
  if(!invoke(READ,0,bias))return 9;
  __u64 counter=policy==1?s.word0:s.word1,final_marker=policy==1?s.word1:s.word0;
  __u64 expected=initial+delta+(policy==2?0:delta+2);
  bool bad=parent_return!=__u64(policy?7:initial+delta) || map_status!=__s64(policy?-7:0) || published!=1 || after_version!=__u64(policy==2?0:4) || after_remaining!=__u64(policy==1?2:1) || after_active!=__u64(policy==2?0:1) || early_copy!=__u64(policy==2?1:16) || continued!=__u64(policy==2?marker+delta+2:initial+2*delta+2) || late_copy!=__u64(policy==1 || policy==2?16:1) || counter!=expected || final_marker!=marker+__u64(policy==2?delta+2:0) || s.version!=__u64(policy==1?5:2) || s.remaining!=__u64(policy==1?1:0) || s.reservation_active!=__u64(policy==1?1:0) || r.returned!=__u64(policy==1?16:counter+bias) || !present[0] || c[0].active || present[1] || reservations!=1 || releases!=unsigned(policy==1?0:1) || entries!=6;
  failures+=bad;total+=entries;
  printf("%s,%s,%u,%llu,%llu,%llu,%llu,%llu,%lld,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u\n",mode,labels[policy],trial,initial,marker,delta,bias,parent_return,map_status,published,after_version,after_remaining,after_active,early_copy,continued,late_copy,counter,final_marker,s.version,s.remaining,s.reservation_active,r.returned,reservations,releases,entries,unsigned(bad));fflush(stdout);
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 11;recursion+=info.recursion_misses;bpf_object__close(base);}else close(pending);
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total<<'\n';return failures || recursion?12:0;
}
