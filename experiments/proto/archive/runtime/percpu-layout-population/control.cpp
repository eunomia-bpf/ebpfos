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
#include "abi.h"

extern "C" __u64 native_original_write(void *, observations *, __u64);
extern "C" __u64 native_original_read(const void *, observations *, __u64);
extern "C" __u64 native_new_write(void *, observations *, __u64);
extern "C" __u64 native_new_read(const void *, observations *, __u64);
extern "C" void native_migrate(void *, observations *);
static std::ofstream layouts;
static bool layout(bpf_object *o,const std::string &name) {
 auto *b=bpf_object__btf(o); int id=btf__find_by_name_kind(b,"shared_state",BTF_KIND_STRUCT); if(id<=0) return false;
 auto *t=btf__type_by_id(b,id); auto *members=btf_members(t);
 for(unsigned i=0;i<btf_vlen(t);i++) layouts<<name<<','<<btf__name_by_offset(b,members[i].name_off)<<','<<t->size<<','<<btf_member_bit_offset(t,i)/8<<','<<btf__resolve_size(b,members[i].type)<<'\n';
 layouts.flush(); return btf_vlen(t)==4 && t->size==32;
}
static bpf_object *load(const char *path,const std::string &name,int target=-1,int state=-1,int report=-1,const char *symbol=nullptr) {
 static char log[2<<20]; log[0]=0;
 bpf_object_open_opts opts={}; opts.sz=sizeof(opts); opts.kernel_log_buf=log; opts.kernel_log_size=sizeof(log); opts.kernel_log_level=2;
 auto *o=bpf_object__open_file(path,&opts); if(libbpf_get_error(o)) return nullptr;
 if(!layout(o,name)) { bpf_object__close(o); return nullptr; }
 auto *p=bpf_object__next_program(o,nullptr);
 int attach=target>=0?bpf_program__set_attach_target(p,target,symbol):0;
 int sr=state>=0?bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"state"),state):0;
 int rr=report>=0?bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"report"),report):0;
 int error=attach?attach:sr?sr:rr?rr:bpf_object__load(o);
 std::ofstream("/output/"+name+"-verifier.log")<<log;
 std::ofstream("/output/"+name+"-admission.csv")<<"error,attach_target_error,state_reuse_error,report_reuse_error\n"<<error<<','<<attach<<','<<sr<<','<<rr<<'\n';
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
static int attach(bpf_object *o,int target,const char *symbol,bpf_link **link) {
 *link=bpf_program__attach_freplace(bpf_object__next_program(o,nullptr),target,symbol);
 int error=libbpf_get_error(*link); if(error) *link=nullptr; return error;
}
static bool write_map(int fd,const void *value) { unsigned key=0; return bpf_map_update_elem(fd,&key,value,BPF_ANY)==0; }
static bool read_map(int fd,void *value) { unsigned key=0; return bpf_map_lookup_elem(fd,&key,value)==0; }
static __u32 map_id(int fd) { bpf_map_info info={}; __u32 size=sizeof(info); return bpf_map_get_info_by_fd(fd,&info,&size)?0:info.id; }
static wire_state reordered(wire_state s) { return {s.second,s.first,s.sum,s.calls}; }

static std::string cpu_list(const char *which) {
 std::ifstream f(std::string("/sys/devices/system/cpu/")+which); std::string s; f>>s; return s;
}
static bool cpu3(bool online) {
 const char *path="/sys/devices/system/cpu/cpu3/online";
 int fd=open(path,O_WRONLY); if(fd<0) return false;
 const char *value=online?"1":"0"; bool ok=write(fd,value,1)==1; close(fd);
 std::ifstream f(path); int actual=-1; f>>actual; return ok && actual==int(online);
}
int main(int argc,char **argv) {
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 if(!pin(2) || cpu_list("possible")!="0-3" || cpu_list("online")!="0-3") return 2;
 layouts.open("/output/layouts.csv"); layouts<<"program,member,record_bytes,offset,member_bytes\n";
 bpf_object *base=nullptr; int target=-1,state=-1,report=-1;
 if(compiled) {
  if(libbpf_num_possible_cpus()!=4) return 2;
  base=load("/component.o","base"); if(!base) return 3;
  target=bpf_program__fd(bpf_object__next_program(base,nullptr));
  state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
  if(!machine(target,"base")) return 4;
 }
 printf("mode,policy,trial,cpu,initial_counter,initial_marker,original_delta,following_delta,original_return,following_writer_before,following_writer_return,following_reader_counter,following_reader_return,writer_generation,reader_generation,wire_first,wire_second,counter,marker,sum,calls,migrated,execution_cpu,errors\n");
 std::ofstream stages("/output/stages.csv"),bindings("/output/bindings.csv"),hotplug("/output/hotplug.csv");
 stages<<"mode,policy,trial,phase,cpu,layout_changed,wire_first,wire_second,counter,marker,sum,calls,migrations\n";
 bindings<<"mode,policy,trial,writer_attach,reader_attach,writer_close,reader_close,original_map_id,writer_map_id,reader_map_id\n";
 hotplug<<"mode,policy,trial,phase,online,possible,execution_cpu,destination_cpu,migrations\n";
 unsigned failures=0; const __u64 deltas[]={1,3,7,19};
 for(unsigned policy=0;policy<3;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *mode=compiled?"compiled":"native",*label=policy==0?"no_replacement":policy==1?"online_only":"all_possible";
  bool published=policy!=0,writer_bound=false,reader_bound=false,migrated[4]={};
  __u64 delta=deltas[trial%4],next=delta+2;
  wire_state storage[4]={}; observations results={};
  __u64 originals[4]={};
  for(unsigned cpu=0;cpu<4;cpu++) storage[cpu]={100+13*trial+31*cpu,1000+17*trial+43*cpu,0,0};
  if(compiled && (!write_map(state,storage) || !write_map(report,&results))) return 5;
  bpf_object *writer=nullptr,*reader=nullptr; bpf_link *wl=nullptr,*rl=nullptr; int wa=0,ra=0,wc=0,rc=0;
  int writer_map=-1,reader_map=-1;
  if(compiled && published) {
   std::string suffix=std::to_string(policy)+"-"+std::to_string(trial);
   writer=load("/writer.o","w-"+suffix,target,state,report,"version_write"); reader=load("/reader.o","r-"+suffix,target,state,report,"version_read");
   if(!writer || !reader) return 6;
   writer_map=bpf_map__fd(bpf_object__find_map_by_name(writer,"state")); reader_map=bpf_map__fd(bpf_object__find_map_by_name(reader,"state"));
   if(!machine(bpf_program__fd(bpf_object__next_program(writer,nullptr)),"w-"+suffix) || !machine(bpf_program__fd(bpf_object__next_program(reader,nullptr)),"r-"+suffix)) return 7;
  }
  auto invoke=[&](unsigned cpu,__u64 amount,unsigned operation=0,unsigned destination=0) {
   if(!pin(cpu)) return false;
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=operation; ctx.cb[0]=amount; ctx.cb[1]=amount>>32; ctx.cb[2]=destination;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&results)) return false;
   } else {
    results.execution_cpu=sched_getcpu();
    if(operation) native_migrate(&storage[operation==1?cpu:destination],&results);
    else {
     results.writer_return=(writer_bound?native_new_write:native_original_write)(&storage[cpu],&results,amount);
     results.reader_return=(reader_bound?native_new_read:native_original_read)(&storage[cpu],&results,amount+11);
    }
   }
   return results.execution_cpu==cpu;
  };
  auto snapshot=[&](const char *phase) {
   if(compiled && !read_map(state,storage)) return false;
   for(unsigned cpu=0;cpu<4;cpu++) {
    wire_state s=storage[cpu],logical=migrated[cpu]?reordered(s):s;
    stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<cpu<<','<<migrated[cpu]<<','<<s.first<<','<<s.second<<','<<logical.first<<','<<logical.second<<','<<s.sum<<','<<s.calls<<','<<results.migrations<<'\n';
   }
   stages.flush(); return true;
  };
  auto hot=[&](const char *phase,int destination=-1) {
   hotplug<<mode<<','<<label<<','<<trial<<','<<phase<<','<<cpu_list("online")<<','<<cpu_list("possible")<<','<<results.execution_cpu<<',';
   if(destination>=0) hotplug<<destination;
   hotplug<<','<<results.migrations<<'\n'; hotplug.flush();
  };
  if(!snapshot("initialized")) return 8;
  for(unsigned cpu=0;cpu<4;cpu++) { if(!invoke(cpu,delta)) return 8; originals[cpu]=results.writer_return; }
  if(!snapshot("original_returned") || !pin(2) || !cpu3(false) || cpu_list("online")!="0-2") return 9;
  hot("offline"); if(!snapshot("offline")) return 9;
  if(published) {
   unsigned count=policy==1?3:4;
   for(unsigned cpu=0;cpu<count;cpu++) {
    if(!invoke(policy==1?cpu:2,0,policy==1?1:2,cpu)) return 10;
    migrated[cpu]=true; hot("migration_returned",cpu);
   }
  }
  if(!pin(2) || !snapshot("migrated")) return 11;
  if(compiled && published) {
   wa=attach(writer,target,"version_write",&wl); ra=attach(reader,target,"version_read",&rl); if(wa || ra) return 12;
  }
  writer_bound=reader_bound=published;
  if(!snapshot("published") || !cpu3(true) || cpu_list("online")!="0-3") return 13;
  hot("online"); if(!snapshot("online")) return 13;
  for(unsigned cpu=0;cpu<4;cpu++) {
   if(!invoke(cpu,next) || (compiled && !read_map(state,storage))) return 14;
   wire_state s=storage[cpu],logical=migrated[cpu]?reordered(s):s;
   __u64 initial=100+13*trial+31*cpu,marker=1000+17*trial+43*cpu,c1=initial+delta;
   bool wrong=published && !migrated[cpu]; __u64 before=wrong?marker:c1,after=before+next;
   bool bad=originals[cpu]!=c1 || results.writer_before!=before || results.writer_return!=after || results.reader_counter!=after || results.reader_return!=after+next+11;
   bad|=logical.first!=(wrong?c1:after) || logical.second!=(wrong?after:marker) || logical.sum!=c1+after || logical.calls!=2;
   bad|=results.writer_generation!=unsigned(published) || results.reader_generation!=unsigned(published) || results.execution_cpu!=cpu;
   failures+=bad;
   printf("%s,%s,%u,%u,",mode,label,trial,cpu);
   std::vector<__u64> row={initial,marker,delta,next,originals[cpu],results.writer_before,results.writer_return,results.reader_counter,results.reader_return,results.writer_generation,results.reader_generation,s.first,s.second,logical.first,logical.second,s.sum,s.calls,migrated[cpu],results.execution_cpu,bad};
   for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  }
  if(!snapshot("following_returned") || results.writer_calls!=8 || results.reader_calls!=8 || results.migrations!=(policy==1?3:policy==2?4:0)) return 15;
  if(compiled && published) { wc=bpf_link__destroy(wl); rc=bpf_link__destroy(rl); if(wc || rc) return 16; }
  bindings<<mode<<','<<label<<','<<trial<<',';
  if(compiled && published) bindings<<wa<<','<<ra<<','<<wc<<','<<rc<<','<<map_id(state)<<','<<map_id(writer_map)<<','<<map_id(reader_map); else bindings<<",,,,,,";
  bindings<<'\n'; bindings.flush();
  if(writer) bpf_object__close(writer); if(reader) bpf_object__close(reader);
 }
 bpf_prog_info info={}; __u32 size=sizeof(info);
 if(compiled && bpf_prog_get_info_by_fd(target,&info,&size)) return 17;
 failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(base) bpf_object__close(base); return failures?18:0;
}
