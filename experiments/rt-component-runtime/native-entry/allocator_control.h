// SPDX-License-Identifier: GPL-2.0-only
// KVM workload, preparation and observation transport. Policy is compiled C.
#include <sys/mount.h>
#include "allocator_samples.h"
struct AllocatorGroup {
 using Invoke=SecondaryGroup::Invoke;
 bool compiled;Invoke invoke;struct rt_native_state *state=nullptr;std::function<void()> write;
 Blob journal,observations[2],oracle; bpf_object *objects[2]={},*diagnostics[2]={};bpf_link *before_link=nullptr,*after_link=nullptr;
 int descriptors[2]={};unsigned current=0;Observation retired={};
 std::atomic<unsigned> tids[8]={};std::atomic<bool> go[8]={},done[8]={};std::thread workers[8];int held_results[8]={};
 std::ofstream operations{"/output/allocator-operations.csv"},programs{"/output/allocator-programs.csv"},trials{"/output/allocator-trials.csv"},counts{"/output/allocator-counts.csv"};
 explicit AllocatorGroup(bool enabled):compiled(enabled){
  operations<<"trial,operation,result,elapsed_ns\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
  trials<<"trial,old_version,new_version,held_in_flight,result,elapsed_ns,epoch,held_first,held_last,other_journals_unchanged\n";
  counts<<"trial,version,entered,completed,busybox,held_entered,held_completed,first,last,work,bad\n";
  need(!mkdir("/tmp/rt-alloc",0700),"allocator base directory");
  // Fork all children before starting any threads. Each later exec/exit
  // uses a known task identity and a private gate.
  int gates[8];pid_t children[8];
  for(unsigned i=0;i<8;++i){int gate[2];need(!pipe2(gate,O_CLOEXEC),"allocator child gate");pid_t child=fork();need(child>=0,"allocator held child");if(!child){close(gate[1]);char start;long result=::read(gate[0],&start,1);close(gate[0]);if(result!=1)_exit(3);execl("/bin/busybox","busybox","true",(char *)nullptr);_exit(3);}close(gate[0]);gates[i]=gate[1];children[i]=child;tids[i].store(child);}
  for(unsigned i=0;i<8;++i){int gate=gates[i];pid_t child=children[i];workers[i]=std::thread([&,i,gate,child](){while(!go[i].load())std::this_thread::yield();char start=1;need(::write(gate,&start,1)==1,"allocator held gate release");close(gate);int status=0;need(waitpid(child,&status,0)==child,"allocator held child wait");held_results[i]=status;done[i].store(true);});}

 }
 Observation read(unsigned v){Observation x={};if(compiled)observations[v].read(&x,sizeof(x));return x;}
 bpf_object *diagnostic(unsigned v,bool native){
  std::string file="/component"+std::to_string(v+5)+".o";auto *object=bpf_object__open_file(file.c_str(),nullptr);need(!libbpf_get_error(object),"allocator diagnostic open");
  bpf_program *program;bpf_object__for_each_program(program,object){const char *name=bpf_program__name(program);bpf_program__set_autoload(program,native?(!strcmp(name,"rt_allocator_before")||!strcmp(name,"rt_allocator_after")):!strcmp(name,"rt_allocator_replay"));}
  std::vector<char> logs[2];unsigned i=0;bpf_object__for_each_program(program,object)if(bpf_program__autoload(program)){logs[i].resize(16<<20);bpf_program__set_log_buf(program,logs[i].data(),logs[i].size());bpf_program__set_log_level(program,2);++i;}
  int result=bpf_object__load(object);i=0;bpf_object__for_each_program(program,object)if(bpf_program__autoload(program)){std::string label=native?bpf_program__name(program):"allocator-replay-v"+std::to_string(v+1);std::ofstream("/output/"+label+"-verifier.log")<<logs[i++].data();bpf_program__set_log_buf(program,nullptr,0);}need(!result,"allocator diagnostic load");diagnostics[v]=object;return object;
 }
 void prepare(bpf_object *manager,btf *types,struct rt_native_state &memory,std::function<void()> transport,Invoke command){
  state=&memory;write=transport;invoke=command;
  if(!compiled){auto *object=diagnostic(0,true);oracle.locate(object,bpf_object__find_map_by_name(object,".data.allocator_samples"),".data.allocator_samples","samples",sizeof(rt_allocator_samples));before_link=bpf_program__attach_trace(bpf_object__find_program_by_name(object,"rt_allocator_before"));after_link=bpf_program__attach_trace(bpf_object__find_program_by_name(object,"rt_allocator_after"));need(!libbpf_get_error(before_link)&&!libbpf_get_error(after_link),"allocator native observers");return;}
  journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_allocator_set",sizeof(ebpfos_tracing_set));
  std::vector<char> log(16<<20);
  for(unsigned v=0;v<2;++v){std::string file="/component"+std::to_string(v+5)+".o";auto *object=objects[v]=bpf_object__open_file(file.c_str(),nullptr);need(!libbpf_get_error(object)&&!bpf_object__prepare(object),"allocator component prepare");
   Blob settings;settings.locate(object,bpf_object__find_map_by_name(object,".data.allocator_setting"),".data.allocator_setting","allocator_tids",64);unsigned long long ids[8];for(unsigned i=0;i<8;++i)ids[i]=tids[i].load();settings.write(ids,sizeof(ids));
   auto *program=bpf_object__find_program_by_name(object,"rt_allocator");int target=btf__find_by_name_kind(types,"pcpu_block_update",BTF_KIND_FUNC);need(program&&target>0,"allocator actual typed entry");
   memory.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};memory.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(memory.description.instructions<=2048&&memory.description.functions<=64,"allocator prepared size");
   memcpy(memory.instructions,bpf_program__insns(program),memory.description.instructions*sizeof(bpf_insn));memcpy(memory.functions,bpf_program__func_info(program),memory.description.functions*sizeof(bpf_func_info));
   ebpfos_field_authority *authority=nullptr;std::string fields="/fields"+std::to_string(v+5)+".tsv";need(!ebpfos_field_authority_open(fields.c_str(),&authority),"allocator source fields");bpf_prog_load_opts access={};access.sz=sizeof(access);access.func_info=bpf_program__func_info(program);access.func_info_cnt=bpf_program__func_info_cnt(program);access.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(object),&access,authority),"allocator active writer contract");memory.count=access.ebpfos_field_access_cnt;need(memory.count<=128,"allocator field count");if(memory.count)memcpy(memory.fields,access.ebpfos_field_accesses,memory.count*sizeof(memory.fields[0]));ebpfos_field_authority_close(authority);write();
   if(v==0){unsigned actual=memory.count;need(actual>0,"allocator owns source writes");memory.count=0;write();memset(log.data(),0,log.size());int refused=invoke(-2,1,0,0,0);std::ofstream("/output/allocator-missing-authority-control.log")<<log.data();need(refused==-EACCES,"allocator missing writer authority refuses");memory.count=actual;write();}
   memset(log.data(),0,log.size());descriptors[v]=invoke(-1,1,0,0,0);std::ofstream("/output/allocator-v"+std::to_string(v+1)+"-verifier.log")<<log.data();need(descriptors[v]>=0,"allocator original program load");
   observations[v].locate(object,bpf_object__find_map_by_name(object,".data.allocator"),".data.allocator","allocator",sizeof(Observation));bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(descriptors[v],&info,&size),"allocator program readback");programs<<v+1<<",pcpu_block_update,"<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }state->next[0]=descriptors[0];write();need(!invoke(-1,12,0,0,0),"allocator initial compiled publication");
 }
 void workload(unsigned trial,const char *prefix="allocator-busybox"){
  std::string file="/output/"+std::string(prefix)+"-"+std::to_string(trial)+".stdout";pid_t child=fork();need(child>=0,"allocator BusyBox fork");if(!child){int fd=open(file.c_str(),O_CREAT|O_WRONLY|O_TRUNC,0600);if(fd<0||dup2(fd,STDOUT_FILENO)<0)_exit(3);close(fd);execl("/bin/busybox","busybox","sh","/allocator-workload",(char *)nullptr);_exit(3);}int status=0;need(waitpid(child,&status,0)==child&&!status,"allocator BusyBox result");
 }
 void snapshot(unsigned trial){for(unsigned v=0;v<2;++v){auto x=read(v);counts<<trial<<','<<v+1<<','<<x.entered<<','<<x.completed<<','<<x.busybox<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work<<','<<x.bad<<'\n';}counts.flush();}
 void switch_version(unsigned trial,Blob &primary,Blob &secondary){
  unsigned next=current^1;ebpfos_tracing_set before[2]={},after[2]={},active={};if(compiled){primary.read(&before[0],sizeof(before[0]));secondary.read(&before[1],sizeof(before[1]));state->next[0]=descriptors[next];write();}
  auto old=read(current);go[trial].store(true);if(compiled){auto deadline=Clock::now()+std::chrono::seconds(8);while(read(current).held_entered==old.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read(current).held_entered>old.held_entered,"allocator old call in flight");}
  bool held=compiled&&!done[trial].load();auto start=Clock::now();int result=compiled?invoke(trial,6,0,0,trial+1):0;auto elapsed=ns(start);workers[trial].join();need(!held_results[trial],"allocator held child result");auto completed=read(current);bool same=true;
  if(compiled){primary.read(&after[0],sizeof(after[0]));secondary.read(&after[1],sizeof(after[1]));same=!memcmp(before,after,sizeof(before));journal.read(&active,sizeof(active));need(!result&&held&&completed.first==current+1&&completed.last==current+1&&completed.held_completed==old.held_completed+1&&active.epoch==trial+2&&same,"allocator whole-call version and independent epoch");}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<held<<','<<result<<','<<elapsed<<','<<active.epoch<<','<<completed.first<<','<<completed.last<<','<<same<<'\n';trials.flush();retired=read(current);current=next;workload(trial);if(compiled){auto stopped=read(current^1);need(!memcmp(&stopped,&retired,sizeof(stopped)),"allocator retired version stays quiescent");}snapshot(trial);
 }
 void remove(Blob &primary,Blob &secondary){
  ebpfos_tracing_set before[2]={},after[2]={},set={};if(compiled){primary.read(&before[0],sizeof(before[0]));secondary.read(&before[1],sizeof(before[1]));journal.read(&set,sizeof(set));}
  auto start=Clock::now();if(compiled){need(!invoke(8,10,0,0,set.epoch),"allocator inverse begin");need(!invoke(8,11,0,0,set.epoch),"allocator synchronous inverse");}auto elapsed=ns(start);Observation stopped[2]={read(0),read(1)};workload(0,"allocator-absent");bool same=true;
  if(compiled){primary.read(&after[0],sizeof(after[0]));secondary.read(&after[1],sizeof(after[1]));same=!memcmp(before,after,sizeof(before));journal.read(&set,sizeof(set));need(same&&set.state==EBPFOS_TRACING_SET_ABSENT&&set.epoch==10,"allocator removed independently");for(unsigned v=0;v<2;++v){auto x=read(v);need(!memcmp(&x,&stopped[v],sizeof(x))&&x.entered==x.completed&&x.entered==x.zero+x.nonzero&&!x.bad,"allocator removed counts conserved");need(!invoke(8,5,0,descriptors[v],0),"allocator source close");}}
  snapshot(8);std::ofstream("/output/allocator-removal.csv")<<"elapsed_ns,state,epoch,other_journals_unchanged\n"<<elapsed<<','<<set.state<<','<<set.epoch<<','<<same<<'\n';
  if(!compiled){bpf_link__destroy(before_link);bpf_link__destroy(after_link);rt_allocator_samples samples={};oracle.read(&samples,sizeof(samples));need(samples.seen>=RT_ALLOCATOR_SAMPLES,"actual native allocator samples");std::ofstream output("/output/allocator-samples.csv");output<<"start,end";for(unsigned i=0;i<8;++i)output<<",b"<<i;for(unsigned i=0;i<8;++i)output<<",a"<<i;output<<",tid\n";for(auto r:samples.records){need(r.entered==1&&r.complete==1,"complete actual native allocator sample");output<<r.start<<','<<r.end;for(int x:r.before)output<<','<<x;for(int x:r.after)output<<','<<x;output<<','<<(unsigned)r.tid<<'\n';}}
  else{
   std::ifstream input("/allocator-oracle.csv");std::string line;need((bool)std::getline(input,line),"allocator oracle header");std::vector<rt_allocator_sample> samples;
   while(std::getline(input,line)){rt_allocator_sample r={};std::vector<int> values;size_t offset=0;while(offset<line.size()){size_t end=line.find(',',offset);values.push_back(std::stoi(line.substr(offset,end-offset)));if(end==std::string::npos)break;offset=end+1;}need(values.size()==19,"allocator oracle row");r.start=values[0];r.end=values[1];for(unsigned i=0;i<8;++i){r.before[i]=values[i+2];r.after[i]=values[i+10];}samples.push_back(r);}need(samples.size()==RT_ALLOCATOR_SAMPLES,"allocator oracle count");
   std::ofstream output("/output/allocator-replay.csv");output<<"version,index,equal\n";for(unsigned v=0;v<2;++v){auto *object=diagnostic(v,false);auto *program=bpf_object__find_program_by_name(object,"rt_allocator_replay");for(unsigned i=0;i<samples.size();++i){auto r=samples[i];int expected[8];memcpy(expected,r.after,32);memset(r.after,0,32);bpf_test_run_opts options={};options.sz=sizeof(options);options.ctx_in=&r;options.ctx_size_in=sizeof(r);need(!bpf_prog_test_run_opts(bpf_program__fd(program),&options)&&!options.retval,"allocator replay execution");bool equal=!memcmp(expected,r.after,32);need(equal,"allocator replay matches original native state");output<<v+1<<','<<i<<','<<equal<<'\n';}}
  }
  for(auto *object:diagnostics)bpf_object__close(object);for(auto *object:objects)bpf_object__close(object);
 }
};
