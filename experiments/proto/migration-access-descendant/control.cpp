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

extern "C" __u64 native_step(shared_state *, continuation *, continuation *, observations *, unsigned, __u64, __u64);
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
 events<<"mode,policy,trial,step,operation,key,arg,flags,returned,previous,acquired,released,deferred,writes,execution_cpu,remaining_previous,selected_offset,count_release_previous,enrolled,enrollment_previous,word0,word1,version,remaining,enroll_before,reservation_active,offset0,delta0,active0,offset1,delta1,active1\n";
 printf("mode,policy,trial,initial_counter,initial_marker,parent_delta,first_delta,second_delta,following_delta,bias,parent_return,initial_copy_return,first_return,second_return,early_copy_return,late_copy_return,final_counter,final_marker,final_version,final_remaining,final_read,reservations,releases,source_entries,errors\n");
 const char *labels[]={"enroll_after_release","enroll_before_release","finish_before_copy"};unsigned failures=0,total=0,recursion=0;
 for(unsigned policy=0;policy<3;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),following=delta+8,bias=delta+13;
  shared_state s={initial,marker,0,0,0,0};continuation c[2]={};observations r={};unsigned entries=0,reservations=0,releases=0;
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
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r) || !read_map(state,&s) || !read_map(pending,&c[0],0) || !read_map(pending,&c[1],1))return false;
   } else {r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&s,&c[key],&c[1],&r,op,arg,flags);}
   if(r.execution_cpu!=1)return false;reservations+=r.acquired;releases+=r.released;
   events<<mode<<','<<labels[policy]<<','<<trial<<','<<entries;
   for(auto v:{__u64(op),__u64(key),arg,flags,r.returned,r.previous,r.acquired,r.released,r.deferred,r.writes,r.execution_cpu,r.remaining_previous,r.selected_offset,r.count_release_previous,r.enrolled,r.enrollment_previous,s.word0,s.word1,s.version,s.remaining,s.enroll_before,s.reservation_active,c[0].offset,c[0].delta,c[0].active,c[1].offset,c[1].delta,c[1].active})events<<','<<v;
   events<<'\n';events.flush();return true;
  };
  if(!invoke(PARENT,0,delta,policy==1?ENROLL_BEFORE:0))return 5;__u64 parent_return=r.returned;
  if(!invoke(CLOSE) || !invoke(COPY))return 5;__u64 initial_copy=r.returned;
  if(!invoke(CONTINUE,0,0,SPAWN))return 5;__u64 first_return=r.returned,second_return=0;
  if(policy==2) {if(!invoke(CONTINUE,1))return 6;second_return=r.returned;}
  if(!invoke(COPY))return 6;__u64 early_copy=r.returned;
  if(policy!=2) {if(!invoke(CONTINUE,1))return 6;second_return=r.returned;}
  if(!invoke(COPY))return 7;__u64 late_copy=r.returned;
  if(!invoke(READ,0,bias) || !invoke(WRITE,0,following) || !invoke(READ,0,bias))return 7;
  __u64 expected=initial+2*delta+2+(policy==0?0:delta+4)+following;
  bool bad=parent_return!=initial+delta || first_return!=initial+2*delta+2 || second_return!=(policy==0?marker+delta+4:initial+3*delta+6) || initial_copy!=16 || early_copy!=(policy==1?16:1) || late_copy!=(policy==1?1:16) || s.word1!=expected || s.word0!=(policy==0?marker+delta+4:marker) || s.version!=2 || s.remaining || s.reservation_active || r.returned!=expected+bias || c[0].active || c[1].active || entries!=10 || reservations!=2 || releases!=2;
  failures+=bad;total+=entries;
  printf("%s,%s,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u,%u,%u\n",mode,labels[policy],trial,initial,marker,delta,delta+2,delta+4,following,bias,parent_return,initial_copy,first_return,second_return,early_copy,late_copy,s.word1,s.word0,s.version,s.remaining,r.returned,reservations,releases,entries,unsigned(bad));fflush(stdout);
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 8;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total<<'\n';return failures || recursion?10:0;
}
