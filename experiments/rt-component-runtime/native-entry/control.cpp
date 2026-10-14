// SPDX-License-Identifier: GPL-2.0-only
// Observation and syscall transport. Publication/recovery execute in compiled C.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include "manager.h"
#include "../../../tools/componentizer/idioms/field_authority.h"
#include "../time_transport.h"
struct Observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work;};
using Clock=std::chrono::steady_clock;
static void need(bool yes,const char *name){if(!yes){fprintf(stderr,"%s errno=%d\n",name,errno);std::exit(7);}}
static long long ns(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
int main(int argc,char **argv){
 need(argc==2,"mode");bool compiled=!strcmp(argv[1],"compiled");need(compiled||!strcmp(argv[1],"native"),"mode value");unsigned failures=0;
 const char *symbols[]={"inode_just_drop","pid_delete_dentry","shmem_file_open"};const char *entries[]={"rt_drop","rt_delete","rt_open"};const char *sections[]={".data.drop",".data.del",".data.open"};const char *variables[]={"drop","del","open"};
 std::atomic<unsigned> tids[8]={};std::atomic<bool> go[8]={},done[8]={};std::thread workers[8];int held_results[8]={};
 for(unsigned i=0;i<8;++i)workers[i]=std::thread([&,i](){tids[i].store(syscall(__NR_gettid));while(!go[i].load())std::this_thread::yield();int fd=open("/tmp/rt-fs/hold",O_CREAT|O_RDWR,0600);held_results[i]=fd<0?-errno:0;if(fd>=0)close(fd);done[i].store(true);});
 for(unsigned i=0;i<8;++i)while(!tids[i].load())std::this_thread::yield();
 bpf_object *manager=nullptr,*objects[2]={};int manager_fd=-1,fds[2][3]={};Blob memory,journal,obs[2][3];struct rt_native_state state={};std::vector<char> log(16<<20);
 std::ofstream operations("/output/operations.csv"),counts("/output/counts.csv"),trials("/output/trials.csv"),cases("/output/cases.csv"),programs("/output/programs.csv"),controls("/output/controls.csv"),call_times("/output/call-times.csv");
 controls<<"name,result,expected,passed\n";
 call_times<<"trial,calls,elapsed_ns\n";
 operations<<"trial,operation,result,elapsed_ns\n";counts<<"trial,version,entry,entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last\n";trials<<"trial,old_version,new_version,held_in_flight,update_result,update_ns,epoch,state,rollback_result,rollback_epoch,rollback_applied,held_first,held_last\n";cases<<"trial,index,write_count,read_count,content_equal,open_error\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
 if(compiled){manager=bpf_object__open_file("/manager.o",nullptr);need(!libbpf_get_error(manager),"manager open");auto *p=bpf_object__find_program_by_name(manager,"rt_native_manager");need(p,"manager program");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int r=bpf_object__load(manager);std::ofstream("/output/manager-verifier.log")<<log.data();need(!r,"manager load");bpf_program__set_log_buf(p,nullptr,0);manager_fd=bpf_program__fd(p);memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_native_state",sizeof(state));journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_native_set",sizeof(ebpfos_tracing_set));}
 auto write=[&](){if(compiled)memory.write(&state,sizeof(state));};
 auto call=[&](unsigned operation,unsigned index=0,unsigned fd=0,unsigned epoch=0){rt_native_request req={operation,index,fd,epoch,0};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&req;run.ctx_size_in=sizeof(req);need(!bpf_prog_test_run_opts(manager_fd,&run)&&!run.retval,"compiled manager invocation");return req.result;};
 auto operation=[&](int trial,unsigned op,unsigned index=0,unsigned fd=0,unsigned epoch=0){auto start=Clock::now();int r=call(op,index,fd,epoch);operations<<trial<<','<<op<<','<<r<<','<<ns(start)<<'\n';operations.flush();return r;};
 auto read=[&](unsigned v,unsigned e){Observation x={};if(compiled)obs[v][e].read(&x,sizeof(x));return x;};
 auto *types=btf__load_vmlinux_btf();need(!libbpf_get_error(types),"native BTF");
 if(compiled)for(unsigned v=0;v<2;++v){
  std::string path="/component"+std::to_string(v+1)+".o";objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(objects[v]),"component open");need(!bpf_object__prepare(objects[v]),"component prepare");
  Blob config;config.locate(objects[v],bpf_object__find_map_by_name(objects[v],".data.setting"),".data.setting","setting",64);unsigned long long ids[8];for(unsigned i=0;i<8;++i)ids[i]=tids[i].load();config.write(ids,sizeof(ids));
  std::string table="/fields"+std::to_string(v+1)+".tsv";ebpfos_field_authority *authority=nullptr;need(!ebpfos_field_authority_open(table.c_str(),&authority),"source write table");
  for(unsigned e=0;e<3;++e){
   auto *p=bpf_object__find_program_by_name(objects[v],entries[e]);need(p,"entry program");int target=btf__find_by_name_kind(types,symbols[e],BTF_KIND_FUNC);need(target>0,"target BTF");
   state.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[v])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};state.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(state.description.instructions<=2048&&state.description.functions<=64,"prepared size");
   memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));
   bpf_prog_load_opts auth={};auth.sz=sizeof(auth);auth.func_info=bpf_program__func_info(p);auth.func_info_cnt=bpf_program__func_info_cnt(p);auth.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(objects[v]),&auth,authority),"bind source write authority");state.count=auth.ebpfos_field_access_cnt;need(state.count<=128,"field count");if(state.count)memcpy(state.fields,auth.ebpfos_field_accesses,state.count*sizeof(state.fields[0]));write();
   if(v==0){
    auto deny=[&](const char *name,int expected){write();memset(log.data(),0,log.size());int r=operation(-2,1,e);std::ofstream(std::string("/output/control-")+name+".log")<<log.data();controls<<name<<','<<r<<','<<expected<<','<<(r==expected)<<'\n';controls.flush();need(r==expected,name);};
    if(e==0){
     state.description.flags=0;deny("missing-component-contract",-EPERM);state.description.flags=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;deny("sleepable-entry",-EINVAL);state.description.flags=BPF_F_EBPFOS_COMPONENT;
     state.attachment.btf_id=btf__find_by_name_kind(types,"inode",BTF_KIND_STRUCT);deny("nonfunction-target",-EINVAL);
     state.attachment.btf_id=btf__find_by_name_kind(types,"dget_parent",BTF_KIND_FUNC);need(state.attachment.btf_id>0,"pointer-return control target");deny("pointer-return-target",-EINVAL);
     state.attachment.btf_id=target;state.attachment.expected_type=BPF_MODIFY_RETURN;state.description.flags=0;deny("legacy-modification-policy",-EINVAL);state.attachment.expected_type=BPF_TRACE_REPLACE;state.description.flags=BPF_F_EBPFOS_COMPONENT;
    }
    if(e==2){unsigned n=state.count;need(n>0,"actual source write declaration");state.count=0;deny("missing-field-authority",-EACCES);state.count=n;unsigned owner=state.fields[0].func_info_idx;state.fields[0].func_info_idx=0;deny("wrong-function-field-authority",-EACCES);state.fields[0].func_info_idx=owner;}
   }
   write();memset(log.data(),0,log.size());fds[v][e]=operation(-1,1,e);std::ofstream("/output/v"+std::to_string(v+1)+"-"+symbols[e]+"-verifier.log")<<log.data();need(fds[v][e]>=0,"compiled original entry load");
   obs[v][e].locate(objects[v],bpf_object__find_map_by_name(objects[v],sections[e]),sections[e],variables[e],sizeof(Observation));bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(fds[v][e],&info,&size),"program readback");programs<<v+1<<','<<symbols[e]<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  ebpfos_field_authority_close(authority);
 }
 if(compiled){
  // A diagnostic literal-zero body distinguishes full replacement from the
  // legacy fmod_ret fall-through. It is not a translated Linux implementation.
  auto *p=bpf_object__find_program_by_name(objects[0],"rt_zero_control");need(p,"zero control program");
  auto source=state;state.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[0])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};
  int target=btf__find_by_name_kind(types,"__x64_sys_rseq",BTF_KIND_FUNC);need(target>0,"zero control native target");state.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};state.count=0;
  memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));write();memset(log.data(),0,log.size());int fd=operation(-2,1,0);std::ofstream("/output/zero-control-verifier.log")<<log.data();need(fd>=0,"zero control load");
  auto probe=[&](const char *name,long expected){errno=0;long result=syscall(__NR_rseq,0,32,0,0);long observed=result<0?-errno:result;controls<<name<<','<<observed<<','<<expected<<','<<(observed==expected)<<'\n';controls.flush();need(observed==expected,name);};
  probe("native-return-before-control",-ENOSYS);int registration=operation(-2,8,0,fd);need(registration>=0,"zero control registration");probe("zero-return-replaces-native",0);need(!operation(-2,9,0,registration),"zero control inverse");need(!operation(-2,5,0,registration),"zero control link close");probe("native-return-after-control",-ENOSYS);need(!operation(-2,5,0,fd),"zero control descriptor close");state=source;write();
 }
 if(compiled)for(unsigned e=0;e<3;++e)need(operation(-1,2,e,fds[0][e])>=0,"initial original entry binding");
 if(compiled){int result=operation(-2,8,0,fds[1][0]);controls<<"exclusive-replacement-binding,"<<result<<','<<-EBUSY<<','<<(result==-EBUSY)<<'\n';controls.flush();need(result==-EBUSY,"exclusive replacement binding");}
 unsigned current=0;
 for(unsigned trial=0;trial<8;++trial){unsigned next=current^1;int rollback=0;ebpfos_tracing_set rolled={};
  if(compiled){ebpfos_tracing_set before={},after={};journal.read(&before,sizeof(before));int stale=operation(trial,6,0,0,0);journal.read(&after,sizeof(after));bool same=!memcmp(&before,&after,sizeof(before));controls<<"stale-group-epoch-"<<trial<<','<<stale<<','<<-ESTALE<<','<<(stale==-ESTALE&&same)<<'\n';failures+=stale!=-ESTALE||!same;}
  if(compiled){for(unsigned e=0;e<3;++e)state.next[e]=fds[next][e];state.next[1]=fds[next][0];write();rollback=operation(trial,6,0,0,trial+1);failures+=rollback!=-EINVAL;journal.read(&rolled,sizeof(rolled));failures+=rolled.epoch!=trial+1||rolled.state!=EBPFOS_TRACING_SET_IDLE||rolled.applied!=0;for(unsigned e=0;e<3;++e)failures+=rolled.bindings[e].program_fd!=(unsigned)fds[current][e];for(unsigned e=0;e<3;++e)state.next[e]=fds[next][e];write();}
  auto held_before=read(current,2);go[trial].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);while(read(current,2).held_entered==held_before.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current,2).held_entered>held_before.held_entered,"old original call held");}
  pid_t child=fork();need(child>=0,"BusyBox fork");if(!child){std::string output="/output/busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  auto start=Clock::now();int update=0;bool in_flight=compiled&&!done[trial].load();if(compiled)update=operation(trial,6,0,0,trial+1);long long update_ns=ns(start);workers[trial].join();failures+=held_results[trial]!=0||update!=0;
  auto held_after=read(current,2);if(compiled)failures+=!in_flight||held_after.held_entered!=held_before.held_entered+1||held_after.held_completed!=held_before.held_completed+1||held_after.first!=current+1||held_after.last!=current+1;
  int status=0;need(waitpid(child,&status,0)==child,"BusyBox wait");failures+=status!=0;
  for(unsigned i=0;i<32;++i){std::string path="/tmp/rt-fs/case-"+std::to_string(i);errno=0;int fd=open(path.c_str(),O_CREAT|O_RDWR|O_TRUNC,0600),error=fd<0?errno:0;char value[32],actual[32]={};int size=snprintf(value,sizeof(value),"trial %u item %u",trial,i);long written=fd<0 ? -1 : ::write(fd,value,size),got=-1;if(fd>=0){lseek(fd,0,SEEK_SET);got=::read(fd,actual,sizeof(actual));close(fd);unlink(path.c_str());}bool same=got==size&&!memcmp(value,actual,size);failures+=written!=size||!same;cases<<trial<<','<<i<<','<<written<<','<<got<<','<<same<<','<<error<<'\n';}
  Observation retired[3]={read(current,0),read(current,1),read(current,2)};
  auto ordinary_start=Clock::now();
  for(unsigned i=0;i<256;++i){int fd=open("/tmp/rt-fs/ordinary",O_CREAT|O_RDWR,0600);need(fd>=0,"ordinary open");close(fd);}
  call_times<<trial<<",256,"<<ns(ordinary_start)<<'\n';call_times.flush();
  if(compiled)for(unsigned e=0;e<3;++e){auto now=read(current,e);failures+=memcmp(&now,&retired[e],sizeof(now))!=0;}
  ebpfos_tracing_set final={};if(compiled){journal.read(&final,sizeof(final));failures+=final.epoch!=trial+2||final.state!=EBPFOS_TRACING_SET_IDLE;}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<in_flight<<','<<update<<','<<update_ns<<','<<final.epoch<<','<<final.state<<','<<rollback<<','<<rolled.epoch<<','<<rolled.applied<<','<<held_after.first<<','<<held_after.last<<'\n';trials.flush();
  for(unsigned v=0;v<2;++v)for(unsigned e=0;e<3;++e){auto x=read(v,e);counts<<trial<<','<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.bad<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<'\n';if(compiled)failures+=x.entered!=x.completed||x.entered!=x.zero+x.nonzero||x.bad;}
  counts.flush();current=next;
 }
 if(compiled){ebpfos_tracing_set last={};journal.read(&last,sizeof(last));for(unsigned e=0;e<3;++e)need(!operation(8,4,e,0,last.bindings[e].epoch),"registration inverse");for(unsigned v=0;v<2;++v)for(unsigned e=0;e<3;++e)need(!operation(8,5,e,fds[v][e]),"source descriptor close");}
 std::ofstream("/output/verdict.csv")<<"implementation,explicit_cases,workloads,switches,rollbacks,failures\n"<<(compiled?"compiled":"native")<<",256,8,"<<(compiled?8:0)<<','<<(compiled?8:0)<<','<<failures<<'\n';btf__free(types);for(auto *o:objects)bpf_object__close(o);bpf_object__close(manager);return failures?1:0;
}
