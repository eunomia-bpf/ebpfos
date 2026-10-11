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

extern "C" void native_call(shared_state *, observations *, __u64);
extern "C" void native_migrate(shared_state *, undo_record *, observations *);
extern "C" void native_check(shared_state *, undo_record *, observations *);
extern "C" void native_apply(shared_state *, undo_record *, observations *, unsigned);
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
static bool read_map(int fd,void *value) { unsigned key=0; return bpf_map_lookup_elem(fd,&key,value)==0; }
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
 stages<<"mode,policy,trial,phase,present,counter,marker,sum,calls,identity,journal_active,journal_identity,journal_key,journal_permit,operation,execution_cpu,error,writer_before,writer_return,reader_counter,reader_return,writer_calls,reader_calls,migrations,undo_applied,undo_skipped,saved_identity,current_identity,creates,deletes,failed_inserts,checked_identity,check_matches,checks,apply_identity\n";
 printf("mode,policy,trial,initial_A,marker_A,identity_A,initial_B,marker_B,identity_B,original_delta,following_delta,original_return,failed_insert_error,saved_identity,current_identity,undo_applied,undo_skipped,writer_before,writer_return,reader_counter,reader_return,final_counter,final_marker,final_sum,final_calls,final_identity,source_entries,writer_calls,reader_calls,migrations,creates,deletes,failed_inserts,checked_identity,check_matches,checks,apply_identity,journal_permit,errors\n");
 unsigned failures=0,total_entries=0,recursion=0; const __u64 deltas[]={1,3,7,19};
 for(unsigned policy=0;policy<4;policy++) for(unsigned trial=0;trial<16;trial++) {
  const char *label=policy==0?"no_migration":policy==1?"saved_check":policy==2?"recheck_on_apply":"reuse_after_apply";
  __u64 initial=100+13*trial,marker=1000+17*trial,id=100+2*trial;
  __u64 fresh=200+23*trial,fresh_marker=2000+29*trial,fresh_id=id+1,delta=deltas[trial%4],next=delta+2;
  bpf_object *base=nullptr; int target=-1,state=-1,report=-1,journal=-1;
  shared_state *native=nullptr; observations result={}; undo_record log={}; unsigned entries=0;
  if(compiled) {
   std::string name="base-"+std::to_string(policy)+"-"+std::to_string(trial);
   base=load(name); if(!base) return 3;
   target=bpf_program__fd(bpf_object__next_program(base,nullptr));
   state=bpf_map__fd(bpf_object__find_map_by_name(base,"state")); report=bpf_map__fd(bpf_object__find_map_by_name(base,"report")); journal=bpf_map__fd(bpf_object__find_map_by_name(base,"journal"));
   if(!machine(target,name)) return 4;
   for(auto item:{std::pair<int,const char *>{state,"state"},{report,"report"},{journal,"journal"}}) describe_map(item.first,name,item.second,maps);
  }
  auto invoke=[&](unsigned cpu,unsigned operation,__u64 x=0,__u64 y=0,__u64 z=0) {
   if(!pin(cpu)) return false;
   entries++;
   if(compiled) {
    unsigned char packet[64]={}; packet[12]=8; __sk_buff ctx={}; ctx.mark=operation; ctx.cb[0]=x; ctx.cb[1]=y; ctx.cb[2]=z;
    bpf_test_run_opts opts={}; opts.sz=sizeof(opts); opts.data_in=packet; opts.data_size_in=sizeof(packet); opts.ctx_in=&ctx; opts.ctx_size_in=sizeof(ctx); opts.repeat=1;
    if(bpf_prog_test_run_opts(target,&opts) || opts.retval || !read_map(report,&result)) return false;
   } else {
    result.operation=operation; result.execution_cpu=sched_getcpu(); result.error=0;
    if(operation==CREATE || operation==FULL_INSERT) {
     if(native) { result.error=operation==FULL_INSERT?-E2BIG:-EEXIST; if(operation==FULL_INSERT) result.failed_inserts++; }
     else { native=new shared_state{x,y,0,0,z}; result.creates++; }
    } else if(operation==DELETE) {
     if(!native) result.error=-ENOENT;
     else { delete native; native=nullptr; result.deletes++; }
    } else if(!native) result.error=-ENOENT;
    else if(operation==CALL) native_call(native,&result,x);
    else if(operation==MIGRATE) native_migrate(native,&log,&result);
    else if(operation==CHECK) native_check(native,&log,&result);
    else if(operation==APPLY) native_apply(native,&log,&result,x);
   }
   return result.execution_cpu==cpu && result.error==(operation==FULL_INSERT?-E2BIG:0);
  };
  auto snapshot=[&](const char *phase) {
   shared_state observed={}; bool present=native!=nullptr;
   if(compiled) {
    unsigned key=0; int rc=bpf_map_lookup_elem(state,&key,&observed);
    present=rc==0; if(rc && errno!=ENOENT) return false;
    if(!read_map(journal,&log) || !read_map(report,&result)) return false;
   } else if(native) observed=*native;
   stages<<mode<<','<<label<<','<<trial<<','<<phase<<','<<present;
   for(auto v:{observed.counter,observed.marker,observed.sum,observed.calls,observed.identity,log.active,log.identity,log.key,log.permit,result.operation,result.execution_cpu}) stages<<','<<v;
   stages<<','<<result.error;
   for(auto v:{result.writer_before,result.writer_return,result.reader_counter,result.reader_return,result.writer_calls,result.reader_calls,result.migrations,result.undo_applied,result.undo_skipped,result.saved_identity,result.current_identity,result.creates,result.deletes,result.failed_inserts,result.checked_identity,result.check_matches,result.checks,result.apply_identity}) stages<<','<<v;
   stages<<'\n'; stages.flush(); return true;
  };
  auto replace=[&] {
   bool okay=false;
   std::thread mutator([&]{okay=invoke(1,DELETE) && invoke(1,CREATE,fresh,fresh_marker,fresh_id);}); mutator.join(); return okay;
  };
  if(!invoke(2,CREATE,initial,marker,id) || !snapshot("created_A") || !invoke(2,CALL,delta) || !snapshot("original_returned")) return 5;
  __u64 original=result.writer_return;
  if(policy && !invoke(2,MIGRATE)) return 6;
  if(!snapshot("migration_finished")) return 6;
  if(!invoke(2,FULL_INSERT,555,999,777) || !snapshot("insertion_failed")) return 7;
  __s64 failure=result.error;
  if(!invoke(2,CHECK) || !snapshot("checked")) return 8;
  if(policy!=3 && !replace()) return 8;
  if(!snapshot("population_changed") || !invoke(2,APPLY,policy==2) || !snapshot("applied")) return 9;
  if(policy==3 && !replace()) return 10;
  if(!snapshot("replacement_ready") || !invoke(2,CALL,next) || !snapshot("following_returned")) return 11;
  shared_state final={}; if(compiled) { if(!read_map(state,&final)) return 12; } else final=*native;
  __u64 before=policy==1?fresh_marker:fresh,after=before+next;
  bool bad=original!=initial+delta || failure!=-E2BIG || result.writer_before!=before || result.writer_return!=after || result.reader_counter!=after || result.reader_return!=after+next+11;
  bad|=final.counter!=after || final.marker!=(policy==1?fresh:fresh_marker) || final.sum!=after || final.calls!=1 || final.identity!=fresh_id;
  bad|=result.writer_calls!=2 || result.reader_calls!=2 || result.migrations!=unsigned(policy!=0) || result.undo_applied!=unsigned(policy==1 || policy==3) || result.undo_skipped!=unsigned(policy==2);
  bad|=result.saved_identity!=(policy?id:0) || result.current_identity!=(policy==3?id:policy?fresh_id:0) || result.creates!=2 || result.deletes!=1 || result.failed_inserts!=1;
  if(!invoke(2,DELETE) || !snapshot("cleaned_up") || log.active || result.deletes!=2 || native) return 13;
  bad|=result.checked_identity!=(policy?id:0) || result.check_matches!=unsigned(policy!=0) || result.checks!=unsigned(policy!=0) || result.apply_identity!=(policy==3?id:policy?fresh_id:0) || log.permit!=unsigned(policy!=0);
  bad|=entries!=(policy?10u:9u); failures+=bad; total_entries+=entries;
  printf("%s,%s,%u,",mode,label,trial);
  std::vector<__u64> first={initial,marker,id,fresh,fresh_marker,fresh_id,delta,next,original};
  for(auto v:first) printf("%llu,",v); printf("%lld",failure);
  std::vector<__u64> rest={result.saved_identity,result.current_identity,result.undo_applied,result.undo_skipped,result.writer_before,result.writer_return,result.reader_counter,result.reader_return,final.counter,final.marker,final.sum,final.calls,final.identity,entries,result.writer_calls,result.reader_calls,result.migrations,result.creates,result.deletes,result.failed_inserts,result.checked_identity,result.check_matches,result.checks,result.apply_identity,log.permit,bad};
  for(auto v:rest) printf(",%llu",v); printf("\n"); fflush(stdout);
  if(compiled) { bpf_prog_info info={}; __u32 bytes=sizeof(info); if(bpf_prog_get_info_by_fd(target,&info,&bytes)) return 14; recursion+=info.recursion_misses; bpf_object__close(base); }
 }
 std::ofstream("/output/verdict.csv")<<"failures,recursion_misses,source_entries\n"<<failures<<','<<recursion<<','<<total_entries<<'\n';
 return failures || recursion?15:0;
}
