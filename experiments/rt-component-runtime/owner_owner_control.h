// SPDX-License-Identifier: GPL-2.0-only
// Test transport/preparation. A separate compiled C instance owns owner code.
extern "C" {int native_outer_manager(rt_runtime_request *);extern struct rt_runtime_owner native_outer_owner;}
struct OwnerOwner {
 bool compiled;unsigned current=0,loads=0,closes=0,publications=0,held=0,refusals=0,frames=0;
 bpf_object *outer=nullptr,*objects[2]={};bpf_map *maps[2][2]={};int outer_fd=-1;
 Blob memory;struct rt_runtime_owner data={};ebpfos_link_contract contracts[2]={};std::atomic<unsigned> *failures;
 std::vector<char> log=std::vector<char>(32<<20);
 std::ofstream states{"/output/owner-handover.csv"},programs{"/output/owner-handover-programs.csv"},timings{"/output/owner-handover-timings.csv"},markers{"/output/owner-handover-frames.csv"},children{"/output/owner-handover-child.csv"};
#ifdef RT_OWNER_ABORT
 unsigned aborted=0,reentries=0;std::ofstream aborts{"/output/owner-abort.csv"},abort_times{"/output/owner-abort-timings.csv"};
#endif
#ifdef RT_OWNER_LOAD_FAILURE
 unsigned rejected_loads=0;std::ofstream rejected{"/output/owner-load-failure.csv"},rejected_times{"/output/owner-load-failure-timings.csv"};
#endif
#ifdef RT_OWNER_EFFECTS
 unsigned effect_rollbacks=0;std::ofstream effects{"/output/owner-effects.csv"};
#endif
#ifdef RT_OWNER_EFFECT_REMOVAL
 unsigned inverse_refusals=0,inverse_reentries=0,inverse_reopens=0;long long inverse_refuse_ns=0;
 std::ofstream inverses{"/output/owner-effect-removal.csv"},inverse_times{"/output/owner-effect-removal-timings.csv"};
#endif
 OwnerOwner(bool mode,std::atomic<unsigned> *errors):compiled(mode),failures(errors){
  states<<"trial,event,current,generation,binding,closed,handle0,state0,handle1,state1,holder0,holder1,complete_control_state\n";programs<<"trial,variant,handle,fd,program_id,slots,jit_bytes,functions,state_map_id\n";timings<<"trial,prepare_ns,publish_ns,retire_ns\n";markers<<"event,variant,before,after,operation,index,result\n";children<<"trial,event,owner_version,child_version,holder,ticket,complete_control_state\n";
#ifdef RT_OWNER_ABORT
  aborts<<"trial,event,result,current,binding,closed,holder0,holder1,candidate_handle,candidate_state,generation,complete_control_state\n";abort_times<<"trial,reopen_ns,discard_ns\n";
#endif
#ifdef RT_OWNER_LOAD_FAILURE
  rejected<<"trial,event,result,current,binding,closed,holder,next_handle,candidate_handle,candidate_state,complete_control_state\n";rejected_times<<"trial,rejected_load_ns\n";
#endif
#ifdef RT_OWNER_EFFECTS
  effects<<"trial,event,result,binding,closed,handle0,reference_state0,ledger_owner0,ledger_state0,applied0,handle1,reference_state1,ledger_owner1,ledger_state1,applied1,cell0_owner,cell0_target,cell0_inc,cell1_owner,cell1_target,cell1_inc,complete_effect_storage\n";
#endif
#ifdef RT_OWNER_EFFECT_REMOVAL
  inverses<<"trial,event,result,current,binding,closed,generation,handle0,state0,ledger_state0,applied0,handle1,state1,ledger_state1,applied1,holder0,holder1,complete_control_state\n";
  inverse_times<<"trial,refused_inverse_ns,reopen_ns\n";
#endif
  for(unsigned v=1;v<=2;++v){std::ifstream f("/owner-contract"+std::to_string(v)+".bin",std::ios::binary);f.read((char *)&contracts[v-1],sizeof(contracts[0]));if(!f)std::exit(33);}
  if(compiled){outer=bpf_object__open_file("/runtime-owner.o",nullptr);if(libbpf_get_error(outer))std::exit(33);auto *program=bpf_object__find_program_by_name(outer,"rt_runtime_manager");if(!program)std::exit(33);
   bpf_program__set_log_level(program,2);bpf_program__set_log_buf(program,log.data(),log.size());int error=bpf_object__load(outer);std::ofstream("/output/outer-owner-verifier.log")<<log.data();bpf_program__set_log_buf(program,nullptr,0);if(error)std::exit(33);outer_fd=bpf_program__fd(program);memory.locate(outer,bpf_object__find_map_by_name(outer,".bss"),".bss","rt_runtime_owner",sizeof(data));}
  data.binding.closed=1;data.required=contracts[0];write();
 }
 void expect(long long result,long long wanted,const char *event){if(result!=wanted){fprintf(stderr,"owner handover %s: %lld expected %lld\n",event,result,wanted);++*failures;}}
 void read(){if(compiled)memory.read(&data,sizeof(data));else data=native_outer_owner;}
 void write(){if(compiled)memory.write(&data,sizeof(data));else native_outer_owner=data;}
 long long invoke(unsigned operation,unsigned index=0,ebpfos_u64 expected=0,unsigned from=0,unsigned to=0){rt_runtime_request request={};request.operation=operation;request.index=index;request.expected=expected;request.from=from;request.to=to;
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);if(bpf_prog_test_run_opts(outer_fd,&run)||run.retval)std::exit(33);}else if(native_outer_manager(&request))std::exit(33);read();return request.response;
 }
 void observe(unsigned trial,const char *event){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;states<<trial<<','<<event<<','<<current+1<<','<<data.inventory.generation<<','<<data.binding.code_version<<','<<data.binding.closed;
  for(auto &ref:data.references)states<<','<<ref.handle<<','<<ref.state;states<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)states<<digits[bytes[i]>>4]<<digits[bytes[i]&15];states<<'\n';states.flush();
#ifdef RT_OWNER_EFFECTS
  effect_record(trial,event,0);
#endif
 }
 int fd()const{return data.references[current].fd;}
 void child(unsigned trial,const char *event,struct rt_runtime_owner state){children<<trial<<','<<event<<','<<current+1<<','<<state.binding.code_version<<','<<state.slots[1].record.holders<<','<<state.slots[1].incarnation<<',';for(auto &ref:state.references)ref.fd=0;auto *bytes=(const unsigned char *)&state;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)children<<digits[bytes[i]>>4]<<digits[bytes[i]&15];children<<'\n';children.flush();}
 bpf_object *object()const{return objects[current];}
 void prepare(unsigned trial,unsigned next,bool reject=false,const std::function<void(const char *,long long)> &observation={}){(void)reject;(void)observation;objects[next]=bpf_object__open_file(next?"/owner2.o":"/owner1.o",nullptr);if(libbpf_get_error(objects[next]))std::exit(33);const char *names[]={".bss",".data.reply.hold"};
  for(unsigned i=0;i<2;++i){maps[next][i]=bpf_object__find_map_by_name(objects[next],names[i]);if(!maps[next][i])std::exit(33);if(objects[current] && next!=current && bpf_map__reuse_fd(maps[next][i],bpf_map__fd(maps[current][i])))std::exit(33);}
  if(bpf_object__prepare(objects[next]))std::exit(33);auto *program=bpf_object__find_program_by_name(objects[next],"rt_runtime_manager");if(!program)std::exit(33);read();data.description={(unsigned)bpf_program__type(program),bpf_program__flags(program)|BPF_F_SLEEPABLE,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[next])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long long)log.data()};
  if(data.description.instructions>RT_RUNTIME_INSTRUCTIONS || data.description.functions>64)std::exit(33);memcpy(data.instructions,bpf_program__insns(program),data.description.instructions*sizeof(bpf_insn));memcpy(data.functions,bpf_program__func_info(program),data.description.functions*sizeof(bpf_func_info));data.contracts[next]=contracts[next];write();
#ifdef RT_OWNER_LOAD_FAILURE
  if(reject){auto saved=data.instructions[0];if(trial%2){data.instructions[0]={};data.instructions[0].code=BPF_ALU64|BPF_MOV|BPF_X;data.instructions[0].dst_reg=BPF_REG_0;data.instructions[0].src_reg=BPF_REG_9;}else data.instructions[0].code=0xff;write();auto before=data;
   rejected_record(trial,"before_rejected_load",0,next);if(observation)observation("before_rejected_load",0);
   memset(log.data(),0,log.size());auto started=std::chrono::steady_clock::now();auto result=invoke(RT_RUNTIME_LOAD,next);auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();expect(result,trial%2?-EACCES:-EINVAL,"stock verifier refuses invalid unpublished owner");++rejected_loads;
   std::ofstream("/output/owner-rejected-"+std::to_string(trial)+"-verifier.log")<<log.data();*failures+=memcmp(&before,&data,offsetof(struct rt_runtime_owner,description))!=0;
   bpf_prog_info old_info={};unsigned old_size=sizeof(old_info);if(bpf_prog_get_info_by_fd(data.references[current].fd,&old_info,&old_size))std::exit(33);
   rejected_record(trial,"rejected_load_preserves_old_owner",result,next);if(observation)observation("rejected_load_preserves_old_owner",result);
   data.instructions[0]=saved;write();rejected_times<<trial<<','<<elapsed<<'\n';rejected_times.flush();
  }
#endif
  memset(log.data(),0,log.size());expect(invoke(RT_RUNTIME_LOAD,next),0,"owned owner-code load");++loads;std::ofstream("/output/owner-code-"+std::to_string(trial)+"-"+std::to_string(next)+"-"+std::to_string(data.references[next].handle)+"-verifier.log")<<log.data();
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[next].fd,&info,&size))std::exit(33);bpf_map_info map_info={};size=sizeof(map_info);if(bpf_map_get_info_by_fd(bpf_map__fd(maps[next][0]),&map_info,&size))std::exit(33);
  programs<<trial<<','<<next+1<<','<<data.references[next].handle<<','<<data.references[next].fd<<','<<info.id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.nr_func_info<<','<<map_info.id<<'\n';programs.flush();expect(invoke(RT_RUNTIME_SELECT,next),0,"typed owner-code selection");observe(trial,"owner_code_prepared");
#ifdef RT_OWNER_LOAD_FAILURE
  if(reject){rejected_record(trial,"valid_retry_prepared",0,next);if(observation)observation("valid_retry_prepared",0);}
#endif
 }
 void bootstrap(){prepare(99,0);expect(invoke(RT_RUNTIME_SCAN),0,"absent owner-code drain");expect(invoke(RT_RUNTIME_PUBLISH),0,"initial owner-code publication");++publications;observe(99,"initial_owner_code");}
 ebpfos_u64 enter(unsigned index){auto ticket=invoke(RT_RUNTIME_ENTER,index);if(ticket<=0)std::exit(33);expect(invoke(RT_RUNTIME_CHANGE,index,ticket,EBPFOS_PENDING_ENTRY,EBPFOS_EXECUTING),0,"owner-code entry executes");return ticket;}
 void leave(unsigned index,ebpfos_u64 ticket){expect(invoke(RT_RUNTIME_CHANGE,index,ticket,EBPFOS_EXECUTING,0),0,"owner-code call returned");}
 void marker(const char *event,const rt_runtime_request &request,unsigned version){*failures+=request.before!=version || request.after!=version;markers<<event<<','<<version<<','<<request.before<<','<<request.after<<','<<request.operation<<','<<request.index<<','<<request.response<<'\n';markers.flush();++frames;}
#ifdef RT_OWNER_LOAD_FAILURE
 void rejected_record(unsigned trial,const char *event,long long result,unsigned next){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;rejected<<trial<<','<<event<<','<<result<<','<<current+1<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.slots[0].record.holders<<','<<data.owner.next_handle<<','<<data.references[next].handle<<','<<data.references[next].state<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)rejected<<digits[bytes[i]>>4]<<digits[bytes[i]&15];rejected<<'\n';rejected.flush();}
#endif
#ifdef RT_OWNER_ABORT
 void abort_record(unsigned trial,const char *event,long long result,unsigned next){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;aborts<<trial<<','<<event<<','<<result<<','<<current+1<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<','<<data.references[next].handle<<','<<data.references[next].state<<','<<data.inventory.generation<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)aborts<<digits[bytes[i]>>4]<<digits[bytes[i]&15];aborts<<'\n';aborts.flush();}
 void abort_held(unsigned trial,unsigned next){auto old=data.references[current].handle;auto candidate=data.references[next].handle;int candidate_fd=data.references[next].fd;
  data.contracts[next].layouts[0]^=1;write();expect(invoke(RT_RUNTIME_SELECT,next),-EPROTO,"incompatible owner candidate refuses selection");abort_record(trial,"candidate_type_refused",-EPROTO,next);
  expect(invoke(RT_RUNTIME_PUBLISH,next),-EPROTO,"incompatible owner candidate refuses publication");abort_record(trial,"candidate_publication_refused",-EPROTO,next);
  expect(invoke(RT_RUNTIME_REOPEN,0,~0ULL),-ESTALE,"abort cannot reopen another owner version");abort_record(trial,"wrong_abort_version_refused",-ESTALE,next);
  auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,next,candidate),0,"discard unpublished owner while old call is active");++closes;++aborted;auto discard_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();abort_record(trial,"unpublished_candidate_closed",0,next);
  rt_runtime_request request={};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);expect(bpf_prog_test_run_opts(candidate_fd,&run),-EBADF,"discarded candidate descriptor refuses execution");
  expect(invoke(RT_RUNTIME_RELEASE,current,candidate),-ESTALE,"discarded candidate handle cannot close old owner");abort_record(trial,"discarded_handle_refused",-ESTALE,next);
  started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"abort reopens unchanged old owner with active call");auto reopen_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();abort_record(trial,"old_owner_reopened_with_active_call",0,next);
  expect(invoke(RT_RUNTIME_REOPEN,0,old),-EALREADY,"duplicate abort cannot reopen an open owner");abort_record(trial,"duplicate_abort_refused",-EALREADY,next);refusals+=6;
  bpf_object__close(objects[next]);objects[next]=nullptr;abort_times<<trial<<','<<reopen_ns<<','<<discard_ns<<'\n';abort_times.flush();
 }
 void reclosed(unsigned trial,unsigned next){expect(invoke(RT_RUNTIME_GATE),0,"close resumed owner for a fresh candidate");++reentries;abort_record(trial,"resumed_old_owner_reclosed",0,next);}
#endif
#ifdef RT_OWNER_EFFECTS
 void effect_record(unsigned trial,const char *event,long long result){read();effects<<trial<<','<<event<<','<<result<<','<<data.binding.code_version<<','<<data.binding.closed;
  for(auto &reference:data.references)effects<<','<<reference.handle<<','<<reference.state<<','<<reference.ledger.owner<<','<<reference.ledger.state<<','<<reference.ledger.applied;
  for(unsigned i=0;i<2;++i){auto &cell=data.registry.cells[i];effects<<','<<cell.owner<<','<<cell.target<<','<<cell.incarnation;}
  auto hex=[&](const void *pointer,unsigned size){auto *bytes=(const unsigned char *)pointer;static const char digits[]="0123456789abcdef";for(unsigned i=0;i<size;++i)effects<<digits[bytes[i]>>4]<<digits[bytes[i]&15];};
  effects<<',';hex(&data.registry,sizeof(data.registry));for(auto &reference:data.references)hex(&reference.ledger,sizeof(reference.ledger));effects<<'\n';effects.flush();
 }
 void rollback_effects(unsigned trial,unsigned next){auto registry=data.registry;auto binding=data.binding;auto reference=data.references[next].registration.reference;
  // A stale second registration is discovered after the first was applied.
  data.references[next].ledger.records[1].before.target^=1;write();effect_record(trial,"before_partial_effect_publication",0);
  expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"partial owner registration publication rolls back");++effect_rollbacks;++refusals;
  *failures+=memcmp(&registry,&data.registry,sizeof(registry)) || memcmp(&binding,&data.binding,sizeof(binding)) || memcmp(&reference,&data.references[next].registration.reference,sizeof(reference));
  auto &ledger=data.references[next].ledger;*failures+=ledger.state!=EBPFOS_EFFECT_ROLLED_BACK || ledger.applied || ledger.records[0].state!=EBPFOS_EFFECT_REVERSED || ledger.records[1].state!=EBPFOS_EFFECT_PENDING;
  effect_record(trial,"first_registration_reversed_old_routes_preserved",-ESTALE);
  expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"rolled-back publication keeps owner admission closed");++refusals;
  expect(invoke(RT_RUNTIME_SELECT,next),0,"reprepare both typed owner registrations after rollback");effect_record(trial,"both_registrations_reprepared",0);
  expect(invoke(RT_RUNTIME_SCAN,0,binding.code_version),0,"fresh drain after registration rollback");
 }
#endif
#ifdef RT_OWNER_EFFECT_REMOVAL
 void inverse_record(unsigned trial,const char *event,long long result){read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;
  inverses<<trial<<','<<event<<','<<result<<','<<current+1<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.inventory.generation;
  for(auto &ref:data.references)inverses<<','<<ref.handle<<','<<ref.state<<','<<ref.ledger.state<<','<<ref.ledger.applied;
  inverses<<','<<data.slots[0].record.holders<<','<<data.slots[1].record.holders<<',';auto *bytes=(const unsigned char *)&normalized;static const char digits[]="0123456789abcdef";
  for(unsigned i=0;i<offsetof(struct rt_runtime_owner,description);++i)inverses<<digits[bytes[i]>>4]<<digits[bytes[i]&15];inverses<<'\n';inverses.flush();
 }
 void refuse_inverse(unsigned trial,const std::function<void(const char *,long long)> &observation={}){
  read();auto old=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,old),0,"fresh drain before owner inverse refusal");
  auto saved=data.references[current].ledger.records[1].after.target;
  // Invalid cold journal input: executable routes themselves are unchanged.
  data.references[current].ledger.records[1].after.target^=1;write();auto before=data;
  inverse_record(trial,"before_inverse_refusal",0);if(observation)observation("before_inverse_refusal",0);
  auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_REMOVE,current,old),-ESTALE,"second invalid inverse refuses before clearing either owner route");
  inverse_refuse_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++inverse_refusals;++refusals;
  before.inventory.generation+=2;*failures+=memcmp(&before,&data,offsetof(struct rt_runtime_owner,description))!=0;
  bpf_prog_info info={};unsigned size=sizeof(info);if(bpf_prog_get_info_by_fd(data.references[current].fd,&info,&size))std::exit(33);
  inverse_record(trial,"inverse_refused_routes_and_descriptor_retained",-ESTALE);if(observation)observation("inverse_refused_routes_and_descriptor_retained",-ESTALE);
  data.references[current].ledger.records[1].after.target=saved;write();inverse_record(trial,"inverse_repaired_closed",0);if(observation)observation("inverse_repaired_closed",0);
 }
 void recover_inverse(unsigned trial,const std::function<long long(unsigned)> &reentry,const std::function<void(const char *,long long)> &observation){
  refuse_inverse(trial,observation);auto old=data.references[current].handle;auto started=std::chrono::steady_clock::now();
  expect(invoke(RT_RUNTIME_REOPEN,0,old),0,"resume unchanged old owner after repairing refused inverse");++inverse_reopens;
  auto reopened_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();inverse_record(trial,"old_owner_reopened",0);observation("old_owner_reopened",0);
  expect(invoke(RT_RUNTIME_REOPEN,0,old),-EALREADY,"duplicate inverse recovery cannot reopen twice");++refusals;inverse_record(trial,"duplicate_reopen_refused",-EALREADY);observation("duplicate_reopen_refused",-EALREADY);
  for(unsigned route=0;route<2;++route){auto execution=enter(route);expect(reentry(route),-EBUSY,"actual resumed owner refuses overwriting its retained child program");leave(route,execution);++inverse_reentries;++refusals;
   auto event=route?"old_route_1_executed":"old_route_0_executed";inverse_record(trial,event,-EBUSY);observation(event,-EBUSY);}
  expect(invoke(RT_RUNTIME_GATE),0,"close resumed owner before normal replacement");inverse_record(trial,"old_owner_reclosed",0);observation("old_owner_reclosed",0);
  inverse_times<<trial<<','<<inverse_refuse_ns<<','<<reopened_ns<<'\n';inverse_times.flush();
 }
#endif
 void close_held(unsigned trial,unsigned next){auto old=data.references[current].handle;expect(invoke(RT_RUNTIME_GATE),0,"close owner-code admission");expect(invoke(RT_RUNTIME_SCAN,0,old),-EBUSY,"active owner code blocks drain");expect(invoke(RT_RUNTIME_PUBLISH,next),-EBUSY,"active owner code blocks publication");expect(invoke(RT_RUNTIME_RELEASE,current,old),-EBUSY,"active owner code blocks retirement");expect(invoke(RT_RUNTIME_ENTER,1),-EAGAIN,"closed owner code refuses new entry");refusals+=4;++held;observe(trial,"held_owner_code_refuses");}
 void publish(unsigned trial,unsigned next,long long prepared_ns){auto old=data.references[current].handle;unsigned retiring=current;expect(invoke(RT_RUNTIME_SCAN,0,old),0,"returned owner code drains");expect(invoke(RT_RUNTIME_CHANGE,1,~0ULL,EBPFOS_SAVED_RETURN,EBPFOS_EXECUTING),-ESTALE,"stale owner-code completion refuses");expect(invoke(RT_RUNTIME_PUBLISH,next),-ESTALE,"expired owner-code zero scan refuses");refusals+=2;expect(invoke(RT_RUNTIME_SCAN,0,old),0,"refresh owner-code drain");
#ifdef RT_OWNER_EFFECTS
  rollback_effects(trial,next);
#endif
  auto started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_PUBLISH,next),0,"publish replacement owner code");auto publish_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();++publications;current=next;
  auto pending=invoke(RT_RUNTIME_ENTER,1);if(pending<=0)std::exit(33);observe(trial,"new_owner_code_pending");expect(invoke(RT_RUNTIME_RELEASE,retiring,old),-ESTALE,"new prelude invalidates old owner-code scan");++refusals;expect(invoke(RT_RUNTIME_SCAN,0,old),0,"new owner code does not pin old code");int retired_fd=data.references[retiring].fd;started=std::chrono::steady_clock::now();expect(invoke(RT_RUNTIME_RELEASE,retiring,old),0,"retire old owner-code descriptor");++closes;auto retire_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  rt_runtime_request request={};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);expect(bpf_prog_test_run_opts(retired_fd,&run),-EBADF,"retired owner descriptor refuses execution");++refusals;expect(invoke(RT_RUNTIME_RELEASE,current,old),-ESTALE,"old handle cannot close new owner code");++refusals;expect(invoke(RT_RUNTIME_CHANGE,1,pending,EBPFOS_PENDING_ENTRY,0),0,"finish new owner-code prelude");bpf_object__close(objects[retiring]);objects[retiring]=nullptr;
#ifdef RT_OWNER_ABORT
  expect(invoke(RT_RUNTIME_REOPEN,0,old),-ESTALE,"delayed abort cannot reopen retired owner version");++refusals;abort_record(trial,"late_abort_after_publication_refused",-ESTALE,retiring);
#endif
  observe(trial,"old_owner_code_closed");timings<<trial<<','<<prepared_ns<<','<<publish_ns<<','<<retire_ns<<'\n';timings.flush();
 }
 void finish(){expect(invoke(RT_RUNTIME_GATE),0,"close final owner code");auto last=data.references[current].handle;expect(invoke(RT_RUNTIME_SCAN,0,last),0,"final owner-code drain");
#ifdef RT_OWNER_EFFECT_REMOVAL
  refuse_inverse(8);expect(invoke(RT_RUNTIME_SCAN,0,last),0,"fresh drain for final current inverse retry");inverse_times<<8<<','<<inverse_refuse_ns<<",0\n";inverse_times.flush();
#endif
  expect(invoke(RT_RUNTIME_REMOVE,current,last),0,"remove final owner-code reference");++closes;observe(8,"all_owner_code_closed");std::ofstream("/output/owner-handover-verdict.csv")<<"loads,closes,publications,held_calls,refusals,frames,failures\n"<<loads<<','<<closes<<','<<publications<<','<<held<<','<<refusals<<','<<frames<<','<<*failures<<'\n';
#ifdef RT_OWNER_ABORT
  std::ofstream("/output/owner-abort-verdict.csv")<<"aborted_candidates,old_owner_reentries,failures\n"<<aborted<<','<<reentries<<','<<*failures<<'\n';
#endif
#ifdef RT_OWNER_LOAD_FAILURE
  std::ofstream("/output/owner-load-failure-verdict.csv")<<"rejected_loads,successful_loads,closes,publications,failures\n"<<rejected_loads<<','<<loads<<','<<closes<<','<<publications<<','<<*failures<<'\n';
#endif
#ifdef RT_OWNER_EFFECTS
  struct ebpfos_effect_registry empty={};*failures+=memcmp(&empty,&data.registry,sizeof(empty))!=0;
  std::ofstream("/output/owner-effect-verdict.csv")<<"partial_rollbacks,publications,closes,failures\n"<<effect_rollbacks<<','<<publications<<','<<closes<<','<<*failures<<'\n';
#endif
#ifdef RT_OWNER_EFFECT_REMOVAL
  inverse_record(8,"repaired_current_removal_completed",0);
  std::ofstream("/output/owner-effect-removal-verdict.csv")<<"inverse_refusals,reopened_versions,reentries,closes,publications,failures\n"<<inverse_refusals<<','<<inverse_reopens<<','<<inverse_reentries<<','<<closes<<','<<publications<<','<<*failures<<'\n';
#endif
  bpf_object__close(objects[current]);objects[current]=nullptr;if(outer)bpf_object__close(outer);}
};
