// SPDX-License-Identifier: GPL-2.0-only
// KVM observations of the compiled admission, migration and removal APIs.
// Included inside the controller so preparation uses its live object handles.
{
 std::ofstream handoff("/output/registered-handoff.csv"),handoff_times("/output/registered-handoff-timings.csv");
 handoff<<"trial,workload_iteration,workload_pages,event,binding,binding_incarnation,closed,generation,old_handle,new_handle,old_variant,new_variant,result,source_calls,input_storage,execution_storage,selection_storage,registry_storage,transaction_storage,old_storage,new_storage\n";
 handoff_times<<"trial,load_ns,pending_boundary_ns,defer_ns,copy_abort_ns,rollback_ns,publication_ns,redispatch_ns,source_ns,retirement_ns,waiting_ns\n";
 unsigned handoff_completed=0,handoff_refusals=0,handoff_rollbacks=0,handoff_cancellations=0,handoff_inverse_refusals=0;
 for(unsigned trial=8;trial<10;++trial){
  const unsigned candidate=current^1,old_variant=variants[current],new_variant=3-old_variant;
  const auto old_handle=rt_reference_program(&data,current)->handle;const int old_fd=fds[current];
  auto loaded_ns=load(candidate,new_variant,trial+1);const auto new_handle=rt_reference_program(&data,candidate)->handle;
  unsigned workload_iteration=0,workload_pages=0;if(scanf("%u %u",&workload_iteration,&workload_pages)!=2 || workload_iteration!=trial+121 || workload_pages!=workload_iteration%7+1)std::exit(26);
  auto record=[&](const char *event,long long result){
   read();handoff<<trial<<','<<workload_iteration<<','<<workload_pages<<','<<event<<','<<data.domain.binding.code_version<<','<<data.domain.binding.incarnation<<','<<data.domain.binding.closed<<','<<data.domain.inventory.generation<<','<<old_handle<<','<<new_handle<<','<<old_variant<<','<<new_variant<<','<<result<<','<<calls;
   auto hex=[&](const void *pointer,unsigned count){handoff<<',';static const char digits[]="0123456789abcdef";auto *bytes=(const unsigned char *)pointer;for(unsigned i=0;i<count;++i)handoff<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
   hex(&data.arrivals[1],sizeof(data.arrivals[1]));hex(&data.slots[1],sizeof(data.slots[1]));hex(&queued_dispatch,sizeof(queued_dispatch));hex(rt_reference_registry(&data),sizeof(ebpfos_effect_registry));hex(&data.migration.transaction,sizeof(data.migration.transaction));
   for(unsigned variant=1;variant<=2;++variant){auto bytes=storage(variant);hex(bytes.data(),bytes.size());}handoff<<'\n';handoff.flush();
  };
  auto elapsed=[&](std::chrono::steady_clock::time_point start){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();};
  queued_dispatch={};queued_acceptance=invoke(RT_REF_ARRIVAL_ACCEPT,1,12000+trial,workload_pages*8,workload_pages*8+8);
  if((long long)queued_acceptance<=0)std::exit(26);++registered_accepted;record("accepted_in_old_layout",queued_acceptance);
  auto start=std::chrono::steady_clock::now();auto old_ticket=invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&queued_dispatch);auto boundary_ns=elapsed(start);
  if(old_ticket<=0)std::exit(26);
  failures+=queued_dispatch.selection.target!=old_handle || data.arrivals[1].claimant!=(ebpfos_u64)old_ticket || data.slots[1].incarnation!=(ebpfos_u64)old_ticket;
  record("old_target_reserved_before_close",old_ticket);
  auto retained_input=data.arrivals[1];auto retained_slot=data.slots[1];auto old_bytes=storage(old_variant);auto registry=*rt_reference_registry(&data);
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare deferred-input replacement");expect(invoke(RT_REF_CLOSE),0,"close old layout with accepted entry pending");
  expect(invoke(RT_REF_SCAN,0,old_handle),-16,"pending accepted input blocks old-layout drain");++handoff_refusals;record("old_pending_blocks_drain",-16);
  expect(invoke(RT_REF_SELECT,candidate),0,"select complete private layout-user set");expect(invoke(RT_REF_PUBLISH,candidate),-16,"old pending input prevents layout migration");++handoff_refusals;
  failures+=memcmp(&retained_input,&data.arrivals[1],sizeof(retained_input)) || memcmp(&retained_slot,&data.slots[1],sizeof(retained_slot)) || storage(old_variant)!=old_bytes;
  record("old_pending_blocks_migration",-16);
  auto waiting_start=std::chrono::steady_clock::now();expect(invoke(RT_REF_REGISTERED_DEFER,1,old_ticket),0,"relinquish old target before layout migration");auto defer_ns=elapsed(waiting_start);++registered_deferred;
  auto waiting=retained_input;waiting.claimant=0;waiting.state=EBPFOS_ARRIVAL_WAITING;queued_dispatch={};
  failures+=memcmp(&waiting,&data.arrivals[1],sizeof(waiting)) || data.slots[1].record.holders || data.slots[1].record.code_version;
  record("input_waiting_without_old_target",0);
  auto preserved=[&](const char *event,long long result){failures+=memcmp(&waiting,&data.arrivals[1],sizeof(waiting)) || data.slots[1].record.holders || data.slots[1].record.code_version || queued_dispatch.selection.target;record(event,result);};
  expect(invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT),-11,"closed layout retains waiting input");++handoff_refusals;preserved("closed_dispatch_preserves_waiting_input",-11);
  expect(invoke(RT_REF_SCAN,0,old_handle),0,"deferred scalar input permits full private-user drain");
  start=std::chrono::steady_clock::now();auto cancel=invoke(RT_REF_PUBLISH,candidate);if(cancel<=0)std::exit(26);
  expect(invoke(RT_REF_MIG_COPY,candidate,cancel),0,"copy current state with input parked");preserved("waiting_during_generated_copy",0);
  expect(invoke(RT_REF_MIG_ABORT,candidate,cancel),-5,"cancel copied layout before publication");auto cancel_ns=elapsed(start);++handoff_cancellations;++cancelled_copies;
  failures+=storage(old_variant)!=old_bytes || memcmp(&registry,rt_reference_registry(&data),sizeof(registry)) || data.domain.binding.code_version!=old_handle || !alive(old_fd) || !alive(fds[candidate]);preserved("waiting_survives_copy_cancellation",-5);
  if(old_variant==2){
   expect(invoke(RT_REF_MIG_PREFIX),0,"make current extension unrepresentable");auto unsupported=storage(2);
   expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare inverse-refusal trial");expect(invoke(RT_REF_SCAN,0,old_handle),0,"drain before unsupported inverse");
   auto inverse=invoke(RT_REF_PUBLISH,candidate);if(inverse<=0)std::exit(26);
   expect(invoke(RT_REF_MIG_COPY,candidate,inverse),-34,"generated inverse rejects information loss");expect(invoke(RT_REF_MIG_ABORT,candidate,inverse,34),-34,"retain unsupported inverse error");++handoff_inverse_refusals;++reverse_refusals;
   failures+=storage(2)!=unsupported || data.domain.binding.code_version!=old_handle || memcmp(&registry,rt_reference_registry(&data),sizeof(registry));preserved("waiting_survives_inverse_refusal",-34);
   expect(invoke(RT_REF_MIG_PREFIX),0,"restore supported extension");failures+=storage(old_variant)!=old_bytes;
  }
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare registration rollback trial");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh drain before rollback trial");expect(invoke(RT_REF_LEDGER_DAMAGE,candidate),0,"fault second registration predecessor");
  start=std::chrono::steady_clock::now();auto rollback=invoke(RT_REF_PUBLISH,candidate);if(rollback<=0)std::exit(26);
  expect(invoke(RT_REF_MIG_COPY,candidate,rollback),0,"copy before failed registration publication");expect(invoke(RT_REF_MIG_PUBLISH,candidate,rollback),-116,"roll back partial registrations and layout");auto rollback_ns=elapsed(start);++handoff_rollbacks;++rollbacks;
  failures+=storage(old_variant)!=old_bytes || memcmp(&registry,rt_reference_registry(&data),sizeof(registry)) || data.domain.binding.code_version!=old_handle || !alive(fds[candidate]);preserved("waiting_survives_registration_rollback",-116);
  expect(invoke(RT_REF_LEDGER_PREPARE,candidate),0,"prepare final deferred-input publication");expect(invoke(RT_REF_SCAN,0,old_handle),0,"fresh complete drain after rollback");
  start=std::chrono::steady_clock::now();auto publish=invoke(RT_REF_PUBLISH,candidate);if(publish<=0)std::exit(26);
  expect(invoke(RT_REF_MIG_COPY,candidate,publish),0,"migrate all private state users");expect(invoke(RT_REF_MIG_PUBLISH,candidate,publish),0,"publish code layout and registrations in one epoch");auto publication_ns=elapsed(start);++publications;
  failures+=data.domain.binding.code_version!=new_handle || data.domain.binding.closed || storage(old_variant)!=old_bytes;preserved("waiting_survives_new_layout_publication",0);
  start=std::chrono::steady_clock::now();auto ticket=invoke(RT_REF_REGISTERED_BEGIN,1,queued_acceptance,trial%2,EBPFOS_TASK_SEGMENT,&queued_dispatch);auto redispatch_ns=elapsed(start);auto waiting_ns=elapsed(waiting_start);if(ticket<=old_ticket)std::exit(26);
  failures+=data.arrivals[1].claimant!=(ebpfos_u64)ticket || data.arrivals[1].acceptance!=queued_acceptance || queued_dispatch.selection.target!=new_handle || queued_dispatch.selection.registration!=data.domain.binding.incarnation || data.slots[1].record.code_version!=new_handle;record("same_input_selects_new_layout_target",ticket);
  auto fresh_input=data.arrivals[1];auto fresh_slot=data.slots[1];expect(invoke(RT_REF_REGISTERED_COMPLETE,1,old_ticket),-116,"old layout owner cannot complete migrated input");++handoff_refusals;
  failures+=memcmp(&fresh_input,&data.arrivals[1],sizeof(fresh_input)) || memcmp(&fresh_slot,&data.slots[1],sizeof(fresh_slot));record("old_completion_preserves_new_owner",-116);
  expect(invoke(RT_REF_SCAN,0,old_handle),0,"new pending entry permits old-version retirement");start=std::chrono::steady_clock::now();expect(invoke(RT_REF_RELEASE,current,old_handle),0,"remove old registrations and program while input pins new version");auto retirement_ns=elapsed(start);++closed;++removed_ledgers;
  failures+=fcntl(old_fd,F_GETFD)>=0 || memcmp(&fresh_input,&data.arrivals[1],sizeof(fresh_input)) || memcmp(&fresh_slot,&data.slots[1],sizeof(fresh_slot));bpf_object__close(objects[current]);objects[current]=nullptr;record("old_program_removed_before_new_source",0);
  for(unsigned i=0;i<2;++i){auto &cell=rt_reference_registry(&data)->cells[i];failures+=cell.owner!=new_handle || cell.target!=new_handle || cell.incarnation!=data.domain.binding.incarnation;}
  expect(invoke(RT_REF_CHANGE,1,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"start freshly selected source version");
  rt_reference_call input={};input.start=data.arrivals[1].arguments.first;input.end=data.arrivals[1].arguments.second;
  start=std::chrono::steady_clock::now();expect(call(candidate,input),0,"execute accepted original Linux input once in new layout");auto source_ns=elapsed(start);output("registered_layout_handoff",trial,candidate,input);++registered_calls;failures+=storage(old_variant)!=old_bytes;record("source_returns_once_in_new_layout",0);
  expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),0,"complete migrated registered input and execution together");++registered_completed;++handoff_completed;record("migrated_input_completed_once",0);
  auto done_input=data.arrivals[1];auto done_slot=data.slots[1];expect(invoke(RT_REF_REGISTERED_COMPLETE,1,ticket),-114,"duplicate migrated completion refuses without another effect");++handoff_refusals;
  failures+=memcmp(&done_input,&data.arrivals[1],sizeof(done_input)) || memcmp(&done_slot,&data.slots[1],sizeof(done_slot));record("duplicate_migrated_completion_refused",-114);
  handoff_times<<trial<<','<<loaded_ns<<','<<boundary_ns<<','<<defer_ns<<','<<cancel_ns<<','<<rollback_ns<<','<<publication_ns<<','<<redispatch_ns<<','<<source_ns<<','<<retirement_ns<<','<<waiting_ns<<'\n';handoff_times.flush();current=candidate;std::ofstream("/ack")<<workload_iteration;
 }
 std::ofstream("/output/registered-handoff-verdict.csv")<<"completed,refusals,cancellations,registration_rollbacks,inverse_refusals,source_calls,failures\n"<<handoff_completed<<','<<handoff_refusals<<','<<handoff_cancellations<<','<<handoff_rollbacks<<','<<handoff_inverse_refusals<<','<<calls<<','<<failures<<'\n';
}
