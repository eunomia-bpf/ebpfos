// SPDX-License-Identifier: GPL-2.0-only
// Test transport for a second independently owned compiled registration set.
#include <functional>
#ifdef RT_BUSYBOX_WHEEL
#include <termios.h>
#include "wheel_samples.h"
#endif
struct SecondaryGroup {
 using Invoke=std::function<int(int,unsigned,unsigned,unsigned,unsigned)>;
 static constexpr unsigned COUNT=RT_SECONDARY_COUNT;
 bool compiled;Invoke invoke;std::function<void()> write;
 struct rt_native_state *state=nullptr;Blob journal,observations[2][COUNT];
 bpf_object *objects[2]={};int descriptors[2][COUNT]={};unsigned current=0;
 std::atomic<unsigned> tids[8]={};std::atomic<bool> go[8]={},done[8]={};
 std::thread workers[8];int held_results[8]={};Observation retired[COUNT]={};
 std::ofstream operations{ "/output/secondary-operations.csv" },programs{ "/output/secondary-programs.csv" },trials{ "/output/secondary-trials.csv" },counts{ "/output/secondary-counts.csv" };
#if defined(RT_BUSYBOX_WHEEL) && !defined(RT_PREPARE_TEST)
 const char *symbols[COUNT]={"inode_just_drop","pid_delete_dentry","shmem_file_open","calc_wheel_index"};
 const char *entries[COUNT]={"rt_drop","rt_delete","rt_open","rt_wheel"};
 const char *sections[COUNT]={".data.drop",".data.del",".data.open",".data.wheel"};
 const char *variables[COUNT]={"drop","del","open","wheel"};
#else
 const char *symbols[3]={"inode_just_drop","pid_delete_dentry","shmem_file_open"};
 const char *entries[3]={"rt_drop","rt_delete","rt_open"};
 const char *sections[3]={".data.drop",".data.del",".data.open"};
 const char *variables[3]={"drop","del","open"};
#endif
#ifdef RT_BUSYBOX_WHEEL
 bpf_object *wheel_oracles[2]={};bpf_link *wheel_link=nullptr;Blob wheel_memory;
 bpf_program *wheel_diagnostic(unsigned version,const char *entry,const char *label){
  std::string path="/component"+std::to_string(version+3)+".o";auto *object=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object),"wheel diagnostic open");
  bpf_program *program;bpf_object__for_each_program(program,object)bpf_program__set_autoload(program,!strcmp(bpf_program__name(program),entry));program=bpf_object__find_program_by_name(object,entry);need(program,"wheel diagnostic entry");
  std::vector<char> log(16<<20);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);int result=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log.data();need(!result,"wheel diagnostic load");bpf_program__set_log_buf(program,nullptr,0);wheel_oracles[version]=object;return program;
 }
 void terminal_cases(unsigned trial){
  std::ofstream cases("/output/terminal-"+std::to_string(trial)+".csv");cases<<"trial,index,vmin,vtime,status,bytes,elapsed_ns\n";
  for(unsigned i=0;i<4;++i){
   int master=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);need(master>=0&&!grantpt(master)&&!unlockpt(master),"terminal master");char *name=ptsname(master);need(name,"terminal slave name");std::string device=name;
   int slave=open(device.c_str(),O_RDWR|O_NOCTTY|O_CLOEXEC);need(slave>=0,"terminal slave");struct termios setting={};need(!tcgetattr(slave,&setting),"terminal attributes");cfmakeraw(&setting);setting.c_cc[VMIN]=0;setting.c_cc[VTIME]=1;need(!tcsetattr(slave,TCSANOW,&setting),"terminal timeout attributes");
   std::string output="/output/terminal-"+std::to_string(trial)+"-"+std::to_string(i)+".out";auto start=Clock::now();pid_t child=fork();need(child>=0,"terminal BusyBox fork");
   if(!child){std::string input="if="+device,destination="of="+output;execl("/bin/busybox","busybox","dd",input.c_str(),destination.c_str(),"bs=1","count=1","status=none",(char *)nullptr);_exit(3);}
   int status=0;need(waitpid(child,&status,0)==child,"terminal BusyBox wait");auto elapsed=ns(start);struct stat info={};need(!stat(output.c_str(),&info)&&!status&&!info.st_size&&elapsed>=50000000,"terminal timeout result");
   cases<<trial<<','<<i<<",0,1,"<<status<<','<<info.st_size<<','<<elapsed<<'\n';close(slave);close(master);
  }
 }
 void wheel_results(){
  if(!compiled){bpf_link__destroy(wheel_link);rt_wheel_samples samples={};wheel_memory.read(&samples,sizeof(samples));need(samples.seen>=RT_WHEEL_SAMPLES,"native wheel observations");std::ofstream output("/output/wheel-samples.csv");output<<"expires,clk,bucket,result\n";for(unsigned i=0;i<RT_WHEEL_SAMPLES;++i){auto r=samples.records[i];need(r.complete==1,"complete native wheel sample");output<<r.expires<<','<<r.clk<<','<<r.bucket<<','<<r.result<<'\n';}}
  else{
   std::ifstream input("/wheel-oracle.csv");std::string line;need((bool)std::getline(input,line),"wheel oracle header");std::vector<rt_wheel_sample> samples;while(std::getline(input,line)){rt_wheel_sample r={};need(sscanf(line.c_str(),"%llu,%llu,%llu,%u",&r.expires,&r.clk,&r.bucket,&r.result)==4,"wheel oracle row");samples.push_back(r);}need(samples.size()==RT_WHEEL_SAMPLES,"wheel oracle count");
   std::ofstream output("/output/wheel-replay.csv");output<<"version,index,expires,clk,native_bucket,compiled_bucket,native_result,compiled_result,equal\n";
   for(unsigned v=0;v<2;++v){std::string label="secondary-v"+std::to_string(v+1)+"-wheel-replay";auto *program=wheel_diagnostic(v,"rt_wheel_replay",label.c_str());for(unsigned i=0;i<samples.size();++i){auto r=samples[i];auto bucket=r.bucket;auto result=r.result;r.bucket=0;r.result=0;bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);need(!bpf_prog_test_run_opts(bpf_program__fd(program),&options)&&!options.retval,"wheel replay");bool equal=r.bucket==bucket&&r.result==result;need(equal,"wheel native scalar/output equality");output<<v+1<<','<<i<<','<<r.expires<<','<<r.clk<<','<<bucket<<','<<r.bucket<<','<<result<<','<<r.result<<','<<equal<<'\n';}}
  }
  for(auto *object:wheel_oracles)bpf_object__close(object);
 }
#endif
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
 void next(unsigned version){if(compiled){for(unsigned e=0;e<COUNT;++e)state->next[e]=descriptors[version][e];write();}}
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command,Blob &primary){
  state=&memory;write=transport;invoke=command;
#ifdef RT_BUSYBOX_WHEEL
  if(!compiled){auto *program=wheel_diagnostic(0,"rt_wheel_observe","native-wheel-observer");wheel_memory.locate(wheel_oracles[0],bpf_object__find_map_by_name(wheel_oracles[0],".data.wheel_samples"),".data.wheel_samples","wheel_samples",sizeof(rt_wheel_samples));wheel_link=bpf_program__attach_trace(program);need(!libbpf_get_error(wheel_link),"native wheel observer");}
#endif
  if(!compiled)return;
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_secondary_set",sizeof(ebpfos_tracing_set));
  std::vector<char> log(16<<20);
#ifdef RT_PREPARE_TEST
  struct rt_native_state candidates[3];
#endif
  for(unsigned v=0;v<2;++v){
   std::string file="/component"+std::to_string(v+3)+".o";objects[v]=bpf_object__open_file(file.c_str(),nullptr);need(!libbpf_get_error(objects[v])&&!bpf_object__prepare(objects[v]),"secondary component prepare");
   Blob config;config.locate(objects[v],bpf_object__find_map_by_name(objects[v],".data.setting"),".data.setting","setting",8*8);unsigned long long ids[8];for(unsigned i=0;i<8;++i)ids[i]=tids[i].load();config.write(ids,sizeof(ids));
   ebpfos_field_authority *authority=nullptr;std::string table="/fields"+std::to_string(v+3)+".tsv";need(!ebpfos_field_authority_open(table.c_str(),&authority),"secondary source authority");
   for(unsigned e=0;e<COUNT;++e){
    auto *program=bpf_object__find_program_by_name(objects[v],entries[e]);int target=btf__find_by_name_kind(types,symbols[e],BTF_KIND_FUNC);need(program&&target>0,"secondary typed entry");
    memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[v])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"secondary prepared size");
    memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));
    bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(program);access.func_info_cnt=bpf_program__func_info_cnt(program);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(objects[v]),&access,authority),"secondary source contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count<=128,"secondary field count");if(memory.count)memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));write();
#ifdef RT_PREPARE_TEST
    if(v==0&&e<3)candidates[e]=memory;
#endif
    memset(log.data(),0,log.size());descriptors[v][e]=invoke(-1,1,e,0,0);std::ofstream("/output/secondary-v"+std::to_string(v+1)+"-"+symbols[e]+"-verifier.log")<<log.data();need(descriptors[v][e]>=0,"secondary compiled original load");
    observations[v][e].locate(objects[v],bpf_object__find_map_by_name(objects[v],sections[e]),sections[e],variables[e],sizeof(Observation));bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(descriptors[v][e],&info,&size),"secondary program readback");programs<<v+1<<','<<symbols[e]<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
   }ebpfos_field_authority_close(authority);
  }
#ifdef RT_PREPARE_TEST
  {auto saved=memory;Blob owner;owner.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_candidates",sizeof(ebpfos_program_batch));ebpfos_program_batch before={},failed={},retry={},after={};ebpfos_tracing_set live_before={},live_after={};primary.read(&live_before,sizeof(live_before));
   // A candidate owns fresh maps. Reusing an already loaded program's writable
   // observation map must remain refused by the ordinary ownership check.
   memory=candidates[0];write();memset(log.data(),0,log.size());int shared=invoke(-3,1,0,0,0);std::ofstream("/output/candidate-shared-map-verifier.log")<<log.data();need(shared==-EBUSY,"shared candidate map remains exclusively owned");
   auto *candidate=bpf_object__open_file("/component3.o",nullptr);need(!libbpf_get_error(candidate)&&!bpf_object__prepare(candidate),"independent candidate object");
   ebpfos_field_authority *authority=nullptr;need(!ebpfos_field_authority_open("/fields3.tsv",&authority),"candidate source authority");
   auto prepare_candidate=[&](unsigned e){
    auto *program=bpf_object__find_program_by_name(candidate,entries[e]);need(program,"candidate original entry");memory=candidates[e];memory.description.btf_fd=btf__fd(bpf_object__btf(candidate));
    memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));
    bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(program);access.func_info_cnt=bpf_program__func_info_cnt(program);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(candidate),&access,authority),"candidate source contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count<=128,"candidate field count");if(memory.count)memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));
   };
   int loaded[3];for(unsigned e=0;e<3;++e){prepare_candidate(e);candidates[e]=memory;write();memset(log.data(),0,log.size());loaded[e]=invoke(-3,13,0,0,e);std::ofstream("/output/candidate-"+std::to_string(e)+"-verifier.log")<<log.data();need(loaded[e]>=0,"candidate prefix verified");
   }owner.read(&before,sizeof(before));need(before.count==3&&before.epoch==3,"candidate prefix owned");
   auto *program=bpf_object__find_program_by_name(candidate,"rt_wheel");int target=btf__find_by_name_kind(types,"calc_wheel_index",BTF_KIND_FUNC);need(program&&target>0,"refused candidate typed target");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(candidate)),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"candidate prepared size");
   memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));memory.count=0;write();memset(log.data(),0,log.size());int refused=invoke(-3,13,0,0,3);std::ofstream("/output/refused-wheel-verifier.log")<<log.data();owner.read(&failed,sizeof(failed));
   unsigned closed=0;for(int fd:loaded){errno=0;closed+=fcntl(fd,F_GETFD)<0&&errno==EBADF;}need(refused==-EACCES&&!failed.count&&!failed.recovering&&failed.epoch==4&&failed.failure==-EACCES&&!failed.cleanup_error&&closed==3,"rejected candidate reverses owned prefix");
   // Closed programs retire asynchronously. A new preparation owns new maps;
   // it must not borrow the previous candidate's still-retiring write owner.
   bpf_object__close(candidate);candidate=bpf_object__open_file("/component3.o",nullptr);need(!libbpf_get_error(candidate)&&!bpf_object__prepare(candidate),"retry candidate object");prepare_candidate(0);write();memset(log.data(),0,log.size());int fd=invoke(-3,13,0,0,4);std::ofstream("/output/candidate-retry-verifier.log")<<log.data();need(fd>=0,"candidate retry");owner.read(&retry,sizeof(retry));int stale=invoke(-3,14,0,0,4);owner.read(&after,sizeof(after));bool same=!memcmp(&retry,&after,sizeof(retry));bool open=fcntl(fd,F_GETFD)>=0;need(stale==-ESTALE&&same&&open,"stale candidate inverse preserves retry");need(!invoke(-3,14,0,0,5),"candidate retry release");owner.read(&after,sizeof(after));errno=0;bool released=fcntl(fd,F_GETFD)<0&&errno==EBADF;primary.read(&live_after,sizeof(live_after));bool live_same=!memcmp(&live_before,&live_after,sizeof(live_before));need(!after.count&&!after.recovering&&after.epoch==6&&released&&live_same&&live_before.state==EBPFOS_TRACING_SET_IDLE,"candidate cleanup preserves live primary");
   std::ofstream output("/output/preparation.csv");output<<"prefix,load_failure,count_after_failure,epoch_after_failure,failure,cleanup_error,closed,retry_count,retry_epoch,stale_release,unchanged,retry_open,final_count,final_epoch,released,primary_unchanged\n"<<before.count<<','<<refused<<','<<failed.count<<','<<failed.epoch<<','<<failed.failure<<','<<failed.cleanup_error<<','<<closed<<','<<retry.count<<','<<retry.epoch<<','<<stale<<','<<same<<','<<open<<','<<after.count<<','<<after.epoch<<','<<released<<','<<live_same<<'\n';ebpfos_field_authority_close(authority);bpf_object__close(candidate);memory=saved;write();}
#else
  (void)primary;
#endif
  next(0);need(!invoke(-1,12,0,0,0),"secondary initial publication");
 }
 void snapshot(unsigned trial){
  for(unsigned v=0;v<2;++v)for(unsigned e=0;e<COUNT;++e){auto x=read(v,e);counts<<trial<<','<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.bad<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.busybox<<'\n';if(compiled)need(x.entered==x.completed&&x.entered==x.zero+x.nonzero&&!x.bad,"secondary conserved observations");}counts.flush();
 }
 static void workload(const char *prefix,unsigned trial){std::string file=std::string("/output/")+prefix+"-"+std::to_string(trial)+".stdout";if(!freopen(file.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
 void switch_version(unsigned trial,Blob &primary){
  unsigned target=current^1;int rollback=0,update=0;ebpfos_tracing_set before={},after={},rolled={},active={};
  if(compiled){primary.read(&before,sizeof(before));next(target);state->next[1]=descriptors[target][0];write();rollback=invoke(trial,6,0,0,trial+1);journal.read(&rolled,sizeof(rolled));need(rollback==-EINVAL&&rolled.state==EBPFOS_TRACING_SET_IDLE&&rolled.epoch==trial+1&&!rolled.applied,"secondary partial update reversed");for(unsigned e=0;e<COUNT;++e)need(rolled.bindings[e].program_fd==(unsigned)descriptors[current][e],"secondary restored bindings");next(target);}
  pid_t child=fork();need(child>=0,"secondary BusyBox fork");if(!child)workload("secondary-busybox",trial);
  auto held_before=read(current,2);go[trial].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);while(read(current,2).held_entered==held_before.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current,2).held_entered>held_before.held_entered,"secondary old call held");}
  bool held=compiled&&!done[trial].load();auto start=Clock::now();if(compiled)update=invoke(trial,6,0,0,trial+1);auto elapsed=ns(start);workers[trial].join();need(!held_results[trial],"secondary held open");auto completed=read(current,2);
  bool unchanged=true;if(compiled){primary.read(&after,sizeof(after));unchanged=!memcmp(&before,&after,sizeof(before));journal.read(&active,sizeof(active));need(!update&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==held_before.held_completed+1&&active.epoch==trial+2&&unchanged,"secondary whole-call switch and primary isolation");}
  int status=0;need(waitpid(child,&status,0)==child&&!status,"secondary BusyBox result");
  trials<<trial<<','<<current+1<<','<<target+1<<','<<held<<','<<update<<','<<elapsed<<','<<active.epoch<<','<<rollback<<','<<rolled.epoch<<','<<rolled.applied<<','<<completed.first<<','<<completed.last<<','<<unchanged<<'\n';trials.flush();
  for(unsigned e=0;e<COUNT;++e)retired[e]=read(current,e);current=target;
 }
 void check_retired(unsigned trial){if(compiled)for(unsigned e=0;e<COUNT;++e){auto now=read(current^1,e);need(!memcmp(&now,&retired[e],sizeof(now)),"secondary retired entry stayed quiescent");}snapshot(trial);}
 void remove(Blob &primary){
  ebpfos_tracing_set before={},after={},set={};if(compiled)primary.read(&before,sizeof(before));
  int live=open("/tmp/rt-fs/secondary-live",O_CREAT|O_RDWR|O_TRUNC,0600);need(live>=0,"secondary live file");const char earlier[]="before removal",later[]="after removal";need(::write(live,earlier,sizeof(earlier))==(long)sizeof(earlier),"secondary live initial write");
  auto start=Clock::now();if(compiled){journal.read(&set,sizeof(set));need(!invoke(8,10,0,0,set.epoch),"secondary inverse begin");for(unsigned e=0;e<COUNT;++e)need(!invoke(8,11,0,0,set.epoch),"secondary inverse step");}auto elapsed=ns(start);
  Observation stopped[2][COUNT];for(unsigned v=0;v<2;++v)for(unsigned e=0;e<COUNT;++e)stopped[v][e]=read(v,e);
  pid_t child=fork();need(child>=0,"secondary absent workload fork");if(!child)workload("secondary-absent",0);int status=0;need(waitpid(child,&status,0)==child&&!status,"secondary absent workload");
  need(!lseek(live,0,SEEK_SET)&&::write(live,later,sizeof(later))==(long)sizeof(later)&&!lseek(live,0,SEEK_SET),"secondary live progress");char actual[sizeof(later)]={};bool equal=::read(live,actual,sizeof(actual))==(long)sizeof(actual)&&!memcmp(actual,later,sizeof(later));need(equal,"secondary retained completed data");close(live);unlink("/tmp/rt-fs/secondary-live");
  bool unchanged=true;if(compiled){primary.read(&after,sizeof(after));unchanged=!memcmp(&before,&after,sizeof(before));journal.read(&set,sizeof(set));need(unchanged&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10&&!set.applied,"secondary absent and primary still published");for(unsigned v=0;v<2;++v)for(unsigned e=0;e<COUNT;++e){auto now=read(v,e);need(!memcmp(&now,&stopped[v][e],sizeof(now)),"secondary absent invokes no retired entry");need(!invoke(8,5,e,descriptors[v][e],0),"secondary source close");}}
  snapshot(8);std::ofstream("/output/secondary-removal.csv")<<"remove_ns,state,epoch,primary_unchanged,live_file_equal\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<unchanged<<','<<equal<<'\n';
#ifdef RT_BUSYBOX_WHEEL
  wheel_results();
#endif
  for(auto *object:objects)bpf_object__close(object);
 }
};
