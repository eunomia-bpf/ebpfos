// SPDX-License-Identifier: GPL-2.0-only
// Test transport. Compiled C loads, registers, updates and closes; Linux is the oracle.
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
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include "switch_manager.h"
#include "../time_transport.h"
extern "C" {
int native_rseq_switch_manager(rt_rseq_switch_request *);
extern struct rt_rseq_manager_state native_rseq_manager_state;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
}
struct Counts {unsigned long long entered,calls,completed,bad;};
struct Hold {unsigned long long tid,entered,stop,timed_out,first,last;};
struct Exits {unsigned long long exits,bad;};
using Clock=std::chrono::steady_clock;
static void require(bool ok,const char *what){if(!ok){fprintf(stderr,"%s errno=%d\n",what,errno);std::exit(7);}}
static long long elapsed(Clock::time_point from){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-from).count();}
int main(int argc,char **argv){
 require(argc==2,"mode");bool compiled=!strcmp(argv[1],"compiled");require(compiled||!strcmp(argv[1],"native"),"mode value");
 unsigned failures=0;std::vector<char> log(16<<20);
 auto *observer=bpf_object__open_file("/observer.o",nullptr);require(!libbpf_get_error(observer),"observer open");require(!bpf_object__load(observer),"observer load");
 auto *observer_program=bpf_object__find_program_by_name(observer,"rt_rseq_exit");auto *exit_link=bpf_program__attach_trace(observer_program);require(!libbpf_get_error(exit_link),"sys_exit observer");
 Blob exits;exits.locate(observer,bpf_object__find_map_by_name(observer,".bss"),".bss","rt_rseq_exit_counts",sizeof(Exits));
 bpf_object *manager=nullptr,*components[2]={};int manager_fd=-1,fds[2]={-1,-1},link=-1,wrong_target_fd=-1,sleepable_fd=-1;Blob memory,journal,observations[2],holds[2];struct rt_rseq_manager_state state={};
 std::ofstream ordinary("/output/ordinary.csv");ordinary<<"trial,index,call_ns\n";
 std::ofstream refusals("/output/refusals.csv");refusals<<"trial,epoch_before,epoch_after,state_before,state_after,unchanged\n";
 std::ofstream programs("/output/programs.csv"),operations("/output/operations.csv"),switches("/output/switches.csv"),cases("/output/cases.csv"),counts("/output/counts.csv");
 programs<<"variant,program_id,attach_btf_id,slots,functions,jit_bytes\n";
 operations<<"name,result,elapsed_ns\n";
 switches<<"trial,probes,old_version,new_version,held_entered,new_calls_while_held,update_returned_while_held,update_result,held_first,held_last,held_timeout,held_result,held_errno,publication_observed_ns,update_return_ns,release_to_return_ns,waiting_state,waiting_epoch,final_state,final_epoch\n";
 cases<<"trial,index,argument0,length,flags,signature,result,error\n";
 counts<<"phase,variant,entered,calls,completed,bad,syscall_exits,bad_returns\n";
 if(compiled){manager=bpf_object__open_file("/manager.o",nullptr);require(!libbpf_get_error(manager),"manager open");auto *p=bpf_object__find_program_by_name(manager,"rt_rseq_switch_manager");require(p,"manager program");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int error=bpf_object__load(manager);std::ofstream("/output/manager-verifier.log")<<log.data();require(!error,"manager load");bpf_program__set_log_buf(p,nullptr,0);manager_fd=bpf_program__fd(p);memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_rseq_manager_state",sizeof(state));journal.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_rseq_binding",sizeof(ebpfos_tracing_binding));}
 auto write=[&](){if(compiled)memory.write(&state,sizeof(state));else native_rseq_manager_state=state;};
 // This serialized cold owner never mutates manager input storage while an update waits.
 auto invoke=[&](unsigned op,unsigned fd=0,unsigned type=0,unsigned next=0,unsigned old=0){rt_rseq_switch_request request={op,fd,type,next,old,0};if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);require(!bpf_prog_test_run_opts(manager_fd,&r)&&!r.retval,"manager invocation");}else require(!native_rseq_switch_manager(&request),"native manager invocation");return request.result;};
 auto operation=[&](const char *name,unsigned op,unsigned fd=0,unsigned type=0,unsigned next=0,unsigned old=0){auto start=Clock::now();int result=invoke(op,fd,type,next,old);operations<<name<<','<<result<<','<<elapsed(start)<<'\n';operations.flush();return result;};
 auto source=[&](unsigned version){Counts s={};if(compiled)observations[version].read(&s,sizeof(s));return s;};
 auto observed=[&](){Exits s={};exits.read(&s,sizeof(s));return s;};
 auto report=[&](const char *phase){auto e=observed();for(unsigned v=0;v<2;++v){auto s=source(v);counts<<phase<<','<<v+1<<','<<s.entered<<','<<s.calls<<','<<s.completed<<','<<s.bad<<','<<e.exits<<','<<e.bad<<'\n';}counts.flush();};
 auto *btf=btf__load_vmlinux_btf();require(!libbpf_get_error(btf),"live BTF");int target=btf__find_by_name_kind(btf,"__x64_sys_rseq",BTF_KIND_FUNC);require(target>0,"rseq BTF");
 if(compiled)for(unsigned v=0;v<2;++v){
  std::string path="/component"+std::to_string(v+1)+".o";components[v]=bpf_object__open_file(path.c_str(),nullptr);require(!libbpf_get_error(components[v]),"component open");require(!bpf_object__prepare(components[v]),"component prepare");auto *p=bpf_object__find_program_by_name(components[v],"rt_rseq_entry");require(p,"entry program");
  state.description={(unsigned)bpf_program__type(p),bpf_program__flags(p),(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(components[v])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};state.attachment={BPF_MODIFY_RETURN,(unsigned)target,0};require(state.description.instructions<=1024&&state.description.functions<=64,"prepared size");memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));write();memset(log.data(),0,log.size());fds[v]=operation("load",1);std::ofstream("/output/component"+std::to_string(v+1)+"-verifier.log")<<log.data();require(fds[v]>=0,"runtime source load");
  observations[v].locate(components[v],bpf_object__find_map_by_name(components[v],".bss"),".bss","rt_rseq_switch_observations",sizeof(Counts));holds[v].locate(components[v],bpf_object__find_map_by_name(components[v],".data.hold"),".data.hold","rt_rseq_switch_hold",sizeof(Hold));
  bpf_prog_info info={};unsigned size=sizeof(info);require(!bpf_prog_get_info_by_fd(fds[v],&info,&size),"loaded readback");programs<<v+1<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
 }
 if(compiled){
  unsigned correct=state.attachment.btf_id;int other=btf__find_by_name_kind(btf,"__x64_sys_close",BTF_KIND_FUNC);require(other>0,"control target BTF");
  state.attachment.btf_id=other;write();memset(log.data(),0,log.size());wrong_target_fd=operation("load-wrong-target-control",1);std::ofstream("/output/wrong-target-verifier.log")<<log.data();require(wrong_target_fd>=0,"control target load");
  state.attachment.btf_id=correct;state.description.flags|=BPF_F_SLEEPABLE;write();memset(log.data(),0,log.size());sleepable_fd=operation("load-sleepable-control",1);std::ofstream("/output/sleepable-verifier.log")<<log.data();require(sleepable_fd>=0,"sleepable control load");
 }
 if(compiled){
  unsigned correct=state.attachment.btf_id;int inode_target=btf__find_by_name_kind(btf,"inode_just_drop",BTF_KIND_FUNC);require(inode_target>0,"admitted inode callback BTF");
  state.attachment.btf_id=inode_target;state.description.flags&=~BPF_F_SLEEPABLE;write();memset(log.data(),0,log.size());
  int rejected=operation("unmodifiable-filesystem-target",1);std::ofstream("/output/unmodifiable-verifier.log")<<log.data();require(rejected==-EINVAL,"preserve ordinary return-modification policy");state.attachment.btf_id=correct;write();
 }
 if(compiled){link=operation("initial-registration",2,fds[0],BPF_MODIFY_RETURN);require(link>=0,"initial registration");}
 unsigned current=0;report("initial");
 for(unsigned trial=0;trial<8;++trial){
  unsigned next=current^1;
  // Invalid updates must preserve the installed source before a real switch.
  if(compiled){ebpfos_tracing_binding before={},after={};journal.read(&before,sizeof(before));failures+=operation("stale-epoch-refusal",4,link,0,fds[next],trial)!=-ESTALE;failures+=operation("stale-old-refusal",5,link,0,fds[next],fds[next])!=-EPERM;failures+=operation("wrong-context-refusal",4,link,0,bpf_program__fd(observer_program),trial+1)!=-EINVAL;failures+=operation("wrong-target-refusal",4,link,0,wrong_target_fd,trial+1)!=-EINVAL;failures+=operation("sleepable-refusal",4,link,0,sleepable_fd,trial+1)!=-EINVAL;journal.read(&after,sizeof(after));bool unchanged=!memcmp(&before,&after,sizeof(before));failures+=!unchanged;refusals<<trial<<','<<before.epoch<<','<<after.epoch<<','<<before.state<<','<<after.state<<','<<unchanged<<'\n';refusals.flush();}
  std::atomic<unsigned> tid{0};std::atomic<bool> go{false},held_done{false},update_done{false};long held_result=0;int held_errno=0,update_result=0;long long update_ns=0;
  std::thread held([&](){tid.store(syscall(__NR_gettid));while(!go.load())std::this_thread::yield();errno=0;held_result=syscall(__NR_rseq,0,32,0,0);held_errno=errno;held_done.store(true);});
  while(!tid.load())std::this_thread::yield();
  Hold hold={tid.load(),0,0,0,0,0};if(compiled)holds[current].write(&hold,sizeof(hold));go.store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);do{holds[current].read(&hold,sizeof(hold));if(hold.entered)break;std::this_thread::yield();}while(Clock::now()<deadline);require(hold.entered,"held old entry");}
  else while(!held_done.load())std::this_thread::yield();
  pid_t child=fork();require(child>=0,"workload fork");if(!child){std::string output="/output/busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  auto before=source(next);auto start=Clock::now();
  std::thread updater;
  if(compiled)updater=std::thread([&](){update_result=invoke(4,link,0,fds[next],trial+1);update_ns=elapsed(start);update_done.store(true);});
  else update_done.store(true);
  unsigned probes=0;long long published_ns=0;Counts new_counts={};
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(4);do{errno=0;long result=syscall(__NR_rseq,0,32,0,0);failures+=result!=-1||errno!=ENOSYS;++probes;new_counts=source(next);if(new_counts.calls>before.calls){published_ns=elapsed(start);break;}std::this_thread::yield();}while(Clock::now()<deadline);require(new_counts.calls>before.calls,"replacement became callable");}
  ebpfos_tracing_binding waiting={},final={};if(compiled)journal.read(&waiting,sizeof(waiting));
  bool returned_held=compiled&&update_done.load();if(compiled)failures+=returned_held||held_done.load()||waiting.state!=EBPFOS_TRACING_UPDATING||waiting.epoch!=trial+1||waiting.program_fd!=(unsigned)fds[current]||waiting.pending_fd!=(unsigned)fds[next];
  auto release=Clock::now();if(compiled){holds[current].read(&hold,sizeof(hold));hold.stop=1;holds[current].write(&hold,sizeof(hold));}
  held.join();if(compiled){updater.join();journal.read(&final,sizeof(final));failures+=final.state!=EBPFOS_TRACING_BOUND||final.epoch!=trial+2||final.program_fd!=(unsigned)fds[next]||final.pending_fd!=0;}auto release_ns=elapsed(release);
  if(compiled)holds[current].read(&hold,sizeof(hold));
  failures+=held_result!=-1||held_errno!=ENOSYS||update_result!=0;
  if(compiled)failures+=hold.timed_out||hold.first!=current+1||hold.last!=current+1;
  for(unsigned i=0;i<64;++i){unsigned long arg=(i&1)?0xdead0000UL+i:0,len=(i*31)&255,flags=i&7,sig=i*0x10001U;auto call_start=Clock::now();errno=0;long result=syscall(__NR_rseq,arg,len,flags,sig);int error=errno;ordinary<<trial<<','<<i<<','<<elapsed(call_start)<<'\n';failures+=result!=-1||error!=ENOSYS;cases<<trial<<','<<i<<','<<arg<<','<<len<<','<<flags<<','<<sig<<','<<result<<','<<error<<'\n';}
  int status=0;require(waitpid(child,&status,0)==child,"workload wait");failures+=status!=0;
  // The synchronous operation has returned; no invocation of the detached old
  // version may appear in any following actual calls, including BusyBox exec.
  auto old_before=source(current);for(unsigned i=0;i<32;++i){errno=0;long result=syscall(__NR_rseq,0,32,0,0);failures+=result!=-1||errno!=ENOSYS;}auto old_after=source(current);
  if(compiled)failures+=memcmp(&old_before,&old_after,sizeof(Counts))!=0;
  switches<<trial<<','<<probes<<','<<current+1<<','<<next+1<<','<<(compiled?hold.entered:0)<<','<<(compiled?new_counts.calls-before.calls:0)<<','<<returned_held<<','<<update_result<<','<<(compiled?hold.first:0)<<','<<(compiled?hold.last:0)<<','<<(compiled?hold.timed_out:0)<<','<<held_result<<','<<held_errno<<','<<published_ns<<','<<update_ns<<','<<release_ns<<','<<waiting.state<<','<<waiting.epoch<<','<<final.state<<','<<final.epoch<<'\n';switches.flush();
  current=next;report(("trial-"+std::to_string(trial)).c_str());
 }
 unsigned long long removed_native_calls=0;
 std::ofstream removals("/output/removals.csv"),remove_cases("/output/remove-cases.csv");
 removals<<"trial,epoch_before,waiting_state,waiting_epoch,final_state,final_epoch,held_first,held_last,held_timeout,remove_returned_held,remove_result,probes,publication_observed_ns,remove_return_ns,release_to_return_ns,retained_fd_update,retained_fd_detach,rebound_epoch,stale_inverse,unchanged_stale_inverse,source_after_remove_unchanged,native_window_calls\n";
 remove_cases<<"trial,index,result,error\n";
 for(unsigned trial=0;trial<8;++trial){
  ebpfos_tracing_binding before={},waiting={},removed={},rebound={};unsigned long long epoch=0;
  int retained=-1;
  if(compiled){
   journal.read(&before,sizeof(before));epoch=before.epoch;retained=dup(link);require(retained>=0,"retained diagnostic link descriptor");
   failures+=operation("wrong-link-detach-refusal",7,bpf_link__fd(exit_link))!=-EOPNOTSUPP;
   failures+=operation("stale-remove-refusal",6,0,0,0,epoch-1)!=-ESTALE;
   ebpfos_tracing_binding after={};journal.read(&after,sizeof(after));failures+=memcmp(&before,&after,sizeof(before))!=0;
  }
  std::atomic<unsigned> tid{0};std::atomic<bool> go{false},held_done{false},remove_done{false};
  long held_result=0;int held_errno=0,remove_result=0;long long remove_ns=0;
  std::thread held([&](){tid.store(syscall(__NR_gettid));while(!go.load())std::this_thread::yield();errno=0;held_result=syscall(__NR_rseq,0,32,0,0);held_errno=errno;held_done.store(true);});
  while(!tid.load())std::this_thread::yield();Hold hold={tid.load(),0,0,0,0,0};
  if(compiled)holds[current].write(&hold,sizeof(hold));go.store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);do{holds[current].read(&hold,sizeof(hold));if(hold.entered)break;std::this_thread::yield();}while(Clock::now()<deadline);require(hold.entered,"held callback before inverse");}
  else while(!held_done.load())std::this_thread::yield();
  auto start=Clock::now();std::thread remover;
  if(compiled)remover=std::thread([&](){remove_result=invoke(6,0,0,0,epoch);remove_ns=elapsed(start);remove_done.store(true);});
  else remove_done.store(true);
  unsigned probes=0;long long published_ns=0;
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(4);bool detached=false;do{
   auto a=source(current);errno=0;long r=syscall(__NR_rseq,0,32,0,0);failures+=r!=-1||errno!=ENOSYS;++probes;auto b=source(current);
   if(a.calls==b.calls){detached=true;++removed_native_calls;published_ns=elapsed(start);break;}
   if(remove_done.load() && remove_result<0){
    journal.read(&waiting,sizeof(waiting));std::ofstream("/output/inverse-refusal.csv")<<"result,state,epoch,expected_epoch\n"<<remove_result<<','<<waiting.state<<','<<waiting.epoch<<','<<epoch<<'\n';
    holds[current].read(&hold,sizeof(hold));hold.stop=1;holds[current].write(&hold,sizeof(hold));held.join();remover.join();require(false,"synchronous native removal refused");
   }
   std::this_thread::yield();
  }while(Clock::now()<deadline);require(detached,"inverse stops new callback entries");journal.read(&waiting,sizeof(waiting));}
  bool returned_held=compiled&&remove_done.load();
  if(compiled)failures+=returned_held||held_done.load()||waiting.state!=EBPFOS_TRACING_REMOVING||waiting.epoch!=epoch;
  auto at_remove=source(current);
  pid_t child=fork();require(child>=0,"removal workload fork");if(!child){std::string output="/output/remove-busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  for(unsigned i=0;i<64;++i){errno=0;long result=syscall(__NR_rseq,0,i,i&7,i*13);int error=errno;failures+=result!=-1||error!=ENOSYS;remove_cases<<trial<<','<<i<<','<<result<<','<<error<<'\n';}
  int status=0;require(waitpid(child,&status,0)==child,"removal workload wait");failures+=status!=0;
  if(compiled)removed_native_calls+=64+65;
  auto after_window=source(current);bool unchanged=!memcmp(&at_remove,&after_window,sizeof(Counts));if(compiled)failures+=!unchanged;
  auto release=Clock::now();if(compiled){holds[current].read(&hold,sizeof(hold));hold.stop=1;holds[current].write(&hold,sizeof(hold));}
  held.join();if(compiled){remover.join();holds[current].read(&hold,sizeof(hold));journal.read(&removed,sizeof(removed));}
  auto release_ns=elapsed(release);failures+=held_result!=-1||held_errno!=ENOSYS||remove_result!=0;
  if(compiled)failures+=hold.first!=current+1||hold.last!=current+1||hold.timed_out||removed.state!=EBPFOS_TRACING_EMPTY||removed.epoch!=epoch||removed.link_fd||removed.program_fd||removed.pending_fd;
  int dead_update=0,dead_detach=0,stale_inverse=0;bool stable=true;
  if(compiled){
   dead_update=operation("retained-detached-link-update",5,retained,0,fds[current^1],fds[current]);failures+=dead_update!=-ENOENT;
   dead_detach=operation("repeat-detach-retained-link",7,retained);failures+=dead_detach!=0;
   failures+=operation("close-retained-link",3,retained)!=0;
   unsigned next=current^1;link=operation("register-next-incarnation",2,fds[next],BPF_MODIFY_RETURN);require(link>=0,"registration after inverse");current=next;
   journal.read(&rebound,sizeof(rebound));failures+=rebound.epoch!=epoch+1||rebound.state!=EBPFOS_TRACING_BOUND;
   failures+=operation("initial-incarnation-inverse-refusal",6,0,0,0,1)!=-ESTALE;
   stale_inverse=operation("preceding-incarnation-inverse-refusal",6,0,0,0,epoch);failures+=stale_inverse!=-ESTALE;
   ebpfos_tracing_binding after={};journal.read(&after,sizeof(after));stable=!memcmp(&rebound,&after,sizeof(after));failures+=!stable;
   auto a=source(current);errno=0;long result=syscall(__NR_rseq,0,32,0,0);failures+=result!=-1||errno!=ENOSYS;auto b=source(current);failures+=b.calls!=a.calls+1;
  }else{errno=0;long result=syscall(__NR_rseq,0,32,0,0);failures+=result!=-1||errno!=ENOSYS;}
  removals<<trial<<','<<epoch<<','<<waiting.state<<','<<waiting.epoch<<','<<removed.state<<','<<removed.epoch<<','<<(compiled?hold.first:0)<<','<<(compiled?hold.last:0)<<','<<(compiled?hold.timed_out:0)<<','<<returned_held<<','<<remove_result<<','<<probes<<','<<published_ns<<','<<remove_ns<<','<<release_ns<<','<<dead_update<<','<<dead_detach<<','<<rebound.epoch<<','<<stale_inverse<<','<<stable<<','<<unchanged<<','<<(compiled?130:129)<<'\n';removals.flush();
  report(("remove-trial-"+std::to_string(trial)).c_str());
 }
 auto final_exits=observed();auto a=source(0),b=source(1);
 if(compiled)failures+=a.entered!=a.calls||a.calls!=a.completed||b.entered!=b.calls||b.calls!=b.completed||a.bad||b.bad||a.calls+b.calls+removed_native_calls!=final_exits.exits;
 failures+=final_exits.bad!=0;
 if(compiled){ebpfos_tracing_binding last={};journal.read(&last,sizeof(last));require(!operation("final-registration-inverse",6,0,0,0,last.epoch),"final inverse");for(unsigned v=0;v<2;++v)require(!operation("close-program",3,fds[v]),"close source");require(!operation("close-control",3,wrong_target_fd),"close target control");require(!operation("close-control",3,sleepable_fd),"close sleepable control");}
 std::ofstream("/output/removal-verdict.csv")<<"implementation,held_removals,rebindings,native_window_calls,failures\n"<<(compiled?"compiled":"native")<<",8,8,"<<removed_native_calls<<','<<failures<<'\n';
 std::ofstream("/output/verdict.csv")<<"implementation,explicit_cases,held_calls,switches,refusals,failures\n"<<(compiled?"compiled":"native")<<",512,8,"<<(compiled?8:0)<<','<<(compiled?40:0)<<','<<failures<<'\n';
 btf__free(btf);bpf_link__destroy(exit_link);for(auto *o:components)bpf_object__close(o);bpf_object__close(manager);bpf_object__close(observer);return failures?1:0;
}
