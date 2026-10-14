// SPDX-License-Identifier: GPL-2.0-only
// Prepared-candidate cancellation observations; compiled C owns every transition.
#ifndef RT_PREPARED_ABORT_REQUEST
#define RT_PREPARED_ABORT_REQUEST rt_time_request
#endif
unsigned prepared_aborts=0,abort_reopens=0;
ebpfos_u64 discarded_handle=0,aborted_old_handle=0;
std::ofstream abort_states("/output/prepared-aborts.csv"),abort_times("/output/prepared-abort-timings.csv");
abort_states<<"trial,event,result,binding,closed,old_handle,candidate_handle,candidate_state,discarded_handle,holder0,holder1,input_storage,execution0_storage,execution1_storage,old_storage,new_storage,complete_control_state\n";
abort_times<<"trial,discard_ns,reopen_ns\n";
auto abort_observe=[&](unsigned trial,const char *event,long long result,unsigned next){
 read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;auto a=old_value();auto b=new_value();
 abort_states<<trial<<','<<event<<','<<result<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<aborted_old_handle<<','<<data.references[next].handle<<','<<data.references[next].state<<','<<discarded_handle<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<','<<hex(&data.arrivals[1],sizeof(data.arrivals[1]))<<','<<hex(&data.slots[0],sizeof(data.slots[0]))<<','<<hex(&data.slots[1],sizeof(data.slots[1]))<<','<<hex(&a,sizeof(a))<<','<<hex(&b,sizeof(b))<<','<<hex(&normalized,offsetof(struct rt_runtime_owner,description))<<'\n';abort_states.flush();
};
auto abort_prepared=[&](unsigned trial,unsigned next){
 read();aborted_old_handle=data.references[current].handle;discarded_handle=data.references[next].handle;
 auto registry=data.registry;auto old_reference=data.references[current];auto old_slot=data.slots[0];auto a=old_value();auto b=new_value();int candidate_fd=data.references[next].fd;
 auto preserved=[&](){read();auto x=old_value();auto y=new_value();failures+=memcmp(&registry,&data.registry,sizeof(registry)) || memcmp(&old_reference,&data.references[current],sizeof(old_reference)) || memcmp(&old_slot,&data.slots[0],sizeof(old_slot)) || memcmp(&a,&x,sizeof(a)) || memcmp(&b,&y,sizeof(b));};
 abort_observe(trial,"prepared_candidate_before_abort",0,next);
 data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"aborted layout candidate refuses typed linking");++refusals;preserved();abort_observe(trial,"candidate_layout_refused",-EPROTO,next);
 expect(invoke(RT_RUNTIME_REOPEN,0,~0ULL),-ESTALE,"abort cannot reopen a different version");++refusals;preserved();abort_observe(trial,"wrong_reopen_refused",-ESTALE,next);
 auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,next,discarded_handle),0,"discard unpublished layout candidate while old call runs");auto discard_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++closes;++prepared_aborts;preserved();abort_observe(trial,"candidate_closed_old_call_retained",0,next);
 RT_PREPARED_ABORT_REQUEST request={};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);expect(bpf_prog_test_run_opts(candidate_fd,&run),-EBADF,"discarded code cannot execute");++refusals;
 expect(invoke(RT_RUNTIME_RELEASE,next,discarded_handle),-ESTALE,"discarded candidate cannot close again");++refusals;
 expect(invoke(RT_RUNTIME_RELEASE,current,discarded_handle),-ESTALE,"discarded handle cannot close old code");++refusals;preserved();abort_observe(trial,"discarded_execution_and_release_refused",-ESTALE,next);
 started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_REOPEN,0,aborted_old_handle),0,"abort reopens old entries with old call active");auto reopen_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++abort_reopens;preserved();preserve_pending(trial,"prepared_abort_reopens_old_entry");abort_observe(trial,"old_entry_reopened_with_active_call",0,next);
 expect(invoke(RT_RUNTIME_REOPEN,0,aborted_old_handle),-EALREADY,"duplicate prepared abort reopen refuses");++refusals;
 auto ticket=invoke(RT_RUNTIME_ARR_BEGIN,1,acceptance,0,0,&dispatch_transport);if(ticket<=0)std::exit(11);
 failures+=dispatch_transport.dispatch.selection.target!=aborted_old_handle || data.slots[1].record.holders!=EBPFOS_PENDING_ENTRY ||
#ifdef RT_OWNER_ARRIVAL_TRIPLET
  data.arrivals[1].base.claimant!=(ebpfos_u64)ticket;
#else
  data.arrivals[1].claimant!=(ebpfos_u64)ticket;
#endif
 preserved();abort_observe(trial,"accepted_input_reserves_reopened_old_entry",ticket,next);
 expect(invoke(RT_RUNTIME_GATE),0,"close reopened entries before fresh replacement");expect(invoke(RT_RUNTIME_SCAN,0,aborted_old_handle),-EBUSY,"active call and pending input block drain");++refusals;
 expect(invoke(RT_RUNTIME_RELEASE,current,aborted_old_handle),-EBUSY,"abort retains old executable holders");++refusals;preserved();abort_observe(trial,"both_old_holders_block_retirement",-EBUSY,next);
 expect(invoke(RT_RUNTIME_ARR_DEFER,1,ticket),0,"unexecuted abort input relinquishes old selection");++deferred_inputs;dispatch_transport={};preserve_pending(trial,"prepared_abort_defers_input_without_replay");
 auto input=data.arrivals[1];auto pending=data.slots[1];expect(invoke(RT_RUNTIME_ARR_DEFER,1,ticket),-ESTALE,"aborted pending claim cannot defer twice");++refusals;failures+=memcmp(&input,&data.arrivals[1],sizeof(input)) || memcmp(&pending,&data.slots[1],sizeof(pending));preserved();abort_observe(trial,"aborted_pending_claim_cleared",0,next);
 bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[current].fd,&info,&size))std::exit(6);
 bpf_object__close(objects[next]);objects[next]=nullptr;
 abort_times<<trial<<','<<discard_ns<<','<<reopen_ns<<'\n';abort_times.flush();
};
auto refuse_discarded_handle=[&](unsigned trial,unsigned next){
 read();auto before=data;expect(invoke(RT_RUNTIME_RELEASE,next,discarded_handle),-ESTALE,"discarded handle cannot close fresh candidate");++refusals;
 failures+=memcmp(&before,&data,offsetof(struct rt_runtime_owner,description));preserve_pending(trial,"fresh_candidate_keeps_aborted_input");abort_observe(trial,"discarded_handle_refuses_fresh_candidate",-ESTALE,next);
};
auto refuse_old_reopen=[&](unsigned trial){
 read();auto registry=data.registry;auto binding=data.binding;auto input=data.arrivals[1];auto a=old_value();auto b=new_value();
 expect(invoke(RT_RUNTIME_REOPEN,0,aborted_old_handle),-ESTALE,"delayed abort cannot reopen retired entry");++refusals;
 auto x=old_value();auto y=new_value();failures+=memcmp(&registry,&data.registry,sizeof(registry)) || memcmp(&binding,&data.binding,sizeof(binding)) || memcmp(&input,&data.arrivals[1],sizeof(input)) || memcmp(&a,&x,sizeof(a)) || memcmp(&b,&y,sizeof(b));abort_observe(trial,"delayed_abort_preserves_published_layout",-ESTALE,current);
};
