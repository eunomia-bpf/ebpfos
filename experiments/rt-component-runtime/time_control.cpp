// SPDX-License-Identifier: GPL-2.0-only
// ELF/BTF preparation and KVM observations; compiled C owns publication and references.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "entry_set_runtime.h"
#include "time_component.h"
#include "time_transport.h"
#ifdef RT_TIME_LAYOUT
#include "time_layout_types.h"
#endif
extern "C" {
int native_time_manager(rt_runtime_request *);extern struct rt_runtime_owner native_time_owner;
int native_time_entry_1(rt_time_request *);int native_time_entry_2(rt_time_request *);
#ifdef RT_TIME_LAYOUT
extern struct timespec64 native_time_layout_old;extern struct timespec64_v2 native_time_layout_new;
#endif
extern struct timespec64 native_time_owned;extern volatile struct rt_time_hold native_time_hold;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_time_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned failures=0,loads=0,closes=0,publications=0,calls=0,refusals=0,current=0;
#ifdef RT_OWNER_EFFECTS
 unsigned rollbacks=0,inverse_refusals=0,entries_count=0,active_entry[2]={};
 std::ofstream entries("/output/entries.csv");entries<<"ordinal,event,slot,ticket,code_version,holders,binding,cell_owner,cell_target,cell_incarnation\n";
 std::ofstream effects("/output/effects.csv");effects<<"trial,event,reference,handle,reference_state,ledger_owner,ledger_state,applied,recorded,slot,record_state,before_owner,before_target,before_incarnation,after_owner,after_target,after_incarnation,cell_owner,cell_target,cell_incarnation\n";
#endif
 auto expect=[&](long long r,long long wanted,const char *label){if(r!=wanted){fprintf(stderr,"time %s: %lld expected %lld\n",label,r,wanted);++failures;}};
 std::vector<char> log(16<<20);bpf_object *manager=nullptr,*objects[2]={};bpf_map *owned_maps[2]={},*hold_maps[2]={};int manager_fd=-1;Blob memory,owned[2],holds[2];struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 std::ofstream ordinary("/output/ordinary.csv");ordinary<<"iteration,trial,variant,call_ns\n";
 std::ofstream states("/output/ownership.csv"),programs("/output/programs.csv"),times("/output/timings.csv"),held_states("/output/held.csv");
 states<<"trial,event,generation,binding,closed,handle0,state0,handle1,state1,holder0,holder1,seconds,nanoseconds,complete_control_state\n";
 programs<<"trial,variant,handle,fd,program_id,map_id,slots,functions,jit_bytes\n";times<<"trial,prepare_ns,publish_ns,retire_ns\n";held_states<<"trial,event,seconds,nanoseconds,holder,binding,closed\n";
 for(unsigned v=0;v<2;++v){std::ifstream f("/contract"+std::to_string(v+1)+".bin",std::ios::binary);f.read((char *)&contracts[v],sizeof(contracts[v]));if(!f)return 3;}
#ifdef RT_TIME_LAYOUT
 std::ofstream layout_times("/output/layout-timings.csv");layout_times<<"trial,cancel_copy_ns,failed_copy_ns,publish_copy_ns,closed_to_publication_ns\n";
 std::ofstream migrations("/output/migrations.csv");migrations<<"trial,event,token,phase,expected,completed,retiring,selected,error,old_seconds,old_nanoseconds,new_reserved,new_seconds,new_nanoseconds,old_storage,new_storage\n";
#endif
 bool prepare_maps=compiled;
#ifdef RT_TIME_LAYOUT
 prepare_maps=true;
#endif
 if(prepare_maps){manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;auto *p=bpf_object__find_program_by_name(manager,"rt_runtime_manager");if(!p)return 3;bpf_program__set_log_level(p,2);bpf_program__set_log_buf(p,log.data(),log.size());int error=compiled?bpf_object__load(manager):bpf_object__prepare(manager);if(compiled)std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(p,nullptr,0);if(error)return 4;manager_fd=bpf_program__fd(p);if(compiled)memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_runtime_owner",sizeof(data));}
#ifdef RT_TIME_LAYOUT
 owned_maps[0]=bpf_object__find_map_by_name(manager,".data.time.old");owned_maps[1]=bpf_object__find_map_by_name(manager,".data.time.new");auto *shared_hold=bpf_object__find_map_by_name(manager,".data.time.hold");
 if(!owned_maps[0]||!owned_maps[1]||!shared_hold)return 4;
 owned[0].locate(manager,owned_maps[0],".data.time.old","rt_time_layout_old",sizeof(timespec64));owned[1].locate(manager,owned_maps[1],".data.time.new","rt_time_layout_new",sizeof(timespec64_v2));
 holds[0].locate(manager,shared_hold,".data.time.hold","rt_time_hold",sizeof(struct rt_time_hold));holds[1]=holds[0];
#endif
 auto read=[&](){if(compiled)memory.read(&data,sizeof(data));else data=native_time_owner;};auto write=[&](){if(compiled)memory.write(&data,sizeof(data));else native_time_owner=data;};
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0
#ifdef RT_OWNER_ARRIVALS
 ,rt_runtime_request *transport=nullptr
#endif
 ){rt_runtime_request request={};
#ifdef RT_OWNER_ARRIVALS
 if(transport)request=*transport;
#endif
 request.operation=operation;request.index=index;request.expected=expected;request.from=from;request.to=to;if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&r)||r.retval)std::exit(5);}else if(native_time_manager(&request))std::exit(5);read();
#ifdef RT_OWNER_ARRIVALS
 if(transport)*transport=request;
#endif
 return request.response;};
 auto value=[&](){struct timespec64 state={};
#ifdef RT_TIME_LAYOUT
 if(current){struct timespec64_v2 next={};if(compiled)owned[1].read(&next,sizeof(next));else next=native_time_layout_new;state.tv_sec=next.tv_sec;state.tv_nsec=next.tv_nsec;}else{if(compiled)owned[0].read(&state,sizeof(state));else state=native_time_layout_old;}
#else
 if(compiled)owned[current].read(&state,sizeof(state));else state=native_time_owned;
#endif
 return state;};
#ifdef RT_TIME_LAYOUT
 auto old_value=[&](){struct timespec64 r;if(compiled)owned[0].read(&r,sizeof(r));else r=native_time_layout_old;return r;};auto new_value=[&](){struct timespec64_v2 r;if(compiled)owned[1].read(&r,sizeof(r));else r=native_time_layout_new;return r;};
 auto put_prefix=[&](unsigned long long prefix){auto r=new_value();r.reserved=prefix;if(compiled)owned[1].write(&r,sizeof(r));else native_time_layout_new=r;};
 auto hex=[](const void *data,unsigned count){std::string result;const auto *bytes=(const unsigned char *)data;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i){result+=digits[bytes[i]>>4];result+=digits[bytes[i]&15];}return result;};
#endif
 auto observe=[&](unsigned trial,const char *event){read();auto state=value();auto normalized=data;for(auto &reference:normalized.references)reference.fd=0;states<<trial<<','<<event<<','<<data.inventory.generation<<','<<data.binding.code_version<<','<<data.binding.closed;for(auto &reference:data.references)states<<','<<reference.handle<<','<<reference.state;states<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<','<<state.tv_sec<<','<<state.tv_nsec<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];states<<'\n';states.flush();
#ifdef RT_OWNER_EFFECTS
 for(unsigned v=0;v<2;++v){const auto &ref=data.references[v];for(unsigned i=0;i<2;++i){const auto &record=ref.ledger.records[i];const auto &cell=data.registry.cells[i];effects<<trial<<','<<event<<','<<v<<','<<ref.handle<<','<<ref.state<<','<<ref.ledger.owner<<','<<ref.ledger.state<<','<<ref.ledger.applied<<','<<ref.ledger.recorded<<','<<i<<','<<record.state<<','<<record.before.owner<<','<<record.before.target<<','<<record.before.incarnation<<','<<record.after.owner<<','<<record.after.target<<','<<record.after.incarnation<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation<<'\n';}}effects.flush();
#endif
#ifdef RT_TIME_LAYOUT
 auto before=old_value();auto after=new_value();const auto &cursor=data.migration.transaction.cursor;migrations<<trial<<','<<event<<','<<cursor.token<<','<<cursor.phase<<','<<cursor.expected<<','<<cursor.completed<<','<<cursor.retiring_version<<','<<cursor.selected_version<<','<<cursor.error<<','<<before.tv_sec<<','<<before.tv_nsec<<','<<after.reserved<<','<<after.tv_sec<<','<<after.tv_nsec<<','<<hex(&before,sizeof(before))<<','<<hex(&after,sizeof(after))<<'\n';migrations.flush();
#endif
 };
#ifdef RT_TIME_LOAD_FAILURE
#include "time_load_failure_control.h"
#endif
 auto prepare=[&](unsigned trial,unsigned next,bool inject_failure=true){(void)inject_failure;auto started=std::chrono::steady_clock::now();objects[next]=bpf_object__open_file(next?"/component2.o":"/component1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(6);
#ifdef RT_TIME_LAYOUT
  auto *component_owned=bpf_object__find_map_by_name(objects[next],next?".data.time.new":".data.time.old");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.time.hold");
  if(!component_owned||!hold_maps[next]||bpf_map__reuse_fd(component_owned,bpf_map__fd(owned_maps[next]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(shared_hold)))std::exit(6);
#else
  owned_maps[next]=bpf_object__find_map_by_name(objects[next],".data.time");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.time.hold");if(!owned_maps[next]||!hold_maps[next])std::exit(6);if(objects[current] && next!=current){if(bpf_map__reuse_fd(owned_maps[next],bpf_map__fd(owned_maps[current]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(hold_maps[current])))std::exit(6);}
#endif
  if(bpf_object__prepare(objects[next]))std::exit(6);
  auto *p=bpf_object__find_program_by_name(objects[next],"rt_time_entry");if(!p)std::exit(6);read();data.description={(unsigned)bpf_program__type(p),bpf_program__flags(p)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(6);memcpy(data.instructions,bpf_program__insns(p),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(p),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();
#ifdef RT_TIME_LOAD_FAILURE
  if(trial!=99 && inject_failure)reject_candidate(trial,next);
#endif
  memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned load");++loads;std::ofstream("/output/component-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
#ifdef RT_TIME_LOAD_FAILURE
  if(trial!=99 && inject_failure)rejected_record(trial,"valid_retry_loaded",0,next);
#endif
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&size))std::exit(6);bpf_map_info mi={};size=sizeof(mi);if(bpf_map_get_info_by_fd(bpf_map__fd(owned_maps[next]),&mi,&size))std::exit(6);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<mi.id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
#ifndef RT_TIME_LAYOUT
  owned[next].locate(objects[next],owned_maps[next],".data.time","rt_time_owned",sizeof(timespec64));holds[next].locate(objects[next],hold_maps[next],".data.time.hold","rt_time_hold",sizeof(struct rt_time_hold));
#else
  data.required=contracts[next];
#endif
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"wrong owned layout refuses linking");++refusals;data.contracts[next]=contracts[next];write();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed selection");return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();};

#ifdef RT_OWNER_EFFECTS
 auto entry_observe=[&](unsigned ordinal,const char *event,unsigned slot,ebpfos_u64 ticket){const auto &record=data.slots[slot].record;const auto &cell=data.registry.cells[slot];failures+=record.code_version!=(record.holders?data.references[current].handle:0) || cell.owner!=data.references[current].handle || cell.target!=data.references[current].handle || cell.incarnation!=data.binding.incarnation;entries<<ordinal<<','<<event<<','<<slot<<','<<ticket<<','<<record.code_version<<','<<record.holders<<','<<data.binding.code_version<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation<<'\n';entries.flush();};
#endif
 auto enter=[&](unsigned slot=0){auto ticket=invoke(RT_RUNTIME_ENTER,slot);if(ticket<=0)std::exit(7);expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");
#ifdef RT_OWNER_EFFECTS
 active_entry[slot]=++entries_count;entry_observe(active_entry[slot],"executing",slot,ticket);
#endif
 return ticket;};
 auto leave=[&](ebpfos_u64 ticket,unsigned slot=0){expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_EXECUTING,0),0,"call returned");
#ifdef RT_OWNER_EFFECTS
 entry_observe(active_entry[slot],"returned",slot,ticket);
#endif
 };
 auto call=[&](rt_time_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(data.references[current].fd,&r)||r.retval)std::exit(7);}else if(current?native_time_entry_2(&request):native_time_entry_1(&request))std::exit(7);};
 printf("iteration,trial,variant,seconds,nanoseconds,result_seconds,result_nanoseconds,before,after,owned_seconds,owned_nanoseconds\n");
 auto output=[&](unsigned iteration,unsigned trial,const rt_time_request &request){auto state=value();++calls;failures+=request.before!=current+1 || request.after!=current+1 || request.result.tv_nsec<0 || request.result.tv_nsec>=1000000000 || memcmp(&state,&request.result,sizeof(state));printf("%u,%u,%u,%lld,%lld,%lld,%ld,%u,%u,%lld,%ld\n",iteration,trial,current+1,request.seconds,request.nanoseconds,request.result.tv_sec,request.result.tv_nsec,request.before,request.after,state.tv_sec,state.tv_nsec);};

#ifdef RT_OWNER_ARRIVALS
#include "time_arrival_control.h"
#endif
#ifdef RT_TIME_PREPARED_ABORT
#include "time_prepared_abort_control.h"
#endif

#ifdef RT_OWNER_EFFECTS
 // Inject an inverse-record mismatch while admission is closed; runtime C owns every inverse.
 auto inverse_refusal=[&](unsigned trial){
  read();auto state=value();auto saved=data.references[current].ledger.records[1].after.target;data.references[current].ledger.records[1].after.target^=1;write();auto expected=data;expected.inventory.generation+=2;int fd=data.references[current].fd;
  expect(invoke(RT_RUNTIME_REMOVE,current,data.references[current].handle),-ESTALE,"inverse mismatch retains both entry routes and code");++refusals;++inverse_refusals;
  failures+=memcmp(&expected,&data,offsetof(struct rt_runtime_owner,description)) || fcntl(fd,F_GETFD)<0;auto retained=value();failures+=memcmp(&state,&retained,sizeof(state));observe(trial,"inverse_refused");
  data.references[current].ledger.records[1].after.target=saved;write();
 };
#endif
 data.binding.closed=1;data.required=contracts[0];write();prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"initial absent drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial publication");++publications;observe(99,"initial");
 for(unsigned trial=0;trial<8;++trial){
#ifdef RT_OWNER_ARRIVALS
 unsigned pending_iteration=0;rt_time_request pending_request={};
#endif
 for(unsigned j=0;j<16;++j){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+j+1)return 8;const long long ns[]={-3000000001LL,-2000000000LL,-1000000001LL,-1000000000LL,-1LL,0LL,999999999LL,1000000000LL,2000000001LL};rt_time_request request={};request.seconds=(long long)(seed%201)-100;request.nanoseconds=ns[iteration%9];
#ifdef RT_OWNER_ARRIVALS
 if(j==15){pending_iteration=iteration;pending_request=request;continue;}
#endif
 unsigned route=0;
#ifdef RT_OWNER_EFFECTS
 route=iteration%2;
#endif
 auto ticket=enter(route);auto call_started=std::chrono::steady_clock::now();call(request);auto call_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-call_started).count();ordinary<<iteration<<','<<trial<<','<<current+1<<','<<call_ns<<'\n';leave(ticket,route);output(iteration,trial,request);std::ofstream("/ack")<<iteration;}
  struct rt_time_hold h={};if(compiled)holds[current].write(&h,sizeof(h));else{native_time_hold.entered=0;native_time_hold.stop=0;native_time_hold.timed_out=0;}auto ticket=enter();rt_time_request request={};request.seconds=-10+(long long)trial;request.nanoseconds=trial%2?-1000000001LL:1000000001LL;request.hold=1;std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(trial%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(9);call(request);returned=true;});auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);auto hold_read=[&](){struct rt_time_hold r={};if(compiled)holds[current].read(&r,sizeof(r));else{r.entered=__sync_val_compare_and_swap(&native_time_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_time_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_time_hold.timed_out,0,0);}return r;};while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(9);std::this_thread::yield();}
  unsigned next=current^1;
#ifndef RT_TIME_LOAD_FAILURE
  auto prepared_ns=prepare(trial,next);
#endif
  expect(invoke(RT_RUNTIME_GATE),0,"close admission");
#ifdef RT_OWNER_ARRIVALS
 accept_pending(trial,pending_iteration,pending_request);
#endif
#ifdef RT_TIME_LOAD_FAILURE
  auto prepared_ns=prepare(trial,next);
  preserve_pending(trial,"load_retry_preserves_input");
#endif
#ifdef RT_TIME_PREPARED_ABORT
  abort_prepared(trial,next);
  prepared_ns+=prepare(trial,next,false);
  refuse_discarded_handle(trial,next);
#endif
 auto old=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held call blocks drain");
#ifdef RT_TIME_LAYOUT
  expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,1),-EBUSY,"held layout user blocks migration");
#else
  expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"held call blocks publication");
#endif
  expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held call retains code");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed admission refuses entry");refusals+=4;observe(trial,"held_refuses");auto state=value();held_states<<trial<<",held,"<<state.tv_sec<<','<<state.tv_nsec<<','<<data.slots[0].record.holders<<','<<data.binding.code_version<<','<<data.binding.closed<<'\n';h=hold_read();h.stop=1;if(compiled)holds[current].write(&h,sizeof(h));else __sync_lock_test_and_set(&native_time_hold.stop,1);worker.join();failures+=hold_read().timed_out;leave(ticket);output(0,trial,request);
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"actual return drains");
#ifdef RT_OWNER_EFFECTS
  inverse_refusal(trial);expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old registration reopens after inverse refusal");expect(invoke(RT_RUNTIME_REOPEN,0,old),-EALREADY,"duplicate reopen refuses");++refusals;
  rt_time_request retry={};retry.seconds=state.tv_sec;retry.nanoseconds=state.tv_nsec;auto retry_ticket=enter(1);call(retry);leave(retry_ticket,1);output(2000+trial,trial,retry);observe(trial,"old_reentered");
#ifdef RT_OWNER_ARRIVALS
 reserve_then_defer(trial);
#endif
#ifndef RT_OWNER_ARRIVALS
  expect(invoke(RT_RUNTIME_GATE),0,"close old routes again");
#endif
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh post-reentry drain");
#ifdef RT_TIME_LAYOUT
  auto registry_before=data.registry;
  auto poison_target=[&](){if(next){struct timespec64_v2 target;memset(&target,0xa5,sizeof(target));if(compiled)owned[1].write(&target,sizeof(target));else native_time_layout_new=target;}else{struct timespec64 target;memset(&target,0x5a,sizeof(target));if(compiled)owned[0].write(&target,sizeof(target));else native_time_layout_old=target;}};
  auto begin=[&](){auto token=invoke(RT_RUNTIME_MIG_BEGIN,next,0,1);if(token<=0)std::exit(10);return (ebpfos_u64)token;};
  auto copy=[&](ebpfos_u64 token){auto before=value();auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),0,"generated typed object copy");auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();auto after=value();failures+=memcmp(&before,&after,sizeof(before));auto a=old_value();auto z=new_value();failures+=a.tv_sec!=z.tv_sec || a.tv_nsec!=z.tv_nsec || z.reserved;return elapsed;};
  auto unchanged_inactive=[&](const timespec64 &a,const timespec64_v2 &z){auto aa=old_value();auto zz=new_value();failures+=memcmp(&a,&aa,sizeof(a)) || memcmp(&z,&zz,sizeof(z));};
  // The prefix is semantically reserved at zero. Injecting another value must
  // refuse the reverse copy before writing its inactive destination.
  if(current==1){poison_target();put_prefix(7);auto a=old_value();auto z=new_value();auto token=begin();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),-ERANGE,"non-default reverse refuses before stores");++refusals;unchanged_inactive(a,z);failures+=data.migration.transaction.cursor.completed;observe(trial,"reverse_refused");expect(invoke(RT_RUNTIME_MIG_ABORT,next,token),-ECANCELED,"abort refused reverse");unchanged_inactive(a,z);failures+=memcmp(&registry_before,&data.registry,sizeof(registry_before));observe(trial,"reverse_aborted");put_prefix(0);observe(trial,"reverse_input_restored");expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild after reverse refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh reverse retry drain");}
  poison_target();auto before_cancel=value();auto cancel=begin();observe(trial,"cancel_begin");
#ifdef RT_OWNER_ARRIVALS
 refuse_during_copy(trial);
#endif
 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,cancel),-EAGAIN,"incomplete object inventory refuses");++refusals;
  auto a=old_value();auto z=new_value();expect(invoke(RT_RUNTIME_MIG_COPY,current,cancel),-ESTALE,"wrong candidate cannot access migration objects");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel+2),-ESTALE,"stale migration token refuses");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel,0,1),-EINVAL,"wrong object ordinal refuses");++refusals;unchanged_inactive(a,z);
  auto cancel_copy_ns=copy(cancel);observe(trial,"cancel_copied");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"copied_before_cancel");
#endif
 expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ECANCELED,"cancel copied inactive object");auto after_cancel=value();failures+=memcmp(&before_cancel,&after_cancel,sizeof(before_cancel)) || memcmp(&registry_before,&data.registry,sizeof(registry_before));observe(trial,"cancel_aborted");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"cancellation_preserves_input");
#endif
 expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ESTALE,"duplicate cancel refuses");++refusals;
  expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old layout resumes after cancellation");rt_time_request resumed={};resumed.seconds=state.tv_sec;resumed.nanoseconds=state.tv_nsec+1000000000LL;auto resumed_ticket=enter(1);call(resumed);leave(resumed_ticket,1);output(3000+trial,trial,resumed);state=value();observe(trial,"cancel_old_updated");
  auto epoch_started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close resumed layout");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"post-update layout drain");expect(invoke(RT_RUNTIME_PUBLISH,next),-EINVAL,"code-only publication cannot replace a layout");++refusals;expect(invoke(RT_RUNTIME_SELECT,next),0,"prepare journal after cancellation");
  data.references[next].ledger.records[1].before.target^=1;write();poison_target();auto failed=begin();auto failed_copy_ns=copy(failed);observe(trial,"failed_publication_copied");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"copied_before_partial_publication");
#endif
 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,failed),-ESTALE,"second route fails after first applied");++refusals;++rollbacks;
  failures+=memcmp(&registry_before,&data.registry,sizeof(registry_before)) || data.binding.code_version!=old || !data.binding.closed || data.references[next].state!=EBPFOS_PROGRAM_PREPARED || data.references[next].ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || data.references[next].ledger.applied || data.references[next].ledger.records[0].state!=EBPFOS_EFFECT_REVERSED || data.references[next].ledger.records[1].state!=EBPFOS_EFFECT_PENDING;
  auto after_failed=value();failures+=memcmp(&state,&after_failed,sizeof(state));observe(trial,"partial_rollback");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"partial_rollback_preserves_input");
#endif
 expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"rollback keeps both layout routes closed");++refusals;expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild typed layout entry ledger");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh drain after rollback");poison_target();auto publish_token=begin();auto publish_copy_ns=copy(publish_token);observe(trial,"publication_copied");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"copied_before_commit");
#endif

#else
  auto prior_registry=data.registry;auto prior_value=value();data.references[next].ledger.records[1].before.target^=1;write();expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"second route fails after first applied");++refusals;++rollbacks;
  failures+=memcmp(&prior_registry,&data.registry,sizeof(prior_registry)) || data.binding.code_version!=old || !data.binding.closed || data.references[next].state!=EBPFOS_PROGRAM_PREPARED || data.references[next].ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || data.references[next].ledger.applied || data.references[next].ledger.records[0].state!=EBPFOS_EFFECT_REVERSED || data.references[next].ledger.records[1].state!=EBPFOS_EFFECT_PENDING;
  auto after_rollback=value();failures+=memcmp(&prior_value,&after_rollback,sizeof(prior_value));observe(trial,"partial_rollback");
  expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"rollback keeps both routes closed");++refusals;expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild typed entry ledger");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh drain after rollback");
#endif
#endif
  unsigned retiring=current;auto started=std::chrono::steady_clock::now();
#ifdef RT_TIME_LAYOUT
 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,publish_token),0,"layout and entry publication");
#else
 expect(invoke(RT_RUNTIME_PUBLISH,next),0,"replacement publication");
#endif
 auto published_at=std::chrono::steady_clock::now();auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(published_at-started).count();
#ifdef RT_TIME_LAYOUT
 layout_times<<trial<<','<<cancel_copy_ns<<','<<failed_copy_ns<<','<<publish_copy_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published_at-epoch_started).count()<<'\n';
#endif
 ++publications;current=next;observe(trial,"published");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"publication_preserves_input");
#endif
#ifdef RT_TIME_PREPARED_ABORT
 refuse_old_reopen(trial);
#endif
 auto published_value=value();failures+=memcmp(&state,&published_value,sizeof(state));rt_time_request continued={};continued.seconds=state.tv_sec;continued.nanoseconds=state.tv_nsec+1000000000LL;unsigned new_route=0;
#ifdef RT_OWNER_EFFECTS
 new_route=1;
#endif
 auto new_ticket=enter(new_route);call(continued);leave(new_ticket,new_route);output(1000+trial,trial,continued);auto completed=value();
  expect(invoke(RT_RUNTIME_SCAN,0,old),0,"detached old scan");int retired_fd=data.references[retiring].fd;started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"old code close");auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++closes;errno=0;failures+=fcntl(retired_fd,F_GETFD)>=0 || errno!=EBADF;bpf_object__close(objects[retiring]);objects[retiring]=nullptr;auto retained=value();failures+=memcmp(&completed,&retained,sizeof(completed));observe(trial,"retired");times<<trial<<','<<prepared_ns<<','<<publish_ns<<','<<retire_ns<<'\n';
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"old_retirement_preserves_input");finish_pending(trial,pending_iteration);
#endif
 }
 expect(invoke(RT_RUNTIME_GATE),0,"final close");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final drain");
#ifdef RT_OWNER_EFFECTS
 inverse_refusal(8);expect(invoke(RT_RUNTIME_SCAN,0,last),0,"fresh drain for inverse retry");
#endif
 expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"final removal");++closes;observe(8,"removed");

#ifdef RT_OWNER_EFFECTS
 for(const auto &cell:data.registry.cells)failures+=cell.owner || cell.target || cell.incarnation;
 for(const auto &ref:data.references)failures+=ref.handle || ref.fd || ref.state || ref.ledger.state!=EBPFOS_EFFECT_REMOVED || ref.ledger.applied;
#ifdef RT_TIME_PREPARED_ABORT
 failures+=prepared_aborts!=8 || abort_reopens!=8;
#endif
 std::ofstream("/output/verdict.csv")<<"loads,closes,publications,source_calls,held_calls,refusals,rollbacks,inverse_refusals,failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<",8,"<<refusals<<','<<rollbacks<<','<<inverse_refusals<<','<<failures<<'\n';
#else
 std::ofstream("/output/verdict.csv")<<"loads,closes,publications,source_calls,held_calls,refusals,failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<",8,"<<refusals<<','<<failures<<'\n';
#endif
#ifdef RT_OWNER_ARRIVALS
 std::ofstream("/output/arrival-verdict.csv")<<"accepted,deferred,completed,source_calls,acknowledged,failures\n"<<accepted_inputs<<','<<deferred_inputs<<','<<completed_inputs<<','<<accepted_source_calls<<','<<acknowledged_inputs<<','<<failures<<'\n';
#endif
#ifdef RT_TIME_LOAD_FAILURE
 failures+=rejected_loads!=8;
 std::ofstream("/output/load-failure-verdict.csv")<<"rejected_loads,failures\n"<<rejected_loads<<','<<failures<<'\n';
#endif
#ifdef RT_TIME_PREPARED_ABORT
 std::ofstream("/output/prepared-abort-verdict.csv")<<"discarded,reopened,failures\n"<<prepared_aborts<<','<<abort_reopens<<','<<failures<<'\n';
#endif
 bpf_object__close(objects[current]);if(manager)bpf_object__close(manager);return failures?12:0;
}
