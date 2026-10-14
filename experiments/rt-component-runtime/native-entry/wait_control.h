// SPDX-License-Identifier: GPL-2.0-only
#include <sched.h>
// Workload and object transport; the compiled runtime owns all publications.
struct WaitGroup {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob journal,observations[2],trace[2];
 struct ReleaseTrace {unsigned long long mask,pending,task,parent,launcher,progress,seen,cpu,parent_cpu;};bpf_object *objects[2]={};int descriptors[2]={};unsigned current=0;
 pid_t children[8]={},guardians[8]={};int gates[8]={};std::thread workers[8];std::atomic<bool> go[8]={},done[8]={};int statuses[8]={};
 std::ofstream mapcontrol{"/output/wait-map-control.csv"};
 std::ofstream operations{"/output/wait-operations.csv"},programs{"/output/wait-programs.csv"},trials{"/output/wait-trials.csv"},counts{"/output/wait-counts.csv"};
 explicit WaitGroup(bool enabled):compiled(enabled){
  mapcontrol<<"version,result,errno,unchanged\n";
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,result,elapsed_ns,epoch,held_first,held_last,other_journals_unchanged\n";
  counts<<"trial,version,entered,completed,zero,nonzero,busybox,held_entered,held_completed,first,last,work,bad\n";
  // Independent waiter processes own the held children and their signal
  // locks. This controller never receives their child-exit signal while held.
  // This constructor runs before every other group's threads. Workers start
  // in prepare(), after every gated child in the experiment has been forked.
  for(unsigned i=0;i<8;++i){
   int gate[2],report[2];need(!pipe2(gate,O_CLOEXEC)&&!pipe2(report,O_CLOEXEC),"wait family pipes");pid_t guardian=fork();need(guardian>=0,"independent waiter fork");
   if(!guardian){cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(3,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(3);close(gate[1]);close(report[0]);pid_t child=fork();if(child<0)_exit(3);
    if(!child){cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(3);close(report[1]);char start;long result=::read(gate[0],&start,1);close(gate[0]);if(result!=1)_exit(3);execl("/bin/busybox","busybox","true",(char *)nullptr);_exit(3);}
    close(gate[0]);if(::write(report[1],&child,sizeof(child))!=sizeof(child))_exit(3);close(report[1]);int status=0;if(waitpid(child,&status,0)!=child)_exit(3);_exit(WIFEXITED(status)?WEXITSTATUS(status):3);
   }
   close(gate[0]);close(report[1]);pid_t child=0;need(::read(report[0],&child,sizeof(child))==sizeof(child)&&child>0,"actual held grandchild identity");close(report[0]);children[i]=child;guardians[i]=guardian;gates[i]=gate[1];
  }
 }
 Observation read(unsigned v){Observation value={};if(compiled)observations[v].read(&value,sizeof(value));return value;}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;
  for(unsigned i=0;i<8;++i)workers[i]=std::thread([&,i](){while(!go[i].load())std::this_thread::yield();char start=1;need(::write(gates[i],&start,1)==1,"wait child release");close(gates[i]);need(waitpid(guardians[i],&statuses[i],0)==guardians[i],"wait child reaped");done[i].store(true);});
  if(!compiled)return;
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_wait_set",sizeof(ebpfos_tracing_set));
  std::vector<char> log(16<<20);
  for(unsigned v=0;v<2;++v){std::string path="/component"+std::to_string(v+7)+".o";auto *object=objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object)&&!bpf_object__prepare(object),"wait component prepare");
   Blob config;config.locate(object,bpf_object__find_map_by_name(object,".data.wait_setting"),".data.wait_setting","wait_tids",64);unsigned long long ids[8];for(unsigned i=0;i<8;++i)ids[i]=children[i];config.write(ids,sizeof(ids));Blob signals;signals.locate(object,bpf_object__find_map_by_name(object,".data.wait_signals"),".data.wait_signals","wait_signal_masks",64);unsigned long long masks[8];for(unsigned i=0;i<8;++i)masks[i]=1ULL<<(SIGRTMIN+i-1);signals.write(masks,sizeof(masks));
   auto *program=bpf_object__find_program_by_name(object,"rt_wait");int target=btf__find_by_name_kind(types,"pid_child_should_wake",BTF_KIND_FUNC);need(program&&target>0,"wait actual typed entry");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"wait prepared size");
   memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));
   ebpfos_field_authority *authority=nullptr;path="/fields"+std::to_string(v+7)+".tsv";need(!ebpfos_field_authority_open(path.c_str(),&authority),"wait source fields");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(program);access.func_info_cnt=bpf_program__func_info_cnt(program);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(object),&access,authority),"wait writer contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count<=128,"wait field count");if(memory.count)memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));ebpfos_field_authority_close(authority);write();
   memset(log.data(),0,log.size());descriptors[v]=invoke(-1,1,0,0,0);std::ofstream("/output/wait-v"+std::to_string(v+1)+"-verifier.log")<<log.data();need(descriptors[v]>=0,"wait original actual load");
   trace[v].locate(object,bpf_object__find_map_by_name(object,".data.wait_trace"),".data.wait_trace","wait_release_trace",8*sizeof(ReleaseTrace));
   observations[v].locate(object,bpf_object__find_map_by_name(object,".data.wait"),".data.wait","wait_calls",sizeof(Observation));Observation before={},after={};observations[v].read(&before,sizeof(before));unsigned key=0;errno=0;int refused=bpf_map_update_elem(observations[v].fd,&key,observations[v].bytes.data(),BPF_ANY),error=errno;observations[v].read(&after,sizeof(after));bool same=!memcmp(&before,&after,sizeof(before));need(refused==-1&&error==EPERM&&same,"owned wait map remains protected");mapcontrol<<v+1<<','<<refused<<','<<error<<','<<same<<'\n';mapcontrol.flush();bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(descriptors[v],&info,&size),"wait program readback");programs<<v+1<<",pid_child_should_wake,"<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  state->next[0]=descriptors[0];write();need(!invoke(-1,12,0,0,0),"wait initial compiled publication");
 }
 void workload(unsigned trial,const char *prefix="wait-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"wait BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/wait-workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"wait BusyBox result");
 }
 void cases(unsigned trial){
  std::ofstream output("/output/wait-cases-"+std::to_string(trial)+".csv"),times("/output/wait-times-"+std::to_string(trial)+".csv");
  output<<"trial,index,exit_code,id_type,waitid_result,code,observed_status,wait_status,consumed,again_result,again_errno\n";times<<"trial,index,elapsed_ns\n";
  for(unsigned i=0;i<32;++i){unsigned code=(i%4)*3;idtype_t kind=i%3==0?P_ALL:(i%3==1?P_PID:P_PGID);std::string argument="sleep 0.01; exit "+std::to_string(code);auto start=Clock::now();pid_t child=fork();need(child>=0,"wait case child");if(!child){execl("/bin/busybox","busybox","sh","-c",argument.c_str(),(char *)nullptr);_exit(127);}
   pid_t other=-1;if(kind!=P_ALL){other=fork();need(other>=0,"unselected child fork");if(!other){if(setpgid(0,0))_exit(127);execl("/bin/busybox","busybox","true",(char *)nullptr);_exit(127);}}
   id_t id=kind==P_ALL?0:(kind==P_PID?(id_t)child:(id_t)getpgrp());siginfo_t info={};int observed=waitid(kind,id,&info,WEXITED|WNOWAIT),status=0;int consumed=waitpid(child,&status,0)==child;errno=0;int again=waitpid(child,&status,WNOHANG),error=errno;auto elapsed=ns(start);int other_status=0;if(other>0)need(waitpid(other,&other_status,0)==other&&!other_status,"unselected child reaped separately");need(!observed&&info.si_pid==child&&info.si_code==CLD_EXITED&&info.si_status==(int)code&&consumed&&status==(int)(code*256)&&again==-1&&error==ECHILD,"wait observation and single consumption");
   output<<trial<<','<<i<<','<<code<<','<<(unsigned)kind<<','<<observed<<','<<info.si_code<<','<<info.si_status<<','<<status<<','<<consumed<<','<<again<<','<<error<<'\n';times<<trial<<','<<i<<','<<elapsed<<'\n';
  }
 }
 void snapshot(unsigned trial){for(unsigned v=0;v<2;++v){auto x=read(v);counts<<trial<<','<<v+1<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';}counts.flush();}
 void switch_version(unsigned trial,Blob &primary,Blob &secondary,Blob &allocator){
  Blob *others[3]={&primary,&secondary,&allocator};ebpfos_tracing_set before[3]={},after[3]={},active={};unsigned next=current^1;
  if(compiled){for(unsigned i=0;i<3;++i)others[i]->read(&before[i],sizeof(before[i]));state->next[0]=descriptors[next];write();}
  cpu_set_t previous,cpu,observer;CPU_ZERO(&cpu);CPU_SET(0,&cpu);CPU_ZERO(&observer);CPU_SET(2,&observer);if(compiled)need(!sched_getaffinity(0,sizeof(previous),&previous)&&!sched_setaffinity(0,sizeof(observer),&observer),"independent publication CPU");
  int result=0,publisher_cpu=-1;std::atomic<bool> publish_go{false},publisher_ready{false};std::thread publisher;
  if(compiled){publisher=std::thread([&](){need(!sched_setaffinity(0,sizeof(cpu),&cpu),"publisher CPU");publisher_cpu=sched_getcpu();publisher_ready.store(true);while(!publish_go.load())std::this_thread::yield();result=invoke(trial,6,0,0,trial+1);});while(!publisher_ready.load())std::this_thread::yield();}
  auto old=read(current);go[trial].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(8);while(read(current).held_entered==old.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current).held_entered>old.held_entered,"wait old call in flight");}
  bool held=false;auto start=Clock::now();
  if(compiled){publish_go.store(true);auto deadline=Clock::now()+std::chrono::seconds(8);ebpfos_tracing_set pending={};bool publishing=false;do{journal.read(&pending,sizeof(pending));publishing=pending.state==EBPFOS_TRACING_SET_UPDATING;
#ifdef RT_STEPPED_UPDATE
   publishing=publishing&&pending.bindings[0].state==EBPFOS_TRACING_UPDATING;
#endif
   if(publishing)break;std::this_thread::yield();}while(Clock::now()<deadline);held=publishing&&!done[trial].load();need(!kill(getpid(),SIGRTMIN+trial),"release old wait call after publication begins");{std::ifstream status("/proc/"+std::to_string(getpid())+"/status");std::ofstream saved("/output/wait-launcher-"+std::to_string(trial)+".status");saved<<status.rdbuf();}publisher.join();}
  auto elapsed=ns(start);workers[trial].join();need(!statuses[trial],"wait child result");auto completed=read(current);bool same=true;int observer_cpu=compiled?sched_getcpu():-1;if(compiled)need(!sched_setaffinity(0,sizeof(previous),&previous)&&observer_cpu==2&&publisher_cpu==0,"publication CPU readback");if(compiled){ReleaseTrace history[8]={};trace[current].read(history,sizeof(history));std::ofstream output("/output/wait-gate-"+std::to_string(trial)+".csv");auto x=history[trial];output<<"trial,version,mask,pending,task,parent,launcher,progress,seen,bad,cpu,parent_cpu\n"<<trial<<','<<current+1<<','<<x.mask<<','<<x.pending<<','<<x.task<<','<<x.parent<<','<<x.launcher<<','<<x.progress<<','<<x.seen<<','<<completed.bad<<','<<x.cpu<<','<<x.parent_cpu<<'\n';output.close();need(x.seen==1&&x.progress>0&&x.progress<8388608&&x.cpu==1&&x.parent_cpu==3&&completed.bad==old.bad,"explicit old-call release before loop expiry");}
  if(compiled){for(unsigned i=0;i<3;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&active,sizeof(active));std::ofstream diagnostics("/output/wait-publication-"+std::to_string(trial)+".csv");diagnostics<<"trial,result,held,first,last,old_held_entered,old_held_completed,held_entered,held_completed,epoch,other_journals_unchanged,observer_cpu,publisher_cpu\n"<<trial<<','<<result<<','<<held<<','<<completed.first<<','<<completed.last<<','<<old.held_entered<<','<<old.held_completed<<','<<completed.held_entered<<','<<completed.held_completed<<','<<active.epoch<<','<<same<<','<<observer_cpu<<','<<publisher_cpu<<'\n';diagnostics.close();need(!result&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==old.held_completed+1&&active.epoch==trial+2&&same,"wait whole-call and independent epoch");}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<held<<','<<result<<','<<elapsed<<','<<active.epoch<<','<<completed.first<<','<<completed.last<<','<<same<<'\n';trials.flush();auto retired=read(current);current=next;workload(trial);if(compiled){auto now=read(current^1);need(!memcmp(&retired,&now,sizeof(now)),"wait retired version quiescent");}snapshot(trial);cases(trial);
 }
 void remove(Blob &primary,Blob &secondary,Blob &allocator){
  Blob *others[3]={&primary,&secondary,&allocator};ebpfos_tracing_set before[3]={},after[3]={},set={};if(compiled){for(unsigned i=0;i<3;++i)others[i]->read(&before[i],sizeof(before[i]));journal.read(&set,sizeof(set));}
  auto start=Clock::now();if(compiled){need(!invoke(8,10,0,0,set.epoch),"wait inverse begin");need(!invoke(8,11,0,0,set.epoch),"wait synchronous inverse");}auto elapsed=ns(start);Observation stopped[2]={read(0),read(1)};workload(0,"wait-absent");bool same=true;
  if(compiled){for(unsigned i=0;i<3;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&set,sizeof(set));need(same&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"wait removed independently");for(unsigned v=0;v<2;++v){auto now=read(v);need(!memcmp(&now,&stopped[v],sizeof(now))&&now.entered==now.completed&&now.entered==now.zero+now.nonzero&&!now.bad,"wait absent and conserved calls");need(!invoke(8,5,0,descriptors[v],0),"wait source close");}}
  snapshot(8);std::ofstream("/output/wait-removal.csv")<<"elapsed_ns,state,epoch,other_journals_unchanged\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<same<<'\n';for(auto *object:objects)bpf_object__close(object);
 }
};
