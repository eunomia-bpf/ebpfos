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
int main(int argc,char **argv) {
 if(argc!=2) return 2;
 bool compiled=!strcmp(argv[1],"compiled"); if(!compiled && strcmp(argv[1],"native")) return 2;
 if(!pin(2)) return 2;
 layouts.open("/output/layouts.csv"); layouts<<"program,member,record_bytes,offset,member_bytes\n";
 bpf_object *base=nullptr; int target=-1,state=-1,report=-1;
 if(compiled) {
  base=load("/component.o","base"); if(!base) return 3;
  target=bpf_program__fd(bpf_object__next_program(base,nullptr));
  state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report"));
  if(!machine(target,"base")) return 4;
 }
 printf("mode,policy,trial,initial_counter,initial_marker,original_delta,middle_delta,following_delta,middle_writer_before,middle_writer_return,middle_reader_counter,middle_reader_return,middle_writer_generation,middle_reader_generation,middle_counter,middle_marker,middle_sum,following_writer_before,following_writer_return,following_reader_counter,following_reader_return,following_writer_generation,following_reader_generation,final_counter,final_marker,final_sum,final_calls,counter_shortfall,migrations,writer_calls,reader_calls,errors\n");
 std::ofstream stages("/output/stages.csv"),bindings("/output/bindings.csv");
 stages<<"mode,policy,trial,phase,layout_changed,wire_first,wire_second,counter,marker,sum,calls,writer_before,writer_after,writer_return,reader_counter,reader_return,writer_generation,reader_generation,writer_calls,reader_calls,migrations\n";
 bindings<<"mode,policy,trial,first_writer,first_reader,writer_attach,reader_attach,writer_close,reader_close,original_map_id,writer_map_id,reader_map_id\n";
 unsigned failures=0; const __u64 deltas[]={1,3,7,19};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *mode=compiled?"compiled":"native",*label=policy==0?"no_replacement":policy==1?"writer_only":policy==2?"reader_only":"both_updated";
  bool published=policy!=0,writer_bound=false,reader_bound=false,migrated=false;
  __u64 initial=100+13*trial,marker=1000+17*trial,delta=deltas[trial%4],middle_delta=delta+2,last_delta=delta+4;
  wire_state storage={initial,marker,0,0}; observations results={};
  if(compiled && (!write_map(state,&storage) || !write_map(report,&results))) return 5;
  bpf_object *writer=nullptr,*reader=nullptr; bpf_link *wl=nullptr,*rl=nullptr; int wa=0,ra=0,wc=0,rc=0;
  int writer_map=-1,reader_map=-1;
  if(compiled && published) {
   std::string suffix=std::to_string(policy)+"-"+std::to_string(trial);
   writer=load("/writer.o","w-"+suffix,target,state,report,"version_write"); reader=load("/reader.o","r-"+suffix,target,state,report,"version_read");
   if(!writer || !reader) return 6;
   writer_map=bpf_map__fd(bpf_object__find_map_by_name(writer,"state")); reader_map=bpf_map__fd(bpf_object__find_map_by_name(reader,"state"));
   if(!machine(bpf_program__fd(bpf_object__next_program(writer,nullptr)),"w-"+suffix) || !machine(bpf_program__fd(bpf_object__next_program(reader,nullptr)),"r-"+suffix)) return 7;
  }
  auto invoke=[&](__u64 amount,unsigned operation=0) {
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=operation; ctx.cb[0]=amount; ctx.cb[1]=amount>>32;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    return bpf_prog_test_run_opts(target,&opts)==0 && opts.retval==0;
   }
   if(operation==1) { native_migrate(&storage,&results); return true; }
   results.writer_return=(writer_bound?native_new_write:native_original_write)(&storage,&results,amount);
   results.reader_return=(reader_bound?native_new_read:native_original_read)(&storage,&results,amount+11); return true;
  };
  auto bind_writer=[&] { if(compiled) wa=attach(writer,target,"version_write",&wl); if(wa) return false; writer_bound=true; return true; };
  auto bind_reader=[&] { if(compiled) ra=attach(reader,target,"version_read",&rl); if(ra) return false; reader_bound=true; return true; };
  auto snapshot=[&](const char *phase) {
   if(compiled && (!read_map(state,&storage) || !read_map(report,&results))) return false;
   wire_state logical=migrated?reordered(storage):storage;
   stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<migrated;
   for(auto v:{storage.first,storage.second,logical.first,logical.second,storage.sum,storage.calls,results.writer_before,results.writer_after,results.writer_return,results.reader_counter,results.reader_return,results.writer_generation,results.reader_generation,results.writer_calls,results.reader_calls,results.migrations}) stages<<','<<v;
   stages<<'\n'; stages.flush(); return true;
  };
  if(!snapshot("initialized") || !invoke(delta) || !snapshot("original_returned")) return 8;
  if(published) { if(!invoke(0,1)) return 9; migrated=true; }
  if(!snapshot("migrated")) return 10;
  if((policy==1 || policy==3) && !bind_writer()) return 11;
  if((policy==2 || policy==3) && !bind_reader()) return 11;
  if(!snapshot("first_publication") || !invoke(middle_delta) || !snapshot("middle_returned")) return 12;
  observations middle=results; wire_state middle_state=migrated?reordered(storage):storage;
  if(published && ((!writer_bound && !bind_writer()) || (!reader_bound && !bind_reader()))) return 13;
  if(!snapshot("complete_publication") || !invoke(last_delta) || !snapshot("following_returned")) return 14;
  wire_state final=migrated?reordered(storage):storage;
  __u64 c1=initial+delta,c2=c1+middle_delta,c3=c2+last_delta,mid_writer=policy==2?marker+middle_delta:c2;
  __u64 mid_reader=policy==1?marker:policy==2?c1:c2,last_before=policy==2?c1:c2;
  bool bad=middle.writer_before!=(policy==2?marker:c1) || middle.writer_return!=mid_writer || middle.reader_counter!=mid_reader || middle.reader_return!=mid_reader+middle_delta+11 || middle.writer_generation!=unsigned(policy==1 || policy==3) || middle.reader_generation!=unsigned(policy==2 || policy==3);
  bad|=middle_state.first!=(policy==2?c1:c2) || middle_state.second!=(policy==2?marker+middle_delta:marker) || middle_state.sum!=c1+mid_writer || middle_state.calls!=2;
  bad|=results.writer_before!=last_before || results.writer_return!=last_before+last_delta || results.reader_counter!=final.first || results.reader_return!=final.first+last_delta+11 || final.first!=last_before+last_delta || final.second!=middle_state.second || final.sum!=c1+mid_writer+final.first || final.calls!=3 || results.writer_calls!=3 || results.reader_calls!=3 || results.writer_generation!=unsigned(published) || results.reader_generation!=unsigned(published) || results.migrations!=unsigned(published);
  failures+=bad;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> row={initial,marker,delta,middle_delta,last_delta,middle.writer_before,middle.writer_return,middle.reader_counter,middle.reader_return,middle.writer_generation,middle.reader_generation,middle_state.first,middle_state.second,middle_state.sum,results.writer_before,results.writer_return,results.reader_counter,results.reader_return,results.writer_generation,results.reader_generation,final.first,final.second,final.sum,final.calls,c3-final.first,results.migrations,results.writer_calls,results.reader_calls,bad};
  for(unsigned i=0;i<row.size();i++) printf("%s%llu",i?",":"",row[i]); printf("\n"); fflush(stdout);
  if(compiled && published) { wc=bpf_link__destroy(wl); rc=bpf_link__destroy(rl); if(wc || rc) return 15; }
  bindings<<mode<<','<<label<<','<<trial<<','<<unsigned(policy==1 || policy==3)<<','<<unsigned(policy==2 || policy==3)<<',';
  if(compiled && published) bindings<<wa<<','<<ra<<','<<wc<<','<<rc<<','<<map_id(state)<<','<<map_id(writer_map)<<','<<map_id(reader_map); else bindings<<",,,,,,";
  bindings<<'\n'; bindings.flush();
  if(writer) bpf_object__close(writer); if(reader) bpf_object__close(reader);
 }
 bpf_prog_info info={}; __u32 size=sizeof(info);
 if(compiled && bpf_prog_get_info_by_fd(target,&info,&size)) return 16;
 failures+=info.recursion_misses!=0;
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses\n"<<failures<<','<<info.recursion_misses<<'\n';
 if(base) bpf_object__close(base); return failures?17:0;
}
