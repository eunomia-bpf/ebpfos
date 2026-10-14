// SPDX-License-Identifier: GPL-2.0-only
// Test transport: every transaction decision and cursor update runs in BPF C.
#include <functional>
struct SteppedUpdates {
 using Raw=std::function<rt_native_request(unsigned,unsigned,unsigned,unsigned,unsigned,ebpfos_u64)>;
 Raw raw;struct rt_native_state &input;std::function<void()> write;
 Blob journals[4];unsigned sequence=0,workloads=0;
 std::ofstream requests{"/output/stepped-requests.csv"},controls{"/output/stepped-controls.csv"};
 static void workload(unsigned index){
  std::string path="/output/stepped-workload-"+std::to_string(index)+".stdout";pid_t child=fork();need(child>=0,"stepped BusyBox fork");
  if(!child){int fd=open(path.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","-c","set -e; printf 'retained step\\n' > /tmp/rt-stepped; cp /tmp/rt-stepped /tmp/rt-stepped-copy; cmp /tmp/rt-stepped /tmp/rt-stepped-copy; cat /tmp/rt-stepped-copy; rm /tmp/rt-stepped /tmp/rt-stepped-copy",(char *)nullptr);_exit(3);}
  int status=0;need(waitpid(child,&status,0)==child&&!status,"stepped BusyBox result");
 }
 SteppedUpdates(bpf_object *manager,struct rt_native_state &state,std::function<void()> transport,Raw invoke):raw(invoke),input(state),write(transport){
  const char *names[]={"rt_native_set","rt_secondary_set","rt_allocator_set","rt_wait_set"};
  for(unsigned i=0;i<4;++i)journals[i].locate(manager,bpf_object__find_map_by_name(manager,".data"),".data",names[i],sizeof(ebpfos_tracing_set));
  requests<<"sequence,group,operation,token,result,before_state,before_applied,before_epoch,after_state,after_applied,after_epoch,after_token,elapsed_ns\n";
  controls<<"group,token,check,result,unchanged\n";
 }
 ebpfos_tracing_set read(unsigned group){ebpfos_tracing_set value={};journals[group].read(&value,sizeof(value));return value;}
 rt_native_request request(unsigned op,unsigned epoch,unsigned group,ebpfos_u64 token){
  auto before=read(group);auto start=Clock::now();auto r=raw(op,0,0,epoch,group,token);auto elapsed=ns(start);auto after=read(group);
  requests<<sequence++<<','<<group<<','<<op<<','<<token<<','<<r.result<<','<<before.state<<','<<before.applied<<','<<before.epoch<<','<<after.state<<','<<after.applied<<','<<after.epoch<<','<<after.update_token<<','<<elapsed<<'\n';requests.flush();return r;
 }
 void refuse(unsigned group,ebpfos_u64 token,const char *name,unsigned op,unsigned epoch,ebpfos_u64 supplied,int expected){
  auto before=read(group);int r=request(op,epoch,group,supplied).result;auto after=read(group);bool same=!memcmp(&before,&after,sizeof(before));controls<<group<<','<<token<<','<<name<<','<<r<<','<<same<<'\n';controls.flush();need(r==expected&&same,name);
 }
 int update(unsigned epoch,unsigned group){
  auto before=read(group);unsigned saved[8];memcpy(saved,input.next,sizeof(saved));auto begin=request(15,epoch,group,0);
  if(begin.result){auto after=read(group);need(!memcmp(&before,&after,sizeof(before)),"refused begin leaves entire journal unchanged");return begin.result;}
  auto active=read(group);auto token=begin.token;need(token==before.update_token+1&&token==active.update_token&&active.epoch==epoch&&!active.applied,"fresh transaction token");
  for(unsigned i=0;i<active.count;++i)need(active.next_fds[i]==saved[i]&&active.old_fds[i]==before.bindings[i].program_fd,"owned prepared target snapshot");
  // The caller may reuse its request storage after begin. Neither publication
  // nor recovery may fetch a target from these replaced input bytes.
  memset(input.next,0,sizeof(input.next));write();
  refuse(group,token,"busy begin",15,epoch,0,-EBUSY);
  refuse(group,token,"delayed step",16,epoch,token-1,-ESTALE);
  refuse(group,token,"delayed recovery",17,epoch,token-1,-ESTALE);
  int result=1;
  for(unsigned i=0;i<active.count&&result==1;++i){
   result=request(16,epoch,group,token).result;auto after=read(group);
   if(result>=0){need(after.epoch==epoch+(result==0)&&after.applied==(result?i+1:0)&&after.state==(result?EBPFOS_TRACING_SET_UPDATING:EBPFOS_TRACING_SET_IDLE),"retained publication cursor");for(unsigned j=0;j<active.count;++j)need(after.bindings[j].program_fd==(j<=i?saved[j]:before.bindings[j].program_fd),"exact published prefix");if(result==1)workload(workloads++);}
   else{need(after.state==EBPFOS_TRACING_SET_RECOVERY&&after.applied==i&&after.failure==result&&after.epoch==epoch,"failed step retains prefix");refuse(group,token,"recovery blocks step",16,epoch,token,-EBUSY);int recovered=request(17,epoch,group,token).result;need(!recovered,"compiled retained prefix recovery");auto restored=read(group);need(restored.state==EBPFOS_TRACING_SET_IDLE&&!restored.applied&&restored.epoch==epoch,"recovered group epoch");for(unsigned j=0;j<active.count;++j)need(restored.bindings[j].program_fd==before.bindings[j].program_fd,"all predecessor targets restored");}
  }
  refuse(group,token,"completed transaction blocks step",16,epoch,token,-EBUSY);
  memcpy(input.next,saved,sizeof(saved));write();return result;
 }
 void failure_prefixes(const int *targets){
  std::ofstream output("/output/stepped-prefixes.csv");output<<"prefix,result,epoch,token,restored\n";
  auto initial=read(0);
  for(unsigned prefix=0;prefix<initial.count;++prefix){
   for(unsigned i=0;i<initial.count;++i)input.next[i]=targets[i];
   input.next[prefix]=targets[(prefix+1)%initial.count];write();
   int r=update(initial.epoch,0);auto after=read(0);bool restored=true;
   for(unsigned i=0;i<initial.count;++i)restored=restored&&after.bindings[i].program_fd==initial.bindings[i].program_fd;
   need(r==-EINVAL&&restored&&after.epoch==initial.epoch,"each failed publication prefix restores predecessor");
   output<<prefix<<','<<r<<','<<after.epoch<<','<<after.update_token<<','<<restored<<'\n';output.flush();
  }
 }
};
