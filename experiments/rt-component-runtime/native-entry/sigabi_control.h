// SPDX-License-Identifier: GPL-2.0-only
// Guest workload and libbpf transport. The compiled manager publishes entries.
#include <sys/resource.h>
struct SigabiGroup {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob journal,observations[2],trace[2],oracle;
 struct ReleaseTrace {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
 bpf_object *objects[2]={},*observer=nullptr;bpf_link *observer_link=nullptr;
 int descriptors[2]={},gates[8]={};pid_t children[8]={};unsigned current=0;
 std::ofstream operations{"/output/sigabi-operations.csv"},programs{"/output/sigabi-programs.csv"},trials{"/output/sigabi-trials.csv"},counts{"/output/sigabi-counts.csv"},cases_out{"/output/sigabi-cases.csv"},times{"/output/sigabi-times.csv"};

 explicit SigabiGroup(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,result,elapsed_ns,epoch,held_first,held_last,other_journals_unchanged,observer_cpu,publisher_cpu\n";
  counts<<"trial,version,entered,completed,zero,nonzero,busybox,held_entered,held_completed,first,last,work,bad\n";
  cases_out<<"trial,index,signal,handler_ignored,blocked,restored,status\n";times<<"trial,cases,elapsed_ns\n";

  // Fork before the other groups start threads. The child only uses system
  // calls and fixed local storage after its gate opens.
  for(unsigned i=0;i<8;++i){int gate[2];need(!pipe2(gate,O_CLOEXEC),"sigabi child pipe");pid_t child=fork();need(child>=0,"sigabi child fork");
   if(!child){close(gate[1]);cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(3);char start;if(::read(gate[0],&start,1)!=1)_exit(3);close(gate[0]);struct sigaction action={};action.sa_handler=SIG_IGN;if(sigaction(SIGUSR1,&action,nullptr))_exit(3);_exit(0);}
   close(gate[0]);children[i]=child;gates[i]=gate[1];
  }
 }
 Observation read(unsigned v){Observation value={};(compiled?observations[v]:oracle).read(&value,sizeof(value));return value;}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;std::vector<char> log(32<<20);
  if(!compiled){observer=bpf_object__open_file("/component11.o",nullptr);need(!libbpf_get_error(observer),"sigabi native observer open");bpf_program *p;bpf_object__for_each_program(p,observer)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"rt_sigabi_observe"));p=bpf_object__find_program_by_name(observer,"rt_sigabi_observe");need(p,"sigabi native observer");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int result=bpf_object__load(observer);std::ofstream("/output/sigabi-native-verifier.log")<<log.data();need(!result,"sigabi native observer load");bpf_program__set_log_buf(p,nullptr,0);oracle.locate(observer,bpf_object__find_map_by_name(observer,".data.sigabi"),".data.sigabi","sigabi",sizeof(Observation));observer_link=bpf_program__attach_trace(p);need(!libbpf_get_error(observer_link),"sigabi native observer attach");return;}
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_sigabi_set",sizeof(ebpfos_tracing_set));
  for(unsigned v=0;v<2;++v){std::string path="/component"+std::to_string(v+11)+".o";auto *object=objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object)&&!bpf_object__prepare(object),"sigabi component prepare");
   Blob setting,signals;setting.locate(object,bpf_object__find_map_by_name(object,".data.sigabi_setting"),".data.sigabi_setting","sigabi_tids",64);signals.locate(object,bpf_object__find_map_by_name(object,".data.sigabi_signals"),".data.sigabi_signals","sigabi_signal_masks",64);unsigned long long ids[8],masks[8];for(unsigned i=0;i<8;++i){ids[i]=children[i];masks[i]=1ULL<<(SIGRTMIN+16+i-1);}setting.write(ids,sizeof(ids));signals.write(masks,sizeof(masks));
   auto *p=bpf_object__find_program_by_name(object,"rt_sigabi");int target=btf__find_by_name_kind(types,"sigaction_compat_abi",BTF_KIND_FUNC);need(p&&target>0,"sigabi actual entry BTF");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"sigabi prepared bounds");memcpy(memory.instructions,bpf_program__insns(p),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(p),memory.description.functions*sizeof(bpf_func_info));
   ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(v+11)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"sigabi source write set");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(p);access.func_info_cnt=bpf_program__func_info_cnt(p);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(object),&access,authority),"sigabi writer contract");memory.count=access.ebpfos_field_access_cnt;need(!memory.count,"this configured hook writes no kernel fields");ebpfos_field_authority_close(authority);write();
   memset(log.data(),0,log.size());descriptors[v]=invoke(-1,1,0,0,0);std::ofstream("/output/sigabi-v"+std::to_string(v+1)+"-verifier.log")<<log.data();need(descriptors[v]>=0,"sigabi original program load");
   observations[v].locate(object,bpf_object__find_map_by_name(object,".data.sigabi"),".data.sigabi","sigabi",sizeof(Observation));trace[v].locate(object,bpf_object__find_map_by_name(object,".data.sigabi_trace"),".data.sigabi_trace","sigabi_release_trace",8*sizeof(ReleaseTrace));
   bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(descriptors[v],&info,&size),"sigabi admitted program info");programs<<v+1<<",sigaction_compat_abi,"<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  state->next[0]=descriptors[0];write();need(!invoke(-1,12,0,0,0),"sigabi initial compiled bind");
 }
 void workload(unsigned trial,const char *prefix="sigabi-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"sigabi BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"sigabi BusyBox completion");
 }
 void observe_libc_restore(){
  struct sigaction before={},action={},after={};action.sa_handler=SIG_IGN;sigemptyset(&action.sa_mask);
  need(!sigaction(SIGUSR1,&action,&before)&&!sigaction(SIGUSR1,&before,nullptr)&&!sigaction(SIGUSR1,nullptr,&after),"libc restoration observer");
  bool old_equal=before.sa_handler==after.sa_handler&&before.sa_flags==after.sa_flags&&!memcmp(&before.sa_mask,&after.sa_mask,sizeof(before.sa_mask));
  std::ofstream("/output/sigabi-libc-observer.csv")<<"before_flags,after_flags,handler_equal,mask_equal,old_full_equal\n"<<before.sa_flags<<','<<after.sa_flags<<','<<(before.sa_handler==after.sa_handler)<<','<<(!memcmp(&before.sa_mask,&after.sa_mask,sizeof(before.sa_mask)))<<','<<old_equal<<'\n';
 }
 void cases(unsigned trial){
  // Use Linux's x86-64 rt_sigaction wire record. Libc reconstructs a restorer
  // flag while restoring a default action, which is a different observation.
  struct KernelAction {unsigned long long handler,flags,restorer,mask;};
  auto start=Clock::now();const int selected[4]={SIGUSR1,SIGUSR2,SIGPIPE,SIGHUP};
  for(unsigned i=0;i<4;++i){
   KernelAction previous={},action={1,0,0,1ULL<<(SIGUSR2-1)},observed={},restored={};
   auto operation=[&](const KernelAction *set,KernelAction *get){return syscall(__NR_rt_sigaction,selected[i],set,get,8);};
   need(!operation(&action,&previous)&&!operation(nullptr,&observed),"install and query raw signal action");
   bool ignored=observed.handler==1,blocked=observed.mask==action.mask;
   need(!operation(&previous,nullptr)&&!operation(nullptr,&restored),"restore and query raw signal action");bool same=!memcmp(&previous,&restored,sizeof(previous));
   need(ignored&&blocked&&same,"signal action and mask survive compatible hook");cases_out<<trial<<','<<i<<','<<selected[i]<<','<<ignored<<','<<blocked<<','<<same<<",0\n";cases_out.flush();
  }
  times<<trial<<",4,"<<ns(start)<<'\n';times.flush();
 }
 void snapshot(unsigned trial){for(unsigned v=0;v<2;++v){auto x=read(v);counts<<trial<<','<<v+1<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';}counts.flush();}
 void switch_version(unsigned trial,Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &sigabi_fault){
  Blob *others[5]={&primary,&secondary,&allocator,&wait,&sigabi_fault};ebpfos_tracing_set before[5]={},after[5]={},active={};unsigned next=current^1;
  if(compiled){for(unsigned i=0;i<5;++i)others[i]->read(&before[i],sizeof(before[i]));state->next[0]=descriptors[next];write();}
  cpu_set_t previous,observer_cpu_set,publisher_cpu_set;CPU_ZERO(&observer_cpu_set);CPU_SET(2,&observer_cpu_set);CPU_ZERO(&publisher_cpu_set);CPU_SET(0,&publisher_cpu_set);if(compiled)need(!sched_getaffinity(0,sizeof(previous),&previous)&&!sched_setaffinity(0,sizeof(observer_cpu_set),&observer_cpu_set),"sigabi observer CPU");
  std::atomic<bool> start_publish{false},publisher_ready{false};std::thread publisher;int result=0,publisher_cpu=-1;
  if(compiled){publisher=std::thread([&](){need(!sched_setaffinity(0,sizeof(publisher_cpu_set),&publisher_cpu_set),"sigabi publisher CPU");publisher_cpu=sched_getcpu();publisher_ready.store(true);while(!start_publish.load())std::this_thread::yield();result=invoke(trial,6,0,0,trial+1);});while(!publisher_ready.load())std::this_thread::yield();}
  auto old=read(current);char byte=1;need(::write(gates[trial],&byte,1)==1,"sigabi release child pipe");close(gates[trial]);bool held=false;auto start=Clock::now();
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(8);while(read(current).held_entered==old.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current).held_entered>old.held_entered,"old sigabi call in flight");start_publish.store(true);ebpfos_tracing_set pending={};bool updating=false;do{journal.read(&pending,sizeof(pending));updating=pending.state==EBPFOS_TRACING_SET_UPDATING&&pending.bindings[0].state==EBPFOS_TRACING_UPDATING;if(updating)break;std::this_thread::yield();}while(Clock::now()<deadline);held=updating&&read(current).held_completed==old.held_completed;need(!kill(getpid(),SIGRTMIN+16+trial),"explicit old sigabi release");publisher.join();}
  auto elapsed=ns(start);int status=0;need(waitpid(children[trial],&status,0)==children[trial]&&!status,"held sigabi child values");auto completed=read(current);bool same=true;int observer_cpu=compiled?sched_getcpu():-1;
  if(compiled){need(!sched_setaffinity(0,sizeof(previous),&previous),"restore sigabi observer affinity");ReleaseTrace history[8]={};trace[current].read(history,sizeof(history));auto x=history[trial];std::ofstream gate("/output/sigabi-gate-"+std::to_string(trial)+".csv");gate<<"trial,version,mask,pending,task,parent,progress,seen,cpu,bad\n"<<trial<<','<<current+1<<','<<x.mask<<','<<x.pending<<','<<x.task<<','<<x.parent<<','<<x.progress<<','<<x.seen<<','<<x.cpu<<','<<completed.bad<<'\n';gate.close();need(x.seen==1&&x.progress>0&&x.progress<8388608&&x.cpu==1&&completed.bad==old.bad,"old sigabi explicitly released without expiry");for(unsigned i=0;i<5;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&active,sizeof(active));need(!result&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==old.held_completed+1&&active.epoch==trial+2&&same&&observer_cpu==2&&publisher_cpu==0,"sigabi whole-call switch and independent journals");}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<held<<','<<result<<','<<elapsed<<','<<active.epoch<<','<<completed.first<<','<<completed.last<<','<<same<<','<<observer_cpu<<','<<publisher_cpu<<'\n';trials.flush();auto retired=read(current);current=next;workload(trial);cases(trial);if(compiled){auto now=read(current^1);need(!memcmp(&now,&retired,sizeof(now)),"retired sigabi code stays quiescent");}snapshot(trial);
 }
 void remove(Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &sigabi_fault){
  Blob *others[5]={&primary,&secondary,&allocator,&wait,&sigabi_fault};ebpfos_tracing_set before[5]={},after[5]={},set={};if(compiled){for(unsigned i=0;i<5;++i)others[i]->read(&before[i],sizeof(before[i]));journal.read(&set,sizeof(set));}
  auto start=Clock::now();if(compiled){need(!invoke(8,10,0,0,set.epoch),"sigabi inverse begin");need(!invoke(8,11,0,0,set.epoch),"sigabi inverse step");}auto elapsed=ns(start);Observation stopped[2]={read(0),read(1)};workload(0,"sigabi-absent");bool same=true;
  if(compiled){for(unsigned i=0;i<5;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&set,sizeof(set));need(same&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"sigabi removed independently");for(unsigned v=0;v<2;++v){auto now=read(v);need(!memcmp(&now,&stopped[v],sizeof(now))&&now.entered==now.completed&&now.entered==now.zero+now.nonzero&&!now.bad,"sigabi removal conserves calls");need(!invoke(8,5,0,descriptors[v],0),"sigabi descriptor close");}}
  snapshot(8);std::ofstream("/output/sigabi-removal.csv")<<"elapsed_ns,state,epoch,other_journals_unchanged\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<same<<'\n';if(!compiled)bpf_link__destroy(observer_link);bpf_object__close(observer);for(auto *object:objects)bpf_object__close(object);
 }
};
