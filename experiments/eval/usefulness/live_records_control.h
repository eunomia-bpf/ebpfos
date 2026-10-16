// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <functional>
#include <memory>
struct EvLiveRecords {
 bool native,counted;pid_t worker=-1;int commands=-1,reports=-1;
 std::vector<Candidate> &ready;
 std::function<void(const char *,int,int)> check;
 std::ofstream events,calls,refusals,survivors;
 EvLiveRecords(bool n,bool c,std::vector<Candidate> &r,std::function<void(const char *,int,int)> f):
  native(n),counted(c),ready(r),check(f),events("/output/live-records.csv"),calls("/output/live-records-calls.csv"),refusals("/output/live-records-refusals.csv"),survivors("/output/live-records-survivors.csv") {
  events<<"label,requested_version,active_version,phase,sequence,pid,arena,begin_ns,end_ns,transactions,snapshots,checksum,transaction_ns,wait_ns,open_ns,finish_ns,vmas,remaining,data_ok\n";
  calls<<"sequence,active_version,observed_version,function,before,after,calls,lookup_rc\n";
  refusals<<"sequence,active_version,admission_rc,admission_ns,entry_matched,reported_state\n";
  survivors<<"sequence,active_version,attempted,admission_rc,admission_begin_ns,admission_end_ns,work_begin_ns,commit_end_ns,batch_end_ns,transactions_before,transactions_after,snapshots_before,snapshots_after,entry_matched,reported_state\n";
 }
 void send(unsigned operation,unsigned sequence,uint64_t rounds=0) {
  ev_live_command command{operation,sequence,rounds};check("live-record-command",ev_lifecycle_transfer(commands,&command,sizeof(command),1),0);
 }
 ev_live_sample receive(unsigned phase,unsigned requested,unsigned active,const std::string &label) {
  ev_live_sample s{};int rc=ev_lifecycle_transfer(reports,&s,sizeof(s),0);check("live-record-report",rc,0);
  if(rc)return s;
  check("live-record-phase",s.phase,phase);check("live-record-same-process",s.pid==uint64_t(worker),1);check("live-record-data",s.data_ok,1);
  events<<label<<','<<requested<<','<<active<<','<<s.phase<<','<<s.sequence<<','<<s.pid<<','<<s.arena<<','<<s.begin_ns<<','<<s.end_ns<<','<<s.transactions<<','<<s.snapshots<<','<<s.checksum<<','<<s.transaction_ns<<','<<s.wait_ns<<','<<s.open_ns<<','<<s.finish_ns<<','<<s.vmas<<','<<s.remaining<<','<<s.data_ok<<'\n';events.flush();return s;
 }
 bool start(unsigned active) {
  int input[2],output[2];if(pipe(input)||pipe(output))return false;
  worker=fork();if(worker<0)return false;
  if(!worker){close(input[1]);close(output[0]);std::string in=std::to_string(input[0]),out=std::to_string(output[1]);execl("/live-records-bench","live-records-bench",in.c_str(),out.c_str(),"/output/live-records",(char*)nullptr);_exit(127);}
  close(input[0]);close(output[1]);commands=input[1];reports=output[0];
  auto s=receive(EV_LR_READY,1,active,"ready");return s.pid==uint64_t(worker)&&s.data_ok;
 }
 int snapshot(std::vector<unsigned long long> &values) {
  unsigned versions=native?1:2;values.assign(versions*ready.size(),0);if(!counted)return 0;
  int cpus=libbpf_num_possible_cpus();if(cpus<1)return -1;std::vector<__u64> per_cpu(cpus);
  for(unsigned v=0;v<versions;++v)for(unsigned i=0;i<ready.size();++i){unsigned key=3*(RT_ENTRY_CAPACITY*2)+v*RT_ENTRY_CAPACITY+i;
   int rc=bpf_map_lookup_elem(hit_map,&key,per_cpu.data());if(rc)return rc;
   for(auto value:per_cpu)values[v*ready.size()+i]+=value;
  }return 0;
 }
 ev_live_sample batch(unsigned sequence,unsigned requested,unsigned active,const std::string &label="batch") {
  std::vector<unsigned long long> before,after;count_phase(0);int first=snapshot(before);if(counted)check("live-record-counter-before",first,0);
  count_phase(3);send(EV_LR_BATCH,sequence,16384);auto sample=receive(EV_LR_BATCH_DONE,requested,active,label);count_phase(0);
  int last=snapshot(after);if(counted){check("live-record-counter-after",last,0);
   for(unsigned v=0;!first&&!last&&v<(native?1u:2u);++v)for(unsigned i=0;i<ready.size();++i){unsigned at=v*ready.size()+i;
    calls<<sequence<<','<<active<<','<<(native?0:v+1)<<','<<ready[i].name<<','<<before[at]<<','<<after[at]<<','<<after[at]-before[at]<<",0\n";}
   calls.flush();}return sample;
 }
 template<class Switch>void balanced(Loaded &manager,rt_entry_request &r,std::ofstream &timing,std::ofstream &journal,std::ofstream &bytes,
  const std::string &fault_name,const std::string &fault_object,const std::string &fault_fields,Switch switch_to) {
  std::ofstream order("/output/balanced-order.csv");
  order<<"trial,block,position,requested_version,active_version,warm_sequence,measured_sequence\n";
  uint32_t seed=uint32_t(strtoul(getenv("EV_BALANCED_RECORDS"),nullptr,10));if(!seed)seed=1;
  bool refused[3]={};
  for(unsigned block=0;block<8;++block){
   seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;
   for(unsigned position=0;position<4;++position){
    unsigned trial=block*4+position,target=1+((position==1||position==2)^(seed&1));
    switch_to(target,"balanced-select-"+std::to_string(trial));unsigned active=native?0:r.state;
    if(!native&&trial>=4&&!refused[target]&&!fault_name.empty()){
     auto begin=now_ns();auto bad=load(fault_object.c_str(),fault_name.c_str(),fault_fields.c_str(),"/output/balanced-faulty-"+std::to_string(target));auto elapsed=now_ns()-begin;
     int rc=bad.rc;check("balanced-fault-refused",rc<0,1);close(bad);
     auto resident=std::find_if(ready.begin(),ready.end(),[&](const Candidate &c){return c.name==fault_name;});
     bool matched=resident!=ready.end()&&code(manager,r,journal,bytes,*resident,active,"balanced-after-refusal");
     check("balanced-fault-entry",matched,1);check("balanced-fault-state",r.state,active);
     refusals<<trial<<','<<active<<','<<rc<<','<<elapsed<<','<<matched<<','<<r.state<<'\n';refusals.flush();refused[target]=true;
    }
    batch(1000+trial,target,active,"balanced-warm");batch(2000+trial,target,active,"balanced-measured");
    order<<trial<<','<<block<<','<<position<<','<<target<<','<<active<<','<<1000+trial<<','<<2000+trial<<'\n';order.flush();
   }
  }
  if(!native){r.operation=4;check("balanced-native-rollback",measured_request(manager,r,timing,"balanced-native-rollback"),0);
   for(auto &c:ready)check("balanced-native-entry",code(manager,r,journal,bytes,c,0,"balanced-native"),1);}
  batch(3000,0,0,"balanced-native-batch");
  send(EV_LR_CLOSE,3001);auto last=receive(EV_LR_CLEANUP,0,0,"balanced-cleanup");check("balanced-arena-released",last.remaining,0);
  close(commands);close(reports);int status=0;check("balanced-wait",waitpid(worker,&status,0)==worker,1);check("balanced-worker",status,0);
 }
 template<class Switch>void controlled(Loaded &manager,rt_entry_request &r,std::ofstream &timing,std::ofstream &journal,std::ofstream &bytes,
  const std::string &fault_name,const std::string &fault_object,const std::string &fault_fields,Switch switch_to) {
  auto resident=std::find_if(ready.begin(),ready.end(),[](const Candidate &c){return c.name=="is_mergeable_anon_vma";});
  check("live-record-resident",resident!=ready.end(),1);if(resident==ready.end())return;
  for(unsigned i=0;i<6;++i){unsigned target=i%2?2:1;count_phase(0);send(EV_LR_OPEN,i);auto opened=receive(EV_LR_OPENED,target,native?0:r.state,"opened");
   uint64_t admission_begin=0,admission_end=0;int admission_rc=0;bool attempted=false;
   if(!native&&(i==1||i==2)&&!fault_name.empty()){
    int state=r.state;admission_begin=now_ns();auto bad=load(fault_object.c_str(),fault_name.c_str(),fault_fields.c_str(),"/output/live-records-faulty-"+std::to_string(i));admission_end=now_ns();auto duration=admission_end-admission_begin;int rc=bad.rc;admission_rc=rc;attempted=true;check("live-record-fault-refused",rc<0,1);close(bad);
    bool matched=code(manager,r,journal,bytes,*resident,state,"live-record-fault");check("live-record-fault-entry",matched,1);check("live-record-fault-state",r.state,state);
    refusals<<i<<','<<state<<','<<rc<<','<<duration<<','<<matched<<','<<r.state<<'\n';refusals.flush();
   }
   if(getenv("EV_AFTER_REFUSAL")&&(i==1||i==2)){
    unsigned active=native?0:r.state;auto begin=now_ns();
    send(EV_LR_FINISH,i);auto committed=receive(EV_LR_COMMITTED,active,active,"after-refusal-committed");
    auto done=batch(100+i,active,active,"after-refusal-batch");
    bool matched=native||code(manager,r,journal,bytes,*resident,active,"after-refusal-work");
    check("after-refusal-work-entry",matched,1);if(!native)check("after-refusal-work-state",r.state,active);
    check("after-refusal-work-transactions",done.transactions-opened.transactions,16385);
    check("after-refusal-work-snapshots",done.snapshots-opened.snapshots,17);
    survivors<<i<<','<<active<<','<<attempted<<','<<admission_rc<<','<<admission_begin<<','<<admission_end<<','<<begin<<','<<committed.end_ns<<','<<done.end_ns<<','<<opened.transactions<<','<<done.transactions<<','<<opened.snapshots<<','<<done.snapshots<<','<<matched<<','<<(native?0:r.state)<<'\n';survivors.flush();
    send(EV_LR_OPEN,i);receive(EV_LR_OPENED,target,active,"after-refusal-reopened");
   }
   switch_to(target,"live-record-switch-"+std::to_string(i));
   if(!native)check("live-record-active-entry",code(manager,r,journal,bytes,*resident,target,"live-record-switch"),1);
   send(EV_LR_FINISH,i);receive(EV_LR_COMMITTED,target,native?0:r.state,"committed");batch(i,target,native?0:r.state);
  }
  send(EV_LR_OPEN,6);receive(EV_LR_OPENED,0,native?0:r.state,"rollback-opened");
  if(!native){r.operation=4;check("live-record-native-rollback",measured_request(manager,r,timing,"live-record-native-rollback"),0);check("live-record-native-entry",code(manager,r,journal,bytes,*resident,0,"live-record-native"),1);}
  send(EV_LR_STATE,6);receive(EV_LR_STATE_SAMPLE,0,native?0:r.state,"after-code-rollback");
  send(EV_LR_FINISH,6);receive(EV_LR_COMMITTED,0,native?0:r.state,"native-committed");batch(6,0,native?0:r.state);
  send(EV_LR_CLOSE,7);auto last=receive(EV_LR_CLEANUP,0,native?0:r.state,"cleanup");check("live-record-arena-released",last.remaining,0);
  close(commands);close(reports);int status=0;check("live-record-wait",waitpid(worker,&status,0)==worker,1);check("live-record-worker",status,0);
 }
};
