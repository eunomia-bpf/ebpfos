/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <signal.h>
struct FaultShared {
 Shared regular;
 alignas(64) uint64_t stable_calls=0,stable_begin=0,stable_end=0;
 int stable_ready=0,stable_errors=0,fault_ready=0,fault_go=0,fault_returned=0;
};
static unsigned retirePolicy(unsigned id){
 auto deadline=now()+5000000000ULL;unsigned attempts=0;
 do{++attempts;errno=0;int held=bpf_prog_get_fd_by_id(id);
  if(held<0){require(errno==ENOENT,"program retirement errno");return attempts;}
  close(held);usleep(25000);
 }while(now()<deadline);
 throw std::runtime_error("program did not retire");
}
static void waitFlag(int *flag,const char *message){
 auto deadline=now()+30000000000ULL;
 while(!__atomic_load_n(flag,__ATOMIC_ACQUIRE)&&now()<deadline)usleep(1000);
 require(__atomic_load_n(flag,__ATOMIC_ACQUIRE),message);
}
static void runSchedulerFaultTrial(bpf_object *manager,RtSourceCompatibility &compatibility,
 const llvm::json::Value &extension,unsigned original,int stable_view,unsigned stable_id,unsigned iterations){
 auto effects=RtSourceCompatibility::read("/loop.json");std::string reason;unsigned compared=0;
 require(!compatibility.check({{"__x64_sys_sched_yield",effects,extension}},reason,compared,RtSourceCompatibility::Domain::ClosedSyscall),"co-running loop source effects");
 unsigned fault_id=0;llvm::json::Object proof;
 int fault_view=bindVerifiedPolicy(manager,original,"__x64_sys_sched_yield","__wk_load_test","/loop.o",
  "/output/loop-verifier.log","/output/loop.btf",2,fault_id,proof);
 compatibility.published({{"__x64_sys_sched_yield",effects,extension}});
 std::ofstream("/output/fault-effects.json")<<llvm::formatv("{0}",llvm::json::Value(llvm::json::Object{
  {"allowed",true},{"compared_versions",compared},{"compiler_fault_operation","bpf_ebpfos_task_view_revoke"},{"proof",std::move(proof)}})).str();
 printf("binding,0,checked_loop,0,0,0,0,0,0,0,1\n");fflush(stdout);
 auto *shared=static_cast<FaultShared *>(mmap(nullptr,sizeof(FaultShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0));
 require(shared!=MAP_FAILED,"fault counters");new(shared) FaultShared;
 pid_t peer=fork();require(peer>=0,"fork global peer");
 if(!peer){pin(0);close(stable_view);close(fault_view);uint64_t value=23,count=0;__atomic_store_n(&shared->regular.ready,1,__ATOMIC_RELEASE);
  while(!__atomic_load_n(&shared->regular.stop,__ATOMIC_ACQUIRE)){value=block(value);__atomic_store_n(&shared->regular.blocks,++count,__ATOMIC_RELEASE);}asm volatile(""::"r"(value));_exit(0);}
 waitFlag(&shared->regular.ready,"global peer ready");
 pid_t stable=fork();require(stable>=0,"fork stable policy peer");
 if(!stable){pin(2);require(!select(manager,stable_view),"select stable peer");close(stable_view);close(fault_view);
  shared->stable_begin=now();__atomic_store_n(&shared->stable_ready,1,__ATOMIC_RELEASE);uint64_t value=29,count=0;
  while(!__atomic_load_n(&shared->regular.stop,__ATOMIC_ACQUIRE)){
   value=block(value);if(syscall(SYS_sched_yield)!=0)++shared->stable_errors;
   __atomic_store_n(&shared->stable_calls,++count,__ATOMIC_RELEASE);
  }
  shared->stable_end=now();asm volatile(""::"r"(value));_exit(shared->stable_errors?1:0);}
 waitFlag(&shared->stable_ready,"stable policy peer ready");
 pid_t worker=fork();require(worker>=0,"fork fault worker");
 if(!worker){pin(0);
  phase(manager,-1,&shared->regular,0,"native",iterations);
  phase(manager,stable_view,&shared->regular,0,"private",iterations);
  require(!select(manager,fault_view),"select checked loop");close(fault_view);
  __atomic_store_n(&shared->fault_ready,1,__ATOMIC_RELEASE);waitFlag(&shared->fault_go,"last loop view fd closed");
  auto before=__atomic_load_n(&shared->stable_calls,__ATOMIC_ACQUIRE),begin=now();errno=0;
  long result=syscall(SYS_sched_yield);int error=errno;auto end=now();
  auto progress=__atomic_load_n(&shared->stable_calls,__ATOMIC_ACQUIRE)-before;
  printf("fault,0,loop_budget,%llu,0,0,0,%llu,0,%d,%u\n",(unsigned long long)(end-begin),(unsigned long long)progress,error,unsigned(result==-1));fflush(stdout);
  require(result==-1&&error==ELOOP,"compiler loop-budget failure");
  __atomic_store_n(&shared->fault_returned,1,__ATOMIC_RELEASE);
  // No manager request occurs between the guard failure and these real calls.
  phase(manager,-1,&shared->regular,0,"automatic_restored",iterations,false);fflush(stdout);_exit(0);}
 waitFlag(&shared->fault_ready,"fault worker selected");close(fault_view);fault_view=-1;
 int held=bpf_prog_get_fd_by_id(fault_id);require(held>=0,"task holds loop graph without loader/view descriptors");close(held);
 __atomic_store_n(&shared->fault_go,1,__ATOMIC_RELEASE);waitFlag(&shared->fault_returned,"loop budget returned");
 // A cold compare-and-request checks the other task still owns its original
 // view. Requesting that same view leaves its policy unchanged.
 int pidfd=syscall(SYS_pidfd_open,stable,0);require(pidfd>=0,"stable peer pidfd");
 rt_task_request request{};request.operation=5;request.pidfd=pidfd;request.expected_descriptor=stable_view;request.descriptor=stable_view;
 int intact=rt_task_view_request(manager,&request);close(pidfd);require(!intact,"stable peer binding after other task's fault");
 printf("isolation,0,stable_expected_view,0,0,0,0,0,0,%d,0\n",intact);
 unsigned attempts=retirePolicy(fault_id);siginfo_t observed{};
 require(!waitid(P_PID,worker,&observed,WEXITED|WNOHANG|WNOWAIT),"faulted worker status");
 printf("retirement,0,fault_program,0,0,0,0,0,0,0,%u\n",attempts);
 printf("isolation,0,fault_program_retired_worker_alive,0,0,0,0,0,0,%u,0\n",unsigned(!observed.si_pid));fflush(stdout);
 int status=0;require(waitpid(worker,&status,0)==worker&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"fault worker completed native calls");
 __atomic_store_n(&shared->regular.stop,1,__ATOMIC_RELEASE);
 for(auto child:{peer,stable})require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"healthy peer completion");
 printf("peer,0,global,0,0,0,0,%llu,0,0,0\n",(unsigned long long)shared->regular.blocks);
 printf("peer,0,stable_policy,%llu,0,0,0,%llu,0,%u,0\n",(unsigned long long)(shared->stable_end-shared->stable_begin),(unsigned long long)shared->stable_calls,unsigned(shared->stable_errors));
 close(stable_view);attempts=retirePolicy(stable_id);
 printf("retirement,0,stable_program,0,0,0,0,0,0,0,%u\n",attempts);fflush(stdout);munmap(shared,sizeof(FaultShared));
}
