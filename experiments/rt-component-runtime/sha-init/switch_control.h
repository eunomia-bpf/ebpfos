// SPDX-License-Identifier: GPL-2.0-only
// Included in the KVM controller after real candidate preparation/loading.
auto contract=state.candidate;state.candidate.layouts[0]^=1;write();
expect(invoke(1),-EPROTO,"wrong layout");state.candidate=contract;write();expect(invoke(1),0,"typed selection");
int hold_fd=-1;
if(compiled){auto *map=bpf_object__find_map_by_name(base,".data.sha.hold");if(!map)return 14;hold_fd=bpf_map__fd(map);}
auto read_hold=[&](){struct rt_sha_hold h={};if(compiled){if(bpf_map_lookup_elem(hold_fd,&key,&h))_exit(14);}else{h.entered=__sync_val_compare_and_swap(&native_sha_hold.entered,0,0);h.stop=__sync_val_compare_and_swap(&native_sha_hold.stop,0,0);h.timed_out=__sync_val_compare_and_swap(&native_sha_hold.timed_out,0,0);}return h;};
auto set_hold=[&](bool stop){if(compiled){auto h=read_hold();if(stop)h.stop=1;else h={};if(bpf_map_update_elem(hold_fd,&key,&h,BPF_ANY))_exit(14);}else if(stop)__sync_lock_test_and_set(&native_sha_hold.stop,1);else{native_sha_hold.entered=0;native_sha_hold.stop=0;native_sha_hold.timed_out=0;}};
auto enter=[&](){auto ticket=invoke(7);if(ticket<=0)_exit(15);expect(invoke(8,0,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry executes");return ticket;};
auto leave=[&](unsigned long long ticket){expect(invoke(8,0,ticket,EBPFOS_EXECUTING,0),0,"actual return");};
auto call=[&](rt_sha_bound_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(target,&r)||r.retval)_exit(16);}else if(variant==1?native_sha_bound_entry1(&request):native_sha_bound_entry2(&request))_exit(16);};
unsigned requests=0,held_calls=0;
#ifdef RT_SHA_EFFECTS
unsigned long long previous_epoch=0;
std::ofstream effects("/output/effects.csv");
effects<<"trial,event,phase,applied,bound,recovery,epoch,owner0,target0,incarnation0,owner1,target1,incarnation1\n";
auto effect_state=[&](unsigned trial,const char *event){read();auto &c=state.domain.exports.cells;effects<<trial<<','<<event<<','<<state.ledger.state<<','<<state.ledger.applied<<','<<state.domain.bound<<','<<state.domain.recovery<<','<<state.domain.registration_epoch<<','<<c[0].owner<<','<<c[0].target<<','<<c[0].incarnation<<','<<c[1].owner<<','<<c[1].target<<','<<c[1].incarnation<<'\n';};
#endif
printf("phase,call,before,after,state_bytes\n");
auto output=[&](unsigned phase,const rt_sha_bound_request &request){
 rt_sha_state result={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&result))_exit(16);}else result=native_sha_owned;
 failures+=request.before!=variant || request.after!=variant;
 printf("%u,%u,%u,%u,",phase,++requests,request.before,request.after);
 for(unsigned char byte:reinterpret_cast<unsigned char (&)[sizeof(result)]>(result))printf("%02x",byte);putchar('\n');};
std::ofstream timings("/output/timings.csv"),ordinary("/output/ordinary.csv");
std::ofstream benchmarks("/output/benchmarks.csv"),benchstates("/output/benchmark-states.csv");
benchmarks<<"trial,variant,batch,source_calls,elapsed_ns\n";
benchstates<<"trial,variant,batch,state_bytes\n";
timings<<"trial,from,to,publication_ns,closed_interval_ns\n";
ordinary<<"trial,variant,request,body_transport_ns\n";
auto ordinary_calls=[&](unsigned trial){for(unsigned i=0;i<32;++i){rt_sha_bound_request request={};request.algorithm=i%2;auto ticket=enter();auto start=std::chrono::steady_clock::now();call(request);auto end=std::chrono::steady_clock::now();leave(ticket);output(trial*10+variant,request);ordinary<<trial<<','<<variant<<','<<i<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count()<<'\n';}
 for(unsigned batch=0;batch<16;++batch){rt_sha_bound_request request={};request.repeat=4096;auto ticket=enter();auto start=std::chrono::steady_clock::now();call(request);auto end=std::chrono::steady_clock::now();leave(ticket);
  rt_sha_state result={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&result))_exit(16);}else result=native_sha_owned;
  benchmarks<<trial<<','<<variant<<','<<batch<<",4096,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count()<<'\n';
  benchstates<<trial<<','<<variant<<','<<batch<<',';for(unsigned char byte:reinterpret_cast<unsigned char (&)[sizeof(result)]>(result))benchstates<<"0123456789abcdef"[byte>>4]<<"0123456789abcdef"[byte&15];benchstates<<'\n';
 }};
auto dump_code=[&](const char *label){
 if(!compiled)return;
 bpf_prog_info initial={};unsigned size=sizeof(initial);if(bpf_prog_get_info_by_fd(target,&initial,&size))_exit(19);
 std::vector<unsigned char> x(initial.xlated_prog_len),j(initial.jited_prog_len);
 bpf_prog_info info={};info.xlated_prog_len=x.size();info.xlated_prog_insns=(unsigned long)x.data();info.jited_prog_len=j.size();info.jited_prog_insns=(unsigned long)j.data();size=sizeof(info);
 if(bpf_prog_get_info_by_fd(target,&info,&size))_exit(19);
 std::ofstream(std::string("/output/")+label+"-bpf.bin",std::ios::binary).write((char *)x.data(),x.size());
 std::ofstream(std::string("/output/")+label+"-jit.bin",std::ios::binary).write((char *)j.data(),j.size());
};
dump_code("initial");
for(unsigned trial=0;trial<8;++trial)for(unsigned direction=0;direction<2;++direction){
 ordinary_calls(trial);
 auto ticket=enter();set_hold(false);rt_sha_bound_request request={};request.algorithm=trial%2;request.hold=1;
 std::atomic<bool> returned{false};std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))_exit(17);call(request);returned=true;});
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);
 while(!read_hold().entered){if(returned || std::chrono::steady_clock::now()>deadline)_exit(17);std::this_thread::yield();}
 auto closed=std::chrono::steady_clock::now();expect(invoke(5),0,"close admission");
 expect(invoke(6),-EBUSY,"held call blocks drain");
 auto handle=state.candidate_reference.handle,epoch=state.domain.registration_epoch;
 expect(invoke(direction?3:2,0,direction?epoch:handle),-EBUSY,"held call blocks direct patch");
 expect(invoke(7,1),-EAGAIN,"closed late entry");
 set_hold(true);worker.join();failures+=read_hold().timed_out;leave(ticket);output(trial*10+3+direction,request);++held_calls;
 expect(invoke(6),0,"returned call drains");
 if(direction){expect(invoke(3,0,epoch+1),-ESTALE,"wrong epoch cannot remove current binding");expect(invoke(6),0,"scan after inverse refusal");}
#ifdef RT_SHA_EFFECTS
 if(!direction){
  expect(invoke(1),0,"prepare current publication journal");
  state.ledger.records[1].before.target^=1;write();expect(invoke(2),-ESTALE,"second export reverses first");
  effect_state(trial,"partial_rollback");for(auto &cell:state.domain.exports.cells)failures+=cell.owner || cell.target || cell.incarnation;
  expect(invoke(1),0,"prepare new export journal");expect(invoke(6),0,"scan after partial rollback");
  auto target_fd=state.domain.target_fd;state.domain.target_fd=~0U;write();expect(invoke(2),-EBADF,"kernel attach failure reverses export metadata");
  effect_state(trial,"kernel_refusal");for(auto &cell:state.domain.exports.cells)failures+=cell.owner || cell.target || cell.incarnation;
  state.domain.target_fd=target_fd;write();expect(invoke(1),0,"prepare after kernel refusal");expect(invoke(6),0,"scan after kernel refusal");
 }else{
  if(previous_epoch){expect(invoke(3,0,previous_epoch),-ESTALE,"past publication of same code cannot remove new registration");expect(invoke(6),0,"scan after old registration refusal");}
  auto target_value=state.domain.exports.cells[1].target;state.domain.exports.cells[1].target^=1;write();
  expect(invoke(3,0,epoch),-ESTALE,"inverse refuses changed current effect");effect_state(trial,"inverse_refused");
  failures+=!state.domain.binding.closed || !state.domain.bound || !state.domain.recovery;
  expect(invoke(7,1),-EAGAIN,"failed inverse retains entry exclusion");
  state.domain.exports.cells[1].target=target_value;write();expect(invoke(6),0,"scan after inverse repair");previous_epoch=epoch;
 }
#endif
 auto start=std::chrono::steady_clock::now();expect(invoke(direction?3:2,0,direction?epoch:handle),0,"closed drained publication");auto done=std::chrono::steady_clock::now();
 unsigned next=direction?1:2;timings<<trial<<','<<variant<<','<<next<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(done-start).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(done-closed).count()<<'\n';variant=next;
 if(!trial)dump_code(direction?"restored":"bound");
#ifdef RT_SHA_EFFECTS
 effect_state(trial,direction?"removed":"published");
 if(direction)for(auto &cell:state.domain.exports.cells)failures+=cell.owner || cell.target || cell.incarnation;
 else failures+=state.ledger.applied!=2 || state.ledger.state!=EBPFOS_EFFECT_PUBLISHED;
#endif
}
expect(invoke(4,0,state.candidate_reference.handle),0,"unbound candidate release");
std::ofstream("/output/results.csv")<<"requests,linux_initializers,benchmark_calls,held_calls,publications,held_patch_refusals,late_entry_refusals,stale_inverse_refusals,failures\n"<<requests<<','<<requests*2<<",1048576,"<<held_calls<<",16,16,16,8,"<<failures<<'\n';
#ifdef RT_SHA_EFFECTS
std::ofstream("/output/effect-results.csv")<<"export_records_per_publication,published_ledgers,partial_rollbacks,kernel_refusal_rollbacks,past_incarnation_refusals,inverse_refusals,inverse_recoveries,source_timer_work_callback_registrations,failures\n2,8,8,8,7,8,8,0,"<<failures<<'\n';
#endif
bpf_object__close(provider);if(manager)bpf_object__close(manager);bpf_object__close(base);return failures?18:0;
