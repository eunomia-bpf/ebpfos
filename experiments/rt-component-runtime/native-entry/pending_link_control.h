// SPDX-License-Identifier: GPL-2.0-only
// Guest workload and libbpf transport. The compiled manager publishes entries.
#include <time.h>
#include <sys/mount.h>
#include <sys/timex.h>
#ifdef RT_PENDING_EFFECTS
#include "pending_effects_control.h"
#endif
struct PendingLinkGroup {
 using Invoke=SecondaryGroup::Invoke;
 #ifdef RT_PENDING_EFFECTS
 PendingEffects effects;
 #endif
 bool compiled;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob journal,observations[2],trace[2],kinds[2],oracle;
 struct ReleaseTrace {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
 bpf_object *objects[2]={},*observer=nullptr;bpf_link *observer_link=nullptr;
 int descriptors[2]={},gates[8]={};pid_t children[8]={};unsigned current=0;
 std::ofstream cases_out{"/output/pending-cases.csv"},times{"/output/pending-times.csv"};
 std::ofstream operations{"/output/pending-link-operations.csv"},programs{"/output/pending-link-programs.csv"},trials{"/output/pending-link-trials.csv"},counts{"/output/pending-link-counts.csv"};

 explicit PendingLinkGroup(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,result,elapsed_ns,epoch,held_first,held_last,other_journals_unchanged,observer_cpu,publisher_cpu\n";
  counts<<"trial,version,entered,completed,zero,nonzero,busybox,held_entered,held_completed,first,last,work,bad\n";
  cases_out<<"trial,index,realtime,sent,consumed,empty_errno,pending_before,pending_cleared,mask_restored\n";times<<"trial,cases,elapsed_ns\n";

  for(unsigned i=0;i<8;++i){int gate[2];need(!pipe2(gate,O_CLOEXEC),"pending child pipe");pid_t child=fork();need(child>=0,"pending child fork");
   if(!child){close(gate[1]);cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(3);struct sigaction action={};action.sa_handler=pending_handler;if(sigaction(SIGUSR1,&action,nullptr))_exit(3);unsigned long mask=1UL<<(SIGUSR1-1),old=0;if(syscall(SYS_rt_sigprocmask,SIG_BLOCK,&mask,&old,8))_exit(3);char start;if(::read(gate[0],&start,1)!=1)_exit(3);close(gate[0]);if(syscall(SYS_tgkill,getpid(),syscall(SYS_gettid),SIGUSR1)||syscall(SYS_rt_sigprocmask,SIG_SETMASK,&old,nullptr,8)||pending_delivered[0]!=1)_exit(3);_exit(0);}
   close(gate[0]);children[i]=child;gates[i]=gate[1];
  }
 }
 Observation read(unsigned v){Observation value={};(compiled?observations[v]:oracle).read(&value,sizeof(value));return value;}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;std::vector<char> log(32<<20);
  if(!compiled){observer=bpf_object__open_file("/component17.o",nullptr);need(!libbpf_get_error(observer),"pending native observer open");bpf_program *p;bpf_object__for_each_program(p,observer)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"rt_pending_observe"));p=bpf_object__find_program_by_name(observer,"rt_pending_observe");need(p,"pending native observer");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int result=bpf_object__load(observer);std::ofstream("/output/pending-link-native-verifier.log")<<log.data();need(!result,"pending native observer load");bpf_program__set_log_buf(p,nullptr,0);oracle.locate(observer,bpf_object__find_map_by_name(observer,".data.pending"),".data.pending","pending",sizeof(Observation));kinds[0].locate(observer,bpf_object__find_map_by_name(observer,".data.pending_kinds"),".data.pending_kinds","pending_kinds",16);observer_link=bpf_program__attach_trace(p);need(!libbpf_get_error(observer_link),"pending native observer attach");return;}
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_pending_set",sizeof(ebpfos_tracing_set));
  for(unsigned v=0;v<2;++v){std::string path="/component"+std::to_string(v+17)+".o";auto *object=objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object)&&!bpf_object__prepare(object),"pending component prepare");
   Blob setting,signals;setting.locate(object,bpf_object__find_map_by_name(object,".data.pending_setting"),".data.pending_setting","pending_tids",64);signals.locate(object,bpf_object__find_map_by_name(object,".data.pending_signals"),".data.pending_signals","pending_signal_masks",64);unsigned long long ids[8],masks[8];for(unsigned i=0;i<8;++i){ids[i]=children[i];masks[i]=1ULL<<(SIGRTMAX-1);}setting.write(ids,sizeof(ids));signals.write(masks,sizeof(masks));
   auto *p=bpf_object__find_program_by_name(object,"rt_pending");int target=btf__find_by_name_kind(types,"recalc_sigpending_tsk",BTF_KIND_FUNC);need(p&&target>0,"pending actual entry BTF");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"pending prepared bounds");memcpy(memory.instructions,bpf_program__insns(p),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(p),memory.description.functions*sizeof(bpf_func_info));
   ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(v+17)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"pending source write set");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(p);access.func_info_cnt=bpf_program__func_info_cnt(p);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(object),&access,authority),"pending writer contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count>0&&memory.count<=128,"pending source field authority");memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));ebpfos_field_authority_close(authority);write();
   if(!v){
    unsigned saved_count=memory.count;memory.count=0;write();memset(log.data(),0,log.size());int refused=invoke(-1,1,0,0,0);std::ofstream("/output/pending-link-no-authority-verifier.log")<<log.data();need(refused<0,"byte writer without source authority refuses");memory.count=saved_count;
    auto saved_attachment=memory.attachment;memory.attachment.expected_type=BPF_TRACE_FENTRY;write();memset(log.data(),0,log.size());int observer_refused=invoke(-1,1,0,0,0);std::ofstream("/output/pending-link-observer-refused-verifier.log")<<log.data();need(observer_refused<0,"ordinary observer cannot obtain byte writer operation");memory.attachment=saved_attachment;write();
    std::ofstream("/output/pending-link-controls.csv")<<"case,result,executed\nno_authority,"<<refused<<",0\nordinary_observer,"<<observer_refused<<",0\n";
   }
   memset(log.data(),0,log.size());descriptors[v]=invoke(-1,1,0,0,0);std::ofstream("/output/pending-link-v"+std::to_string(v+1)+"-verifier.log")<<log.data();need(descriptors[v]>=0,"pending original program load");
   observations[v].locate(object,bpf_object__find_map_by_name(object,".data.pending"),".data.pending","pending",sizeof(Observation));kinds[v].locate(object,bpf_object__find_map_by_name(object,".data.pending_kinds"),".data.pending_kinds","pending_kinds",16);trace[v].locate(object,bpf_object__find_map_by_name(object,".data.pending_trace"),".data.pending_trace","pending_release_trace",8*sizeof(ReleaseTrace));
   bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(descriptors[v],&info,&size),"pending admitted program info");programs<<v+1<<",recalc_sigpending_tsk,"<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  state->next[0]=descriptors[0];write();need(!invoke(-1,12,0,0,0),"pending initial compiled bind");
 }
 void workload(unsigned trial,const char *prefix="pending-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"pending BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/pending-workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"pending BusyBox completion");
 }
 void cases(unsigned trial){
  auto start=Clock::now();
  for(unsigned i=0;i<4;++i){int signal=i<2?SIGUSR1:SIGRTMIN+25;unsigned long mask=1UL<<(signal-1),old=0,pending_before=0,pending_after=0;struct timespec zero={};siginfo_t info={};
   need(!syscall(SYS_rt_sigprocmask,SIG_BLOCK,&mask,&old,8),"block case signal");
   unsigned sent=i<2?2:3;for(unsigned j=0;j<sent;++j)need(!syscall(SYS_tgkill,getpid(),syscall(SYS_gettid),signal),"queue case signal");
   need(!syscall(SYS_rt_sigpending,&pending_before,8)&&(pending_before&mask),"pending bit observed");unsigned consumed=0;int last=0;for(unsigned j=0;j<sent+1;++j){errno=0;long result=syscall(SYS_rt_sigtimedwait,&mask,&info,&zero,8);if(result==signal){++consumed;continue;}last=errno;need(result==-1&&last==EAGAIN,"signal queue drained");break;}
   need(!syscall(SYS_rt_sigpending,&pending_after,8)&&!(pending_after&mask),"pending bit cleared after consume");need(consumed==(i<2?1U:3U),"standard coalescing and realtime multiplicity");
   unsigned long restored=~old;need(!syscall(SYS_rt_sigprocmask,SIG_SETMASK,&old,nullptr,8)&&!syscall(SYS_rt_sigprocmask,SIG_SETMASK,nullptr,&restored,8)&&restored==old,"restore and query case mask");cases_out<<trial<<','<<i<<','<<(i<2?0:1)<<','<<sent<<','<<consumed<<','<<last<<','<<((pending_before&mask)!=0)<<','<<((pending_after&mask)==0)<<",1\n";cases_out.flush();
  }
  times<<trial<<",4,"<<ns(start)<<'\n';times.flush();
 }
 void delivery(unsigned trial){
  struct KernelAction {unsigned long long handler,flags,restorer,mask;};
  KernelAction saved[2]={},after[2]={};const int signals[2]={SIGUSR1,SIGUSR2};
  unsigned long mask=(1UL<<(SIGUSR1-1))|(1UL<<(SIGUSR2-1)),old=0,seen=0;
  need(!syscall(SYS_rt_sigprocmask,SIG_BLOCK,&mask,&old,8),"block two delivery signals");pending_delivered[0]=pending_delivered[1]=0;
  for(unsigned i=0;i<2;++i){need(!syscall(SYS_rt_sigaction,signals[i],nullptr,&saved[i],8),"save raw delivery action");struct sigaction action={};action.sa_handler=pending_handler;need(!sigaction(signals[i],&action,nullptr),"install delivery handler");need(!syscall(SYS_tgkill,getpid(),syscall(SYS_gettid),signals[i]),"queue blocked handler signal");}
  need(!syscall(SYS_rt_sigpending,&seen,8)&&(seen&mask)==mask,"both deliveries pending");
  need(!syscall(SYS_rt_sigprocmask,SIG_SETMASK,&old,nullptr,8)&&pending_delivered[0]==1&&pending_delivered[1]==1,"unblock delivers each accepted signal once");
  need(!syscall(SYS_rt_sigpending,&seen,8)&&!(seen&mask),"both delivered signals cleared");
  for(unsigned i=0;i<2;++i)need(!syscall(SYS_rt_sigaction,signals[i],&saved[i],nullptr,8)&&!syscall(SYS_rt_sigaction,signals[i],nullptr,&after[i],8)&&!memcmp(&saved[i],&after[i],sizeof(KernelAction)),"restore exact raw delivery action");
  std::ofstream output("/output/pending-delivery-"+std::to_string(trial)+".csv");output<<"trial,first,second,pending_cleared,actions_restored\n"<<trial<<','<<pending_delivered[0]<<','<<pending_delivered[1]<<",1,1\n";
 }
 void snapshot(unsigned trial){for(unsigned v=0;v<2;++v){auto x=read(v);counts<<trial<<','<<v+1<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';}counts.flush();}
 void switch_version(unsigned trial,Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &pending_fault,Blob &signal_hook,Blob &tracefs_hook,Blob &time_hook){
  Blob *others[8]={&primary,&secondary,&allocator,&wait,&pending_fault,&signal_hook,&tracefs_hook,&time_hook};ebpfos_tracing_set before[8]={},after[8]={},active={};unsigned next=current^1;
  #ifdef RT_PENDING_EFFECTS
  effects.begin(0,trial);
  if(compiled){
   for(unsigned i=0;i<8;++i)others[i]->read(&before[i],sizeof(before[i]));
   ebpfos_tracing_set original={},wrong={},refused={};journal.read(&original,sizeof(original));primary.read(&wrong,sizeof(wrong));
   unsigned saved=state->next[0];state->next[0]=wrong.bindings[0].program_fd;write();int failure=invoke(trial,6,0,0,original.epoch);journal.read(&refused,sizeof(refused));
   bool binding=!memcmp(original.bindings,refused.bindings,sizeof(original.bindings)),same=true;
   for(unsigned i=0;i<8;++i){others[i]->read(&after[i],sizeof(after[i]));same=same&&!memcmp(&before[i],&after[i],sizeof(before[i]));}
   need(failure==-EINVAL&&binding&&same&&refused.state==EBPFOS_TRACING_SET_IDLE&&!refused.applied&&refused.epoch==original.epoch&&refused.update_token==original.update_token+1&&refused.failure==failure,"typed publication failure recovers without restoring source state");
   effects.refusal("wrong_target",failure,refused,binding,same);effects.pending("publication_refused");
   auto stable=refused;int stale=invoke(trial,10,0,0,original.epoch-1);journal.read(&refused,sizeof(refused));need(stale==-ESTALE&&!memcmp(&stable,&refused,sizeof(stable)),"stale signal inverse preserves journal");for(unsigned i=0;i<8;++i){others[i]->read(&after[i],sizeof(after[i]));same=same&&!memcmp(&before[i],&after[i],sizeof(before[i]));}need(same,"stale signal inverse preserves independent journals");effects.refusal("stale_inverse",stale,refused,true,same);
   state->next[0]=saved;write();
  }
  workload(trial,"pending-abort");effects.pending("completed_work_after_abort");
  #endif
  if(compiled){for(unsigned i=0;i<8;++i)others[i]->read(&before[i],sizeof(before[i]));state->next[0]=descriptors[next];write();}
  cpu_set_t previous,observer_cpu_set,publisher_cpu_set;CPU_ZERO(&observer_cpu_set);CPU_SET(2,&observer_cpu_set);CPU_ZERO(&publisher_cpu_set);CPU_SET(0,&publisher_cpu_set);if(compiled)need(!sched_getaffinity(0,sizeof(previous),&previous)&&!sched_setaffinity(0,sizeof(observer_cpu_set),&observer_cpu_set),"pending observer CPU");
  std::atomic<bool> start_publish{false},publisher_ready{false};std::thread publisher;int result=0,publisher_cpu=-1;
  if(compiled){publisher=std::thread([&](){need(!sched_setaffinity(0,sizeof(publisher_cpu_set),&publisher_cpu_set),"pending publisher CPU");publisher_cpu=sched_getcpu();publisher_ready.store(true);while(!start_publish.load())std::this_thread::yield();result=invoke(trial,6,0,0,trial+1);});while(!publisher_ready.load())std::this_thread::yield();}
  sigset_t release_set,pending_signals;sigemptyset(&release_set);sigaddset(&release_set,SIGRTMAX);need(!sigpending(&pending_signals)&&!sigismember(&pending_signals,SIGRTMAX),"pending release bit starts clear");auto old=read(current);char byte=1;need(::write(gates[trial],&byte,1)==1,"pending release child pipe");close(gates[trial]);bool held=false;auto start=Clock::now();
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(8);while(read(current).held_entered==old.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current).held_entered>old.held_entered,"old pending call in flight");start_publish.store(true);ebpfos_tracing_set pending={};bool updating=false;do{journal.read(&pending,sizeof(pending));updating=pending.state==EBPFOS_TRACING_SET_UPDATING&&pending.bindings[0].state==EBPFOS_TRACING_UPDATING;if(updating)break;std::this_thread::yield();}while(Clock::now()<deadline);held=updating&&read(current).held_completed==old.held_completed;need(!kill(getpid(),SIGRTMAX),"explicit old pending release");publisher.join();need(sigwaitinfo(&release_set,nullptr)==SIGRTMAX&&!sigpending(&pending_signals)&&!sigismember(&pending_signals,SIGRTMAX),"consume pending release bit before next call");}
  auto elapsed=ns(start);int status=0;need(waitpid(children[trial],&status,0)==children[trial]&&!status,"held pending child values");auto completed=read(current);bool same=true;int observer_cpu=compiled?sched_getcpu():-1;
  if(compiled){need(!sched_setaffinity(0,sizeof(previous),&previous),"restore pending observer affinity");ReleaseTrace history[8]={};trace[current].read(history,sizeof(history));auto x=history[trial];std::ofstream gate("/output/pending-link-gate-"+std::to_string(trial)+".csv");gate<<"trial,version,mask,pending,task,parent,progress,seen,cpu,bad\n"<<trial<<','<<current+1<<','<<x.mask<<','<<x.pending<<','<<x.task<<','<<x.parent<<','<<x.progress<<','<<x.seen<<','<<x.cpu<<','<<completed.bad<<'\n';gate.close();need(x.seen==1&&x.progress>0&&x.progress<8388608&&x.cpu==1&&completed.bad==old.bad,"old pending explicitly released without expiry");for(unsigned i=0;i<8;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&active,sizeof(active));need(!result&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==old.held_completed+1&&active.epoch==trial+2&&same&&observer_cpu==2&&publisher_cpu==0,"pending whole-call switch and independent journals");}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<held<<','<<result<<','<<elapsed<<','<<active.epoch<<','<<completed.first<<','<<completed.last<<','<<same<<','<<observer_cpu<<','<<publisher_cpu<<'\n';trials.flush();auto retired=read(current);current=next;
#ifdef RT_PENDING_EFFECTS
  effects.pending("switch_committed");effects.finish();
#endif
  workload(trial);cases(trial);delivery(trial);
  if(compiled){auto now=read(current^1);need(!memcmp(&now,&retired,sizeof(now)),"retired pending code stays quiescent");}snapshot(trial);
 }
 void remove(Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &pending_fault,Blob &signal_hook,Blob &tracefs_hook,Blob &time_hook){
  Blob *others[8]={&primary,&secondary,&allocator,&wait,&pending_fault,&signal_hook,&tracefs_hook,&time_hook};ebpfos_tracing_set before[8]={},after[8]={},set={};if(compiled){for(unsigned i=0;i<8;++i)others[i]->read(&before[i],sizeof(before[i]));journal.read(&set,sizeof(set));}

  #ifdef RT_PENDING_EFFECTS
  effects.begin(1,0);
  if(compiled){
   need(!invoke(8,10,0,0,set.epoch),"pending inverse begin");ebpfos_tracing_set damaged={},refused={};journal.read(&damaged,sizeof(damaged));unsigned link=damaged.bindings[0].link_fd;damaged.bindings[0].link_fd=descriptors[current];journal.write(&damaged,sizeof(damaged));
   int failure=invoke(8,11,0,0,set.epoch);journal.read(&refused,sizeof(refused));auto expected=damaged;expected.failure=failure;
   need(failure==-EINVAL&&!memcmp(&expected,&refused,sizeof(expected))&&refused.state==EBPFOS_TRACING_SET_REMOVING&&!refused.applied,"failed signal detach retains binding and inverse cursor");bool independent=true;for(unsigned i=0;i<8;++i){others[i]->read(&after[i],sizeof(after[i]));independent=independent&&!memcmp(&before[i],&after[i],sizeof(before[i]));}need(independent,"refused signal detach preserves independent journals");effects.refusal("wrong_link_class",failure,refused,true,independent);effects.pending("inverse_refused");
   auto stable=refused;int busy=invoke(8,6,0,0,set.epoch);journal.read(&refused,sizeof(refused));need(busy==-EBUSY&&!memcmp(&stable,&refused,sizeof(stable)),"failed inverse excludes publication");for(unsigned i=0;i<8;++i){others[i]->read(&after[i],sizeof(after[i]));independent=independent&&!memcmp(&before[i],&after[i],sizeof(before[i]));}need(independent,"excluded publication preserves independent journals");effects.refusal("update_during_inverse",busy,refused,true,independent);
   // Repair only the diagnostically replaced descriptor. Retain the actual
   // failure, cursor, epochs and every accepted source effect before retry.
   refused.bindings[0].link_fd=link;journal.write(&refused,sizeof(refused));
  }
  workload(0,"pending-inverse-refused");effects.pending("completed_work_after_inverse_refusal");
  #endif
  auto start=Clock::now();if(compiled){
#ifndef RT_PENDING_EFFECTS
   need(!invoke(8,10,0,0,set.epoch),"pending inverse begin");
#endif
   need(!invoke(8,11,0,0,set.epoch),"pending inverse step");}auto elapsed=ns(start);Observation stopped[2]={read(0),read(1)};workload(0,"pending-absent");bool same=true;
  if(compiled){for(unsigned i=0;i<8;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&set,sizeof(set));need(same&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"pending removed independently");for(unsigned v=0;v<2;++v){auto now=read(v);need(!memcmp(&now,&stopped[v],sizeof(now))&&now.entered==now.completed&&now.entered==now.zero+now.nonzero&&!now.bad,"pending removal conserves calls");need(!invoke(8,5,0,descriptors[v],0),"pending descriptor close");}}
  #ifdef RT_PENDING_EFFECTS
  effects.pending("inverse_completed");effects.finish();
  #endif
  std::ofstream categories("/output/pending-link-kinds.csv");categories<<"version,true_flag_checked,false_flag_set\n";for(unsigned v=0;v<(compiled?2U:1U);++v){unsigned long long values[2]={};kinds[v].read(values,sizeof(values));categories<<(compiled?v+1:0)<<','<<values[0]<<','<<values[1]<<'\n';}
  snapshot(8);std::ofstream("/output/pending-link-removal.csv")<<"elapsed_ns,state,epoch,other_journals_unchanged\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<same<<'\n';if(!compiled)bpf_link__destroy(observer_link);bpf_object__close(observer);for(auto *object:objects)bpf_object__close(object);
 }
};
