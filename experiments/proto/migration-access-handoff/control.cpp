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
 std::ofstream maps("/output/maps.csv"),stages("/output/stages.csv");maps<<"program,map,id,type,key_bytes,value_bytes,max_entries\n";
 stages<<"mode,policy,trial,phase,executed,operation,arg,transfer,execution_cpu,returned,previous,acquired,released,deferred,writes,word0,word1,version,offset,delta,token,completed,parent_done\n";
 printf("mode,policy,trial,initial_counter,initial_marker,delta,continuation_delta,following_delta,bias,parent_return,continuation_return,continuation_completed,final_counter,final_marker,final_version,final_read,source_entries,errors\n");
 const char *labels[]={"no_migration","release_then_acquire","transfer_reservation","continue_before_close"};unsigned errors=0,total=0,recursion=0;
 for(unsigned policy=0;policy<4;policy++)for(unsigned trial=0;trial<16;trial++) {
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=1+2*(trial%4),following=delta+4,bias=delta+13;
  shared_state s={initial,marker,0};continuation c={};observations r={};bool parent_done=false;unsigned entries=0;
  bpf_object *base=nullptr;int target=-1,state=-1,pending=-1,report=-1;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);base=load(name);if(!base)return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));state=bpf_map__fd(bpf_object__find_map_by_name(base,"state"));pending=bpf_map__fd(bpf_object__find_map_by_name(base,"pending"));report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
   unsigned zero=0;if(bpf_map_update_elem(state,&zero,&s,BPF_ANY) || !machine(target,name))return 4;
   describe_map(state,name,"state",maps);describe_map(pending,name,"pending",maps);describe_map(report,name,"report",maps);
  }
  auto action=[&](const char *phase,unsigned op=0,__u64 arg=0,__u64 transfer=0) {
   r={};if(op) {
    entries++;
    if(compiled) {
     unsigned char packet[64]={};packet[12]=8;__sk_buff ctx={};ctx.mark=op;ctx.cb[0]=arg;ctx.cb[1]=transfer;
     bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.data_in=packet;opts.data_size_in=sizeof(packet);opts.ctx_in=&ctx;opts.ctx_size_in=sizeof(ctx);opts.repeat=1;
     if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&r))return false;
    } else {r.operation=op;r.execution_cpu=sched_getcpu();r.returned=native_step(&s,&c,&r,op,arg,transfer);}
    if(r.execution_cpu!=1)return false;
   }
   if(op==PARENT)parent_done=true;
   if(compiled && (!read_map(state,&s) || !read_map(pending,&c)))return false;
   stages<<mode<<','<<labels[policy]<<','<<trial<<','<<phase;
   for(auto value:{__u64(bool(op)),__u64(op),arg,transfer,r.execution_cpu,r.returned,r.previous,r.acquired,r.released,r.deferred,r.writes,s.word0,s.word1,s.version,c.offset,c.delta,c.token,c.completed,__u64(parent_done)})stages<<','<<value;
   stages<<'\n';stages.flush();return true;
  };
  if(!action("initialized") || !action("parent",PARENT,delta,policy==0 || policy==2))return 5;__u64 parent_return=r.returned;
  if(!action("early_close",policy==1 || policy==2?CLOSE:0) || !action("early_external",policy==1 || policy==2?WRITE:0,99) || !action("early_copy",policy==2?COPY:0))return 6;
  if(!action("continuation",CONTINUE))return 7;__u64 continuation_return=r.returned;
  if(!action("late_close",policy==3?CLOSE:0) || !action("late_external",policy==3?WRITE:0,99) || !action("copy",policy?COPY:0) || !action("following_read",READ,bias) || !action("following_write",WRITE,following) || !action("final_read",READ,bias))return 8;
  __u64 expected=initial+delta+(policy==1?0:delta+2)+following,counter=policy?s.word1:s.word0,final_marker=policy?s.word0:s.word1;
  bool bad=parent_return!=initial+delta || continuation_return!=(policy==1?16:initial+2*delta+2) || c.completed!=__u64(policy!=1) || c.token || counter!=expected || final_marker!=marker || s.version!=__u64(policy?2:0) || r.returned!=expected+bias || entries!=unsigned(policy==2?9:policy?8:5);
  errors+=bad;total+=entries;
  printf("%s,%s,%u,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%llu,%u,%u\n",mode,labels[policy],trial,initial,marker,delta,delta+2,following,bias,parent_return,continuation_return,c.completed,counter,final_marker,s.version,r.returned,entries,unsigned(bad));fflush(stdout);
  if(compiled) {bpf_prog_info info={};__u32 bytes=sizeof(info);if(bpf_prog_get_info_by_fd(target,&info,&bytes))return 9;recursion+=info.recursion_misses;bpf_object__close(base);}
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<errors<<','<<recursion<<','<<total<<'\n';return errors || recursion?10:0;
}
