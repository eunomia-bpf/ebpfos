// SPDX-License-Identifier: GPL-2.0-only
// Guest-only source-effect observations. Publication and inverse policy run in C BPF.
struct PendingEffects {
 unsigned long saved_mask=0,mask=0;unsigned phase=0,trial=0;int signal=0;
 std::ofstream boundaries{"/output/pending-effects-boundaries.csv"};
 std::ofstream receipts{"/output/pending-effects-receipts.csv"};
 std::ofstream failures{"/output/pending-effects-failures.csv"};
 PendingEffects(){
  boundaries<<"phase,trial,boundary,pending\n";
  receipts<<"phase,trial,index,payload,signal,queue_code,sender_checked,empty_errno,pending_cleared,mask_restored\n";
  failures<<"phase,trial,operation,result,state,applied,epoch,token,binding_epoch,binding_preserved,other_journals_unchanged\n";
 }
 unsigned payload(unsigned i)const{return 0x52540000U|(phase<<12)|(trial<<4)|i;}
 void pending(const char *boundary){unsigned long value=0;need(!syscall(SYS_rt_sigpending,&value,8)&&(value&mask),"accepted realtime signal remains pending");boundaries<<phase<<','<<trial<<','<<boundary<<",1\n";boundaries.flush();}
 void begin(unsigned p,unsigned t){
  phase=p;trial=t;signal=SIGRTMIN+26;mask=1UL<<(signal-1);unsigned long before=0;
  need(!syscall(SYS_rt_sigprocmask,SIG_BLOCK,&mask,&saved_mask,8),"block retained-effect signal");
  need(!syscall(SYS_rt_sigpending,&before,8)&&!(before&mask),"effect queue starts empty");
  for(unsigned i=0;i<3;++i){siginfo_t info={};info.si_signo=signal;info.si_code=SI_QUEUE;info.si_pid=getpid();info.si_uid=getuid();info.si_value.sival_int=(int)payload(i);need(!syscall(SYS_rt_tgsigqueueinfo,getpid(),syscall(SYS_gettid),signal,&info),"accept distinct queued signal payload");}
  pending("accepted");
 }
 void finish(){
  pending("before_consume");struct timespec zero={};siginfo_t info[3]={};
  for(unsigned i=0;i<3;++i)need(syscall(SYS_rt_sigtimedwait,&mask,&info[i],&zero,8)==signal&&info[i].si_code==SI_QUEUE&&info[i].si_pid==getpid()&&info[i].si_uid==getuid()&&(unsigned)info[i].si_value.sival_int==payload(i),"accepted payload delivered once in source order");
  siginfo_t extra={};errno=0;long result=syscall(SYS_rt_sigtimedwait,&mask,&extra,&zero,8);int empty=errno;need(result==-1&&empty==EAGAIN,"no duplicate accepted source signal");
  unsigned long remaining=0,restored=0;need(!syscall(SYS_rt_sigpending,&remaining,8)&&!(remaining&mask),"retained-effect queue completely consumed");
  need(!syscall(SYS_rt_sigprocmask,SIG_SETMASK,&saved_mask,nullptr,8)&&!syscall(SYS_rt_sigprocmask,SIG_SETMASK,nullptr,&restored,8)&&restored==saved_mask,"restore exact effect mask");
  for(unsigned i=0;i<3;++i)receipts<<phase<<','<<trial<<','<<i<<','<<payload(i)<<','<<signal<<','<<info[i].si_code<<",1,"<<empty<<",1,1\n";receipts.flush();
 }
 void refusal(const char *operation,int result,const ebpfos_tracing_set &s,bool binding,bool others){
  failures<<phase<<','<<trial<<','<<operation<<','<<result<<','<<s.state<<','<<s.applied<<','<<s.epoch<<','<<s.update_token<<','<<s.bindings[0].epoch<<','<<binding<<','<<others<<'\n';failures.flush();
 }
};
