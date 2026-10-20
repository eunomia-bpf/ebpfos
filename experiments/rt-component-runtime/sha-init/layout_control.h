// SPDX-License-Identifier: GPL-2.0-only
// KVM test transport for generated migration and product publication policy.
const auto old_contract=state.required,new_contract=state.candidate;
auto map_fd=[&](bpf_object *object,const char *name){auto *m=bpf_object__find_map_by_name(object,name);if(!m)_exit(20);return bpf_map__fd(m);};
int new_fd=map_fd(manager,".data.sha.new"),sha256_fd=map_fd(base,".data.sha256"),counts_fd=map_fd(base,".data.sha.counts"),hold_fd=map_fd(base,".data.sha.hold");
auto old_value=[&](){struct sha224_ctx v={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&v))_exit(20);}else v=native_sha224_owned;return v;};
auto new_value=[&](){struct sha224_ctx_v2 v={};if(compiled){if(bpf_map_lookup_elem(new_fd,&key,&v))_exit(20);}else v=native_sha_new_owned;return v;};
auto value=[&](){struct rt_sha_state v={};v.sha224=old_value();if(variant==2)v.sha224.ctx=new_value().ctx;
 if(compiled){struct rt_sha_counters c={};if(bpf_map_lookup_elem(sha256_fd,&key,&v.sha256)||bpf_map_lookup_elem(counts_fd,&key,&c))_exit(20);v.calls=c.calls;v.last=c.last;}
 else{v.sha256=native_sha256_owned;v.calls=native_sha_counters.calls;v.last=native_sha_counters.last;}return v;};
auto hex=[](const void *address,size_t n){std::string s;auto *b=(const unsigned char *)address;for(size_t i=0;i<n;++i){s+="0123456789abcdef"[b[i]>>4];s+="0123456789abcdef"[b[i]&15];}return s;};
auto set_reserved=[&](unsigned long long n){auto v=new_value();v.reserved=n;if(compiled){if(bpf_map_update_elem(new_fd,&key,&v,BPF_ANY))_exit(20);}else native_sha_new_owned=v;};
auto seed=old_value();for(unsigned i=0;i<64;++i)seed.ctx.buf[i]=(unsigned char)(17+i*31);
if(compiled){if(bpf_map_update_elem(owned,&key,&seed,BPF_ANY))return 20;}else native_sha224_owned=seed;
auto enter=[&](){auto ticket=invoke(7);if(ticket<=0)_exit(21);expect(invoke(8,0,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"source entry");return ticket;};
auto leave=[&](unsigned long long ticket){expect(invoke(8,0,ticket,EBPFOS_EXECUTING,0),0,"source return");};
auto call=[&](rt_sha_bound_request &request){if(compiled){bpf_test_run_opts r={};r.sz=sizeof(r);r.ctx_in=&request;r.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(target,&r)||r.retval)_exit(22);}else if(variant==1?native_sha_bound_entry1(&request):native_sha_bound_entry2(&request))_exit(22);};
unsigned requests=0,held_calls=0,commits=0,cancellations=0,prefix_aborts=0,kernel_aborts=0,default_refusals=0;
printf("phase,call,before,after,state_bytes\n");
auto output=[&](unsigned phase,const rt_sha_bound_request &r){failures+=r.before!=variant || r.after!=variant;auto v=value();printf("%u,%u,%u,%u,%s\n",phase,++requests,r.before,r.after,hex(&v,sizeof(v)).c_str());fflush(stdout);};
auto calls=[&](unsigned phase,unsigned count){for(unsigned i=0;i<count;++i){rt_sha_bound_request r={};r.algorithm=i%2;auto ticket=enter();call(r);leave(ticket);output(phase,r);}};
std::ofstream events("/output/migrations.csv"),timings("/output/timings.csv");
std::ofstream recovery("/output/recovery.csv");recovery<<"attempt,token,result,phase,closed,bound,recovery\n";
events<<"trial,event,current,code,closed,phase,completed,old_bytes,new_bytes\n";
timings<<"trial,destination,copy_ns,publish_ns\n";
auto record=[&](unsigned trial,const char *event){read();auto a=old_value();auto z=new_value();events<<trial<<','<<event<<','<<variant<<','<<state.domain.binding.code_version<<','<<state.domain.binding.closed<<','<<state.layout.transaction.cursor.phase<<','<<state.layout.transaction.cursor.completed<<','<<hex(&a,sizeof(a))<<','<<hex(&z,sizeof(z))<<'\n';events.flush();};
auto prepare=[&](bool to_base){read();state.required=to_base?old_contract:new_contract;state.candidate=state.required;write();expect(invoke(10,0,0,to_base),0,"typed new graph and export journal");};
auto close=[&](){expect(invoke(5),0,"close all source users");expect(invoke(6),0,"complete zero source-user drain");};
auto begin=[&](){auto token=invoke(11);if(token<=0)_exit(23);return (unsigned long long)token;};
auto reopen=[&](){expect(invoke(9,0,variant),0,"reopen unchanged graph after abort");};
auto same=[&](const rt_sha_state &before){auto after=value();failures+=memcmp(&before,&after,sizeof(before));};
auto publish=[&](unsigned long long token,long long expected,const char *label){
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);unsigned attempt=0;
 for(;;){auto result=invoke(13,0,token);if(result==expected){expect(result,expected,label);return;}
  if(result!=-EBUSY || state.layout.transaction.cursor.phase!=EBPFOS_MIGRATION_ABORTING){expect(result,expected,label);return;}
  failures+=!state.domain.binding.closed || !state.domain.recovery || state.domain.inventory.generation!=token;
  recovery<<++attempt<<','<<token<<','<<result<<','<<state.layout.transaction.cursor.phase<<','<<state.domain.binding.closed<<','<<state.domain.bound<<','<<state.domain.recovery<<'\n';recovery.flush();
  if(std::chrono::steady_clock::now()>deadline)_exit(26);
 }
};
for(unsigned trial=0;trial<4;++trial){
 calls(trial*10,16);prepare(false);
 // A real frame holds the old layout through both source calls.
 auto ticket=enter();struct rt_sha_hold h={};if(compiled){if(bpf_map_update_elem(hold_fd,&key,&h,BPF_ANY))return 24;}else{native_sha_hold.entered=0;native_sha_hold.stop=0;native_sha_hold.timed_out=0;}
 rt_sha_bound_request request={};request.algorithm=trial%2;request.hold=1;std::atomic<bool> returned{false};
 std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))_exit(24);call(request);returned=true;});
 auto read_hold=[&](){struct rt_sha_hold r={};if(compiled){if(bpf_map_lookup_elem(hold_fd,&key,&r))_exit(24);}else{r.entered=__sync_val_compare_and_swap(&native_sha_hold.entered,0,0);r.stop=__sync_val_compare_and_swap(&native_sha_hold.stop,0,0);r.timed_out=__sync_val_compare_and_swap(&native_sha_hold.timed_out,0,0);}return r;};
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);while(!read_hold().entered){if(returned || std::chrono::steady_clock::now()>deadline)_exit(24);std::this_thread::yield();}
 expect(invoke(5),0,"close with old frame held");expect(invoke(6),-EBUSY,"held old layout blocks drain");expect(invoke(11),-EBUSY,"held old layout blocks migration");expect(invoke(7,1),-EAGAIN,"park late layout user");
 h=read_hold();h.stop=1;if(compiled){if(bpf_map_update_elem(hold_fd,&key,&h,BPF_ANY))return 24;}else __sync_lock_test_and_set(&native_sha_hold.stop,1);
 worker.join();failures+=read_hold().timed_out;leave(ticket);output(trial*10+1,request);++held_calls;expect(invoke(6),0,"actual return drains layout users");
 // Cancellation after a complete inactive copy retains post-drain live data.
 auto before=value();auto token=begin();expect(invoke(13,0,token),-EAGAIN,"missing object copy blocks publication");expect(invoke(12,0,token),0,"generated forward copy");expect(invoke(14,0,token),-ECANCELED,"cancel inactive copy");same(before);record(trial,"cancelled_copy");++cancellations;reopen();calls(trial*10+2,2);
 // A second export refusal occurs after the actual JIT binding changed.
 prepare(false);close();before=value();state.layout.preparation.journal.records[1].before.target^=1;write();token=begin();expect(invoke(12,0,token),0,"copy before partial publication");publish(token,-ESTALE,"reverse code and first export after second export refusal");same(before);record(trial,"forward_prefix_abort");++prefix_aborts;reopen();calls(trial*10+3,2);
 // Kernel failure after copying also leaves the current source graph intact.
 prepare(false);close();before=value();auto target_fd=state.domain.target_fd;state.domain.target_fd=~0U;write();token=begin();expect(invoke(12,0,token),0,"copy before kernel refusal");expect(invoke(13,0,token),-EBADF,"kernel refusal rolls back epoch");same(before);state.domain.target_fd=target_fd;write();record(trial,"kernel_abort");++kernel_aborts;reopen();
 // Commit the changed original Linux type and every private user together.
 prepare(false);close();before=value();token=begin();expect(invoke(12,0,token+2),-ESTALE,"stale copy token");auto started=std::chrono::steady_clock::now();expect(invoke(12,0,token),0,"complete forward copy");auto copied=std::chrono::steady_clock::now();expect(invoke(13,0,token+2),-ESTALE,"stale publication token");expect(invoke(13,0,token),0,"publish new layout and direct implementation");auto published=std::chrono::steady_clock::now();variant=2;++commits;same(before);failures+=new_value().reserved!=0;record(trial,"new_layout");timings<<trial<<",2,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(copied-started).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-copied).count()<<'\n';calls(trial*10+4,16);
 // The generated inverse refuses information loss before any target write.
 set_reserved(1);prepare(true);close();auto old_before=old_value();before=value();token=begin();expect(invoke(12,0,token),-ERANGE,"nondefault addition refuses inverse");expect(invoke(14,0,token),-ECANCELED,"abort refused inverse");auto old_after=old_value();failures+=memcmp(&old_before,&old_after,sizeof(old_before)) || new_value().reserved!=1;same(before);record(trial,"inverse_default_refusal");++default_refusals;reopen();set_reserved(0);
 // A reverse publication failure must rebind the currently live new code.
 prepare(true);close();before=value();state.layout.preparation.journal.records[1].before.target^=1;write();token=begin();expect(invoke(12,0,token),0,"copy current new state back");publish(token,-ESTALE,"reverse refusal restores new code");same(before);record(trial,"reverse_prefix_abort");++prefix_aborts;reopen();calls(trial*10+5,2);
 prepare(true);close();before=value();token=begin();started=std::chrono::steady_clock::now();expect(invoke(12,0,token),0,"generated current-state inverse");copied=std::chrono::steady_clock::now();expect(invoke(13,0,token),0,"publish original layout and implementation");published=std::chrono::steady_clock::now();variant=1;++commits;same(before);record(trial,"original_layout");timings<<trial<<",1,"<<std::chrono::duration_cast<std::chrono::nanoseconds>(copied-started).count()<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(published-copied).count()<<'\n';expect(invoke(13,0,token),-ESTALE,"completed epoch cannot publish twice");calls(trial*10+6,2);
}
expect(invoke(4,0,state.candidate_reference.handle),0,"release unbound changed-layout code");
std::ofstream("/output/results.csv")<<"requests,source_initializers,held_old_layout_calls,committed_layout_epochs,cancelled_copies,partial_publication_aborts,kernel_publication_aborts,inverse_domain_refusals,failures\n"<<requests<<','<<requests*2<<','<<held_calls<<','<<commits<<','<<cancellations<<','<<prefix_aborts<<','<<kernel_aborts<<','<<default_refusals<<','<<failures<<'\n';
bpf_object__close(provider);if(manager)bpf_object__close(manager);bpf_object__close(base);return failures?25:0;
