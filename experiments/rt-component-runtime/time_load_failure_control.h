// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic load inputs and observations; the compiled C loader owns references.
 unsigned rejected_loads=0;
 std::ofstream rejected("/output/load-failures.csv"),rejected_times("/output/load-failure-timings.csv");
 rejected<<"trial,event,result,binding,closed,holder,next_handle,candidate_handle,candidate_state,input_storage,old_storage,new_storage,complete_control_state\n";
 rejected_times<<"trial,rejected_load_ns\n";
 auto rejected_record=[&](unsigned trial,const char *event,long long result,unsigned next){
  read();auto normalized=data;for(auto &ref:normalized.references)ref.fd=0;
  auto before=old_value();auto after=new_value();
  rejected<<trial<<','<<event<<','<<result<<','<<data.binding.code_version<<','<<data.binding.closed<<','<<data.slots[0].record.holders<<','<<data.owner.next_handle<<','<<data.references[next].handle<<','<<data.references[next].state<<','<<hex(&data.arrivals[1],sizeof(data.arrivals[1]))<<','<<hex(&before,sizeof(before))<<','<<hex(&after,sizeof(after))<<','<<hex(&normalized,offsetof(struct rt_runtime_owner,description))<<'\n';rejected.flush();
 };
 auto reject_candidate=[&](unsigned trial,unsigned next){
  const auto instruction=data.instructions[0];const auto before=data;const auto old_record=old_value();const auto new_record=new_value();
  failures+=!data.binding.closed || data.slots[0].record.holders!=EBPFOS_EXECUTING ||
#ifdef RT_OWNER_ARRIVAL_TRIPLET
   data.arrivals[1].base.state!=EBPFOS_ARRIVAL_WAITING;
#else
   data.arrivals[1].state!=EBPFOS_ARRIVAL_WAITING;
#endif
  if(trial%2){data.instructions[0]={};data.instructions[0].code=BPF_ALU64|BPF_MOV|BPF_X;data.instructions[0].dst_reg=BPF_REG_0;data.instructions[0].src_reg=BPF_REG_9;}else data.instructions[0].code=0xff;
  write();rejected_record(trial,"before_rejected_load",0,next);memset(log.data(),0,log.size());
  auto started=std::chrono::steady_clock::now();auto result=invoke(RT_RUNTIME_LOAD,next);
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-started).count();
  expect(result,trial%2?-EACCES:-EINVAL,"verifier refuses unpublished replacement");++rejected_loads;
  std::ofstream("/output/rejected-"+std::to_string(trial)+"-verifier.log")<<log.data();
  auto retained_old=old_value();auto retained_new=new_value();
  failures+=memcmp(&before,&data,offsetof(struct rt_runtime_owner,description)) || memcmp(&old_record,&retained_old,sizeof(old_record)) || memcmp(&new_record,&retained_new,sizeof(new_record));
  bpf_prog_info old_info={};unsigned size=sizeof(old_info);if(bpf_prog_get_info_by_fd(data.references[current].fd,&old_info,&size))std::exit(6);
  rejected_record(trial,"rejected_load_preserves_old_call_and_input",result,next);
  data.instructions[0]=instruction;write();rejected_record(trial,"exact_instruction_restored",0,next);
  rejected_times<<trial<<','<<elapsed<<'\n';rejected_times.flush();
 };
