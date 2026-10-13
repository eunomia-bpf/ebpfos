// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap a stable compiled entry over the same typed input inventory.
bpf_object *parking_object=nullptr;int parking_fd=-1;Blob parking_memory;
#ifdef RT_PARKING_HANDOVER
ParkingOwner parking_owner(compiled,&failures,manager_memory.fd,compiled?bpf_map__fd(runtime.maps[runtime.current][2]):-1);parking_owner.bootstrap();
if(compiled){parking_object=parking_owner.object();parking_fd=parking_owner.fd();parking_memory.locate(parking_object,parking_owner.maps[parking_owner.current][0],".bss","rt_reference_data",sizeof(data));failures+=map_id(parking_memory.fd)!=map_id(manager_memory.fd);}
#else
if(compiled){
 parking_object=bpf_object__open_file("/parking.o",nullptr);if(libbpf_get_error(parking_object))std::exit(29);
 auto *map=bpf_object__find_map_by_name(parking_object,".bss");auto *program=bpf_object__find_program_by_name(parking_object,"rt_reference_park");if(!map || !program)std::exit(29);
 if(bpf_map__reuse_fd(map,manager_memory.fd))std::exit(29);
#ifdef RT_STORAGE_WRITER_HOLD
 auto *hold_map=bpf_object__find_map_by_name(parking_object,".data.storage.hold");if(!hold_map || bpf_map__reuse_fd(hold_map,bpf_map__fd(runtime.maps[runtime.current][2])))std::exit(29);
#endif
 std::vector<char> log(32<<20);bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());
 int error=bpf_object__load(parking_object);std::ofstream("/output/parking-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)std::exit(29);
 parking_fd=bpf_program__fd(program);parking_memory.locate(parking_object,map,".bss","rt_reference_data",sizeof(data));
 failures+=map_id(parking_memory.fd)!=map_id(manager_memory.fd);
}
#endif
#ifdef RT_OWNER_REPLY_TEST
#include "owner_reply_control.h"
#endif
unsigned parked_accepted=0,parked_completed=0,parking_busy=0,parking_closed=0,parking_data_blocks=0,parking_ended=0;
ebpfos_u64 parked_acceptance=0;struct ebpfos_arrival_record parked_input={};
std::ofstream parking_states("/output/runtime-parking.csv"),parking_meta("/output/runtime-parking-meta.csv"),parking_times("/output/runtime-parking-timings.csv");
parking_states<<"trial,event,runtime_variant,runtime_binding,runtime_closed,runtime_holder,generation,source_binding,source_closed,storage_handle,source_calls,result,input0,input1,execution0,execution1,complete_mm_storage\n";
parking_meta<<"trial,event,parking_program_id,parking_state_map_id,runtime_state_map_id,storage_map_id\n";
parking_times<<"trial,accept_ns\n";
auto parking_record=[&](unsigned trial,const char *event,long long result){
 read();runtime.read();parking_states<<trial<<','<<event<<','<<runtime.current+1<<','<<runtime.data.binding.code_version<<','<<runtime.data.binding.closed<<','<<runtime.data.slots[0].record.holders<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.storage.handle<<','<<calls<<','<<result;
 auto hex=[&](const void *pointer,unsigned count){parking_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)parking_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
 for(auto &input:data.arrivals)hex(&input,sizeof(input));for(auto &slot:data.slots)hex(&slot,sizeof(slot));
 std::vector<unsigned char> mm;if(data.storage.handle){mm.resize(owned_extent);if(compiled){auto blob=owned[current];blob.fd=data.storage.fd;blob.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());}hex(mm.data(),mm.size());parking_states<<'\n';parking_states.flush();
 bpf_prog_info info={};unsigned length=sizeof(info);if(compiled && bpf_prog_get_info_by_fd(parking_fd,&info,&length))std::exit(29);
 parking_meta<<trial<<','<<event<<','<<info.id<<','<<(compiled?map_id(parking_memory.fd):0)<<','<<(compiled?map_id(manager_memory.fd):0)<<','<<(data.storage.handle?map_id(data.storage.fd):0)<<'\n';parking_meta.flush();
};
auto park_raw=[&](unsigned index,ebpfos_u64 operation,ebpfos_u64 first,ebpfos_u64 second){
 rt_parking_request request={};request.index=index;request.operation=operation;request.arguments={first,second};
#ifdef RT_PARKING_HANDOVER
 return parking_owner.call(request);
#else
 if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(parking_fd,&run) || run.retval)std::exit(29);}
 else if(native_reference_park(&request))std::exit(29);
 return request.response;
#endif
};
auto park=[&](unsigned index,ebpfos_u64 operation,ebpfos_u64 first,ebpfos_u64 second){auto result=park_raw(index,operation,first,second);read();return result;};
#ifdef RT_PARKING_REMOVAL
#include "reference_removal_control.h"
#endif
auto accept_parked_input=[&](unsigned trial){
 auto input0=data.arrivals[0];auto slot0=data.slots[0];auto slot1=data.slots[1];auto storage_reference=data.storage;
 expect(runtime.invoke(RT_RUNTIME_ENTER,1),-11,"runtime admission is closed for incoming work");++parking_closed;
 parking_record(trial,"incoming_operation_cannot_enter_closed_runtime",-11);
 auto started=std::chrono::steady_clock::now();
#ifdef RT_PARKING_HANDOVER
 #ifdef RT_OWNER_REPLY_TEST
 test_parking_owner_reply(trial);
 #endif
 unsigned parking_next=parking_owner.current^1;parking_owner.prepare(trial,parking_next);
 auto parking_prepared_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
 // A layout mismatch refuses selection while the old parking graph stays live.
 auto compatible=parking_owner.data.contracts[parking_next];parking_owner.data.contracts[parking_next].layouts[0]^=1;parking_owner.write();parking_owner.expect(parking_owner.invoke(RT_RUNTIME_SELECT,parking_next),-EPROTO,"incompatible shared parking layout refuses");++parking_owner.refusals;parking_owner.observe(trial,"bad_parking_layout_refused",-EPROTO);
 parking_owner.data.contracts[parking_next]=compatible;parking_owner.write();parking_owner.expect(parking_owner.invoke(RT_RUNTIME_SELECT,parking_next),0,"repair parking selection");
 auto accepted=parking_owner.held(trial,parking_next);read();
#else
 auto accepted=park(1,60000+trial,2,trial+1);
#endif
 if(accepted<=0)std::exit(29);
 parking_times<<trial<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';parking_times.flush();
 parked_acceptance=accepted;parked_input=data.arrivals[1];++parked_accepted;++registered_accepted;
 failures+=memcmp(&input0,&data.arrivals[0],sizeof(input0)) || memcmp(&slot0,&data.slots[0],sizeof(slot0)) || memcmp(&slot1,&data.slots[1],sizeof(slot1)) || memcmp(&storage_reference,&data.storage,sizeof(storage_reference));
 failures+=parked_input.arguments.first!=2 || parked_input.arguments.second!=trial+1 || parked_input.operation!=60000+trial || parked_input.state!=EBPFOS_ARRIVAL_WAITING || parked_input.claimant;
 parking_record(trial,"stable_entry_accepts_while_old_runtime_is_held",accepted);
#ifdef RT_PARKING_HANDOVER
 parking_owner.publish(trial,parking_next,parking_prepared_ns);
 if(compiled){parking_object=parking_owner.object();parking_fd=parking_owner.fd();parking_memory.locate(parking_object,parking_owner.maps[parking_owner.current][0],".bss","rt_reference_data",sizeof(data));}
 read();failures+=memcmp(&parked_input,&data.arrivals[1],sizeof(parked_input)) || memcmp(&input0,&data.arrivals[0],sizeof(input0)) || memcmp(&slot0,&data.slots[0],sizeof(slot0)) || memcmp(&slot1,&data.slots[1],sizeof(slot1));
#endif
 expect(park(1,61000+trial,4,999),-16,"occupied parking record retains original operation");++parking_busy;
 failures+=memcmp(&parked_input,&data.arrivals[1],sizeof(parked_input));parking_record(trial,"duplicate_offer_preserves_parked_input",-16);
};
auto preserve_parked_input=[&](unsigned trial,const char *event){
 read();failures+=memcmp(&parked_input,&data.arrivals[1],sizeof(parked_input)) || data.slots[1].record.holders;parking_record(trial,event,0);
};
auto resume_parked_input=[&](unsigned trial){
 expect(invoke(RT_REF_DATA_SCAN),-16,"complete object scan counts parked input as a second user");
 failures+=data.data_scan.pending!=1 || data.data_scan.executions.blockers; // input zero has completed.
 expect(invoke(RT_REF_DATA_REMOVE,0,data.storage.handle),-16,"parked input keeps the object owned");++parking_data_blocks;parking_record(trial,"parked_input_still_blocks_data_destruction",-16);
 struct ebpfos_registered_arrival_entry selected={};auto ticket=invoke(RT_REF_REGISTERED_BEGIN,1,parked_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&selected);if(ticket<=0)std::exit(29);
 failures+=selected.selection.target!=rt_reference_program(&data,current)->handle || selected.selection.registration!=data.domain.binding.incarnation || data.arrivals[1].claimant!=(ebpfos_u64)ticket;
 parking_record(trial,"new_runtime_selects_current_source_for_parked_input",ticket);
 expect(invoke(RT_REF_CHANGE,1,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"start parked source operation");
 rt_reference_call input={};input.flags=data.arrivals[1].arguments.first;input.pages=data.arrivals[1].arguments.second;input.retain=1;
 expect(call(current,input),0,"original Linux source commits parked operation once");expected_accounting.total+=input.pages;expected_accounting.data+=input.pages;output("runtime_parked_input",trial,current,input);parking_record(trial,"parked_source_returned_once",0);
 expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),0,"complete parked input and returned frame together");++parked_completed;++registered_completed;parking_record(trial,"parked_input_completed_once",0);
 expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),-114,"duplicate parked completion refuses source replay");parking_record(trial,"duplicate_parked_completion_refuses",-114);
};
auto parking_finish=[&](){
 auto completed=data.arrivals[1];expect(park(1,60009,2,1),-19,"stable entry refuses input after object removal");++parking_ended;
 failures+=memcmp(&completed,&data.arrivals[1],sizeof(completed));parking_record(8,"ended_object_refuses_stable_entry_input",-19);
 std::ofstream("/output/runtime-parking-verdict.csv")<<"accepted,completed,closed_runtime_refusals,occupied_record_refusals,data_destruction_refusals,ended_object_refusals,source_calls,failures\n"<<parked_accepted<<','<<parked_completed<<','<<parking_closed<<','<<parking_busy<<','<<parking_data_blocks<<','<<parking_ended<<','<<calls<<','<<failures<<'\n';
#ifdef RT_PARKING_HANDOVER
 #ifdef RT_OWNER_REPLY_TEST
 owner_reply_finish();
 #endif
 parking_owner.finish();
#else
 if(parking_object)bpf_object__close(parking_object);
#endif
};
