// SPDX-License-Identifier: GPL-2.0-only
// Test preparation/transport for a second instance of the compiled C owner.
// The owner never calls the parking program or either management version.
extern "C" {
int native_parking_manager(rt_runtime_request *);
#ifdef RT_OWNER_HANDOVER
int native_parking_manager_2(rt_runtime_request *);
#endif
extern struct rt_runtime_owner native_parking_owner;
int native_reference_park_2(rt_parking_request *);
#ifdef RT_OWNER_REPLY_TEST
extern volatile struct rt_owner_reply_hold native_parking_reply_hold;
#endif
}
#ifdef RT_OWNER_HANDOVER
#include "owner_owner_control.h"
#endif
struct ParkingOwner {
 bool compiled;unsigned current=0,loads=0,closes=0,publications=0,held_calls=0,refusals=0,frames=0;
 bpf_object *owner_object=nullptr,*objects[2]={};bpf_map *maps[2][2]={};int owner_fd=-1,state_fd,hold_fd;
 Blob memory,hold;struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};ebpfos_u64 segment=0;
#ifdef RT_OWNER_HANDOVER
 OwnerOwner *code_owner=nullptr;
#endif
 std::atomic<unsigned> *failures;std::vector<char> log=std::vector<char>(32<<20);
 std::ofstream states{"/output/parking-owner.csv"},programs{"/output/parking-owner-programs.csv"},timings{"/output/parking-owner-timings.csv"},markers{"/output/parking-owner-frames.csv"};
 ParkingOwner(bool mode,std::atomic<unsigned> *errors,int state,int control):compiled(mode),state_fd(state),hold_fd(control),failures(errors){
  states<<"trial,event,current,generation,binding,closed,handle0,state0,handle1,state1,holders0,holders1,result,complete_control_state\n";
  programs<<"trial,variant,handle,fd,program_id,slots,jit_bytes,functions\n";timings<<"trial,prepare_ns,publish_ns,retire_ns\n";markers<<"trial,event,variant,before,after,operation,result\n";
  for(unsigned v=1;v<=2;++v){std::ifstream f("/parking-contract"+std::to_string(v)+".bin",std::ios::binary);f.read((char *)&contracts[v-1],sizeof(contracts[0]));if(!f)std::exit(31);}
#ifdef RT_OWNER_HANDOVER
  code_owner=new OwnerOwner(compiled,failures);code_owner->bootstrap();rebind_owner();
#else
  if(compiled){
   owner_object=bpf_object__open_file("/runtime-owner.o",nullptr);if(libbpf_get_error(owner_object))std::exit(31);auto *program=bpf_object__find_program_by_name(owner_object,"rt_runtime_manager");if(!program)std::exit(31);
   bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());int error=bpf_object__load(owner_object);std::ofstream("/output/parking-owner-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)std::exit(31);
   owner_fd=bpf_program__fd(program);memory.locate(owner_object,bpf_object__find_map_by_name(owner_object,".bss"),".bss","rt_runtime_owner",sizeof(data));
  }
#endif
  data.binding.closed=1;data.required=contracts[0];write();
 }
 void expect(long long result,long long wanted,const char *event){if(result!=wanted){fprintf(stderr,"parking %s: %lld expected %lld\n",event,result,wanted);++*failures;}}
 void read(){if(compiled)memory.read(&data,sizeof(data));else data=native_parking_owner;}
 void write(){if(compiled)memory.write(&data,sizeof(data));else native_parking_owner=data;}
#ifdef RT_OWNER_HANDOVER
 void rebind_owner(){owner_object=code_owner->object();owner_fd=code_owner->fd();if(compiled)memory.locate(owner_object,code_owner->maps[code_owner->current][0],".bss","rt_runtime_owner",sizeof(data));}
#endif
 long long invoke(unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){rt_runtime_request request={};request.operation=operation;request.index=index;request.from=from;request.to=to;request.expected=expected;
#ifdef RT_OWNER_HANDOVER
  auto owner_ticket=code_owner->enter(0);unsigned owner_version=code_owner->current+1;
#endif
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(owner_fd,&run)||run.retval)std::exit(31);}
#ifdef RT_OWNER_HANDOVER
  else if(code_owner->current?native_parking_manager_2(&request):native_parking_manager(&request))std::exit(31);
  code_owner->marker("owner_command",request,owner_version);code_owner->leave(0,owner_ticket);
#else
  else if(native_parking_manager(&request))std::exit(31);
#endif
  read();
#ifdef RT_LEGACY_OWNER_REPLY
  return data.result;
#else
  return request.response;
#endif
 }
 void observe(unsigned trial,const char *event,long long result=0){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;
  states<<trial<<','<<event<<','<<current+1<<','<<data.inventory.generation<<','<<data.binding.code_version<<','<<data.binding.closed;
  for(auto &ref:data.references)states<<','<<ref.handle<<','<<ref.state;states<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<','<<result<<',';
  auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];states<<'\n';states.flush();
 }
 int fd()const{return data.references[current].fd;}
 bpf_object *object()const{return objects[current];}
 void prepare(unsigned trial,unsigned next){
  objects[next]=bpf_object__open_file(next?"/parking2.o":"/parking1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(31);
  const char *names[]={".bss",".data.storage.hold"};int descriptors[]={state_fd,hold_fd};
  for(unsigned i=0;i<2;++i){maps[next][i]=bpf_object__find_map_by_name(objects[next],names[i]);if(!maps[next][i])std::exit(31);int reuse=objects[current] && next!=current?bpf_map__fd(maps[current][i]):(compiled?descriptors[i]:-1);if(reuse>=0 && bpf_map__reuse_fd(maps[next][i],reuse))std::exit(31);}
  if(bpf_object__prepare(objects[next]))std::exit(31);auto *program=bpf_object__find_program_by_name(objects[next],"rt_reference_park");if(!program)std::exit(31);read();
  data.description={(unsigned)bpf_program__type(program),bpf_program__flags(program)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(31);
  memcpy(data.instructions,bpf_program__insns(program),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(program),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];memset(log.data(),0,log.size());write();
  expect(invoke(RT_RUNTIME_LOAD,next),0,"independently owned parking load");++loads;std::ofstream("/output/parking-"+std::to_string(trial)+"-"+std::to_string(next)+"-verifier.log")<<log.data();
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&size))std::exit(31);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<'\n';programs.flush();
  expect(invoke(RT_RUNTIME_SELECT,next),0,"typed parking and shared-storage selection");observe(trial,"parking_prepared");
 }
 void bootstrap(){prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"absent parking drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial parking publication");++publications;hold.locate(object(),maps[current][1],".data.storage.hold","rt_storage_hold",sizeof(struct rt_storage_hold));observe(99,"initial_parking");}
 void enter(){auto ticket=invoke(RT_RUNTIME_ENTER);if(ticket<=0)std::exit(31);segment=ticket;expect(invoke(RT_RUNTIME_CHANGE,0,segment,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"parking entry executes");}
 void leave(){expect(invoke(RT_RUNTIME_CHANGE,0,segment,EBPFOS_EXECUTING,0),0,"actual parking entry returned");segment=0;}
 void execute(rt_parking_request &request,unsigned version,int program_fd){
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(program_fd,&run)||run.retval)std::exit(31);}else if(version==1?native_reference_park(&request):native_reference_park_2(&request))std::exit(31);
 }
 void marker(unsigned trial,const char *event,const rt_parking_request &request,unsigned version){*failures+=request.before!=version || request.after!=version;markers<<trial<<','<<event<<','<<version<<','<<request.before<<','<<request.after<<','<<request.operation<<','<<request.response<<'\n';markers.flush();++frames;}
 long long call(rt_parking_request &request){enter();unsigned version=current+1;execute(request,version,fd());marker(8,"current_entry",request,version);leave();return request.response;}
 struct rt_storage_hold held_read(){struct rt_storage_hold value={};if(compiled)hold.read(&value,sizeof(value));else{value.armed=__sync_val_compare_and_swap(&native_storage_hold.armed,0,0);value.entered=__sync_val_compare_and_swap(&native_storage_hold.entered,0,0);value.stop=__sync_val_compare_and_swap(&native_storage_hold.stop,0,0);value.timed_out=__sync_val_compare_and_swap(&native_storage_hold.timed_out,0,0);}return value;}
 long long held(unsigned trial,unsigned next){
  struct rt_storage_hold control={1,0,0,0};if(compiled)hold.write(&control,sizeof(control));else{native_storage_hold.entered=0;native_storage_hold.stop=0;native_storage_hold.timed_out=0;__sync_lock_test_and_set(&native_storage_hold.armed,1);}
  enter();unsigned version=current+1;int program_fd=fd();rt_parking_request request={};request.index=1;request.operation=60000+trial;request.arguments={2,trial+1};std::atomic<bool> returned{false};
  std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((trial+1)%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(31);execute(request,version,program_fd);returned=true;});
  auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);while(!held_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(31);std::this_thread::yield();}observe(trial,"old_parking_call_held");
  expect(invoke(RT_RUNTIME_GATE),0,"close parking admission");auto old=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held parking call blocks drain");expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"held parking call blocks publication");expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held parking call keeps code reference");
  auto spare=data.slots[1];expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed parking refuses new entry");*failures+=memcmp(&spare,&data.slots[1],sizeof(spare)) || returned.load();refusals+=4;observe(trial,"closed_parking_preserves_old_call",-EAGAIN);
  control=held_read();control.stop=1;if(compiled)hold.write(&control,sizeof(control));else __sync_lock_test_and_set(&native_storage_hold.stop,1);worker.join();*failures+=held_read().timed_out;marker(trial,"held_acceptance",request,version);++held_calls;leave();observe(trial,"old_parking_returned");return request.response;
 }
 void publish(unsigned trial,unsigned next,long long prepared_ns){
  auto old=data.references[current].handle;unsigned retiring=current;expect(invoke(RT_RUNTIME_SCAN,0,old),0,"parking call has drained");expect(invoke(RT_RUNTIME_CHANGE,1,~0ULL,EBPFOS_SAVED_RETURN,EBPFOS_EXECUTING),-ESTALE,"stale parking completion refuses");expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"expired parking zero scan refuses");refusals+=2;
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh parking drain");auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_PUBLISH,next),0,"publish replacement parking");auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++publications;current=next;
  auto pending=invoke(RT_RUNTIME_ENTER,1);if(pending<=0)std::exit(31);observe(trial,"new_parking_entry_pending");expect(invoke(RT_RUNTIME_RELEASE,retiring,old),-ESTALE,"pending replacement invalidates saved parking drain");++refusals;
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"new parking entry does not pin old version");int retired_fd=data.references[retiring].fd;started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"close old parking descriptor");++closes;auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  rt_parking_request untouched={};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&untouched;run.ctx_size_in=sizeof(untouched);errno=0;expect(bpf_prog_test_run_opts(retired_fd,&run),-EBADF,"retired parking descriptor cannot execute");++refusals;
  expect(invoke(RT_RUNTIME_RELEASE,current,old),-ESTALE,"old parking handle cannot close replacement");++refusals;expect(invoke(RT_RUNTIME_CHANGE,1,pending,EBPFOS_PENDING_ENTRY,0),0,"finish new parking prelude");bpf_object__close(objects[retiring]);objects[retiring]=nullptr;hold.locate(object(),maps[current][1],".data.storage.hold","rt_storage_hold",sizeof(struct rt_storage_hold));observe(trial,"old_parking_closed_new_live");timings<<trial<<','<<prepared_ns<<','<<publish_ns<<','<<retire_ns<<'\n';timings.flush();
 }
 void finish(){expect(invoke(RT_RUNTIME_GATE),0,"close final parking admission");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final parking drain");expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"remove final parking reference");++closes;observe(8,"all_parking_descriptors_closed");
  std::ofstream("/output/parking-owner-verdict.csv")<<"loads,closes,publications,held_calls,refusals,frames,failures\n"<<loads<<','<<closes<<','<<publications<<','<<held_calls<<','<<refusals<<','<<frames<<','<<*failures<<'\n';bpf_object__close(objects[current]);objects[current]=nullptr;
#ifdef RT_OWNER_HANDOVER
  code_owner->finish();delete code_owner;code_owner=nullptr;
#else
  if(owner_object)bpf_object__close(owner_object);
#endif
 }
};
