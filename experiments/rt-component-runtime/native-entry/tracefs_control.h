// SPDX-License-Identifier: GPL-2.0-only
// Guest workload and libbpf transport. The compiled manager publishes entries.
#include <sys/mount.h>
#ifdef RT_TRACEFS_LIFECYCLE
#include "tracefs_lifecycle.h"
#endif
struct TracefsGroup {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob journal,observations[2],trace[2],kinds[2],oracle;
 #ifdef RT_TRACEFS_LIFECYCLE
 TracefsLifecycle lifecycle;
 #endif
 int retained=-1;struct stat retained_info={};
 struct ReleaseTrace {unsigned long long mask,pending,task,parent,progress,seen,cpu;};
 bpf_object *objects[2]={},*observer=nullptr;bpf_link *observer_link=nullptr;
 int descriptors[2]={},gates[8]={};pid_t children[8]={};unsigned current=0;
 std::ofstream operations{"/output/tracefs-operations.csv"},programs{"/output/tracefs-programs.csv"},trials{"/output/tracefs-trials.csv"},counts{"/output/tracefs-counts.csv"},cases_out{"/output/tracefs-cases.csv"},times{"/output/tracefs-times.csv"};

 explicit TracefsGroup(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,result,elapsed_ns,epoch,held_first,held_last,other_journals_unchanged,observer_cpu,publisher_cpu\n";
  counts<<"trial,version,entered,completed,zero,nonzero,busybox,held_entered,held_completed,first,last,work,bad\n";
  cases_out<<"trial,index,path,stat_result,directory,regular,retained_identity,retained_value,missing_errno\n";times<<"trial,cases,elapsed_ns\n";

  need(!mkdir("/tmp/rt-trace",0700)&&!mount("tracefs","/tmp/rt-trace","tracefs",0,nullptr),"mount tracefs");
  retained=open("/tmp/rt-trace/tracing_on",O_RDONLY|O_CLOEXEC);need(retained>=0&&!fstat(retained,&retained_info),"retain actual tracefs file");
  // Fork before the other groups start threads. The child only uses system
  // calls and fixed local storage after its gate opens.
  for(unsigned i=0;i<8;++i){int gate[2];need(!pipe2(gate,O_CLOEXEC),"tracefs child pipe");pid_t child=fork();need(child>=0,"tracefs child fork");
   if(!child){close(gate[1]);cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(3);char start;if(::read(gate[0],&start,1)!=1)_exit(3);close(gate[0]);struct stat st={};if(stat("/tmp/rt-trace/tracing_on",&st))_exit(3);_exit(0);}
   close(gate[0]);children[i]=child;gates[i]=gate[1];
  }
 }
 Observation read(unsigned v){Observation value={};(compiled?observations[v]:oracle).read(&value,sizeof(value));return value;}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;std::vector<char> log(32<<20);
  if(!compiled){observer=bpf_object__open_file("/component13.o",nullptr);need(!libbpf_get_error(observer),"tracefs native observer open");bpf_program *p;bpf_object__for_each_program(p,observer)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"rt_tracefs_observe"));p=bpf_object__find_program_by_name(observer,"rt_tracefs_observe");need(p,"tracefs native observer");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int result=bpf_object__load(observer);std::ofstream("/output/tracefs-native-verifier.log")<<log.data();need(!result,"tracefs native observer load");bpf_program__set_log_buf(p,nullptr,0);oracle.locate(observer,bpf_object__find_map_by_name(observer,".data.tracefs"),".data.tracefs","tracefs",sizeof(Observation));kinds[0].locate(observer,bpf_object__find_map_by_name(observer,".data.tracefs_kinds"),".data.tracefs_kinds","tracefs_kinds",16);observer_link=bpf_program__attach_trace(p);need(!libbpf_get_error(observer_link),"tracefs native observer attach");return;}
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_tracefs_set",sizeof(ebpfos_tracing_set));
  for(unsigned v=0;v<2;++v){std::string path="/component"+std::to_string(v+13)+".o";auto *object=objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object)&&!bpf_object__prepare(object),"tracefs component prepare");
   Blob setting,signals;setting.locate(object,bpf_object__find_map_by_name(object,".data.tracefs_setting"),".data.tracefs_setting","tracefs_tids",64);signals.locate(object,bpf_object__find_map_by_name(object,".data.tracefs_signals"),".data.tracefs_signals","tracefs_signal_masks",64);unsigned long long ids[8],masks[8];for(unsigned i=0;i<8;++i){ids[i]=children[i];masks[i]=1ULL<<(SIGRTMAX-1);}setting.write(ids,sizeof(ids));signals.write(masks,sizeof(masks));
   auto *p=bpf_object__find_program_by_name(object,"rt_tracefs");int target=btf__find_by_name_kind(types,"tracefs_d_revalidate",BTF_KIND_FUNC);need(p&&target>0,"tracefs actual entry BTF");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"tracefs prepared bounds");memcpy(memory.instructions,bpf_program__insns(p),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(p),memory.description.functions*sizeof(bpf_func_info));
   ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(v+13)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"tracefs source write set");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(p);access.func_info_cnt=bpf_program__func_info_cnt(p);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(object),&access,authority),"tracefs writer contract");memory.count=access.ebpfos_field_access_cnt;need(!memory.count,"revalidation writes no kernel fields");ebpfos_field_authority_close(authority);write();
   memset(log.data(),0,log.size());descriptors[v]=invoke(-1,1,0,0,0);std::ofstream("/output/tracefs-v"+std::to_string(v+1)+"-verifier.log")<<log.data();need(descriptors[v]>=0,"tracefs original program load");
   observations[v].locate(object,bpf_object__find_map_by_name(object,".data.tracefs"),".data.tracefs","tracefs",sizeof(Observation));kinds[v].locate(object,bpf_object__find_map_by_name(object,".data.tracefs_kinds"),".data.tracefs_kinds","tracefs_kinds",16);trace[v].locate(object,bpf_object__find_map_by_name(object,".data.tracefs_trace"),".data.tracefs_trace","tracefs_release_trace",8*sizeof(ReleaseTrace));
   bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_obj_get_info_by_fd(descriptors[v],&info,&size),"tracefs admitted program info");programs<<v+1<<",tracefs_d_revalidate,"<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  state->next[0]=descriptors[0];write();need(!invoke(-1,12,0,0,0),"tracefs initial compiled bind");
 }
 void workload(unsigned trial,const char *prefix="tracefs-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"tracefs BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/tracefs-workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"tracefs BusyBox completion");
 }
 void cases(unsigned trial){
  auto start=Clock::now();const char *paths[]={"tracing_on","events","events/sched","events/sched/sched_switch/enable"};
  struct stat current_info={};need(!fstat(retained,&current_info),"retained tracefs stat");bool same=current_info.st_dev==retained_info.st_dev&&current_info.st_ino==retained_info.st_ino;
  char value[16]={};need(lseek(retained,0,SEEK_SET)==0&&::read(retained,value,sizeof(value)-1)>0,"read retained tracefs file");int enabled=atoi(value);need(same&&(enabled==0||enabled==1),"retained tracefs object identity and value");
  for(unsigned i=0;i<4;++i){std::string path="/tmp/rt-trace/"+std::string(paths[i]);struct stat st={};int status=stat(path.c_str(),&st);need(!status,"tracefs path lookup");struct stat absent={};errno=0;int missing=stat((path+"/rt-no-such-entry").c_str(),&absent);int error=errno;need(missing<0&&error==(S_ISDIR(st.st_mode)?ENOENT:ENOTDIR),"tracefs absent child result");
   cases_out<<trial<<','<<i<<','<<paths[i]<<','<<status<<','<<S_ISDIR(st.st_mode)<<','<<S_ISREG(st.st_mode)<<','<<same<<','<<enabled<<','<<error<<'\n';cases_out.flush();
  }
  times<<trial<<",4,"<<ns(start)<<'\n';times.flush();
 }
 void snapshot(unsigned trial){for(unsigned v=0;v<2;++v){auto x=read(v);counts<<trial<<','<<v+1<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';}counts.flush();}
 void switch_version(unsigned trial,Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &tracefs_fault,Blob &signal_hook){
  Blob *others[6]={&primary,&secondary,&allocator,&wait,&tracefs_fault,&signal_hook};ebpfos_tracing_set before[6]={},after[6]={},active={};unsigned next=current^1;
  #ifdef RT_TRACEFS_LIFECYCLE
  lifecycle.retain(trial);
  #endif
  if(compiled){for(unsigned i=0;i<6;++i)others[i]->read(&before[i],sizeof(before[i]));state->next[0]=descriptors[next];write();}
  cpu_set_t previous,observer_cpu_set,publisher_cpu_set;CPU_ZERO(&observer_cpu_set);CPU_SET(2,&observer_cpu_set);CPU_ZERO(&publisher_cpu_set);CPU_SET(0,&publisher_cpu_set);if(compiled)need(!sched_getaffinity(0,sizeof(previous),&previous)&&!sched_setaffinity(0,sizeof(observer_cpu_set),&observer_cpu_set),"tracefs observer CPU");
  std::atomic<bool> start_publish{false},publisher_ready{false};std::thread publisher;int result=0,publisher_cpu=-1;
  if(compiled){publisher=std::thread([&](){need(!sched_setaffinity(0,sizeof(publisher_cpu_set),&publisher_cpu_set),"tracefs publisher CPU");publisher_cpu=sched_getcpu();publisher_ready.store(true);while(!start_publish.load())std::this_thread::yield();result=invoke(trial,6,0,0,trial+1);});while(!publisher_ready.load())std::this_thread::yield();}
  sigset_t release_set,pending_signals;sigemptyset(&release_set);sigaddset(&release_set,SIGRTMAX);need(!sigpending(&pending_signals)&&!sigismember(&pending_signals,SIGRTMAX),"tracefs release bit starts clear");auto old=read(current);char byte=1;need(::write(gates[trial],&byte,1)==1,"tracefs release child pipe");close(gates[trial]);bool held=false;auto start=Clock::now();
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(8);while(read(current).held_entered==old.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current).held_entered>old.held_entered,"old tracefs call in flight");start_publish.store(true);ebpfos_tracing_set pending={};bool updating=false;do{journal.read(&pending,sizeof(pending));updating=pending.state==EBPFOS_TRACING_SET_UPDATING&&pending.bindings[0].state==EBPFOS_TRACING_UPDATING;if(updating)break;std::this_thread::yield();}while(Clock::now()<deadline);held=updating&&read(current).held_completed==old.held_completed;need(!kill(getpid(),SIGRTMAX),"explicit old tracefs release");publisher.join();need(sigwaitinfo(&release_set,nullptr)==SIGRTMAX&&!sigpending(&pending_signals)&&!sigismember(&pending_signals,SIGRTMAX),"consume tracefs release bit before next call");}
  auto elapsed=ns(start);int status=0;need(waitpid(children[trial],&status,0)==children[trial]&&!status,"held tracefs child values");auto completed=read(current);bool same=true;int observer_cpu=compiled?sched_getcpu():-1;
  if(compiled){need(!sched_setaffinity(0,sizeof(previous),&previous),"restore tracefs observer affinity");ReleaseTrace history[8]={};trace[current].read(history,sizeof(history));auto x=history[trial];std::ofstream gate("/output/tracefs-gate-"+std::to_string(trial)+".csv");gate<<"trial,version,mask,pending,task,parent,progress,seen,cpu,bad\n"<<trial<<','<<current+1<<','<<x.mask<<','<<x.pending<<','<<x.task<<','<<x.parent<<','<<x.progress<<','<<x.seen<<','<<x.cpu<<','<<completed.bad<<'\n';gate.close();need(x.seen==1&&x.progress>0&&x.progress<8388608&&x.cpu==1&&completed.bad==old.bad,"old tracefs explicitly released without expiry");for(unsigned i=0;i<6;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&active,sizeof(active));need(!result&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==old.held_completed+1&&active.epoch==trial+2&&same&&observer_cpu==2&&publisher_cpu==0,"tracefs whole-call switch and independent journals");}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<held<<','<<result<<','<<elapsed<<','<<active.epoch<<','<<completed.first<<','<<completed.last<<','<<same<<','<<observer_cpu<<','<<publisher_cpu<<'\n';trials.flush();auto retired=read(current);current=next;workload(trial);cases(trial);
  #ifdef RT_TRACEFS_LIFECYCLE
  lifecycle.remove_and_recreate(trial);
  #endif
  if(compiled){auto now=read(current^1);need(!memcmp(&now,&retired,sizeof(now)),"retired tracefs code stays quiescent");}snapshot(trial);
 }
 void remove(Blob &primary,Blob &secondary,Blob &allocator,Blob &wait,Blob &tracefs_fault,Blob &signal_hook){
  Blob *others[6]={&primary,&secondary,&allocator,&wait,&tracefs_fault,&signal_hook};ebpfos_tracing_set before[6]={},after[6]={},set={};if(compiled){for(unsigned i=0;i<6;++i)others[i]->read(&before[i],sizeof(before[i]));journal.read(&set,sizeof(set));}
  auto start=Clock::now();if(compiled){need(!invoke(8,10,0,0,set.epoch),"tracefs inverse begin");need(!invoke(8,11,0,0,set.epoch),"tracefs inverse step");}auto elapsed=ns(start);Observation stopped[2]={read(0),read(1)};workload(0,"tracefs-absent");bool same=true;
  if(compiled){for(unsigned i=0;i<6;++i)others[i]->read(&after[i],sizeof(after[i]));same=!memcmp(before,after,sizeof(before));journal.read(&set,sizeof(set));need(same&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"tracefs removed independently");for(unsigned v=0;v<2;++v){auto now=read(v);need(!memcmp(&now,&stopped[v],sizeof(now))&&now.entered==now.completed&&now.entered==now.zero+now.nonzero&&!now.bad,"tracefs removal conserves calls");need(!invoke(8,5,0,descriptors[v],0),"tracefs descriptor close");}}
  std::ofstream categories("/output/tracefs-kinds.csv");categories<<"version,ordinary,event\n";for(unsigned v=0;v<(compiled?2U:1U);++v){unsigned long long values[2]={};kinds[v].read(values,sizeof(values));categories<<(compiled?v+1:0)<<','<<values[0]<<','<<values[1]<<'\n';}close(retained);
  snapshot(8);std::ofstream("/output/tracefs-removal.csv")<<"elapsed_ns,state,epoch,other_journals_unchanged\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<same<<'\n';if(!compiled)bpf_link__destroy(observer_link);bpf_object__close(observer);for(auto *object:objects)bpf_object__close(object);
 }
};
