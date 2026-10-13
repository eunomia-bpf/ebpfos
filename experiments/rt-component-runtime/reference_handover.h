// SPDX-License-Identifier: GPL-2.0-only
// Observe source ownership while an independent compiled C owner replaces
// the actual reference-management program, including its entire dependency graph.
std::ofstream reference_handover("/output/reference-handover.csv"),reference_handover_meta("/output/reference-handover-meta.csv");
reference_handover<<"trial,event,runtime_variant,source_binding,source_closed,storage_handle,source_calls,input_storage,execution_storage,complete_mm_storage\n";
reference_handover_meta<<"trial,event,runtime_variant,state_map_id,storage_map_id,storage_fd\n";
unsigned reference_runtime_switches=0;
auto handover_absent_runtime=[&](unsigned trial){
 auto input=data.arrivals[0];auto slot=data.slots[0];auto reference=data.storage;
 std::vector<unsigned char> before(owned_extent);if(compiled){auto blob=owned[current];blob.fd=reference.fd;blob.read(before.data(),before.size());}else rt_vm_reference_snapshot(before.data());
 auto record=[&](const char *event){
  read();std::vector<unsigned char> mm(owned_extent);if(compiled){auto blob=owned[current];blob.fd=data.storage.fd;blob.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());
  failures+=memcmp(&input,&data.arrivals[0],sizeof(input)) || memcmp(&slot,&data.slots[0],sizeof(slot)) || memcmp(&reference,&data.storage,sizeof(reference)) || mm!=before || data.domain.binding.code_version || !data.domain.binding.closed;
  reference_handover<<trial<<','<<event<<','<<runtime.current+1<<','<<data.domain.binding.code_version<<','<<data.domain.binding.closed<<','<<data.storage.handle<<','<<calls;
  auto hex=[&](const void *pointer,unsigned count){reference_handover<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)reference_handover<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  hex(&data.arrivals[0],sizeof(data.arrivals[0]));hex(&data.slots[0],sizeof(data.slots[0]));hex(mm.data(),mm.size());reference_handover<<'\n';reference_handover.flush();
  reference_handover_meta<<trial<<','<<event<<','<<runtime.current+1<<','<<(compiled?map_id(manager_memory.fd):0)<<','<<map_id(data.storage.fd)<<','<<data.storage.fd<<'\n';reference_handover_meta.flush();
 };
 record("waiting_input_before_runtime_preparation");unsigned next=runtime.current^1;
 auto start=std::chrono::steady_clock::now();runtime.prepare(trial,next);
 auto prepared_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();record("new_runtime_prepared_over_same_state");
 #ifdef RT_OWNER_REPLY_TEST
 test_runtime_owner_reply(trial);
 #endif
 #ifdef RT_RUNTIME_PARKING
 runtime.held(trial,next,[&](){accept_parked_input(trial);});
#else
 runtime.held(trial,next);
#endif
 record("held_runtime_drained_without_source_replay");
 runtime.publish(trial,next,prepared_ns);
 if(compiled){manager_object=runtime.object();manager_fd=runtime.fd();manager_memory.locate(manager_object,runtime.map(0),".bss","rt_reference_data",sizeof(data));}
 ++reference_runtime_switches;record("old_runtime_closed_waiting_object_retained");
#ifdef RT_RUNTIME_PARKING
 preserve_parked_input(trial,"new_runtime_preserves_parked_input");
 expect(invoke(RT_REF_DATA_SCAN),-16,"waiting and parked inputs retain data with source code absent");
 failures+=data.data_scan.pending!=2 || data.data_scan.executions.blockers;
 expect(invoke(RT_REF_DATA_REMOVE,0,data.storage.handle),-16,"both input holders forbid absent-code data destruction");++parking_data_blocks;parking_record(trial,"complete_absent_scan_counts_both_inputs",-16);
#endif
};
