// SPDX-License-Identifier: GPL-2.0-only
// Object preparation and observations; compiled C owns references and entries.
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
#include "binprm_component.h"
#include "binprm_types.h"
#ifdef RT_BINPRM_LAYOUT
#include "binprm_layout_types.h"
#endif
#include "time_transport.h"
extern "C" {
int native_binprm_manager(rt_runtime_request *);extern struct rt_runtime_owner native_binprm_owner;
int native_binprm_entry_1(rt_binprm_request *);int native_binprm_entry_2(rt_binprm_request *);
#ifdef RT_BINPRM_LAYOUT
extern struct rt_binprm_record native_binprm_layout_old;extern struct rt_binprm_record_v2 native_binprm_layout_new;
#ifdef RT_BINPRM_OBJECTS
extern struct rt_binprm_record native_binprm_layout_old1,native_binprm_layout_old2;
extern struct rt_binprm_record_v2 native_binprm_layout_new1,native_binprm_layout_new2;
#endif
#endif
extern struct linux_binprm native_binprm_owned;extern volatile struct rt_binprm_hold native_binprm_hold;
long ebpfos_test_sys_bpf(unsigned cmd,void *attr,unsigned size){int r=syscall(__NR_bpf,cmd,attr,size);return r<0?-errno:r;}
long ebpfos_test_sys_close(unsigned fd){return close(fd)?-errno:0;}
long rt_binprm_native_loop(unsigned count,long (*callback)(unsigned,void *),void *context,unsigned long long flags){if(flags)return -EINVAL;for(unsigned i=0;i<count;++i)if(callback(i,context))return i+1;return count;}
}
int main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled && strcmp(argv[1],"native"))return 2;
 unsigned failures=0,loads=0,closes=0,publications=0,calls=0,refusals=0,rollbacks=0,current=0;
 auto expect=[&](long long result,long long wanted,const char *event){if(result!=wanted){fprintf(stderr,"binprm %s: %lld expected %lld\n",event,result,wanted);++failures;}};
 std::vector<char> log(16<<20);bpf_object *manager=nullptr,*objects[2]={};bpf_map *owned_maps[2]={},*hold_maps[2]={};int manager_fd=-1;Blob memory,owned[2],holds[2];struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};
 std::ofstream states("/output/ownership.csv"),effects("/output/effects.csv"),programs("/output/programs.csv"),timings("/output/timings.csv"),ordinary("/output/ordinary.csv"),entries("/output/entries.csv"),held("/output/held.csv");
 states<<"trial,event,generation,binding,closed,handle0,state0,handle1,state1,holder0,holder1,argmin,p,argc,envc,stack_limit,owned_storage,complete_control_state\n";
 effects<<"trial,event,reference,handle,reference_state,ledger_state,applied,slot,record_state,cell_owner,cell_target,cell_incarnation\n";
 programs<<"trial,variant,handle,fd,program_id,map_id,slots,functions,jit_bytes\n";timings<<"trial,prepare_ns,publish_ns,retire_ns\n";ordinary<<"iteration,trial,variant,call_ns\n";
 entries<<"trial,event,slot,ticket,code_version,holders,binding,cell_owner,cell_target,cell_incarnation\n";held<<"trial,argmin,holder,binding,closed\n";
 for(unsigned v=0;v<2;++v){std::ifstream f("/contract"+std::to_string(v+1)+".bin",std::ios::binary);f.read((char *)&contracts[v],sizeof(contracts[v]));if(!f)return 3;}
#ifdef RT_BINPRM_LAYOUT
 unsigned inverse_refusals=0,pointer_refusals=0;
 std::ofstream layout_times("/output/layout-timings.csv"),migrations("/output/migrations.csv");
 std::ofstream pointer_states("/output/pointer-raw.csv");pointer_states<<"trial,result,pointer_present,source_before,source_after,target_before,target_after\n";
 layout_times<<"trial,cancel_copy_ns,failed_copy_ns,publish_copy_ns,closed_to_publication_ns\n";
 migrations<<"trial,event,token,phase,expected,completed,retiring,selected,error,new_reserved,old_storage,new_storage\n";
#endif
 bool prepare_maps=compiled;
#ifdef RT_BINPRM_LAYOUT
 prepare_maps=true;
#endif
 if(prepare_maps){manager=bpf_object__open_file("/manager.o",nullptr);if(libbpf_get_error(manager))return 3;auto *p=bpf_object__find_program_by_name(manager,"rt_runtime_manager");if(!p)return 3;bpf_program__set_log_level(p,2);bpf_program__set_log_buf(p,log.data(),log.size());int error=compiled?bpf_object__load(manager):bpf_object__prepare(manager);if(compiled)std::ofstream("/output/manager-verifier.log")<<log.data();bpf_program__set_log_buf(p,nullptr,0);if(error)return 4;manager_fd=bpf_program__fd(p);if(compiled)memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_runtime_owner",sizeof(data));}
#ifdef RT_BINPRM_LAYOUT
 owned_maps[0]=bpf_object__find_map_by_name(manager,".data.binprm.old");owned_maps[1]=bpf_object__find_map_by_name(manager,".data.binprm.new");auto *shared_hold=bpf_object__find_map_by_name(manager,".data.binprm.hold");
 if(!owned_maps[0]||!owned_maps[1]||!shared_hold)return 4;
 owned[0].locate(manager,owned_maps[0],".data.binprm.old","rt_binprm_layout_old",sizeof(rt_binprm_record));owned[1].locate(manager,owned_maps[1],".data.binprm.new","rt_binprm_layout_new",sizeof(rt_binprm_record_v2));
 holds[0].locate(manager,shared_hold,".data.binprm.hold","rt_binprm_hold",sizeof(struct rt_binprm_hold));holds[1]=holds[0];
#endif
 auto read=[&](){if(compiled)memory.read(&data,sizeof(data));else data=native_binprm_owner;};auto write=[&](){if(compiled)memory.write(&data,sizeof(data));else native_binprm_owner=data;};
 auto invoke=[&](unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0
#ifdef RT_OWNER_ARRIVALS
 ,rt_runtime_request *transport=nullptr
#endif
 ){rt_runtime_request request={};
#ifdef RT_OWNER_ARRIVALS
 if(transport)request=*transport;
#endif
 request.operation=operation;request.index=index;request.from=from;request.to=to;request.expected=expected;if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(manager_fd,&run)||run.retval)std::exit(5);}else if(native_binprm_manager(&request))std::exit(5);read();
#ifdef RT_OWNER_ARRIVALS
 if(transport)*transport=request;
#endif
 return request.response;};
#ifdef RT_BINPRM_OBJECTS
 Blob extra_owned[2][2];
 for(unsigned object=1;object<3;++object){
  auto old_name="rt_binprm_layout_old"+std::to_string(object),new_name="rt_binprm_layout_new"+std::to_string(object);
  extra_owned[0][object-1].locate(manager,owned_maps[0],".data.binprm.old",old_name.c_str(),sizeof(rt_binprm_record));
  extra_owned[1][object-1].locate(manager,owned_maps[1],".data.binprm.new",new_name.c_str(),sizeof(rt_binprm_record_v2));
 }
 auto old_value=[&](unsigned object=0){rt_binprm_record r;if(compiled){auto &blob=object?extra_owned[0][object-1]:owned[0];blob.read(&r,sizeof(r));}else r=object==0?native_binprm_layout_old:object==1?native_binprm_layout_old1:native_binprm_layout_old2;return r;};
 auto new_value=[&](unsigned object=0){rt_binprm_record_v2 r;if(compiled){auto &blob=object?extra_owned[1][object-1]:owned[1];blob.read(&r,sizeof(r));}else r=object==0?native_binprm_layout_new:object==1?native_binprm_layout_new1:native_binprm_layout_new2;return r;};
 auto put_old=[&](unsigned object,const rt_binprm_record &r){if(compiled){auto &blob=object?extra_owned[0][object-1]:owned[0];blob.write(&r,sizeof(r));}else (object==0?native_binprm_layout_old:object==1?native_binprm_layout_old1:native_binprm_layout_old2)=r;};
 auto put_new=[&](unsigned object,const rt_binprm_record_v2 &r){if(compiled){auto &blob=object?extra_owned[1][object-1]:owned[1];blob.write(&r,sizeof(r));}else (object==0?native_binprm_layout_new:object==1?native_binprm_layout_new1:native_binprm_layout_new2)=r;};
 std::ofstream object_states("/output/objects.csv");object_states<<"trial,event,object,variant,argmin,p,argc,envc,stack_limit,owned_storage,old_storage,new_storage\n";
#endif
 auto value=[&](unsigned object=0){(void)object;linux_binprm result;
#ifdef RT_BINPRM_LAYOUT
#ifdef RT_BINPRM_OBJECTS
 result=current?new_value(object).state:old_value(object).state;
#else
 if(current){rt_binprm_record_v2 r;if(compiled)owned[1].read(&r,sizeof(r));else r=native_binprm_layout_new;result=r.state;}else{rt_binprm_record r;if(compiled)owned[0].read(&r,sizeof(r));else r=native_binprm_layout_old;result=r.state;}
#endif
#else
 if(compiled)owned[current].read(&result,sizeof(result));else result=native_binprm_owned;
#endif
 return result;};
#ifdef RT_BINPRM_LAYOUT
#ifndef RT_BINPRM_OBJECTS
 auto old_value=[&](){rt_binprm_record r;if(compiled)owned[0].read(&r,sizeof(r));else r=native_binprm_layout_old;return r;};auto new_value=[&](){rt_binprm_record_v2 r;if(compiled)owned[1].read(&r,sizeof(r));else r=native_binprm_layout_new;return r;};
#endif
 auto put_prefix=[&](unsigned long long prefix){auto r=new_value();r.reserved=prefix;if(compiled)owned[1].write(&r,sizeof(r));else native_binprm_layout_new=r;};
#endif
 auto hex=[](const void *data,unsigned count){std::string result;const auto *bytes=(const unsigned char *)data;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i){result+=digits[bytes[i]>>4];result+=digits[bytes[i]&15];}return result;};
 auto observe=[&](unsigned trial,const char *event){read();auto result=value();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;states<<trial<<','<<event<<','<<data.inventory.generation<<','<<data.binding.code_version<<','<<data.binding.closed;for(auto &ref:data.references)states<<','<<ref.handle<<','<<ref.state;states<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<','<<result.argmin<<','<<result.p<<','<<result.argc<<','<<result.envc<<','<<result.rlim_stack.rlim_cur<<','<<hex(&result,sizeof(result))<<',';const auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];states<<'\n';states.flush();for(unsigned v=0;v<2;++v)for(unsigned i=0;i<2;++i){const auto &ref=data.references[v];const auto &record=ref.ledger.records[i];const auto &cell=data.registry.cells[i];effects<<trial<<','<<event<<','<<v<<','<<ref.handle<<','<<ref.state<<','<<ref.ledger.state<<','<<ref.ledger.applied<<','<<i<<','<<record.state<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation<<'\n';}effects.flush();
#ifdef RT_BINPRM_LAYOUT
 auto before=old_value();auto after=new_value();const auto &cursor=data.migration.transaction.cursor;migrations<<trial<<','<<event<<','<<cursor.token<<','<<cursor.phase<<','<<cursor.expected<<','<<cursor.completed<<','<<cursor.retiring_version<<','<<cursor.selected_version<<','<<cursor.error<<','<<after.reserved<<','<<hex(&before,sizeof(before))<<','<<hex(&after,sizeof(after))<<'\n';migrations.flush();
#ifdef RT_BINPRM_OBJECTS
 for(unsigned object=0;object<3;++object){auto a=old_value(object);auto b=new_value(object);auto v=current?b.state:a.state;object_states<<trial<<','<<event<<','<<object<<','<<current+1<<','<<v.argmin<<','<<v.p<<','<<v.argc<<','<<v.envc<<','<<v.rlim_stack.rlim_cur<<','<<hex(&v,sizeof(v))<<','<<hex(&a,sizeof(a))<<','<<hex(&b,sizeof(b))<<'\n';}object_states.flush();
#endif
#endif
 };
#ifdef RT_BINPRM_LAYOUT
 auto inverse_refusal=[&](unsigned trial){read();auto state=value();auto saved=data.references[current].ledger.records[1].after.target;data.references[current].ledger.records[1].after.target^=1;write();auto expected=data;expected.inventory.generation+=2;int fd=data.references[current].fd;
 expect(invoke(RT_RUNTIME_REMOVE,current,data.references[current].handle),-ESTALE,"inverse mismatch retains entries and code");++refusals;++inverse_refusals;failures+=memcmp(&expected,&data,offsetof(struct rt_runtime_owner,description)) || fcntl(fd,F_GETFD)<0;auto retained=value();failures+=memcmp(&state,&retained,sizeof(state));observe(trial,"inverse_refused");data.references[current].ledger.records[1].after.target=saved;write();};
#endif
#ifdef RT_BINPRM_LOAD_FAILURE
#include "time_load_failure_control.h"
#endif
 auto prepare=[&](unsigned trial,unsigned next,bool inject_failure=true){(void)inject_failure;auto started=std::chrono::steady_clock::now();objects[next]=bpf_object__open_file(next?"/component2.o":"/component1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(6);
#ifdef RT_BINPRM_LAYOUT
 auto *component_owned=bpf_object__find_map_by_name(objects[next],next?".data.binprm.new":".data.binprm.old");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.binprm.hold");
 if(!component_owned||!hold_maps[next]||bpf_map__reuse_fd(component_owned,bpf_map__fd(owned_maps[next]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(shared_hold)))std::exit(6);
#else
 owned_maps[next]=bpf_object__find_map_by_name(objects[next],".data.binprm");hold_maps[next]=bpf_object__find_map_by_name(objects[next],".data.binprm.hold");if(!owned_maps[next]||!hold_maps[next])std::exit(6);if(objects[current] && next!=current){if(bpf_map__reuse_fd(owned_maps[next],bpf_map__fd(owned_maps[current]))||bpf_map__reuse_fd(hold_maps[next],bpf_map__fd(hold_maps[current])))std::exit(6);}
#endif
 if(bpf_object__prepare(objects[next]))std::exit(6);auto *p=bpf_object__find_program_by_name(objects[next],"rt_binprm_entry");if(!p)std::exit(6);read();data.description={(unsigned)bpf_program__type(p),bpf_program__flags(p)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(6);memcpy(data.instructions,bpf_program__insns(p),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(p),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();
#ifdef RT_BINPRM_LOAD_FAILURE
 if(trial!=99 && inject_failure)reject_candidate(trial,next);
#endif
 memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned load");++loads;std::ofstream("/output/component-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
#ifdef RT_BINPRM_LOAD_FAILURE
 if(trial!=99 && inject_failure)rejected_record(trial,"valid_retry_loaded",0,next);
#endif
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&size))std::exit(6);bpf_map_info map={};size=sizeof(map);if(bpf_map_get_info_by_fd(bpf_map__fd(owned_maps[next]),&map,&size))std::exit(6);programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<map.id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
#ifndef RT_BINPRM_LAYOUT
 owned[next].locate(objects[next],owned_maps[next],".data.binprm","rt_binprm_owned",sizeof(linux_binprm));holds[next].locate(objects[next],hold_maps[next],".data.binprm.hold","rt_binprm_hold",sizeof(struct rt_binprm_hold));

#else
 data.required=contracts[next];
#endif
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"wrong owned type version refuses");++refusals;data.contracts[next]=contracts[next];write();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed selection");return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();};
 auto entry=[&](unsigned trial,const char *event,unsigned slot,ebpfos_u64 ticket){const auto &record=data.slots[slot].record;const auto &cell=data.registry.cells[slot];failures+=record.code_version!=(record.holders?data.references[current].handle:0) || cell.owner!=data.references[current].handle || cell.target!=data.references[current].handle || cell.incarnation!=data.binding.incarnation;entries<<trial<<','<<event<<','<<slot<<','<<ticket<<','<<record.code_version<<','<<record.holders<<','<<data.binding.code_version<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation<<'\n';entries.flush();};
 auto enter=[&](unsigned trial,unsigned slot){auto ticket=invoke(RT_RUNTIME_ENTER,slot);if(ticket<=0)std::exit(7);expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");entry(trial,"executing",slot,ticket);return ticket;};
 auto leave=[&](unsigned trial,unsigned slot,ebpfos_u64 ticket){expect(invoke(RT_RUNTIME_CHANGE,slot,ticket,EBPFOS_EXECUTING,0),0,"entry returned");entry(trial,"returned",slot,ticket);};
 auto call=[&](rt_binprm_request &request){if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(data.references[current].fd,&run)||run.retval)std::exit(7);}else if(current?native_binprm_entry_2(&request):native_binprm_entry_1(&request))std::exit(7);};
 printf("iteration,trial,variant,p,stack_limit,argc,envc,status,before_argmin,argmin,before,after,owned_storage"
#ifdef RT_BINPRM_OBJECTS
 ",object"
#endif
 "\n");
 auto output=[&](unsigned iteration,unsigned trial,const rt_binprm_request &request){auto state=value(
#ifdef RT_BINPRM_OBJECTS
 request.object
#endif
 );++calls;failures+=request.before!=current+1 || request.after!=current+1 || (request.status && request.status!=-7) || request.argmin!=state.argmin || (request.status && request.before_argmin!=request.argmin);printf("%u,%u,%u,%lu,%lu,%d,%d,%d,%lu,%lu,%u,%u,%s",iteration,trial,current+1,request.p,request.stack_limit,request.argc,request.envc,request.status,request.before_argmin,request.argmin,request.before,request.after,hex(&state,sizeof(state)).c_str());
#ifdef RT_BINPRM_OBJECTS
 printf(",%u",request.object);
#endif
 printf("\n");};
#ifdef RT_OWNER_ARRIVALS
#include "binprm_arrival_control.h"
#endif
#ifdef RT_BINPRM_PREPARED_ABORT
#define RT_PREPARED_ABORT_REQUEST rt_binprm_request
#include "time_prepared_abort_control.h"
#endif
 const unsigned long limits[]={0,4096,524288,8388608,33554432,~0UL,1048576,16777216};
 const int counts[][2]={{0,0},{1,0},{-1,1},{2,-1},{16384,0},{16383,0},{2147483647,2147483647},{16000,8},{128,256},{0,1024},{3,5},{4,0}};
 auto input=[&](unsigned iteration,unsigned seed){rt_binprm_request request={};request.p=iteration%7==0?65536UL:iteration%11==0?~0UL:0x7fff0000UL+seed;request.stack_limit=limits[iteration%8];request.argc=counts[iteration%12][0];request.envc=counts[iteration%12][1];return request;};
#ifdef RT_BINPRM_OBJECTS
 auto extra_calls=[&](unsigned trial,unsigned phase){for(unsigned object=1;object<3;++object){auto request=input(4000+phase*100+trial*3+object,object+trial);request.object=object;auto ticket=enter(trial,1);call(request);leave(trial,1,ticket);output(4000+phase*100+trial*3+object,trial,request);}};
#endif
 data.binding.closed=1;data.required=contracts[0];write();prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"initial absent drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial publication");++publications;observe(99,"initial");
 for(unsigned trial=0;trial<8;++trial){
#ifdef RT_OWNER_ARRIVALS
 unsigned pending_iteration=0;rt_binprm_request pending_request={};
#endif
  for(unsigned j=0;j<16;++j){unsigned iteration,seed;if(scanf("%u %u",&iteration,&seed)!=2 || iteration!=trial*16+j+1)return 8;auto request=input(iteration,seed);
#ifdef RT_OWNER_ARRIVALS
 if(j==15){pending_iteration=iteration;pending_request=request;if(trial%4==1){pending_request.argc=-1;pending_request.envc=(-2147483647-1);}else if(trial%4==2){pending_request.argc=0;pending_request.envc=0;}else if(trial%4==3){pending_request.argc=2147483647;pending_request.envc=2147483647;}continue;}
#endif
 unsigned slot=iteration%2;auto ticket=enter(trial,slot);auto started=std::chrono::steady_clock::now();call(request);ordinary<<iteration<<','<<trial<<','<<current+1<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';leave(trial,slot,ticket);output(iteration,trial,request);std::ofstream("/ack")<<iteration;}
#ifdef RT_BINPRM_OBJECTS
 extra_calls(trial,0);
#endif
  struct rt_binprm_hold hold={};if(compiled)holds[current].write(&hold,sizeof(hold));else{native_binprm_hold.entered=0;native_binprm_hold.stop=0;native_binprm_hold.timed_out=0;}
  auto ticket=enter(trial,0);auto request=input(1000+trial,trial+1);request.hold=1;std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(trial%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(9);call(request);returned=true;});auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);auto hold_read=[&](){struct rt_binprm_hold r={};if(compiled)holds[current].read(&r,sizeof(r));else{r.entered=__sync_val_compare_and_swap(&native_binprm_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_binprm_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_binprm_hold.timed_out,0,0);}return r;};while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(9);std::this_thread::yield();}
  unsigned next=current^1;
#ifndef RT_BINPRM_LOAD_FAILURE
 auto prepare_ns=prepare(trial,next);
#endif
 expect(invoke(RT_RUNTIME_GATE),0,"close entries");
#ifdef RT_OWNER_ARRIVALS
 accept_pending(trial,pending_iteration,pending_request);
#endif
#ifdef RT_BINPRM_LOAD_FAILURE
 auto prepare_ns=prepare(trial,next);preserve_pending(trial,"load_retry_preserves_input");
#endif
#ifdef RT_BINPRM_PREPARED_ABORT
 abort_prepared(trial,next);prepare_ns+=prepare(trial,next,false);refuse_discarded_handle(trial,next);
#endif
 auto old=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"held entry blocks drain");
#ifdef RT_BINPRM_LAYOUT
 expect(invoke(RT_RUNTIME_MIG_BEGIN,next,0,RT_BINPRM_MIGRATION_COUNT),-EBUSY,"held layout user blocks migration");
#else
 expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"held entry blocks publication");
#endif
expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"held entry retains code");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed entry refuses");refusals+=4;observe(trial,"held_refuses");auto state=value();held<<trial<<','<<state.argmin<<','<<data.slots[0].record.holders<<','<<data.binding.code_version<<','<<data.binding.closed<<'\n';hold=hold_read();hold.stop=1;if(compiled)holds[current].write(&hold,sizeof(hold));else __sync_lock_test_and_set(&native_binprm_hold.stop,1);worker.join();failures+=hold_read().timed_out;leave(trial,0,ticket);output(0,trial,request);expect(invoke(RT_RUNTIME_SCAN,0,old),0,"returned entry drains");
#ifdef RT_BINPRM_LAYOUT
 inverse_refusal(trial);expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old routes reopen after inverse refusal");expect(invoke(RT_RUNTIME_REOPEN,0,old),-EALREADY,"duplicate reopen refuses");++refusals;
 auto retry=request;retry.hold=0;auto retry_ticket=enter(trial,1);call(retry);leave(trial,1,retry_ticket);output(2000+trial,trial,retry);state=value();observe(trial,"old_reentered");
#ifdef RT_OWNER_ARRIVALS
 reserve_then_defer(trial);
#else
 expect(invoke(RT_RUNTIME_GATE),0,"close old routes again");
#endif
expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh post-reentry drain");
#include "binprm_layout_control.h"
#else
  auto registry=data.registry;data.references[next].ledger.records[1].before.target^=1;write();expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"second route fails after first update");++refusals;++rollbacks;failures+=memcmp(&registry,&data.registry,sizeof(registry)) || data.binding.code_version!=old || !data.binding.closed || data.references[next].ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || data.references[next].ledger.applied;auto rolled=value();failures+=memcmp(&state,&rolled,sizeof(state));observe(trial,"partial_rollback");expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild entry ledger");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh rollback drain");
#endif
  unsigned retiring=current;auto started=std::chrono::steady_clock::now();
#ifdef RT_BINPRM_LAYOUT
 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,publish_token),0,"layout and entry publication");
#else
 expect(invoke(RT_RUNTIME_PUBLISH,next),0,"replacement publication");
#endif
auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
#ifdef RT_BINPRM_LAYOUT
 layout_times<<trial<<','<<cancel_copy_ns<<','<<failed_copy_ns<<','<<publish_copy_ns<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-epoch_started).count()<<'\n';
#endif
 ++publications;current=next;
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"publication_preserves_input");
#endif
 auto published=value();failures+=memcmp(&state,&published,sizeof(state));observe(trial,"published");
#ifdef RT_BINPRM_OBJECTS
 extra_calls(trial,2);
#endif
auto continued=input(2000+trial,trial+1);auto new_ticket=enter(trial,1);call(continued);leave(trial,1,new_ticket);output(1000+trial,trial,continued);auto completed=value();expect(invoke(RT_RUNTIME_SCAN,0,old),0,"detached old drain");int retired_fd=data.references[retiring].fd;started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"old code close");auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++closes;errno=0;failures+=fcntl(retired_fd,F_GETFD)>=0 || errno!=EBADF;bpf_object__close(objects[retiring]);objects[retiring]=nullptr;auto retained=value();failures+=memcmp(&completed,&retained,sizeof(completed));observe(trial,"retired");timings<<trial<<','<<prepare_ns<<','<<publish_ns<<','<<retire_ns<<'\n';
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"old_retirement_preserves_input");finish_pending(trial,pending_iteration);
#endif
#ifdef RT_BINPRM_PREPARED_ABORT
 refuse_old_reopen(trial);
#endif
 }
#ifdef RT_OWNER_ARRIVALS
 std::ofstream("/output/arrival-verdict.csv")<<"accepted,deferred,completed,source_calls,acknowledged,failures\n"<<accepted_inputs<<','<<deferred_inputs<<','<<completed_inputs<<','<<accepted_source_calls<<','<<acknowledged_inputs<<','<<failures<<'\n';
#endif
 expect(invoke(RT_RUNTIME_GATE),0,"final close");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final drain");
#ifdef RT_BINPRM_LAYOUT
 inverse_refusal(8);expect(invoke(RT_RUNTIME_SCAN,0,last),0,"fresh final inverse drain");
#endif
 expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"final remove");++closes;observe(8,"removed");for(const auto &cell:data.registry.cells)failures+=cell.owner || cell.target || cell.incarnation;for(const auto &ref:data.references)failures+=ref.handle || ref.fd || ref.state || ref.ledger.state!=EBPFOS_EFFECT_REMOVED || ref.ledger.applied;
 std::ofstream verdict("/output/verdict.csv");verdict<<"loads,closes,publications,source_calls,held_calls,refusals,rollbacks,"
#ifdef RT_BINPRM_LAYOUT
 "inverse_refusals,pointer_refusals,"
#endif
 "failures\n"<<loads<<','<<closes<<','<<publications<<','<<calls<<",8,"<<refusals<<','<<rollbacks<<','
#ifdef RT_BINPRM_LAYOUT
 <<inverse_refusals<<','<<pointer_refusals<<','
#endif
 <<failures<<'\n';
#ifdef RT_BINPRM_LOAD_FAILURE
 failures+=rejected_loads!=8;
 std::ofstream("/output/load-failure-verdict.csv")<<"rejected_loads,failures\n"<<rejected_loads<<','<<failures<<'\n';
#endif
#ifdef RT_BINPRM_PREPARED_ABORT
 failures+=prepared_aborts!=8 || abort_reopens!=8;
 std::ofstream("/output/prepared-abort-verdict.csv")<<"discarded,reopened,failures\n"<<prepared_aborts<<','<<abort_reopens<<','<<failures<<'\n';
#endif
 bpf_object__close(objects[current]);if(manager)bpf_object__close(manager);return failures?12:0;
}
