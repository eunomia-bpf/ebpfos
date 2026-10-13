// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic interleaving: replies are read by their actual calling contexts.
unsigned owner_reply_trials=0,owner_reply_correct=0,owner_reply_lost=0,owner_reply_busy=0,owner_reply_drains=0,owner_reply_cleaned=0;
std::ofstream owner_reply_states("/output/owner-replies.csv"),owner_reply_times("/output/owner-reply-timings.csv");
owner_reply_states<<"owner,trial,event,result,ticket,generation,binding,holder,code_version,incarnation,input0,input1,complete_mm_storage\n";owner_reply_times<<"owner,trial,elapsed_ns\n";
auto owner_reply_trial=[&](const char *name,unsigned trial,bpf_object *object,int fd,Blob memory,struct rt_runtime_owner *oracle,int (*native)(rt_runtime_request *),volatile struct rt_owner_reply_hold *native_hold){
 Blob hold;if(compiled)hold.locate(object,bpf_object__find_map_by_name(object,".data.reply.hold"),".data.reply.hold","rt_owner_reply_hold",sizeof(struct rt_owner_reply_hold));
 auto snapshot=[&](){struct rt_runtime_owner value={};if(compiled){auto reader=memory;reader.read(&value,sizeof(value));}else value=*oracle;return value;};
 auto hold_read=[&](){struct rt_owner_reply_hold value={};if(compiled)hold.read(&value,sizeof(value));else{value.armed=__sync_val_compare_and_swap(&native_hold->armed,0,0);value.entered=__sync_val_compare_and_swap(&native_hold->entered,0,0);value.stop=__sync_val_compare_and_swap(&native_hold->stop,0,0);value.timed_out=__sync_val_compare_and_swap(&native_hold->timed_out,0,0);}return value;};
 auto command=[&](rt_runtime_request &request){
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(fd,&run)||run.retval)std::exit(32);}else if(native(&request))std::exit(32);
#ifdef RT_LEGACY_OWNER_REPLY
  return snapshot().result;
#else
  return request.response;
#endif
 };
 ebpfos_u64 ticket=0;auto record=[&](const char *event,long long result){auto state=snapshot();read();owner_reply_states<<name<<','<<trial<<','<<event<<','<<result<<','<<ticket<<','<<state.inventory.generation<<','<<state.binding.code_version<<','<<state.slots[1].record.holders<<','<<state.slots[1].record.code_version<<','<<state.slots[1].incarnation;
  auto hex=[&](const void *pointer,unsigned count){owner_reply_states<<',';auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<count;++i)owner_reply_states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};for(auto &input:data.arrivals)hex(&input,sizeof(input));std::vector<unsigned char> mm(owned_extent);if(compiled){auto reader=owned[current];reader.fd=data.storage.fd;reader.read(mm.data(),mm.size());}else rt_vm_reference_snapshot(mm.data());hex(mm.data(),mm.size());owner_reply_states<<'\n';owner_reply_states.flush();};
 struct rt_owner_reply_hold control={1,0,0,0};if(compiled)hold.write(&control,sizeof(control));else{native_hold->entered=0;native_hold->stop=0;native_hold->timed_out=0;__sync_lock_test_and_set(&native_hold->armed,1);}
 rt_runtime_request first={};first.operation=RT_RUNTIME_ENTER;first.index=1;long long first_result=0;std::atomic<bool> returned{false};auto started=std::chrono::steady_clock::now();
 std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET((trial+2)%4,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))std::exit(32);first_result=command(first);returned=true;});
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);while(!hold_read().entered){if(returned || std::chrono::steady_clock::now()>deadline)std::exit(32);std::this_thread::yield();}
 auto reserved=snapshot();ticket=reserved.slots[1].incarnation;failures+=reserved.slots[1].record.holders!=EBPFOS_PENDING_ENTRY || !ticket;record("reserved_response_held",ticket);
 rt_runtime_request second={};second.operation=RT_RUNTIME_ENTER;second.index=1;expect(command(second),-EBUSY,"occupied owner entry refuses second caller");++owner_reply_busy;failures+=returned.load();record("second_caller_receives_occupied_error",-EBUSY);
 control=hold_read();control.stop=1;if(compiled)hold.write(&control,sizeof(control));else __sync_lock_test_and_set(&native_hold->stop,1);worker.join();failures+=hold_read().timed_out;
#ifdef RT_LEGACY_OWNER_REPLY
 expect(first_result,-EBUSY,"previous shared reply overwrites the first ticket");++owner_reply_lost;
#else
 expect(first_result,ticket,"first caller retains its private reservation ticket");++owner_reply_correct;
#endif
 record("first_caller_receives_reply",first_result);
 rt_runtime_request scan={};scan.operation=RT_RUNTIME_SCAN;scan.expected=reserved.binding.code_version;expect(command(scan),-EBUSY,"pending owner frame still blocks drain");++owner_reply_drains;record("pending_frame_blocks_drain",-EBUSY);
 // Legacy cleanup uses the observed test record because its caller lost the
 // ticket. The fixed caller supplies its own returned ticket. No source ran.
 rt_runtime_request finish={};finish.operation=RT_RUNTIME_CHANGE;finish.index=1;finish.from=EBPFOS_PENDING_ENTRY;
#ifdef RT_LEGACY_OWNER_REPLY
 finish.expected=ticket;
#else
 finish.expected=first_result;
#endif
 expect(command(finish),0,"release unexecuted owner prelude");++owner_reply_cleaned;record("unexecuted_reservation_released",0);++owner_reply_trials;
 owner_reply_times<<name<<','<<trial<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count()<<'\n';owner_reply_times.flush();
};
auto test_runtime_owner_reply=[&](unsigned trial){owner_reply_trial("management",trial,runtime.handover,runtime.handover_fd,runtime.memory,&native_runtime_owner,native_runtime_manager,&native_runtime_reply_hold);runtime.read();};
auto test_parking_owner_reply=[&](unsigned trial){owner_reply_trial("parking",trial,parking_owner.owner_object,parking_owner.owner_fd,parking_owner.memory,&native_parking_owner,native_parking_manager,&native_parking_reply_hold);parking_owner.read();};
auto owner_reply_finish=[&](){std::ofstream("/output/owner-reply-verdict.csv")<<"trials,correct_tickets,lost_tickets,occupied_refusals,pending_drains,cleaned_preludes,source_calls,failures\n"<<owner_reply_trials<<','<<owner_reply_correct<<','<<owner_reply_lost<<','<<owner_reply_busy<<','<<owner_reply_drains<<','<<owner_reply_cleaned<<','<<calls<<','<<failures<<'\n';};
