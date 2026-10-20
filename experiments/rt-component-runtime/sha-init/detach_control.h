// SPDX-License-Identifier: GPL-2.0-only
// Pause the publisher after inverse publication but before invocation return.
(void)variant;
auto contract=state.candidate;state.candidate=contract;write();expect(invoke(1),0,"typed export preparation");
int inverse_fd=-1;if(compiled){auto *m=bpf_object__find_map_by_name(manager,".data.inverse.hold");if(!m)return 28;inverse_fd=bpf_map__fd(m);}
auto read_inverse=[&](){struct rt_sha_hold h={};if(compiled){if(bpf_map_lookup_elem(inverse_fd,&key,&h))_exit(28);}else{h.entered=__sync_val_compare_and_swap(&native_sha_inverse_hold.entered,0,0);h.stop=__sync_val_compare_and_swap(&native_sha_inverse_hold.stop,0,0);h.timed_out=__sync_val_compare_and_swap(&native_sha_inverse_hold.timed_out,0,0);}return h;};
auto enter=[&](){auto ticket=invoke(7);if(ticket<=0)_exit(28);expect(invoke(8,0,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"entry runs");return ticket;};
auto leave=[&](unsigned long long ticket){expect(invoke(8,0,ticket,EBPFOS_EXECUTING,0),0,"entry returns");};
unsigned calls=0,mismatches=0;
printf("trial,phase,call,selected,before,after,state_bytes\n");
auto source_call=[&](unsigned trial,const char *phase,unsigned selected){rt_sha_bound_request r={};r.algorithm=trial%2;auto ticket=enter();
 if(compiled){bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.ctx_in=&r;opts.ctx_size_in=sizeof(r);if(bpf_prog_test_run_opts(target,&opts)||opts.retval)_exit(28);}else if(selected==2?native_sha_bound_entry2(&r):native_sha_bound_entry1(&r))_exit(28);
 leave(ticket);rt_sha_state v={};if(compiled){if(bpf_map_lookup_elem(owned,&key,&v))_exit(28);}else v=native_sha_owned;
 mismatches+=r.before!=selected || r.after!=selected;printf("%u,%s,%u,%u,%u,%u,",trial,phase,++calls,selected,r.before,r.after);for(unsigned char b:reinterpret_cast<unsigned char (&)[sizeof(v)]>(v))printf("%02x",b);putchar('\n');fflush(stdout);
};
for(unsigned trial=0;trial<8;++trial){
 expect(invoke(1),0,"fresh export journal");expect(invoke(5),0,"close base entry");expect(invoke(6),0,"base drain");expect(invoke(2),0,"publish replacement");source_call(trial,"replacement",2);
 expect(invoke(5),0,"close replacement");expect(invoke(6),0,"replacement drain");auto epoch=state.domain.registration_epoch;
 struct rt_sha_hold empty={};if(compiled){if(bpf_map_update_elem(inverse_fd,&key,&empty,BPF_ANY))return 28;}else{native_sha_inverse_hold.entered=0;native_sha_inverse_hold.stop=0;native_sha_inverse_hold.timed_out=0;}
 std::atomic<bool> returned{false};long long inverse_result=0;
 std::thread worker([&](){cpu_set_t mask;CPU_ZERO(&mask);CPU_SET(2,&mask);if(pthread_setaffinity_np(pthread_self(),sizeof(mask),&mask))_exit(28);inverse_result=invoke(3,0,epoch);returned=true;});
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);while(!read_inverse().entered){if(returned || std::chrono::steady_clock::now()>deadline)_exit(28);std::this_thread::yield();}
 // The inverse has reopened source admission. The manager has not returned.
 for(unsigned i=0;i<4;++i)source_call(trial,"before_inverse_return",1);
 auto h=read_inverse();h.stop=1;if(compiled){if(bpf_map_update_elem(inverse_fd,&key,&h,BPF_ANY))return 28;}else __sync_lock_test_and_set(&native_sha_inverse_hold.stop,1);
 worker.join();failures+=read_inverse().timed_out;expect(inverse_result,0,"inverse result");source_call(trial,"after_inverse_return",1);
}
expect(invoke(4,0,state.candidate_reference.handle),0,"release candidate");
std::ofstream("/output/results.csv")<<"requests,source_initializers,inverse_windows,calls_before_inverse_return,wrong_selected_version,other_failures\n"<<calls<<','<<calls*2<<",8,32,"<<mismatches<<','<<failures<<'\n';
bpf_object__close(provider);if(manager)bpf_object__close(manager);bpf_object__close(base);return failures?28:(mismatches?27:0);
