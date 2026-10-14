// SPDX-License-Identifier: GPL-2.0-only
// Workload and fault transport; inverse order and cursor policy execute in C BPF.
struct RecoverySteps {
 using Raw=SteppedUpdates::Raw;Raw raw;struct rt_native_state &input;std::function<void()> write;
 Blob journals[4];unsigned sequence=0,workloads=0;
 std::ofstream requests{"/output/recovery-requests.csv"},controls{"/output/recovery-controls.csv"},trials{"/output/recovery-trials.csv"};
 static void workload(unsigned i){
  std::string path="/output/recovery-workload-"+std::to_string(i)+".stdout";pid_t child=fork();need(child>=0,"recovery BusyBox fork");
  if(!child){int fd=open(path.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","-c","set -e; printf 'completed recovery work\\n' >> /tmp/rt-recovery; cp /tmp/rt-recovery /tmp/rt-recovery-copy; cmp /tmp/rt-recovery /tmp/rt-recovery-copy; tail -n 1 /tmp/rt-recovery-copy; rm /tmp/rt-recovery-copy",(char *)nullptr);_exit(3);}
  int status=0;need(waitpid(child,&status,0)==child&&!status,"recovery BusyBox result");
 }
 static void effects(unsigned expected){
  std::ifstream retained("/tmp/rt-recovery");std::string line;unsigned count=0;while(std::getline(retained,line)){need(line=="completed recovery work","retained completed source write");++count;}need(count==expected&&count==64,"all completed writes retained across recovery");std::ofstream("/output/recovery-effects.csv")<<"workloads,retained_lines\n"<<expected<<','<<count<<'\n';
 }
 RecoverySteps(bpf_object *manager,struct rt_native_state &state,std::function<void()> transport,Raw invoke):raw(invoke),input(state),write(transport){
  const char *names[]={"rt_native_set","rt_secondary_set","rt_allocator_set","rt_wait_set"};
  for(unsigned i=0;i<4;++i)journals[i].locate(manager,bpf_object__find_map_by_name(manager,".data"),".data",names[i],sizeof(ebpfos_tracing_set));
  requests<<"sequence,prefix,operation,token,result,before_state,before_applied,before_epoch,after_state,after_applied,after_epoch,elapsed_ns\n";
  controls<<"prefix,operation,result,unchanged\n";
  trials<<"prefix,token,cancel_result,inverse_refusal,refusal_unchanged,reverse_steps,epoch,state,restored,other_journals_unchanged\n";
 }
 ebpfos_tracing_set read(unsigned i=0){ebpfos_tracing_set value={};journals[i].read(&value,sizeof(value));return value;}
 rt_native_request request(unsigned prefix,unsigned op,ebpfos_u64 token){
  auto before=read();auto start=Clock::now();auto r=raw(op,0,0,before.epoch,0,token);auto elapsed=ns(start);auto after=read();
  requests<<sequence++<<','<<prefix<<','<<op<<','<<token<<','<<r.result<<','<<before.state<<','<<before.applied<<','<<before.epoch<<','<<after.state<<','<<after.applied<<','<<after.epoch<<','<<elapsed<<'\n';requests.flush();return r;
 }
 void refuse(unsigned prefix,unsigned op,ebpfos_u64 token,int expected){
  auto before=read();int r=request(prefix,op,token).result;auto after=read();bool same=!memcmp(&before,&after,sizeof(before));controls<<prefix<<','<<op<<','<<r<<','<<same<<'\n';controls.flush();need(r==expected&&same,"recovery state and token refusal");
 }
 void run(const int *targets){
  unsigned saved[8];memcpy(saved,input.next,sizeof(saved));
  for(unsigned prefix=0;prefix<8;++prefix){
   auto initial=read();ebpfos_tracing_set others[3]={read(1),read(2),read(3)};
   for(unsigned i=0;i<8;++i)input.next[i]=targets[i];write();auto begin=request(prefix,15,0);auto token=begin.token;need(!begin.result&&token==initial.update_token+1,"recovery trial begin");
   refuse(prefix,17,token,-EBUSY); // reservation alone is not a recovery state
   for(unsigned i=0;i<prefix;++i){need(request(prefix,16,token).result==1,"cancelled publication prefix");workload(workloads++);}
   refuse(prefix,18,token-1,-ESTALE);int cancelled=request(prefix,18,token).result;auto reserved=read();need(!cancelled&&reserved.state==EBPFOS_TRACING_SET_RECOVERY&&reserved.applied==prefix&&reserved.failure==-ECANCELED,"compiled cancellation retains prefix");
   refuse(prefix,18,token,-EBUSY);refuse(prefix,16,token,-EBUSY);refuse(prefix,19,token-1,-ESTALE);
   int inverse_refusal=0;bool refusal_same=true;
   if(prefix){
    // Diagnostic damage to one cold journal descriptor causes a real typed
    // BPF_LINK_UPDATE refusal. Restore only that descriptor before retrying;
    // never restore a binding epoch, cursor or any source object snapshot.
    unsigned i=prefix-1,old=reserved.old_fds[i];reserved.old_fds[i]=initial.bindings[(i+1)%8].program_fd;journals[0].write(&reserved,sizeof(reserved));
    auto before=read();inverse_refusal=request(prefix,19,token).result;auto after=read();refusal_same=!memcmp(&before,&after,sizeof(before));need(inverse_refusal==-EINVAL&&refusal_same&&after.state==EBPFOS_TRACING_SET_RECOVERY&&after.applied==prefix,"failed inverse retains owned cursor");
    workload(workloads++);after=read();after.old_fds[i]=old;journals[0].write(&after,sizeof(after));
   }
   unsigned steps=0;int r=1;
   do{r=request(prefix,19,token).result;++steps;auto after=read();unsigned remaining=prefix>=steps?prefix-steps:0;need(r==(remaining?1:0)&&after.applied==remaining&&after.epoch==initial.epoch&&after.state==(remaining?EBPFOS_TRACING_SET_RECOVERY:EBPFOS_TRACING_SET_IDLE),"one retained inverse per invocation");
    for(unsigned i=0;i<8;++i)need(after.bindings[i].program_fd==(i<remaining?(unsigned)targets[i]:initial.bindings[i].program_fd),"exact reverse prefix");workload(workloads++);
   }while(r==1);
   refuse(prefix,19,token,-EBUSY);auto final=read();bool same=true,restored=true;for(unsigned i=0;i<3;++i){auto now=read(i+1);same=same&&!memcmp(&now,&others[i],sizeof(now));}for(unsigned i=0;i<8;++i)restored=restored&&final.bindings[i].program_fd==initial.bindings[i].program_fd;
   need(same&&restored,"recovery preserves independent components");trials<<prefix<<','<<token<<','<<cancelled<<','<<inverse_refusal<<','<<refusal_same<<','<<steps<<','<<final.epoch<<','<<final.state<<','<<restored<<','<<same<<'\n';trials.flush();
  }
  memcpy(input.next,saved,sizeof(saved));write();
  effects(workloads);
 }
};
