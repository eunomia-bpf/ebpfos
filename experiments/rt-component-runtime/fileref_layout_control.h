// SPDX-License-Identifier: GPL-2.0-only
// Included inside a trial after the old three-call request has actually returned.
  auto registry=data.registry;
  auto poison_target=[&](){if(next){auto r=new_value();memset(&r.state.view,0xa5,sizeof(r.state.view));r.state.marker=0xa5a5a5a5a5a5a5a5UL;put_new(r);}else{auto r=old_value();memset(&r.state.view,0x5a,sizeof(r.state.view));r.state.marker=0x5a5a5a5a5a5a5a5aUL;put_old(r);}};
  auto unchanged=[&](const rt_fileref_record &a,const rt_fileref_record_v2 &z){auto aa=old_value();auto zz=new_value();failures+=memcmp(&a,&aa,sizeof(a)) || memcmp(&z,&zz,sizeof(z));++unchanged_checks;};
  auto begin=[&](){auto token=invoke(RT_RUNTIME_MIG_BEGIN,next,0,1);if(token<=0)std::exit(10);return (ebpfos_u64)token;};
  auto copy=[&](ebpfos_u64 token){auto before=value();auto source_a=old_value();auto source_z=new_value();auto pinned=stable_value();auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),0,"BTF generated complete state copy");auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();auto after=value();auto a=old_value();auto z=new_value();failures+=memcmp(&before,&after,sizeof(before)) || memcmp(&a.state.view,&z.state.view,sizeof(rt_fileref_view)) || z.reserved || a.state.marker!=0x52454632 || z.state.marker!=0x52454632;failures+=current?memcmp(&source_z,&z,sizeof(z)):memcmp(&source_a,&a,sizeof(a));failures+=inspect(0)!=15 || inspect(1)!=15;auto pinned_after=stable_value();failures+=memcmp(&pinned,&pinned_after,sizeof(pinned));++unchanged_checks;return elapsed;};
  if(current==1){poison_target();put_prefix(7);auto a=old_value();auto z=new_value();auto token=begin();expect(invoke(RT_RUNTIME_MIG_COPY,next,token),-ERANGE,"non-default reverse refuses before stores");++refusals;unchanged(a,z);failures+=data.migration.transaction.cursor.completed;observe(trial,"reverse_refused");expect(invoke(RT_RUNTIME_MIG_ABORT,next,token),-ECANCELED,"cancel refused reverse");unchanged(a,z);failures+=memcmp(&registry,&data.registry,sizeof(registry));observe(trial,"reverse_aborted");put_prefix(0);observe(trial,"reverse_input_restored");expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild reverse candidate");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh reverse drain");}
  poison_target();auto before_cancel=value();auto cancel=begin();observe(trial,"cancel_begin");
  expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,cancel),-EAGAIN,"incomplete object inventory refuses publication");++refusals;
  auto a=old_value();auto z=new_value();expect(invoke(RT_RUNTIME_MIG_COPY,current,cancel),-ESTALE,"wrong candidate refuses object access");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel+2),-ESTALE,"stale epoch refuses object access");++refusals;expect(invoke(RT_RUNTIME_MIG_COPY,next,cancel,0,1),-EINVAL,"wrong object ordinal refuses");++refusals;unchanged(a,z);
  auto cancel_copy_ns=copy(cancel);observe(trial,"cancel_copied");
  // A self-derived normalization base would hide an unchanged old pointer.
  // Deliberately install all old aliases in the copied inactive object. The
  // separately admitted read-only observer must detect them before restore.
  auto correct_a=old_value();auto correct_z=new_value();bool normalized_equal=false;
  if(next){auto stale=correct_z;stale.state.target=correct_a.state.target;stale.state.const_target=correct_a.state.const_target;stale.state.opaque_target=correct_a.state.opaque_target;stale.state.anchor=correct_a.state.anchor;normalized_equal=encode(stale.state)==encode(correct_z.state);put_new(stale);}
  else{auto stale=correct_a;stale.state.target=correct_z.state.target;stale.state.const_target=correct_z.state.const_target;stale.state.opaque_target=correct_z.state.opaque_target;stale.state.anchor=correct_z.state.anchor;normalized_equal=encode(stale.state)==encode(correct_a.state);put_old(stale);}
  auto source_flags=inspect(current),stale_flags=inspect(next);failures+=source_flags!=15 || stale_flags!=0 || !normalized_equal;++stale_aliases;
  if(next)put_new(correct_z);else put_old(correct_a);
  auto restored_flags=inspect(next);failures+=restored_flags!=15;aliases<<trial<<','<<current<<','<<source_flags<<','<<stale_flags<<','<<restored_flags<<','<<normalized_equal<<'\n';expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ECANCELED,"cancel copied inactive object");auto after_cancel=value();failures+=memcmp(&before_cancel,&after_cancel,sizeof(before_cancel)) || memcmp(&registry,&data.registry,sizeof(registry));observe(trial,"cancel_aborted");
  expect(invoke(RT_RUNTIME_MIG_ABORT,next,cancel),-ESTALE,"duplicate cancellation refuses");++refusals;
  expect(invoke(RT_RUNTIME_SELECT,next),0,"prepare external-reference refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"drain for reference refusal");
  for(unsigned kind=0;kind<3;++kind){
   if(kind){expect(invoke(RT_RUNTIME_SELECT,next),0,"prepare another reference refusal");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh reference drain");}
   auto active_old=old_value();auto active_new=new_value();
   auto corrupt=[&](auto &r,void *external){if(kind==0)r.state.target=(decltype(r.state.target))external;else if(kind==1)r.state.opaque_target=external;else r.state.const_target=(decltype(r.state.const_target))external;};
   if(current){auto invalid=active_new;corrupt(invalid,&native_fileref_layout_old);put_new(invalid);}else{auto invalid=active_old;corrupt(invalid,&native_fileref_layout_new);put_old(invalid);}
   auto bad_a=old_value();auto bad_z=new_value();auto bad_token=begin();
   expect(invoke(RT_RUNTIME_MIG_COPY,next,bad_token),-ERANGE,"external reference/void/const-reference reference refuses before stores");++refusals;
   unchanged(bad_a,bad_z);failures+=data.migration.transaction.cursor.completed;
   const char *refused[]={"external_reference_refused","external_void_refused","external_const_refused"};
   const char *aborted[]={"external_reference_aborted","external_void_aborted","external_const_aborted"};
   const char *restored[]={"external_reference_input_restored","external_void_input_restored","external_const_input_restored"};
   observe(trial,refused[kind]);expect(invoke(RT_RUNTIME_MIG_ABORT,next,bad_token),-ECANCELED,"cancel external-reference refusal");unchanged(bad_a,bad_z);observe(trial,aborted[kind]);
   if(current)put_new(active_new);else put_old(active_old);observe(trial,restored[kind]);
  }
  expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"old layout reopens after cancellation");rt_fileref_request resumed={};resumed.base=request.base;resumed.probe=request.probe;resumed.feed=3;auto resumed_before=value();auto resumed_ticket=enter(1);call(resumed);leave(1,resumed_ticket);output(3000+trial,trial,resumed,resumed_before);observe(trial,"cancel_old_updated");
  auto epoch_started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_GATE),0,"close resumed old entries");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"post-progress drain");expect(invoke(RT_RUNTIME_PUBLISH,next),-EINVAL,"code-only publication cannot change the owned layout");++refusals;expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild candidate after cancellation");
  auto retained=value();data.references[next].ledger.records[1].before.target^=1;write();poison_target();auto failed=begin();auto failed_copy_ns=copy(failed);observe(trial,"failed_publication_copied");
  expect(invoke(RT_RUNTIME_MIG_PUBLISH,next,failed),-ESTALE,"second entry refuses after first applied");++refusals;++rollbacks;
  failures+=memcmp(&registry,&data.registry,sizeof(registry)) || data.binding.code_version!=old || !data.binding.closed || data.references[next].state!=EBPFOS_PROGRAM_PREPARED || data.references[next].ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || data.references[next].ledger.applied;
  auto after_failure=value();failures+=memcmp(&retained,&after_failure,sizeof(retained));observe(trial,"partial_rollback");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"rollback leaves both layout entries closed");++refusals;
  expect(invoke(RT_RUNTIME_SELECT,next),0,"rebuild typed layout ledger");expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh drain after rollback");poison_target();auto publish_token=begin();auto publish_copy_ns=copy(publish_token);observe(trial,"publication_copied");
