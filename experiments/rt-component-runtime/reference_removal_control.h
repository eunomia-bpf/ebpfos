// SPDX-License-Identifier: GPL-2.0-only
// Test two actual writer orders on distinct KVM CPUs. Policy stays in C.
Blob storage_hold_memory;
if(compiled)storage_hold_memory.locate(parking_object,bpf_object__find_map_by_name(parking_object,".data.storage.hold"),".data.storage.hold","rt_storage_hold",sizeof(rt_storage_hold));
std::ofstream removal_states("/output/removal-race.csv"),removal_times("/output/removal-race-timings.csv");
removal_states<<"event,generation,binding,closed,storage_handle,pending,frames,result,source_calls,input,execution,complete_mm_storage\n";
removal_times<<"order,held_ns\n";
auto removal_record=[&](const char *event,long long result){
 read();removal_states<<event<<','<<data.domain.inventory.generation<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.storage.handle<<','<<data.data_scan.pending<<','<<data.data_scan.executions.blockers<<','<<result<<','<<calls;
 auto hex=[&](const void *pointer,unsigned count){removal_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)removal_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
 hex(&data.arrivals[1],sizeof(data.arrivals[1]));hex(&data.slots[1],sizeof(data.slots[1]));
 std::vector<unsigned char> mm;if(data.storage.handle){mm.resize(owned_extent);if(compiled){auto blob=owned[current];blob.fd=data.storage.fd;blob.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());}hex(mm.data(),mm.size());removal_states<<'\n';removal_states.flush();
};
auto storage_hold_read=[&](){struct rt_storage_hold value={};if(compiled)storage_hold_memory.read(&value,sizeof(value));else{
 value.armed=__sync_val_compare_and_swap(&native_storage_hold.armed,0,0);value.entered=__sync_val_compare_and_swap(&native_storage_hold.entered,0,0);value.stop=__sync_val_compare_and_swap(&native_storage_hold.stop,0,0);value.timed_out=__sync_val_compare_and_swap(&native_storage_hold.timed_out,0,0);}return value;};
auto storage_hold_arm=[&](unsigned op){struct rt_storage_hold value={op,0,0,0};if(compiled)storage_hold_memory.write(&value,sizeof(value));else{native_storage_hold.entered=0;native_storage_hold.stop=0;native_storage_hold.timed_out=0;__sync_lock_test_and_set(&native_storage_hold.armed,op);}};
auto storage_hold_release=[&](){if(compiled){auto value=storage_hold_read();value.stop=1;storage_hold_memory.write(&value,sizeof(value));}else __sync_lock_test_and_set(&native_storage_hold.stop,1);};
auto storage_hold_wait=[&](){auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);while(!storage_hold_read().entered){if(std::chrono::steady_clock::now()>deadline)std::exit(30);std::this_thread::yield();}};
auto removal_races=[&](){
 cpu_set_t previous_mask,main_mask;if(pthread_getaffinity_np(pthread_self(),sizeof(previous_mask),&previous_mask))std::exit(30);CPU_ZERO(&main_mask);CPU_SET(1,&main_mask);if(pthread_setaffinity_np(pthread_self(),sizeof(main_mask),&main_mask))std::exit(30);
 auto reference=data.storage;auto completed=data.arrivals[1];auto returned=data.slots[1];removal_record("complete_zero_before_acceptance",0);
 storage_hold_arm(1);long long accepted=0;auto started=std::chrono::steady_clock::now();
 std::thread incoming([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(30);accepted=park_raw(1,62000,2,5);});
 storage_hold_wait();expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-11,"acceptance owns data writer before removal");
 failures+=memcmp(&completed,&data.arrivals[1],sizeof(completed)) || memcmp(&returned,&data.slots[1],sizeof(returned)) || data.storage.handle!=reference.handle || !(data.domain.inventory.generation&1);removal_record("held_acceptance_refuses_concurrent_removal",-11);
 storage_hold_release();incoming.join();read();failures+=storage_hold_read().timed_out;if(accepted<=0)std::exit(30);++registered_accepted;removal_record("acceptance_commits_before_removal",accepted);
 removal_times<<"acceptance_first,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';
 auto waiting=data.arrivals[1];std::vector<unsigned char> conserved_mm(owned_extent);if(compiled){auto blob=owned[current];blob.fd=data.storage.fd;blob.read(conserved_mm.data(),conserved_mm.size());}else rt_vm_reference_snapshot(conserved_mm.data());expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-116,"acceptance invalidates preceding zero scan");removal_record("pre_acceptance_zero_scan_is_stale",-116);
 expect(invoke(RT_REF_DATA_SCAN),-16,"fresh scan counts incoming operation");expect(invoke(RT_REF_DATA_REMOVE,0,reference.handle),-16,"accepted operation keeps object alive");removal_record("accepted_operation_blocks_destruction",-16);
 // Reload original source over the same object and finish the accepted work.
 load(current,3-variants[current],17);failures+=owned_snapshot(current)!=conserved_mm || memcmp(&waiting,&data.arrivals[1],sizeof(waiting));
 expect(invoke(RT_REF_LEDGER_PREPARE,current),0,"prepare source for racing accepted input");expect(invoke(RT_REF_SELECT,current),0,"select source for racing accepted input");expect(invoke(RT_REF_SCAN_ABSENT),0,"drain absent source graph");expect(invoke(RT_REF_ACTIVATE,current),0,"republish original source over retained object");++publications;++reactivations;
 struct ebpfos_registered_arrival_entry selected={};auto ticket=invoke(RT_REF_REGISTERED_BEGIN,1,accepted,0,EBPFOS_TASK_SEGMENT,&selected);if(ticket<=0)std::exit(30);
 expect(invoke(RT_REF_CHANGE,1,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"start racing accepted operation");rt_reference_call input={};input.flags=2;input.pages=5;input.retain=1;
 expect(call(current,input),0,"original source finishes racing accepted operation once");expected_accounting.total+=5;expected_accounting.data+=5;output("removal_race_input",8,current,input);
 expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),0,"complete racing input after source return");++registered_completed;removal_record("accepted_source_completed_once",0);
 expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),-114,"duplicate racing completion refuses");removal_record("duplicate_completion_preserves_completed_effect",-114);
 auto handle=rt_reference_program(&data,current)->handle;int fd=fds[current];expect(invoke(RT_REF_CLOSE),0,"close reactivated source");expect(invoke(RT_REF_SCAN,0,handle),0,"drain reactivated source");expect(invoke(RT_REF_REMOVE,current,handle),0,"remove reactivated source and effects");++closed;++removed_ledgers;failures+=fcntl(fd,F_GETFD)>=0;bpf_object__close(objects[current]);objects[current]=nullptr;
 expect(invoke(RT_REF_DATA_SCAN),0,"fresh complete zero scan after racing input finishes");removal_record("complete_zero_after_racing_source_removal",0);
 completed=data.arrivals[1];returned=data.slots[1];storage_hold_arm(2);long long removed=0;started=std::chrono::steady_clock::now();
 std::thread remover([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(30);removed=invoke(RT_REF_DATA_REMOVE,0,reference.handle);});
 storage_hold_wait();expect(park_raw(1,62001,2,7),-11,"removal owns data writer before acceptance");read();failures+=memcmp(&completed,&data.arrivals[1],sizeof(completed)) || memcmp(&returned,&data.slots[1],sizeof(returned)) || !(data.domain.inventory.generation&1);removal_record("held_removal_refuses_concurrent_acceptance",-11);
 storage_hold_release();remover.join();read();expect(removed,0,"remove fully drained object");++storage_releases;failures+=storage_hold_read().timed_out || data.storage.handle || fcntl(reference.fd,F_GETFD)>=0;removal_record("removal_commits_before_acceptance",0);
 removal_times<<"removal_first,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';removal_times.flush();
 expect(park(1,62001,2,7),-19,"retry after removal refuses ended object");failures+=memcmp(&completed,&data.arrivals[1],sizeof(completed)) || memcmp(&returned,&data.slots[1],sizeof(returned));removal_record("retry_refuses_ended_object_without_input_change",-19);
 std::ofstream("/output/removal-race-verdict.csv")<<"writer_orders,writer_refusals,accepted,completed,stale_scans,pending_destruction_refusals,ended_acceptance_refusals,source_calls,failures\n2,2,1,1,1,1,1,"<<calls<<','<<failures<<'\n';
 std::ofstream("/output/effect-verdict.csv")<<"partial_rollbacks,removed_ledgers,inverse_refusals,failures\n"<<rollbacks<<','<<removed_ledgers<<','<<inverse_refusals<<','<<failures<<'\n';
 if(pthread_setaffinity_np(pthread_self(),sizeof(previous_mask),&previous_mask))std::exit(30);
};
