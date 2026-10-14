// SPDX-License-Identifier: GPL-2.0-only
// Observations and fault inputs; compiled C owns the closed migration epoch.
  auto registry_before=data.registry;
#ifdef RT_BINPRM_OBJECTS
  auto poison_target=[&](){for(unsigned object=0;object<3;++object){if(next){rt_binprm_record_v2 r;memset(&r,0xa5,sizeof(r));put_new(object,r);}else{rt_binprm_record r;memset(&r,0x5a,sizeof(r));put_old(object,r);}}};
#else
  auto poison_target=[&](){if(next){struct rt_binprm_record_v2 target;memset(&target,0xa5,sizeof(target));if(compiled)owned[1].write(&target,sizeof(target));else native_binprm_layout_new=target;}else{struct rt_binprm_record target;memset(&target,0x5a,sizeof(target));if(compiled)owned[0].write(&target,sizeof(target));else native_binprm_layout_old=target;}};
#endif
  auto begin=[&](){auto token=invoke(RT_RUNTIME_MIG_BEGIN,next,0,RT_BINPRM_MIGRATION_COUNT);if(token<=0)std::exit(10);return (ebpfos_u64)token;};
#ifdef RT_BINPRM_OBJECTS
  auto copy=[&](ebpfos_u64 token,unsigned count=3){auto started=std::chrono::steady_clock::now();for(unsigned object=0;object<count;++object){auto before=current?new_value(object).state:old_value(object).state;expect(invoke(RT_RUNTIME_MIG_COPY,next,token,0,object),0,"generated object inventory copy");auto after=current?new_value(object).state:old_value(object).state;auto a=old_value(object);auto z=new_value(object);failures+=memcmp(&before,&after,sizeof(before)) || memcmp(&a.state,&z.state,sizeof(a.state)) || z.reserved;}return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();};
#else
  auto copy=[&](ebpfos_u64 token){auto before=value();auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),0,"generated typed object copy");auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();auto after=value();failures+=memcmp(&before,&after,sizeof(before));auto a=old_value();auto z=new_value();failures+=memcmp(&a.state,&z.state,sizeof(a.state)) || z.reserved;return elapsed;};
#endif
  auto unchanged_inactive=[&](const rt_binprm_record &a,const rt_binprm_record_v2 &z){auto aa=old_value();auto zz=new_value();failures+=memcmp(&a,&aa,sizeof(a)) || memcmp(&z,&zz,sizeof(z));};
  // The prefix is semantically reserved at zero. Injecting another value must
  // refuse the reverse copy before writing its inactive destination.
  if(current==1){poison_target();put_prefix(7);auto a=old_value();auto z=new_value();auto token=begin();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),-ERANGE,"non-default reverse refuses before stores");++refusals;unchanged_inactive(a,z);failures+=data.migration.transaction.cursor.completed;observe(trial,"reverse_refused");expect(invoke(RT_RUNTIME_MIG_ABORT,next,token),-ECANCELED,"abort refused reverse");unchanged_inactive(a,z);failures+=memcmp(&registry_before,&data.registry,sizeof(registry_before));observe(trial,"reverse_aborted");put_prefix(0);observe(trial,"reverse_input_restored");expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild after reverse refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh reverse retry drain");}
  // A valid pointer into the owned argument buffer cannot migrate by copying
  // scalar bytes. The admitted source entry constructs it; the generator must
  // refuse before writing any inactive byte. Preserve raw per-guest addresses.
  poison_target();rt_binprm_request pointer_probe={};pointer_probe.hold=2;call(pointer_probe);failures+=pointer_probe.status!=1;auto pointer_before=value();auto target_old=old_value();auto target_new=new_value();auto pointer_token=begin();auto pointer_result=invoke(RT_RUNTIME_MIG_COPY,next,pointer_token);expect(pointer_result,-ERANGE,"non-null interior pointer refuses before stores");++refusals;++pointer_refusals;auto pointer_after=value();auto old_after=old_value();auto new_after=new_value();failures+=memcmp(&pointer_before,&pointer_after,sizeof(pointer_before)) || memcmp(&target_old,&old_after,sizeof(target_old)) || memcmp(&target_new,&new_after,sizeof(target_new)) || data.migration.transaction.cursor.completed;
  pointer_states<<trial<<','<<pointer_result<<','<<(pointer_before.filename!=nullptr)<<','<<hex(&pointer_before,sizeof(pointer_before))<<','<<hex(&pointer_after,sizeof(pointer_after))<<','<<(next?hex(&target_new,sizeof(target_new)):hex(&target_old,sizeof(target_old)))<<','<<(next?hex(&new_after,sizeof(new_after)):hex(&old_after,sizeof(old_after)))<<'\n';pointer_states.flush();
  expect(invoke(RT_RUNTIME_MIG_ABORT,next,pointer_token),-ECANCELED,"abort refused pointer migration");pointer_probe.hold=3;call(pointer_probe);failures+=pointer_probe.status;observe(trial,"pointer_refused_and_cleared");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"pointer_refusal_preserves_input");
#endif
expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild after pointer refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh pointer retry drain");
  poison_target();auto before_cancel=value();auto cancel=begin();observe(trial,"cancel_begin");
#ifdef RT_OWNER_ARRIVALS
 refuse_during_copy(trial);
#endif


 expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,cancel),-EAGAIN,"incomplete object inventory refuses");++refusals;
  auto a=old_value();auto z=new_value();expect(invoke(RT_RUNTIME_MIG_COPY,current,cancel),-ESTALE,"wrong candidate cannot access migration objects");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel+2),-ESTALE,"stale migration token refuses");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel,0,1),-EINVAL,"wrong object ordinal refuses");++refusals;unchanged_inactive(a,z);
#ifdef RT_BINPRM_OBJECTS
  auto cancel_copy_ns=copy(cancel,1);expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,cancel),-EAGAIN,"partial object inventory cannot publish");++refusals;
#else
  auto cancel_copy_ns=copy(cancel);
#endif
 observe(trial,"cancel_copied");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"copied_before_cancel");
#endif


 expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ECANCELED,"cancel copied inactive object");auto after_cancel=value();failures+=memcmp(&before_cancel,&after_cancel,sizeof(before_cancel)) || memcmp(&registry_before,&data.registry,sizeof(registry_before));observe(trial,"cancel_aborted");
#ifdef RT_OWNER_ARRIVALS
 preserve_pending(trial,"cancellation_preserves_input");
#endif


 expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ESTALE,"duplicate cancel refuses");++refusals;
  expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old layout resumes after cancellation");auto resumed=input(3000+trial,trial+1);auto resumed_ticket=enter(trial,1);call(resumed);leave(trial,1,resumed_ticket);output(3000+trial,trial,resumed);state=value();observe(trial,"cancel_old_updated");
#ifdef RT_BINPRM_OBJECTS
 extra_calls(trial,1);observe(trial,"cancel_all_objects_updated");
#endif
  auto epoch_started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close resumed layout");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"post-update layout drain");expect(invoke(RT_RUNTIME_PUBLISH,next),-EINVAL,"code-only publication cannot replace a layout");++refusals;expect(invoke(RT_RUNTIME_SELECT,next),0,"prepare journal after cancellation");
#ifdef RT_BINPRM_OBJECTS
#include "binprm_objects_control.h"
#endif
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
