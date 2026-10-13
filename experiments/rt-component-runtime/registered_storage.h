// SPDX-License-Identifier: GPL-2.0-only
// Observations/preparation only. Compiled C owns input, code and data lifetime.
std::ofstream registered_storage("/output/registered-storage.csv"),registered_storage_meta("/output/registered-storage-meta.csv");
registered_storage<<"trial,event,generation,binding,closed,storage_handle,reference0,state0,reference1,state1,result,source_calls,input_storage,execution_storage,dispatch_storage,scan_storage,complete_mm_storage\n";
registered_storage_meta<<"trial,event,storage_handle,map_id,storage_fd,live_map_id\n";
unsigned registered_storage_pending=0,registered_storage_stale=0,registered_storage_absent=0,registered_storage_resumed=0,registered_storage_ended=0;
ebpfos_u64 absent_acceptance=0,retained_client_ticket=0;
struct ebpfos_registered_arrival_entry absent_dispatch={};
auto registered_storage_record=[&](unsigned trial,const char *event,long long result){
 read();registered_storage<<trial<<','<<event<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.storage.handle;
 for(unsigned i=0;i<2;++i)registered_storage<<','<<data.registrations[i].reference.handle<<','<<data.registrations[i].reference.state;
 registered_storage<<','<<result<<','<<calls;
 auto hex=[&](const void *pointer,unsigned count){registered_storage<<',';static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned i=0;i<count;++i)registered_storage<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
 hex(&data.arrivals[0],sizeof(data.arrivals[0]));hex(&data.slots[0],sizeof(data.slots[0]));hex(&absent_dispatch,sizeof(absent_dispatch));hex(&data.data_scan,sizeof(data.data_scan));
 std::vector<unsigned char> mm;
 if(data.storage.handle){mm.resize(owned_extent);if(compiled){auto retained=owned[current];retained.fd=data.storage.fd;retained.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());}
 hex(mm.data(),mm.size());registered_storage<<'\n';registered_storage.flush();
 registered_storage_meta<<trial<<','<<event<<','<<data.storage.handle<<','<<data.storage.map_id<<','<<data.storage.fd<<','<<(data.storage.handle?map_id(data.storage.fd):0)<<'\n';registered_storage_meta.flush();
};
auto accept_without_code=[&](unsigned trial){
 expect(invoke(RT_REF_DATA_SCAN),0,"zero data scan before new absent-code input");auto old_zero=data.data_scan;
 absent_dispatch={};absent_acceptance=invoke(RT_REF_ARRIVAL_ACCEPT,0,30000+trial,2,trial+3);if((long long)absent_acceptance<=0)std::exit(28);++registered_accepted;
 auto waiting=data.arrivals[0];auto slot=data.slots[0];auto reference=data.storage;registered_storage_record(trial,"accepted_with_no_component_code",absent_acceptance);
 expect(invoke(RT_REF_REGISTERED_BEGIN,0,absent_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&absent_dispatch),-11,"absent registered target retains accepted object input");++registered_storage_absent;
 failures+=memcmp(&waiting,&data.arrivals[0],sizeof(waiting)) || memcmp(&slot,&data.slots[0],sizeof(slot));registered_storage_record(trial,"absent_dispatch_preserves_waiting_input",-11);
 data.data_scan=old_zero;write();expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-116,"scan before acceptance cannot destroy its object");++registered_storage_stale;
 failures+=memcmp(&reference,&data.storage,sizeof(reference)) || fcntl(reference.fd,F_GETFD)<0;registered_storage_record(trial,"old_zero_scan_refuses_destruction",-116);
 expect(invoke(RT_REF_DATA_SCAN),-16,"complete data scan sees waiting input with no frames");
 failures+=data.data_scan.executions.blockers || data.data_scan.pending!=1 || !data.data_scan.finished;
 expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-16,"waiting input keeps object alive after all code closes");++registered_storage_pending;
 failures+=memcmp(&waiting,&data.arrivals[0],sizeof(waiting)) || memcmp(&reference,&data.storage,sizeof(reference));registered_storage_record(trial,"waiting_input_blocks_data_destruction",-16);
#ifdef RT_VM_MANAGER_HANDOVER
 handover_absent_runtime(trial);
#endif
#ifdef RT_STORAGE_ROTATION
 rotate_absent_storage(trial);
#endif
};
auto preserve_absent_input=[&](unsigned trial,const char *event){
 failures+=data.arrivals[0].acceptance!=absent_acceptance || data.arrivals[0].operation!=30000+trial || data.arrivals[0].arguments.first!=2 || data.arrivals[0].arguments.second!=trial+3 || data.arrivals[0].claimant || data.arrivals[0].state!=EBPFOS_ARRIVAL_WAITING || data.slots[0].record.holders;
 registered_storage_record(trial,event,0);
#ifdef RT_RUNTIME_PARKING
 preserve_parked_input(trial,event);
#endif
};
auto resume_absent_input=[&](unsigned trial){
 auto ticket=invoke(RT_REF_REGISTERED_BEGIN,0,absent_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&absent_dispatch);if(ticket<=0)std::exit(28);
 failures+=absent_dispatch.selection.target!=rt_reference_program(&data,current)->handle || absent_dispatch.selection.registration!=data.domain.binding.incarnation || data.arrivals[0].claimant!=(ebpfos_u64)ticket || data.slots[0].incarnation!=(ebpfos_u64)ticket;registered_storage_record(trial,"registered_input_selects_reactivated_code",ticket);
 expect(invoke(RT_REF_CHANGE,0,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute registered input over retained object");
 rt_reference_call input={};input.flags=data.arrivals[0].arguments.first;input.pages=data.arrivals[0].arguments.second;input.retain=1;
 expect(call(current,input),0,"original source commits absent-code accepted input once");expected_accounting.total+=input.pages;expected_accounting.data+=input.pages;output("registered_absent_input",trial,current,input);registered_storage_record(trial,"accepted_source_returned_over_same_object",0);
 expect(invoke(RT_REF_REGISTERED_COMPLETE,0,ticket),0,"finish registered input after compatible code returns");++registered_completed;++registered_storage_resumed;registered_storage_record(trial,"absent_input_completed_once",0);
#ifdef RT_RUNTIME_PARKING
 resume_parked_input(trial);
#endif
};
auto hold_final_client=[&](){
 absent_dispatch={};absent_acceptance=invoke(RT_REF_ARRIVAL_ACCEPT,0,40000,2,1);if((long long)absent_acceptance<=0)std::exit(28);++registered_accepted;
 retained_client_ticket=invoke(RT_REF_REGISTERED_BEGIN,0,absent_acceptance,0,EBPFOS_TASK_SEGMENT,&absent_dispatch);if((long long)retained_client_ticket<=0)std::exit(28);
 expect(invoke(RT_REF_CHANGE,0,retained_client_ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"execute final client input");rt_reference_call input={};input.flags=2;input.pages=1;input.retain=1;
 expect(call(current,input),0,"source returns before final client acknowledgement");++expected_accounting.total;++expected_accounting.data;output("registered_pending_client",8,current,input);
 expect(invoke(RT_REF_CHANGE,0,retained_client_ticket,EBPFOS_EXECUTING,0),0,"release actual returned source frame before client acknowledgement");
 registered_storage_record(8,"claimed_client_input_without_source_frame",0);
};
auto complete_final_client=[&](){
 auto reference=data.storage;auto claimed=data.arrivals[0];
 expect(invoke(RT_REF_DATA_SCAN),-16,"claimed client input keeps data after final code removal");
 failures+=data.data_scan.executions.blockers || data.data_scan.pending!=1;
 expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-16,"client input refuses final object destruction");++registered_storage_pending;
 failures+=memcmp(&claimed,&data.arrivals[0],sizeof(claimed)) || memcmp(&reference,&data.storage,sizeof(reference));registered_storage_record(8,"client_input_blocks_destruction_without_frames",-16);
 // The returned execution frame and still-owned client input have separate lifetimes.
 expect(invoke(RT_REF_ARRIVAL_COMPLETE,0,retained_client_ticket),0,"acknowledge final owned client input without replaying source");++registered_completed;registered_storage_record(8,"final_client_completed_once",0);
 expect(invoke(RT_REF_DATA_SCAN),0,"fresh complete scan after all client inputs finish");registered_storage_record(8,"complete_zero_data_scan",0);
 expect(invoke(RT_REF_ARRIVAL_COMPLETE,0,retained_client_ticket),-114,"duplicate client finish cannot repeat source work");
 expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-116,"delayed finish invalidates saved zero scan");++registered_storage_stale;registered_storage_record(8,"stale_zero_after_delayed_finish",-116);
 expect(invoke(RT_REF_DATA_SCAN),0,"refresh complete data scan");
#ifdef RT_PARKING_REMOVAL
 removal_races();
#else
 expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),0,"end object lifetime after complete input and frame drain");++storage_releases;
#endif
 registered_storage_record(8,"object_lifetime_ended_after_all_inputs",0);
};
