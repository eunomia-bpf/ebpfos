// SPDX-License-Identifier: GPL-2.0-only
// Guest diagnostics transport requests to the compiled C preparation journal.
static volatile sig_atomic_t pending_delivered[2]={0,0};
static void pending_handler(int signal){++pending_delivered[signal==SIGUSR1?0:1];}
struct PendingCandidate {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;btf *native_types=nullptr;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob batch,journals[8],oracle;ebpfos_tracing_set baseline[8]={};
 bpf_object *objects[5]={},*observer=nullptr;bpf_link *observer_link=nullptr;

 std::ofstream operations{"/output/pending-operations.csv"},programs{"/output/pending-programs.csv"},history{"/output/pending-candidate-history.csv"},counts{"/output/pending-counts.csv"},cases_out{"/output/pending-cases.csv"},times{"/output/pending-times.csv"};
 explicit PendingCandidate(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,fd,id,type,btf_target,slots,functions,jit_bytes\n";
  history<<"stage,result,epoch,count,recovering,failure,cleanup_error,other_journals_unchanged\n";
  cases_out<<"trial,index,realtime,sent,consumed,empty_errno,pending_before,pending_cleared,mask_restored\n";times<<"trial,cases,elapsed_ns\n";
  counts<<"trial,entered,completed,zero,nonzero,busybox,bad,execution\n";

 }

 ebpfos_program_batch read_batch(){ebpfos_program_batch b={};batch.read(&b,sizeof(b));return b;}
 void capture(const char *stage,int result){ebpfos_tracing_set current[8]={};for(unsigned i=0;i<8;++i)journals[i].read(&current[i],sizeof(current[i]));bool same=!memcmp(current,baseline,sizeof(current));need(same,"candidate preparation preserves eight journals");auto b=read_batch();history<<stage<<','<<result<<','<<b.epoch<<','<<b.count<<','<<b.recovering<<','<<b.failure<<','<<b.cleanup_error<<','<<same<<'\n';history.flush();}
 void object(unsigned index,unsigned number,const char *entry,const char *target_name){
  std::string path="/component"+std::to_string(number)+".o";auto *o=objects[index]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(o)&&!bpf_object__prepare(o),"candidate object prepare");auto *p=bpf_object__find_program_by_name(o,entry);int target=btf__find_by_name_kind(native_types,target_name,BTF_KIND_FUNC);need(p&&target>0,"actual candidate BTF entry");
  state->description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(o)),bpf_program__func_info_cnt(p),0,2,0};state->attachment={BPF_TRACE_REPLACE,(unsigned)target,0};if(!strcmp(entry,"rt_pending_private")){state->description.type=BPF_PROG_TYPE_SYSCALL;state->description.flags|=BPF_F_SLEEPABLE;state->attachment={};}need(state->description.instructions<=2048&&state->description.functions<=64,"candidate load bounds");memcpy(state->instructions,bpf_program__insns(p),state->description.instructions*sizeof(bpf_insn));memcpy(state->functions,bpf_program__func_info(p),state->description.functions*sizeof(bpf_func_info));
  ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(number)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"candidate original field authority");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(p);access.func_info_cnt=bpf_program__func_info_cnt(p);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(o),&access,authority),"candidate source writer contract");state->count=access.ebpfos_field_access_cnt;need(state->count>0&&state->count<=128,"candidate source fields bounded");memcpy(state->fields,access.ebpfos_field_accesses,state->count*sizeof(state->fields[0]));ebpfos_field_authority_close(authority);
 }
 int load(unsigned epoch,const char *label){std::vector<char> log(32<<20);state->description.log_size=log.size();state->description.log_user_address=(unsigned long long)log.data();write();int result=invoke(-1,20,0,0,epoch);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log.data();return result;}
 void info(unsigned v,int fd){bpf_prog_info p={};unsigned size=sizeof(p);need(!bpf_obj_get_info_by_fd(fd,&p,&size),"prepared prefix program info");programs<<v<<",recalc_sigpending_tsk-unpublished,"<<fd<<','<<p.id<<','<<p.type<<','<<p.attach_btf_id<<','<<p.xlated_prog_len/8<<','<<p.nr_func_info<<','<<p.jited_prog_len<<'\n';programs.flush();}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  native_types=types;state=&memory;write=transport;invoke=command;std::vector<char> log(32<<20);
  // Both guests observe the original native writer. Refused candidates are
  // never attached or invoked; these counts are not compiled-source credit.
  observer=bpf_object__open_file("/component17.o",nullptr);need(!libbpf_get_error(observer),"pending native observer open");bpf_program *p;bpf_object__for_each_program(p,observer)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),"rt_pending_observe"));p=bpf_object__find_program_by_name(observer,"rt_pending_observe");need(p,"pending native observer");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int result=bpf_object__load(observer);std::ofstream("/output/pending-native-verifier.log")<<log.data();need(!result,"pending native observer load");bpf_program__set_log_buf(p,nullptr,0);oracle.locate(observer,bpf_object__find_map_by_name(observer,".data.pending"),".data.pending","pending",sizeof(Observation));observer_link=bpf_program__attach_trace(p);need(!libbpf_get_error(observer_link),"pending native observer attach");
  if(!compiled)return;
  batch.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_pending_candidates",sizeof(ebpfos_program_batch));
  const char *names[]={"rt_native_set","rt_secondary_set","rt_allocator_set","rt_wait_set","rt_fault_set","rt_sigabi_set","rt_tracefs_set","rt_timestamp_set"};
  for(unsigned i=0;i<8;++i){journals[i].locate(manager,bpf_object__find_map_by_name(manager,".data"),".data",names[i],sizeof(ebpfos_tracing_set));journals[i].read(&baseline[i],sizeof(baseline[i]));}
  object(0,17,"rt_pending","recalc_sigpending_tsk");int refused=load(0,"pending-entry-v1-refused");auto b=read_batch();need(refused==-ENOENT&&b.epoch==1&&!b.count&&!b.recovering&&b.failure==-ENOENT&&!b.cleanup_error,"actual replacement retains operation context refusal");capture("empty-refusal",refused);
  object(1,17,"rt_pending_private","recalc_sigpending_tsk");int first=load(1,"pending-prefix-v1");need(first>=0,"valid original pending writer prefix one");info(1,first);capture("prefix-v1",first);
  object(2,18,"rt_pending_private","recalc_sigpending_tsk");int second=load(2,"pending-prefix-v2");need(second>=0,"valid original pending writer prefix two");info(2,second);capture("prefix-v2",second);
  auto saved=read_batch();int stale=invoke(-1,21,0,0,2);b=read_batch();need(stale==-ESTALE&&!memcmp(&saved,&b,sizeof(b)),"stale inverse preserves prepared prefix");capture("stale-prefix-release",stale);info(1,first);info(2,second);
  object(3,18,"rt_pending","recalc_sigpending_tsk");refused=load(3,"pending-entry-v2-refused");b=read_batch();need(refused==-ENOENT&&b.epoch==4&&!b.count&&!b.recovering&&b.failure==-ENOENT&&!b.cleanup_error,"operation context refusal reverses prepared prefix");
  for(int fd:{first,second}){errno=0;need(fcntl(fd,F_GETFD)<0&&errno==EBADF,"actual failed preparation closes accepted descriptors");}capture("prefix-refusal",refused);
  // A later preparation has a new epoch even if Linux reuses a descriptor.
  object(4,17,"rt_pending_private","recalc_sigpending_tsk");int later=load(4,"pending-later-prefix");need(later>=0,"later preparation survives previous refusal");info(3,later);capture("later-prefix",later);saved=read_batch();stale=invoke(-1,21,0,0,3);b=read_batch();need(stale==-ESTALE&&!memcmp(&saved,&b,sizeof(b)),"late inverse cannot close new candidate");capture("stale-later-release",stale);info(3,later);
  need(!invoke(-1,21,0,0,5),"release later unpublished preparation");b=read_batch();errno=0;need(b.epoch==6&&!b.count&&!b.recovering&&!b.cleanup_error&&fcntl(later,F_GETFD)<0&&errno==EBADF,"later candidate inverse completes");capture("later-release",0);
  for(unsigned i:{0U,3U}){Blob unused;unused.locate(objects[i],bpf_object__find_map_by_name(objects[i],".data.pending"),".data.pending","pending",sizeof(Observation));Observation value={};unused.read(&value,sizeof(value));Observation zero={};need(!memcmp(&value,&zero,sizeof(value)),"refused pending candidate never executes");}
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
 void snapshot(unsigned trial){Observation x={};oracle.read(&x,sizeof(x));need(x.entered==x.completed&&x.entered==x.zero+x.nonzero&&!x.bad,"original native pending observer completes");counts<<trial<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.busybox<<','<<x.bad<<",original_native\n";counts.flush();}
 void finish(){snapshot(8);if(compiled){auto b=read_batch();need(b.epoch==6&&!b.count&&!b.recovering&&!b.cleanup_error,"unpublished preparation remains removed");}bpf_link__destroy(observer_link);bpf_object__close(observer);for(auto *o:objects)bpf_object__close(o);}
};
