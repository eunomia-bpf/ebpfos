// SPDX-License-Identifier: GPL-2.0-only
// Observations and fault inputs; compiled C owns the closed migration epoch.
  auto registry_before=data.registry;
  auto poison_target=[&](){if(next){struct rt_wheel_record_v2 target;memset(&target,0xa5,sizeof(target));if(compiled)owned[1].write(&target,sizeof(target));else native_wheel_layout_new=target;}else{struct rt_wheel_record target;memset(&target,0x5a,sizeof(target));if(compiled)owned[0].write(&target,sizeof(target));else native_wheel_layout_old=target;}};
  auto begin=[&](){auto token=invoke(RT_RUNTIME_MIG_BEGIN,next,0,1);if(token<=0)std::exit(10);return (ebpfos_u64)token;};
  auto copy=[&](ebpfos_u64 token){auto before=value();auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),0,"generated typed object copy");auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();auto after=value();failures+=memcmp(&before,&after,sizeof(before));auto a=old_value();auto z=new_value();failures+=a.bucket_expiry!=z.bucket_expiry || a.index!=z.index || z.reserved;return elapsed;};
  auto unchanged_inactive=[&](const rt_wheel_record &a,const rt_wheel_record_v2 &z){auto aa=old_value();auto zz=new_value();failures+=memcmp(&a,&aa,sizeof(a)) || memcmp(&z,&zz,sizeof(z));};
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
  expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old layout resumes after cancellation");rt_wheel_request resumed={};resumed.clock=request.clock;resumed.expires=resumed.clock+64+trial;auto resumed_ticket=enter(trial,1);call(resumed);leave(trial,1,resumed_ticket);output(3000+trial,trial,resumed);state=value();observe(trial,"cancel_old_updated");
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
