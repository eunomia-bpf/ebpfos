// SPDX-License-Identifier: GPL-2.0-only
// Integration workload: use the shared admission, binding and timing helpers.
// Renaming their command-line entry points keeps their implementations intact.
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wmissing-field-initializers"
#pragma clang diagnostic ignored "-Wmacro-redefined"
#pragma clang diagnostic ignored "-Wunused-parameter"
#pragma clang diagnostic ignored "-Wunused-function"
#define main rt_object_reference_main
#include "../../runtime/link/host/object_link.cpp"
#undef main
#define main rt_scheduler_reference_main
#include "../../runtime/link/host/scheduler_policy.cpp"
#undef main
#include "../../runtime/link/include/view_channel.h"
#include <poll.h>
#include <sys/stat.h>
#pragma clang diagnostic pop

struct CombinedRequest { char phase[32]; int error=0, mode=0; };
static const char *file_columns="phase,pid,file,calls,seek_result,write_result,write_errno,errors,begin_ns,end_ns\n";
static void channels(bool create,int &input,int &output){
 if(create)require(!mkfifo("/output/combined-commands",0600)&&!mkfifo("/output/combined-replies",0600),"create channels");
 input=open("/output/combined-commands",O_RDWR|O_CLOEXEC);output=open("/output/combined-replies",O_RDWR|O_CLOEXEC);
 require(input>=0&&output>=0,"open channels");
}
static void filePhase(FILE *output,int file,const CombinedRequest &request,long expected_seek=7){
 constexpr unsigned calls=20000;unsigned errors=0;long seek=0,written=0;int error=0;auto begin=now();
 for(unsigned i=0;i<calls;++i){
  errno=0;seek=lseek(file,0,SEEK_SET);errors+=seek!=expected_seek||errno;
  errno=0;written=write(file,"x",1);error=errno;errors+=written!=(request.error?-1:1)||error!=request.error;
 }
 fprintf(output,"%s,%d,%d,%u,%ld,%ld,%d,%u,%llu,%llu\n",request.phase,getpid(),file,calls,seek,written,error,errors,
  (unsigned long long)begin,(unsigned long long)now());fflush(output);require(!errors,"held private file follows global write");
}

int main(int argc,char **argv){
 try{
  require(argc>=2,"hold, phase or stop required");int input=-1,output=-1;
  if(!strcmp(argv[1],"probe")){
   require(argc==4,"probe tag errno required");CombinedRequest request{};
   snprintf(request.phase,sizeof(request.phase),"%s",argv[2]);request.error=atoi(argv[3]);
   int file=open("/dev/null",O_RDWR);require(file>=0,"open global file");fputs(file_columns,stdout);
   filePhase(stdout,file,request,0);require(!close(file),"close global file");return 0;
  }
  if(strcmp(argv[1],"hold")){
   CombinedRequest request{};
   if(!strcmp(argv[1],"stop"))request.mode=3;
   else{require(argc==5&&!strcmp(argv[1],"phase"),"phase tag errno mode required");
    snprintf(request.phase,sizeof(request.phase),"%s",argv[2]);request.error=atoi(argv[3]);request.mode=atoi(argv[4]);
    require(request.mode>=0&&request.mode<=2,"phase mode");}
   channels(false,input,output);require(!rt_view_write(input,&request,sizeof(request)),"send phase");
   pollfd wait{output,POLLIN,0};require(poll(&wait,1,30000)==1,"phase reply timeout");int result=-1;
   require(!rt_view_read(output,&result,sizeof(result))&&!result,"phase reply");close(input);close(output);return 0;
  }
  require(argc==2,"hold arguments");pin(1);channels(true,input,output);
  int file=open("/dev/null",O_RDWR);require(file>=0,"open selected file");
  {ObjectPolicy objects("/manager.o");require(!objects.select(-1),"clear object selection after open");}
  FILE *files=fopen("/output/files.csv","w");require(files,"file results");
  fputs(file_columns,files);fflush(files);
  auto *manager=bpf_object__open_file("/task-manager.o",nullptr);require(!libbpf_get_error(manager),"open task manager");
  auto *control=bpf_object__find_program_by_name(manager,"task_control");require(control,"task manager entry");
  bpf_program__set_flags(control,BPF_F_SLEEPABLE);require(!bpf_object__load(manager),"load task manager");
  RtSourceCompatibility compatibility;auto old=RtSourceCompatibility::read("/original.json"),candidate=RtSourceCompatibility::read("/policy.json"),
   bad=RtSourceCompatibility::read("/write.json"),loop=RtSourceCompatibility::read("/loop.json"),extension=RtSourceCompatibility::read("/declaration.json");
  compatibility.baseline({"__x64_sys_sched_yield",old});std::string reason;unsigned compared=0;
  require(compatibility.check({{"__x64_sys_sched_yield",candidate,nullptr}},reason,compared,RtSourceCompatibility::Domain::ClosedSyscall)<0,"undeclared policy refused");
  require(compatibility.check({{"__x64_sys_sched_yield",candidate,extension}},reason,compared,RtSourceCompatibility::Domain::Function)<0,"ordinary function exception refused");
  require(compatibility.check({{"__x64_sys_sched_yield",bad,extension}},reason,compared,RtSourceCompatibility::Domain::ClosedSyscall)<0,"scheduler global write refused");
  require(!compatibility.check({{"__x64_sys_sched_yield",candidate,extension}},reason,compared,RtSourceCompatibility::Domain::ClosedSyscall),"declared policy source");
  auto receipt=ebpfos::effects::closedSyscallNoEffects(old,candidate,extension);
  auto *types=btf__load_vmlinux_btf();require(types&&!libbpf_get_error(types),"native types");
  int original=btf__find_by_name_kind(types,"__x64_sys_sched_yield",BTF_KIND_FUNC);require(original>0,"native yield type");
  unsigned stable_id=0,fault_id=0;llvm::json::Object stable_proof,fault_proof;
  int stable=bindVerifiedPolicy(manager,original,"__x64_sys_sched_yield","__wk_load_test","/yield-policy.o",
   "/output/yield-verifier.log","/output/yield.btf",1,stable_id,stable_proof);
  compatibility.published({{"__x64_sys_sched_yield",candidate,extension}});
  require(!compatibility.check({{"__x64_sys_sched_yield",loop,extension}},reason,compared,RtSourceCompatibility::Domain::ClosedSyscall)&&compared==2,"co-running loop source");
  int fault=bindVerifiedPolicy(manager,original,"__x64_sys_sched_yield","__wk_load_test","/yield-loop.o",
   "/output/loop-verifier.log","/output/loop.btf",2,fault_id,fault_proof);btf__free(types);
  receipt["stable_proof"]=std::move(stable_proof);receipt["fault_proof"]=std::move(fault_proof);receipt["loop_compared_versions"]=compared;
  std::ofstream("/output/scheduler-effects.json")<<llvm::formatv("{0}",llvm::json::Value(std::move(receipt))).str();
  auto *shared=static_cast<Shared *>(mmap(nullptr,sizeof(Shared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0));
  require(shared!=MAP_FAILED,"shared counters");new(shared) Shared;
  pid_t peer=fork();require(peer>=0,"fork global scheduler peer");
  if(!peer){pin(0);close(file);close(stable);close(fault);close(input);close(output);close(fileno(files));
   const char *ready=getenv("RT_WORKLOAD_READY_FD");if(ready)close(atoi(ready));
   uint64_t value=23,count=0;__atomic_store_n(&shared->ready,1,__ATOMIC_RELEASE);
   while(!__atomic_load_n(&shared->stop,__ATOMIC_ACQUIRE)){value=block(value);__atomic_store_n(&shared->blocks,++count,__ATOMIC_RELEASE);}
   asm volatile(""::"r"(value));_exit(0);
  }
  auto deadline=now()+5000000000ULL;while(!__atomic_load_n(&shared->ready,__ATOMIC_ACQUIRE)&&now()<deadline)usleep(1000);
  require(shared->ready,"global peer ready");require(!select(manager,stable),"select stable scheduler policy");pin(0);
  puts("kind,round,phase,elapsed_ns,select_ns,voluntary,involuntary,peer_blocks,checksum,result,iterations");fflush(stdout);
  const char *ready=getenv("RT_WORKLOAD_READY_FD");require(ready,"ready descriptor");int fd=atoi(ready);int64_t pid=getpid();
  require(!rt_view_write(fd,&pid,sizeof(pid)),"ready reply");close(fd);
  bool faulted=false;
  for(;;){
   pollfd wait{input,POLLIN,0};require(poll(&wait,1,30000)==1,"phase timeout");CombinedRequest request;
   require(!rt_view_read(input,&request,sizeof(request)),"read phase");
   if(request.mode==3){
    require(!select(manager,-1),"final native scheduler");__atomic_store_n(&shared->stop,1,__ATOMIC_RELEASE);int status;
    require(waitpid(peer,&status,0)==peer&&WIFEXITED(status)&&!WEXITSTATUS(status),"peer drained");
    printf("peer,0,global,0,0,0,0,%llu,0,0,0\n",(unsigned long long)shared->blocks);
    require(!close(file),"close held file");fclose(files);close(stable);if(fault>=0)close(fault);
    printf("retirement,0,stable_program,0,0,0,0,0,0,0,%u\n",retirePolicy(stable_id));
    if(!faulted)retirePolicy(fault_id);munmap(shared,sizeof(Shared));fflush(stdout);
    int result=0;require(!rt_view_write(output,&result,sizeof(result)),"stop reply");break;
   }
   if(request.mode==1){
    for(unsigned round=0;round<2;++round){
     char native[48],private_name[48],restored[48];snprintf(native,sizeof(native),"%s-native",request.phase);
     snprintf(private_name,sizeof(private_name),"%s-private",request.phase);snprintf(restored,sizeof(restored),"%s-restored",request.phase);
     if(!(round&1))phase(manager,-1,shared,round,native,400);
     phase(manager,stable,shared,round,private_name,400);phase(manager,-1,shared,round,restored,400);
     if(round&1)phase(manager,-1,shared,round,native,400);
    }
    require(!select(manager,stable),"stable scheduler after comparison");
   }else if(request.mode==2){
    require(!faulted&&!select(manager,fault),"select scheduler fault");close(fault);fault=-1;
    int held=bpf_prog_get_fd_by_id(fault_id);require(held>=0,"task retains fault code");close(held);
    auto begin=now();errno=0;long result=syscall(SYS_sched_yield);int error=errno;auto elapsed=now()-begin;
    printf("fault,0,loop_budget,%llu,0,0,0,0,0,%d,%u\n",(unsigned long long)elapsed,error,unsigned(result==-1));fflush(stdout);
    require(result==-1&&error==ELOOP,"scheduler guard fault");
    // No task-manager request occurs between the fault and these native calls.
    phase(manager,-1,shared,0,"automatic_restored",400,false);
    printf("retirement,0,fault_program,0,0,0,0,0,0,0,%u\n",retirePolicy(fault_id));faulted=true;
   }
   filePhase(files,file,request);int result=0;require(!rt_view_write(output,&result,sizeof(result)),"phase reply");
  }
  close(input);close(output);bpf_object__close(manager);return 0;
 }catch(const std::exception &error){fprintf(stderr,"%s\n",error.what());return 1;}
}
