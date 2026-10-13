// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic hardware/test boundary. All ownership, drain and publication
// decisions below are made by the separately loaded compiled C handover.
#include "entry_set_runtime.h"
#include <cstddef>
#include <functional>
extern "C" {
int native_runtime_manager(rt_runtime_request *);
extern struct rt_runtime_owner native_runtime_owner;
#ifdef RT_VM_MANAGER_HANDOVER
int native_reference_manager_2(rt_reference_request *);
#else
int native_set_manager_2(const rt_entry_set_request *);
#endif
extern volatile struct rt_runtime_hold native_runtime_hold;
#ifdef RT_OWNER_REPLY_TEST
extern volatile struct rt_owner_reply_hold native_runtime_reply_hold;
#endif
}
struct RuntimeOwner {
 bool compiled;unsigned current=0;unsigned loads=0,closes=0,publications=0,held_calls=0,saved_calls=0,refusals=0;
#ifdef RT_VM_MANAGER_HANDOVER
#ifdef RT_STORAGE_WRITER_HOLD
 static constexpr unsigned map_count=3;
#else
 static constexpr unsigned map_count=2;
#endif
#elif defined(RT_REFERENCE_RETENTION)
 static constexpr unsigned map_count=6;
#elif defined(RT_REFERENCE_ABORT_COMMAND)
 static constexpr unsigned map_count=5;
#else
 static constexpr unsigned map_count=4;
#endif
 bpf_map *maps[2][map_count]={};
 bpf_object *handover=nullptr,*objects[2]={};int handover_fd=-1;Blob memory,hold;
 struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 ebpfos_u64 segment=0;unsigned holder=0;std::vector<char> log=std::vector<char>(32<<20);
 std::ofstream states{"/output/runtime.csv"},programs{"/output/runtime-programs.csv"},timings{"/output/runtime-timings.csv"};
 std::atomic<unsigned> *failures;
 RuntimeOwner(bool mode,std::atomic<unsigned> *errors):compiled(mode),failures(errors){
  states<<"trial,event,current,generation,binding,closed,owner,handle0,state0,handle1,state1,slot0,holder0,incarnation0,slot1,holder1,incarnation1,complete_control_state\n";
  programs<<"trial,event,variant,handle,fd,program_id,instructions,jit_bytes,functions\n";
  timings<<"trial,prepare_ns,publish_ns,retire_ns\n";
  for(unsigned v=1;v<=2;++v){std::ifstream f("/runtime-contract"+std::to_string(v)+".bin",std::ios::binary);f.read((char *)&contracts[v-1],sizeof(contracts[0]));if(!f)std::exit(20);}
  if(compiled){
   handover=bpf_object__open_file("/runtime-owner.o",nullptr);if(libbpf_get_error(handover))std::exit(20);
   auto *program=bpf_object__find_program_by_name(handover,"rt_runtime_manager");if(!program)std::exit(20);
   bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());
   int error=bpf_object__load(handover);std::ofstream("/output/runtime-owner-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)std::exit(20);
   handover_fd=bpf_program__fd(program);memory.locate(handover,bpf_object__find_map_by_name(handover,".bss"),".bss","rt_runtime_owner",sizeof(data));
  }
  data.binding.closed=1;data.required=contracts[0];write();
 }
 void expect(long long result,long long required,const char *event){if(result!=required){fprintf(stderr,"runtime %s: %lld expected %lld\n",event,result,required);++*failures;}}
 void read(){if(compiled)memory.read(&data,sizeof(data));else data=native_runtime_owner;}
 void write(){if(compiled)memory.write(&data,sizeof(data));else native_runtime_owner=data;}
 long long invoke(unsigned op,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){
  rt_runtime_request request={};request.operation=op;request.index=index;request.from=from;request.to=to;request.expected=expected;
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(handover_fd,&run)||run.retval)std::exit(20);}
  else if(native_runtime_manager(&request))std::exit(20);read();
#ifdef RT_LEGACY_OWNER_REPLY
  return data.result;
#else
  return request.response;
#endif
 }
 void observe(unsigned trial,const char *event){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;
  states<<trial<<','<<event<<','<<current+1<<','<<data.inventory.generation<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.owner.next_handle;
  for(auto &ref:data.references)states<<','<<ref.handle<<','<<ref.state;
  for(auto &slot:data.slots)states<<','<<slot.record.code_version<<','<<slot.record.holders<<','<<slot.incarnation;
  states<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";
  for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];states<<'\n';states.flush();
 }
 int fd()const{return data.references[current].fd;}
 bpf_object *object()const{return objects[current];}
 void prepare(unsigned trial,unsigned index){
  objects[index]=bpf_object__open_file(index?"/manager2.o":"/manager1.o",nullptr);if(libbpf_get_error(objects[index]))std::exit(20);
  const char *names[]={".bss",
#ifdef RT_VM_MANAGER_HANDOVER
   ".data.runtime.hold"
#ifdef RT_STORAGE_WRITER_HOLD
   ,".data.storage.hold"
#endif
#else
#ifdef RT_REFERENCE_PERCPU
   "rt_pcpu_old","rt_pcpu_new",
#else
   ".data.layout.old",".data.layout.new",
#endif
   ".data.runtime.hold"
#ifdef RT_REFERENCE_ABORT_COMMAND
   ,".data.mig.hold"
#endif
#ifdef RT_REFERENCE_RETENTION
   ,".data.mig.result"
#endif
#endif
  };
  for(unsigned i=0;i<map_count;++i){
   // libbpf can rename a reused map. Retain its actual object before reuse.
   maps[index][i]=bpf_object__find_map_by_name(objects[index],names[i]);
   if(!maps[index][i]){fprintf(stderr,"runtime preparation missing map %s\n",names[i]);std::exit(20);}
   if(objects[current] && index!=current){
    int error=bpf_map__reuse_fd(maps[index][i],bpf_map__fd(maps[current][i]));
    if(error){fprintf(stderr,"runtime reuse %s: %d\n",names[i],error);std::exit(20);}
   }
  }
  int preparation=bpf_object__prepare(objects[index]);if(preparation){fprintf(stderr,"runtime object preparation: %d\n",preparation);std::exit(20);}
  auto *program=bpf_object__find_program_by_name(objects[index],
#ifdef RT_VM_MANAGER_HANDOVER
   "rt_reference_manager"
#else
   "rt_entry_set_manager"
#endif
  );if(!program)std::exit(20);read();
  data.description={(unsigned)bpf_program__type(program),bpf_program__flags(program)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[index])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS||data.description.functions>64)std::exit(20);
  memcpy(data.instructions,bpf_program__insns(program),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(program),data.description.functions*sizeof(bpf_func_info));
  data.contracts[index]=contracts[index];memset(log.data(),0,log.size());write();expect(invoke(RT_RUNTIME_LOAD,index),0,"actual independently owned load");
  std::ofstream("/output/runtime-"+std::to_string(trial)+"-"+std::to_string(index)+".log")<<log.data();++loads;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[index].fd,&info,&size))std::exit(20);
  programs<<trial<<",loaded,"<<index+1<<','<<data.references[index].handle<<','<<data.references[index].fd<<','<<info.id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<'\n';
  expect(invoke(RT_RUNTIME_SELECT,index),0,"typed runtime and storage selection");
 }
 void bootstrap(){prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"absent runtime drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial runtime publication");++publications;bind_hold();observe(99,"initial_runtime");}
 bpf_map *map(unsigned index)const{return maps[current][index];}
 void bind_hold(){hold.locate(object(),map(
#ifdef RT_VM_MANAGER_HANDOVER
 1
#else
 3
#endif
 ),".data.runtime.hold","rt_runtime_hold",sizeof(struct rt_runtime_hold));}
 void enter(){
  if(segment){expect(invoke(RT_RUNTIME_CHANGE,0,segment,EBPFOS_SAVED_RETURN,EBPFOS_EXECUTING),0,"resume exact saved runtime");holder=EBPFOS_EXECUTING;return;}
  auto result=invoke(RT_RUNTIME_ENTER);if(result<=0)std::exit(20);segment=result;
  expect(invoke(RT_RUNTIME_CHANGE,0,segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"runtime entry executes");holder=EBPFOS_EXECUTING;
 }
 void leave(unsigned continuation){
  unsigned next=continuation?EBPFOS_SAVED_RETURN:0;
  expect(invoke(RT_RUNTIME_CHANGE,0,segment,EBPFOS_EXECUTING,next),0,"retain disposition of actual runtime call");holder=next;if(!next)segment=0;
 }
 void close_and_refuse(unsigned trial,unsigned next,const char *event){
  expect(invoke(RT_RUNTIME_GATE),0,"close runtime admission");auto old=data.references[current].handle;
  expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held or saved runtime blocks drain");
  expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"holder blocks runtime publication");
  expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"current runtime cannot close");
  auto saved=data.slots[1];expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"new runtime entry parks");
  *failures+=memcmp(&saved,&data.slots[1],sizeof(saved))!=0;refusals+=4;observe(trial,event);
 }
 void held(unsigned trial,unsigned next,const std::function<void()> &during_closed={}){
  struct rt_runtime_hold control={};if(compiled)hold.write(&control,sizeof(control));else memset((void *)&native_runtime_hold,0,sizeof(control));
  enter();unsigned version=current+1;int source_fd=fd();
#ifdef RT_VM_MANAGER_HANDOVER
  rt_reference_request request={};request.operation=RT_REF_RUNTIME_HOLD;
#else
  rt_entry_set_request request={RT_SET_RUNTIME_HOLD,0,0,0,0,0};
#endif
  std::atomic<bool> returned{false};
  std::thread worker([&](){
#if defined(RT_REFERENCE_CONCURRENT) || defined(RT_VM_MANAGER_HANDOVER)
   cpu_set_t affinity;CPU_ZERO(&affinity);CPU_SET((trial+3)%4,&affinity);if(pthread_setaffinity_np(pthread_self(),sizeof(affinity),&affinity))std::exit(18);
#endif
   int error;if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);error=bpf_prog_test_run_opts(source_fd,&run);if(!error)error=run.retval;}
#ifdef RT_VM_MANAGER_HANDOVER
   else error=version==1?native_reference_manager(&request):native_reference_manager_2(&request);
   *failures+=request.runtime_before!=version || request.runtime_after!=version || request.response!=0;
#else
   else error=version==1?native_set_manager(&request):native_set_manager_2(&request);
#endif
   if(error)++*failures;returned=true;
  });
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(3);
  do{if(compiled)hold.read(&control,sizeof(control));else memcpy(&control,(const void *)&native_runtime_hold,sizeof(control));if(control.entered)break;std::this_thread::yield();}while(std::chrono::steady_clock::now()<deadline&&!returned);
  if(!control.entered||returned)std::exit(20);close_and_refuse(trial,next,"held_runtime_refuses");*failures+=returned.load();
  if(during_closed)during_closed();
  control.stop=1;if(compiled)hold.write(&control,sizeof(control));else __sync_lock_test_and_set(&native_runtime_hold.stop,1);worker.join();++held_calls;leave(0);observe(trial,"held_runtime_finished");
 }
 void publish(unsigned trial,unsigned next,long long prepare_ns){
  auto old=data.references[current].handle;unsigned retiring=current;
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh whole-runtime drain");
  // A denied stale completion still changes inventory generation; zero must be inspected again.
  expect(invoke(RT_RUNTIME_CHANGE,1,~0ULL,EBPFOS_SAVED_RETURN,EBPFOS_EXECUTING),-ESTALE,"stale segment cannot finish successor");
  expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"expired runtime zero refuses publication");refusals+=2;
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"refresh runtime drain");auto start=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_PUBLISH,next),0,"new runtime publication");++publications;
  auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();current=next;
  auto pending=invoke(RT_RUNTIME_ENTER,1);if(pending<=0)std::exit(20);observe(trial,"replacement_runtime_pending");
  expect(invoke(RT_RUNTIME_RELEASE,retiring,old),-ESTALE,"new runtime entry invalidates old zero");++refusals;
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"new pending runtime does not pin old graph");int retired_fd=data.references[retiring].fd;start=std::chrono::steady_clock::now();
  expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"close superseded entire runtime graph");++closes;
  auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();errno=0;*failures+=fcntl(retired_fd,F_GETFD)>=0||errno!=EBADF;
  expect(invoke(RT_RUNTIME_RELEASE,current,old),-ESTALE,"saved old ownership cannot close replacement");++refusals;
  expect(invoke(RT_RUNTIME_CHANGE,1,pending,EBPFOS_PENDING_ENTRY,0),0,"release replacement prelude");
  bpf_object__close(objects[retiring]);objects[retiring]=nullptr;for(auto &map:maps[retiring])map=nullptr;bind_hold();observe(trial,"old_runtime_closed_new_live");timings<<trial<<','<<prepare_ns<<','<<publish_ns<<','<<retire_ns<<'\n';
 }
 void finish(){expect(invoke(RT_RUNTIME_GATE),0,"close final runtime");auto last=data.references[current].handle;
  expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final runtime drain");expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"remove final runtime reference");++closes;observe(8,"all_runtime_descriptors_closed");
  std::ofstream("/output/runtime-verdict.csv")<<"loads,closes,publications,held_calls,saved_calls,refusals,failures\n"<<loads<<','<<closes<<','<<publications<<','<<held_calls<<','<<saved_calls<<','<<refusals<<','<<*failures<<'\n';
  bpf_object__close(objects[current]);objects[current]=nullptr;if(handover)bpf_object__close(handover);
 }
};
