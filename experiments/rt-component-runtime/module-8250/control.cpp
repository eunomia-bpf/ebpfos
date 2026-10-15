// SPDX-License-Identifier: GPL-2.0-only
// Transport and observations. Candidate ownership stays in compiled C.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <signal.h>
#include <unistd.h>
#include <termios.h>
#include <chrono>
extern "C" {
#include "manager.h"
long ebpfos_test_sys_bpf(unsigned command,void *attributes,unsigned size) {
 long result=syscall(__NR_bpf,command,attributes,size);return result<0?-errno:result;
}
long ebpfos_test_sys_close(unsigned fd) { return close(fd)?-errno:0; }
}
#include "../time_transport.h"
static pid_t writer_pid=-1;
static void stop_writer(){if(writer_pid>0){kill(writer_pid,SIGTERM);while(waitpid(writer_pid,nullptr,0)<0&&errno==EINTR){}writer_pid=-1;}}
static void need(bool value,const char *what) {
 if(!value){fprintf(stderr,"%s: errno=%d\n",what,errno);exit(7);}
}
int main(int argc,char **argv) {
 if(argc==2&&!strcmp(argv[1],"drain")){int fd=open("/dev/ttyS0",O_WRONLY);if(fd<0)return 3;int result=tcdrain(fd);close(fd);return result?4:0;}
 need(argc==2,"mode");bool compiled=!strcmp(argv[1],"compiled");
 need(compiled||!strcmp(argv[1],"native"),"mode value");
 std::ofstream checks("/output/checks.csv"),history("/output/candidates.csv");
 checks<<"check,pass\n";history<<"operation,result,count,epoch,failure,cleanup_error,nanoseconds\n";
 auto check=[&](bool ok,const char *name){checks<<name<<','<<ok<<'\n';checks.flush();need(ok,name);};
 auto *image=btf__load_vmlinux_btf();need(!libbpf_get_error(image),"image BTF");
 int target=btf__find_by_name_kind(image,"serial8250_type",BTF_KIND_FUNC);need(target>0,"uart_ops.type BTF");
 Blob input,journal;int manager=-1;struct bpf_object *object=nullptr;
 std::vector<char> manager_log(8<<20);
 if(compiled) {
  bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=manager_log.data();options.kernel_log_size=manager_log.size();options.kernel_log_level=2;
  object=bpf_object__open_file("/manager.o",&options);need(!libbpf_get_error(object),"manager open");
  int result=bpf_object__load(object);std::ofstream("/output/manager-verifier.log")<<manager_log.data();need(!result,"manager stock admission");
  manager=bpf_program__fd(bpf_object__find_program_by_name(object,"module_prepare"));
  auto *map=bpf_object__find_map_by_name(object,".bss");
  input.locate(object,map,".bss","module_input",sizeof(struct module_input));
  journal.locate(object,map,".bss","module_candidates",sizeof(struct ebpfos_program_batch));
 }
 auto state=[&](){struct ebpfos_program_batch result;if(compiled)journal.read(&result,sizeof(result));else result=module_candidates;return result;};
 auto invoke=[&](unsigned operation,ebpfos_u64 epoch,struct module_input *next=nullptr) {
  if(next){if(compiled)input.write(next,sizeof(*next));else module_input=*next;}
  module_request request={operation,epoch,0};auto start=std::chrono::steady_clock::now();
  if(compiled){bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);need(!bpf_prog_test_run_opts(manager,&run)&&!run.retval,"manager invocation");}
  else need(!module_prepare(&request),"native policy invocation");
  auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();auto current=state();
  history<<operation<<','<<request.result<<','<<current.count<<','<<current.epoch<<','<<current.failure<<','<<current.cleanup_error<<','<<elapsed<<'\n';history.flush();return request.result;
 };
 // BusyBox drives the original tty and printk console entries during every
 // candidate attempt. No test program is attached to a driver entry.
 pid_t writer=fork();need(writer>=0,"console workload fork");if(!writer){execl("/bin/busybox","busybox","sh","/console-workload",(char *)nullptr);_exit(6);}
 writer_pid=writer;atexit(stop_writer);
 for(unsigned retry=0;access("/output/console-completed",F_OK)&&retry<10000;++retry)usleep(1000);
 check(!access("/output/console-completed",F_OK),"console produced bytes before preparation");
 struct module_input candidate={};candidate.description.type=BPF_PROG_TYPE_SYSCALL;candidate.description.instructions=2;
 candidate.description.flags=BPF_F_SLEEPABLE;
 candidate.instructions[0].code=BPF_ALU64|BPF_MOV|BPF_K;
 candidate.instructions[1].code=BPF_JMP|BPF_EXIT;
 std::vector<unsigned> owned;
 for(unsigned i=0;i<EBPFOS_PROGRAM_BATCH_CAPACITY;++i){auto before=state();int fd=invoke(0,before.epoch,&candidate);need(fd>=0,"candidate append");owned.push_back(fd);}
 auto full=state();check(full.count==129,"full module sized journal");
 check(invoke(0,full.epoch,&candidate)==-ENOSPC,"capacity refuses before load");
 auto unchanged=state();check(!memcmp(&full,&unchanged,sizeof(full)),"capacity preserves owned candidates");
 check(invoke(1,full.epoch)==0,"full candidate release");
 for(auto fd:owned)check(fcntl(fd,F_GETFD)==-1&&errno==EBADF,"released descriptor closed");
 owned.clear();
 for(unsigned i=0;i<128;++i){int fd=invoke(0,state().epoch,&candidate);need(fd>=0,"candidate retry append");owned.push_back(fd);}
 auto *types=btf__new_empty();int integer=btf__add_int(types,"int",4,BTF_INT_SIGNED),pointer=btf__add_ptr(types,0),prototype=btf__add_func_proto(types,integer);
 btf__add_func_param(types,"ctx",pointer);int function=btf__add_func(types,"module_candidate",BTF_FUNC_GLOBAL,prototype);
 need(function>0&&!btf__load_into_kernel(types),"control BTF load");
 // A two-instruction attachment control isolates the actual pointer-return
 // restriction. It is never represented as serial8250_type's source body.
 std::vector<char> refusal(4<<20);candidate.description.type=BPF_PROG_TYPE_TRACING;
 candidate.description.flags=BPF_F_EBPFOS_COMPONENT;candidate.description.btf_fd=btf__fd(types);
 candidate.description.functions=1;candidate.function={0,(unsigned)function};
 candidate.description.log_level=2;candidate.description.log_size=refusal.size();candidate.description.log_user_address=(unsigned long)refusal.data();
 candidate.attachment.expected_type=BPF_TRACE_REPLACE;candidate.attachment.btf_id=target;
 int result=invoke(0,state().epoch,&candidate);std::ofstream("/output/type-refusal.log")<<refusal.data();
 check(result<0,"pointer return attachment refused");
 check(strstr(refusal.data(),"replacement requires a scalar or void result"),"pointer return diagnostic isolated");
 auto released=state();check(released.count==0&&!released.recovering&&!released.cleanup_error,"failed load releases complete prefix");
 check(released.failure==result,"original refusal retained");
 for(auto fd:owned)check(fcntl(fd,F_GETFD)==-1&&errno==EBADF,"failed candidate prefix descriptor closed");
 candidate.description={};candidate.description.type=BPF_PROG_TYPE_SYSCALL;candidate.description.instructions=2;candidate.attachment={};
 candidate.description.flags=BPF_F_SLEEPABLE;
 int retry=invoke(0,released.epoch,&candidate);check(retry>=0,"fresh candidate retry");auto fresh=state();
 check(invoke(1,released.epoch)==-ESTALE,"old cleanup epoch refused");auto after=state();
 check(!memcmp(&fresh,&after,sizeof(fresh))&&fcntl(retry,F_GETFD)>=0,"stale cleanup leaves retry owned");
 check(invoke(1,fresh.epoch)==0,"retry released");
 check(waitpid(writer,nullptr,WNOHANG)==0,"console writer remains live after rollback");
 int status=0;need(waitpid(writer,&status,0)==writer,"console workload wait");check(WIFEXITED(status)&&WEXITSTATUS(status)==0,"BusyBox console completed");
 writer_pid=-1;
 btf__free(types);btf__free(image);bpf_object__close(object);return 0;
}
