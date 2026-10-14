// SPDX-License-Identifier: GPL-2.0-only
// Test transport for a second independently owned compiled registration set.
#include <functional>
struct SecondaryGroup {
 using Invoke=std::function<int(int,unsigned,unsigned,unsigned,unsigned)>;
 bool compiled;Invoke invoke;std::function<void()> write;
 struct rt_native_state *state=nullptr;Blob journal,observations[2][3];
 bpf_object *objects[2]={};int descriptors[2][3]={};unsigned current=0;
 std::atomic<unsigned> tids[8]={};std::atomic<bool> go[8]={},done[8]={};
 std::thread workers[8];int held_results[8]={};Observation retired[3]={};
 std::ofstream operations{ "/output/secondary-operations.csv" },programs{ "/output/secondary-programs.csv" },trials{ "/output/secondary-trials.csv" },counts{ "/output/secondary-counts.csv" };
 const char *symbols[3]={"inode_just_drop","pid_delete_dentry","shmem_file_open"};
 const char *entries[3]={"rt_drop","rt_delete","rt_open"};
 const char *sections[3]={".data.drop",".data.del",".data.open"};
 const char *variables[3]={"drop","del","open"};
 explicit SecondaryGroup(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";
  programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,update_result,update_ns,epoch,rollback_result,rollback_epoch,rollback_applied,held_first,held_last,primary_unchanged\n";
  counts<<"trial,version,entry,entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox\n";
  for(unsigned i=0;i<8;++i)workers[i]=std::thread([&,i](){
   tids[i].store(syscall(__NR_gettid));while(!go[i].load())std::this_thread::yield();
   std::string path="/tmp/rt-fs/secondary-held-"+std::to_string(i);int fd=open(path.c_str(),O_CREAT|O_RDWR,0600);held_results[i]=fd<0?-errno:0;if(fd>=0)close(fd);done[i].store(true);
  });
  for(unsigned i=0;i<8;++i)while(!tids[i].load())std::this_thread::yield();
 }
 Observation read(unsigned version,unsigned entry){Observation value={};if(compiled)observations[version][entry].read(&value,sizeof(value));return value;}
 void next(unsigned version){if(compiled){for(unsigned e=0;e<3;++e)state->next[e]=descriptors[version][e];write();}}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;if(!compiled)return;
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_secondary_set",sizeof(ebpfos_tracing_set));
  std::vector<char> log(16<<20);
  for(unsigned v=0;v<2;++v){
   std::string file="/component"+std::to_string(v+3)+".o";objects[v]=bpf_object__open_file(file.c_str(),nullptr);need(!libbpf_get_error(objects[v])&&!bpf_object__prepare(objects[v]),"secondary component prepare");
   Blob config;config.locate(objects[v],bpf_object__find_map_by_name(objects[v],".data.setting"),".data.setting","setting",8*8);unsigned long long ids[8];for(unsigned i=0;i<8;++i)ids[i]=tids[i].load();config.write(ids,sizeof(ids));
   ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(v+3)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"secondary source authority");
   for(unsigned e=0;e<3;++e){
    auto *program=bpf_object__find_program_by_name(objects[v],entries[e]);int target=btf__find_by_name_kind(types,symbols[e],BTF_KIND_FUNC);need(program&&target>0,"secondary typed entry");
    memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[v])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"secondary prepared size");
    memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));
    bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(program);access.func_info_cnt=bpf_program__func_info_cnt(program);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(objects[v]),&access,authority),"secondary source contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count<=128,"secondary field count");if(memory.count)memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));write();
    memset(log.data(),0,log.size());descriptors[v][e]=invoke(-1,1,e,0,0);std::ofstream("/output/secondary-v"+std::to_string(v+1)+"-"+symbols[e]+"-verifier.log")<<log.data();need(descriptors[v][e]>=0,"secondary compiled original load");
    observations[v][e].locate(objects[v],bpf_object__find_map_by_name(objects[v],sections[e]),sections[e],variables[e],sizeof(Observation));bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(descriptors[v][e],&info,&size),"secondary program readback");programs<<v+1<<','<<symbols[e]<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
   }ebpfos_field_authority_close(authority);
  }
  next(0);need(!invoke(-1,12,0,0,0),"secondary initial publication");
 }
 void snapshot(unsigned trial){
  for(unsigned v=0;v<2;++v)for(unsigned e=0;e<3;++e){auto x=read(v,e);counts<<trial<<','<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.bad<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.busybox<<'\n';if(compiled)need(x.entered==x.completed&&x.entered==x.zero+x.nonzero&&!x.bad,"secondary conserved observations");}counts.flush();
 }
 static void workload(const char *prefix,unsigned trial){std::string file=std::string("/output/")+prefix+"-"+std::to_string(trial)+".stdout";if(!freopen(file.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
 void switch_version(unsigned trial,Blob &primary){
  unsigned target=current^1;int rollback=0,update=0;ebpfos_tracing_set before={},after={},rolled={},active={};
  if(compiled){primary.read(&before,sizeof(before));next(target);state->next[1]=descriptors[target][0];write();rollback=invoke(trial,6,0,0,trial+1);journal.read(&rolled,sizeof(rolled));need(rollback==-EINVAL&&rolled.state==EBPFOS_TRACING_SET_IDLE&&rolled.epoch==trial+1&&!rolled.applied,"secondary partial update reversed");for(unsigned e=0;e<3;++e)need(rolled.bindings[e].program_fd==(unsigned)descriptors[current][e],"secondary restored bindings");next(target);}
  pid_t child=fork();need(child>=0,"secondary BusyBox fork");if(!child)workload("secondary-busybox",trial);
  auto held_before=read(current,2);go[trial].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);while(read(current,2).held_entered==held_before.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current,2).held_entered>held_before.held_entered,"secondary old call held");}
  bool held=compiled&&!done[trial].load();auto start=Clock::now();if(compiled)update=invoke(trial,6,0,0,trial+1);auto elapsed=ns(start);workers[trial].join();need(!held_results[trial],"secondary held open");auto completed=read(current,2);
  bool unchanged=true;if(compiled){primary.read(&after,sizeof(after));unchanged=!memcmp(&before,&after,sizeof(before));journal.read(&active,sizeof(active));need(!update&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==held_before.held_completed+1&&active.epoch==trial+2&&unchanged,"secondary whole-call switch and primary isolation");}
  int status=0;need(waitpid(child,&status,0)==child&&!status,"secondary BusyBox result");
  trials<<trial<<','<<current+1<<','<<target+1<<','<<held<<','<<update<<','<<elapsed<<','<<active.epoch<<','<<rollback<<','<<rolled.epoch<<','<<rolled.applied<<','<<completed.first<<','<<completed.last<<','<<unchanged<<'\n';trials.flush();
  for(unsigned e=0;e<3;++e)retired[e]=read(current,e);current=target;
 }
 void check_retired(unsigned trial){if(compiled)for(unsigned e=0;e<3;++e){auto now=read(current^1,e);need(!memcmp(&now,&retired[e],sizeof(now)),"secondary retired entry stayed quiescent");}snapshot(trial);}
 void remove(Blob &primary){
  ebpfos_tracing_set before={},after={},set={};if(compiled)primary.read(&before,sizeof(before));
  int live=open("/tmp/rt-fs/secondary-live",O_CREAT|O_RDWR|O_TRUNC,0600);need(live>=0,"secondary live file");const char earlier[]="before removal",later[]="after removal";need(::write(live,earlier,sizeof(earlier))==(long)sizeof(earlier),"secondary live initial write");
  auto start=Clock::now();if(compiled){journal.read(&set,sizeof(set));need(!invoke(8,10,0,0,set.epoch),"secondary inverse begin");for(unsigned e=0;e<3;++e)need(!invoke(8,11,0,0,set.epoch),"secondary inverse step");}auto elapsed=ns(start);
  Observation stopped[2][3];for(unsigned v=0;v<2;++v)for(unsigned e=0;e<3;++e)stopped[v][e]=read(v,e);
  pid_t child=fork();need(child>=0,"secondary absent workload fork");if(!child)workload("secondary-absent",0);int status=0;need(waitpid(child,&status,0)==child&&!status,"secondary absent workload");
  need(!lseek(live,0,SEEK_SET)&&::write(live,later,sizeof(later))==(long)sizeof(later)&&!lseek(live,0,SEEK_SET),"secondary live progress");char actual[sizeof(later)]={};bool equal=::read(live,actual,sizeof(actual))==(long)sizeof(actual)&&!memcmp(actual,later,sizeof(later));need(equal,"secondary retained completed data");close(live);unlink("/tmp/rt-fs/secondary-live");
  bool unchanged=true;if(compiled){primary.read(&after,sizeof(after));unchanged=!memcmp(&before,&after,sizeof(before));journal.read(&set,sizeof(set));need(unchanged&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10&&!set.applied,"secondary absent and primary still published");for(unsigned v=0;v<2;++v)for(unsigned e=0;e<3;++e){auto now=read(v,e);need(!memcmp(&now,&stopped[v][e],sizeof(now)),"secondary absent invokes no retired entry");need(!invoke(8,5,e,descriptors[v][e],0),"secondary source close");}}
  snapshot(8);std::ofstream("/output/secondary-removal.csv")<<"remove_ns,state,epoch,primary_unchanged,live_file_equal\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<unchanged<<','<<equal<<'\n';
  for(auto *object:objects)bpf_object__close(object);
 }
};
