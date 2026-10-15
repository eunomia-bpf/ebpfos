// SPDX-License-Identifier: GPL-2.0-only
// Observation and syscall transport. Publication/recovery execute in compiled C.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <atomic>
#include <chrono>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <memory>
#include <string>
#include <thread>
#include <vector>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/mman.h>
#ifdef RT_BUSYBOX_EXEC
#include <sys/resource.h>
#endif
#include <unistd.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include "manager.h"
#include "../../../tools/componentizer/idioms/field_authority.h"
#include "../../../tools/componentizer/native_set/jit_readback.h"
#include "../time_transport.h"
#ifdef RT_BUSYBOX_LOAD
#include "pelt_samples.h"
#endif
struct Observation {unsigned long long entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work;
#ifdef RT_BUSYBOX_SETUP
 unsigned long long busybox;
#endif
};
#ifdef RT_LIFECYCLE
static constexpr unsigned WORKERS=16;
#else
static constexpr unsigned WORKERS=8;
#endif
using Clock=std::chrono::steady_clock;
static void need(bool yes,const char *name){if(!yes){fprintf(stderr,"%s errno=%d\n",name,errno);std::exit(7);}}
static long long ns(Clock::time_point t){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-t).count();}
#ifdef RT_MULTIPLE_COMPONENTS
#include "multi_control.h"
#ifdef RT_BUSYBOX_ALLOCATOR
#include "allocator_control.h"
#ifdef RT_BUSYBOX_WAIT
#include "wait_control.h"
#ifdef RT_BUSYBOX_FAULT
#include "fault_control.h"
#ifdef RT_BUSYBOX_SIGABI
#include "sigabi_control.h"
#ifdef RT_BUSYBOX_TRACEFS
#include "tracefs_control.h"
#ifdef RT_BUSYBOX_TIMESTAMP
#include "timestamp_control.h"
#ifdef RT_BUSYBOX_PENDING
#include "pending_control.h"
#ifdef RT_PENDING_LINK
#include "pending_link_control.h"
#ifdef RT_RANDOM_LINK
#include "random_link_control.h"
#endif
#endif
#endif
#ifdef RT_ANON_MEMBER
#include "anon_control.h"
#endif
#ifdef RT_BUSYBOX_OWNER
#include "owner_control.h"
#endif
#endif
#endif
#endif
#ifdef RT_BUSYBOX_RANDOM
#include "random_control.h"
#endif
#endif
#endif
#endif
#endif
#ifdef RT_STEPPED_UPDATE
#include "stepped_control.h"
#ifdef RT_RECOVERY_STEPS
#include "recovery_control.h"
#endif
#endif
int main(int argc,char **argv){
 need(argc==2,"mode");
#ifdef RT_BUSYBOX_WAIT
 // Keep diagnostic release independent of the parent's wait/signal locks.
 // The launcher performs no experiment operation and waits for this child.
 sigset_t blocked;sigemptyset(&blocked);
#ifdef RT_BUSYBOX_SIGABI
 constexpr unsigned blocked_count=24;
#elif defined(RT_BUSYBOX_FAULT)
 constexpr unsigned blocked_count=16;
#else
 constexpr unsigned blocked_count=8;
#endif
 for(unsigned i=0;i<blocked_count;++i)sigaddset(&blocked,SIGRTMIN+i);
#ifdef RT_BUSYBOX_TRACEFS
 sigaddset(&blocked,SIGRTMAX);
#endif
 need(!pthread_sigmask(SIG_BLOCK,&blocked,nullptr),"block launcher diagnostic signals");
 pid_t experiment=fork();need(experiment>=0,"wait experiment fork");if(experiment){int status=0;need(waitpid(experiment,&status,0)==experiment,"wait experiment completion");return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);}
#endif
 bool compiled=!strcmp(argv[1],"compiled");need(compiled||!strcmp(argv[1],"native"),"mode value");unsigned failures=0;
#ifdef RT_BUSYBOX_MERGE
 const char *symbols[]={"d_op_flags","bprm_stack_limits","vm_stat_account","avg_vruntime","vruntime_eligible","__accumulate_pelt_segments","can_vma_merge_left","can_vma_merge_right"};const char *entries[]={"rt_ops","rt_exec","rt_flags","rt_avg","rt_eligible","rt_pelt","rt_left","rt_right"};const char *sections[]={".data.ops",".data.exec",".data.flags",".data.avg",".data.eligible",".data.pelt",".data.left",".data.right"};const char *variables[]={"ops","exec","flags","avg","eligible","pelt","left","right"};
#elif defined(RT_BUSYBOX_LOAD)
 const char *symbols[]={"d_op_flags","bprm_stack_limits","vm_stat_account","avg_vruntime","vruntime_eligible","__accumulate_pelt_segments"};const char *entries[]={"rt_ops","rt_exec","rt_flags","rt_avg","rt_eligible","rt_pelt"};const char *sections[]={".data.ops",".data.exec",".data.flags",".data.avg",".data.eligible",".data.pelt"};const char *variables[]={"ops","exec","flags","avg","eligible","pelt"};
#elif defined(RT_BUSYBOX_SCHED)
 const char *symbols[]={"d_op_flags","bprm_stack_limits","vm_stat_account","avg_vruntime","vruntime_eligible"};const char *entries[]={"rt_ops","rt_exec","rt_flags","rt_avg","rt_eligible"};const char *sections[]={".data.ops",".data.exec",".data.flags",".data.avg",".data.eligible"};const char *variables[]={"ops","exec","flags","avg","eligible"};
#elif defined(RT_BUSYBOX_EXEC)
 const char *symbols[]={"d_op_flags","bprm_stack_limits","vm_stat_account"};const char *entries[]={"rt_ops","rt_exec","rt_flags"};const char *sections[]={".data.ops",".data.exec",".data.flags"};const char *variables[]={"ops","exec","flags"};
#elif defined(RT_BUSYBOX_SETUP)
 const char *symbols[]={"d_op_flags","vm_stat_account"};const char *entries[]={"rt_ops","rt_flags"};const char *sections[]={".data.ops",".data.flags"};const char *variables[]={"ops","flags"};
#else
 const char *symbols[]={"inode_just_drop","pid_delete_dentry","shmem_file_open"};const char *entries[]={"rt_drop","rt_delete","rt_open"};const char *sections[]={".data.drop",".data.del",".data.open"};const char *variables[]={"drop","del","open"};
#endif
#ifdef RT_BUSYBOX_EXEC
 constexpr unsigned HELD_ENTRY=1;
#else
 constexpr unsigned HELD_ENTRY=RT_ENTRY_COUNT-1;
#endif
 std::atomic<unsigned> tids[WORKERS]={};std::atomic<bool> go[WORKERS]={},done[WORKERS]={};std::thread workers[WORKERS];int held_results[WORKERS]={};[[maybe_unused]] void *held_areas[WORKERS]={};
#ifdef RT_BUSYBOX_EXEC
 // Create children before any threads or BPF registrations. Each child has a
 // known TID and reaches execve only when its parent opens the pipe gate.
 int gates[WORKERS];pid_t exec_children[WORKERS];
 for(unsigned i=0;i<WORKERS;++i){int gate[2];need(!pipe2(gate,O_CLOEXEC),"held exec pipe");pid_t pid=fork();need(pid>=0,"held exec fork");if(!pid){close(gate[1]);char start;long got=::read(gate[0],&start,1);close(gate[0]);if(got!=1)_exit(4);
#ifdef RT_ANON_MEMBER
 cpu_set_t cpu;CPU_ZERO(&cpu);CPU_SET(1,&cpu);if(sched_setaffinity(0,sizeof(cpu),&cpu))_exit(6);
 auto *area=(volatile unsigned char *)mmap(nullptr,6*4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(area==MAP_FAILED)_exit(6);for(unsigned page=0;page<6;++page)area[page*4096]=(unsigned char)(page+i);if(mprotect((void *)(area+2*4096),2*4096,PROT_READ)||mprotect((void *)(area+2*4096),2*4096,PROT_READ|PROT_WRITE))_exit(6);for(unsigned page=0;page<6;++page)if(area[page*4096]!=(unsigned char)(page+i))_exit(6);if(munmap((void *)area,6*4096))_exit(6);
#endif
 execl("/bin/busybox","busybox","true",(char *)nullptr);_exit(5);}close(gate[0]);gates[i]=gate[1];exec_children[i]=pid;tids[i].store(pid);}
#endif
#ifdef RT_MULTIPLE_COMPONENTS
#ifdef RT_BUSYBOX_ALLOCATOR
#ifdef RT_BUSYBOX_WAIT
#ifdef RT_BUSYBOX_FAULT
#ifdef RT_BUSYBOX_RANDOM
 RandomGroup random_group(compiled);
#endif
 #ifdef RT_BUSYBOX_SIGABI
#ifdef RT_BUSYBOX_TRACEFS
 TracefsGroup tracefs_group(compiled);
#ifdef RT_BUSYBOX_TIMESTAMP
 TimestampGroup timestamp_group(compiled);
#ifdef RT_BUSYBOX_PENDING
#ifdef RT_PENDING_LINK
 PendingLinkGroup pending_group(compiled);
#ifdef RT_RANDOM_LINK
 RandomLinkGroup random_link_group(compiled);
#endif
#else
 PendingCandidate pending_group(compiled);
#endif
#endif
#ifdef RT_ANON_MEMBER
 AnonMember anon_member(compiled);
#endif
#ifdef RT_BUSYBOX_OWNER
 OwnerCandidate owner_group(compiled);
#endif
#endif
#endif
 SigabiGroup sigabi_group(compiled);
 #endif
 FaultGroup fault_group(compiled);
 struct rlimit core_limit={0,0};need(!setrlimit(RLIMIT_CORE,&core_limit),"disable fault case cores");
#endif
 WaitGroup wait_group(compiled);
#endif
 AllocatorGroup allocator_group(compiled);
#endif
 SecondaryGroup secondary(compiled);
#endif
 for(unsigned i=0;i<WORKERS;++i)workers[i]=std::thread([&,i](){
#ifndef RT_BUSYBOX_EXEC
 tids[i].store(syscall(__NR_gettid));
#endif
 while(!go[i].load())std::this_thread::yield();
#ifdef RT_BUSYBOX_EXEC
 char start=1;need(::write(gates[i],&start,1)==1,"held exec start");close(gates[i]);int status=0;need(waitpid(exec_children[i],&status,0)==exec_children[i],"held exec wait");held_results[i]=status;
#elif defined(RT_BUSYBOX_SETUP)
void *area=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);held_results[i]=area==MAP_FAILED?-errno:0;if(area!=MAP_FAILED){held_areas[i]=area;*(volatile char *)area=1;}
#else
std::string hold="/tmp/rt-fs/hold-"+std::to_string(i);int fd=open(hold.c_str(),O_CREAT|O_RDWR,0600);held_results[i]=fd<0?-errno:0;if(fd>=0)close(fd);
#endif
done[i].store(true);});
 for(unsigned i=0;i<WORKERS;++i)while(!tids[i].load())std::this_thread::yield();
 bpf_object *manager=nullptr,*objects[2]={};int manager_fd=-1,fds[2][RT_ENTRY_COUNT]={};Blob memory,journal,obs[2][RT_ENTRY_COUNT];struct rt_native_state state={};std::vector<char> log(16<<20);
 std::ofstream operations("/output/operations.csv"),counts("/output/counts.csv"),trials("/output/trials.csv"),cases("/output/cases.csv"),programs("/output/programs.csv"),controls("/output/controls.csv"),call_times("/output/call-times.csv");
 controls<<"name,result,expected,passed\n";
 call_times<<"trial,calls,elapsed_ns\n";
 operations<<"trial,operation,result,elapsed_ns\n";counts<<"trial,version,entry,entered,completed,zero,nonzero,bad,held_entered,held_completed,first,last,work,busybox\n";trials<<"trial,old_version,new_version,held_in_flight,update_result,update_ns,epoch,state,rollback_result,rollback_epoch,rollback_applied,held_first,held_last\n";cases<<"trial,index,write_count,read_count,content_equal,open_error\n";programs<<"version,entry,id,btf_target,slots,functions,jit_bytes\n";
 if(compiled){manager=bpf_object__open_file("/manager.o",nullptr);need(!libbpf_get_error(manager),"manager open");auto *p=bpf_object__find_program_by_name(manager,"rt_native_manager");need(p,"manager program");bpf_program__set_log_buf(p,log.data(),log.size());bpf_program__set_log_level(p,2);int r=bpf_object__load(manager);std::ofstream("/output/manager-verifier.log")<<log.data();need(!r,"manager load");bpf_program__set_log_buf(p,nullptr,0);manager_fd=bpf_program__fd(p);memory.locate(manager,bpf_object__find_map_by_name(manager,".bss"),".bss","rt_native_state",sizeof(state));journal.locate(manager,bpf_object__find_map_by_name(manager,".data"),".data","rt_native_set",sizeof(ebpfos_tracing_set));}
 auto write=[&](){if(compiled)memory.write(&state,sizeof(state));};
 auto raw_call=[&](unsigned operation,unsigned index,unsigned fd,unsigned epoch,unsigned group,ebpfos_u64 token){rt_native_request req={};req.operation=operation;req.index=index;req.fd=fd;req.epoch=epoch;
#ifdef RT_MULTIPLE_COMPONENTS
 req.group=group;
#else
 (void)group;
#endif
#ifdef RT_STEPPED_UPDATE
 req.token=token;
#else
 (void)token;
#endif
bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&req;run.ctx_size_in=sizeof(req);need(!bpf_prog_test_run_opts(manager_fd,&run)&&!run.retval,"compiled manager invocation");
// One diagnostic for every admitted entry, independent of its Linux symbol.
// Readback occurs after load, never on the replacement's ordinary call path.
if(operation==1 && req.result>=0){static std::atomic<unsigned long> sequence{0};auto prefix="/output/jit-"+std::to_string(sequence.fetch_add(1));int result=ebpfos::native_set::readbackJit(req.result,prefix);std::ofstream(prefix+".status")<<result<<'\n';}
return req;};
#ifdef RT_STEPPED_UPDATE
 std::unique_ptr<SteppedUpdates> stepped;
 if(compiled)stepped.reset(new SteppedUpdates(manager,state,write,raw_call));else {SteppedUpdates::workload(0);
#ifdef RT_RECOVERY_STEPS
 for(unsigned i=0;i<64;++i)RecoverySteps::workload(i);RecoverySteps::effects(64);
#endif
 }
#endif
 auto call=[&](unsigned operation,unsigned index=0,unsigned fd=0,unsigned epoch=0,unsigned group=0){
#ifdef RT_STEPPED_UPDATE
  if(operation==6)return stepped->update(epoch,group);
#endif
  return raw_call(operation,index,fd,epoch,group,0).result;
 };
 auto operation=[&](int trial,unsigned op,unsigned index=0,unsigned fd=0,unsigned epoch=0){auto start=Clock::now();int r=call(op,index,fd,epoch);operations<<trial<<','<<op<<','<<r<<','<<ns(start)<<'\n';operations.flush();return r;};
 auto read=[&](unsigned v,unsigned e){Observation x={};if(compiled)obs[v][e].read(&x,sizeof(x));return x;};
 auto read_held=[&](unsigned v){
#ifdef RT_ANON_MEMBER
 return anon_member.read(v);
#else
 return read(v,HELD_ENTRY);
#endif
 };
 auto *types=btf__load_vmlinux_btf();need(!libbpf_get_error(types),"native BTF");
#ifdef RT_BUSYBOX_LOAD
 // These objects observe native results or replay a pure scalar body. They
 // never publish replacements or contribute entry-execution credit.
 bpf_object *sample_objects[2]={};bpf_link *sample_link=nullptr;Blob sample_memory;
 auto diagnostic=[&](unsigned v,const char *name,const char *label){
  std::string path="/component"+std::to_string(v+1)+".o";auto *object=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(object),"diagnostic open");
  bpf_program *p; bpf_object__for_each_program(p,object)bpf_program__set_autoload(p,!strcmp(bpf_program__name(p),name));
  auto *program=bpf_object__find_program_by_name(object,name);need(program,"diagnostic program");memset(log.data(),0,log.size());bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,2);int r=bpf_object__load(object);std::ofstream(std::string("/output/")+label+"-verifier.log")<<log.data();need(!r,"diagnostic load");bpf_program__set_log_buf(program,nullptr,0);sample_objects[v]=object;return program;
 };
 if(!compiled){auto *program=diagnostic(0,"rt_pelt_observe","native-pelt-observer");sample_memory.locate(sample_objects[0],bpf_object__find_map_by_name(sample_objects[0],".data.pelt_samples"),".data.pelt_samples","pelt_samples",sizeof(rt_pelt_samples));sample_link=bpf_program__attach_trace(program);need(!libbpf_get_error(sample_link),"native exit observer");}
#endif
 if(compiled)for(unsigned v=0;v<2;++v){
  std::string path="/component"+std::to_string(v+1)+".o";objects[v]=bpf_object__open_file(path.c_str(),nullptr);need(!libbpf_get_error(objects[v]),"component open");need(!bpf_object__prepare(objects[v]),"component prepare");
  unsigned long long ids[WORKERS];for(unsigned i=0;i<WORKERS;++i)ids[i]=tids[i].load();
#ifndef RT_ANON_MEMBER
  Blob config;config.locate(objects[v],bpf_object__find_map_by_name(objects[v],".data.setting"),".data.setting","setting",WORKERS*8);config.write(ids,sizeof(ids));
#endif
#ifdef RT_ANON_MEMBER
  anon_member.component(v,objects[v],ids);
#endif
  std::string table="/fields"+std::to_string(v+1)+".tsv";ebpfos_field_authority *authority=nullptr;need(!ebpfos_field_authority_open(table.c_str(),&authority),"source write table");
  for(unsigned e=0;e<RT_ENTRY_COUNT;++e){
   auto *p=bpf_object__find_program_by_name(objects[v],entries[e]);need(p,"entry program");int target=btf__find_by_name_kind(types,symbols[e],BTF_KIND_FUNC);if(target<=0){fprintf(stderr,"native BTF target missing: %s (%d)\n",symbols[e],target);need(false,"target BTF");}
   state.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[v])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};state.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};need(state.description.instructions<=2048&&state.description.functions<=64,"prepared size");
   memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));
   bpf_prog_load_opts auth={};auth.sz=sizeof(auth);auth.func_info=bpf_program__func_info(p);auth.func_info_cnt=bpf_program__func_info_cnt(p);auth.func_info_rec_size=sizeof(bpf_func_info);need(!ebpfos_field_authority_prepare(bpf_object__btf(objects[v]),&auth,authority),"bind source write authority");state.count=auth.ebpfos_field_access_cnt;need(state.count<=128,"field count");if(state.count)memcpy(state.fields,auth.ebpfos_field_accesses,state.count*sizeof(state.fields[0]));write();
   if(v==0){
    auto deny=[&](const char *label,int expected){std::string full=std::string(label)+(RT_ENTRY_COUNT==2 && e==1?"-accounting":"")+(e>=3?std::string("-")+symbols[e]:"");const char *name=full.c_str();write();memset(log.data(),0,log.size());int r=operation(-2,1,e);std::ofstream(std::string("/output/control-")+name+".log")<<log.data();controls<<name<<','<<r<<','<<expected<<','<<(r==expected)<<'\n';controls.flush();need(r==expected,name);};
    if(e==0){
     state.description.flags=0;deny("missing-component-contract",-EPERM);state.description.flags=BPF_F_EBPFOS_COMPONENT|BPF_F_SLEEPABLE;deny("sleepable-entry",-EINVAL);state.description.flags=BPF_F_EBPFOS_COMPONENT;
     state.attachment.btf_id=btf__find_by_name_kind(types,"inode",BTF_KIND_STRUCT);deny("nonfunction-target",-EINVAL);
     state.attachment.btf_id=btf__find_by_name_kind(types,"dget_parent",BTF_KIND_FUNC);need(state.attachment.btf_id>0,"pointer-return control target");deny("pointer-return-target",-EINVAL);
     state.attachment.btf_id=target;state.attachment.expected_type=BPF_MODIFY_RETURN;state.description.flags=0;deny("legacy-modification-policy",-EINVAL);state.attachment.expected_type=BPF_TRACE_REPLACE;state.description.flags=BPF_F_EBPFOS_COMPONENT;
    }
    if(e==HELD_ENTRY){unsigned n=state.count;need(n>0,"actual source write declaration");state.count=0;deny("missing-field-authority",-EACCES);state.count=n;unsigned owner=state.fields[0].func_info_idx;state.fields[0].func_info_idx=0;deny("wrong-function-field-authority",-EACCES);state.fields[0].func_info_idx=owner;}
#ifdef RT_BUSYBOX_SCHED
    if(e==3){unsigned n=state.count;need(n>0,"scheduler source write declaration");state.count=0;deny("missing-field-authority",-EACCES);state.count=n;unsigned owner=state.fields[0].func_info_idx;state.fields[0].func_info_idx=0;deny("wrong-function-field-authority",-EACCES);state.fields[0].func_info_idx=owner;}
#endif
   }
   write();memset(log.data(),0,log.size());fds[v][e]=operation(-1,1,e);std::ofstream("/output/v"+std::to_string(v+1)+"-"+symbols[e]+"-verifier.log")<<log.data();need(fds[v][e]>=0,"compiled original entry load");
   obs[v][e].locate(objects[v],bpf_object__find_map_by_name(objects[v],sections[e]),sections[e],variables[e],sizeof(Observation));bpf_prog_info info={};unsigned size=sizeof(info);need(!bpf_prog_get_info_by_fd(fds[v][e],&info,&size),"program readback");programs<<v+1<<','<<symbols[e]<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.nr_func_info<<','<<info.jited_prog_len<<'\n';programs.flush();
  }
  ebpfos_field_authority_close(authority);
 }
 if(compiled){
  // A diagnostic literal-zero body distinguishes full replacement from the
  // legacy fmod_ret fall-through. It is not a translated Linux implementation.
  auto *p=bpf_object__find_program_by_name(objects[0],"rt_zero_control");need(p,"zero control program");
  auto source=state;state.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(p),(unsigned)btf__fd(bpf_object__btf(objects[0])),bpf_program__func_info_cnt(p),(unsigned)log.size(),2,(unsigned long long)log.data()};
  int target=btf__find_by_name_kind(types,"__x64_sys_rseq",BTF_KIND_FUNC);need(target>0,"zero control native target");state.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};state.count=0;
  memcpy(state.instructions,bpf_program__insns(p),state.description.instructions*sizeof(bpf_insn));memcpy(state.functions,bpf_program__func_info(p),state.description.functions*sizeof(bpf_func_info));write();memset(log.data(),0,log.size());int fd=operation(-2,1,0);std::ofstream("/output/zero-control-verifier.log")<<log.data();need(fd>=0,"zero control load");
  auto probe=[&](const char *name,long expected){errno=0;long result=syscall(__NR_rseq,0,32,0,0);long observed=result<0?-errno:result;controls<<name<<','<<observed<<','<<expected<<','<<(observed==expected)<<'\n';controls.flush();need(observed==expected,name);};
  probe("native-return-before-control",-ENOSYS);int registration=operation(-2,8,0,fd);need(registration>=0,"zero control registration");probe("zero-return-replaces-native",0);need(!operation(-2,9,0,registration),"zero control inverse");need(!operation(-2,5,0,registration),"zero control link close");probe("native-return-after-control",-ENOSYS);need(!operation(-2,5,0,fd),"zero control descriptor close");state=source;write();
 }
 if(compiled){for(unsigned e=0;e<RT_ENTRY_COUNT;++e)state.next[e]=fds[0][e];write();}
#ifdef RT_BOOTSTRAP_TEST
 ebpfos_tracing_set refused_initial={};int refused_result=0,restored_slots=0;
 if(compiled){
  struct rlimit original={},limited={};need(!getrlimit(RLIMIT_NOFILE,&original),"descriptor limit");limited=original;limited.rlim_cur=256;need(original.rlim_cur>=256&&!setrlimit(RLIMIT_NOFILE,&limited),"bounded descriptor exhaustion");
  std::vector<int> fillers;int fd;while((fd=open("/dev/null",O_RDONLY|O_CLOEXEC))>=0)fillers.push_back(fd);need(errno==EMFILE&&!fillers.empty(),"actual descriptor exhaustion");close(fillers.back());fillers.pop_back();
  refused_result=operation(-3,12,0,0,0);journal.read(&refused_initial,sizeof(refused_initial));
  int slot=fcntl(manager_fd,F_DUPFD_CLOEXEC,0);errno=0;int extra=fcntl(manager_fd,F_DUPFD_CLOEXEC,0);restored_slots=slot>=0&&extra<0&&errno==EMFILE;if(slot>=0)close(slot);if(extra>=0)close(extra);
  for(int filler:fillers)close(filler);need(!setrlimit(RLIMIT_NOFILE,&original),"restore descriptor limit");
  need(refused_result==-EMFILE&&refused_initial.state==EBPFOS_TRACING_SET_ABSENT&&refused_initial.epoch==0&&refused_initial.applied==0&&refused_initial.failure==-EMFILE&&restored_slots,"initial partial activation reversal");
  for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(refused_initial.bindings[e].state==EBPFOS_TRACING_EMPTY&&!refused_initial.bindings[e].link_fd&&!refused_initial.bindings[e].program_fd,"initial inverse descriptors");
  need(refused_initial.bindings[0].epoch==1,"temporary initial binding retained its epoch");
 }
#endif
 if(compiled){need(!operation(-1,12,0,0,0),"whole initial entry publication");
#ifdef RT_BOOTSTRAP_TEST
  ebpfos_tracing_set active={},after={};journal.read(&active,sizeof(active));int stale=operation(-3,4,0,0,refused_initial.bindings[0].epoch);journal.read(&after,sizeof(after));bool same=!memcmp(&active,&after,sizeof(active));unsigned bound=0,empty=0;for(unsigned e=0;e<RT_ENTRY_COUNT;++e){bound+=active.bindings[e].state==EBPFOS_TRACING_BOUND;empty+=refused_initial.bindings[e].state==EBPFOS_TRACING_EMPTY;}
  need(stale==-ESTALE&&same&&active.state==EBPFOS_TRACING_SET_IDLE&&active.epoch==1&&bound==RT_ENTRY_COUNT,"initial reactivation and stale inverse");
  std::ofstream output("/output/bootstrap.csv");output<<"failed_bind,state,epoch,applied,failure,empty_members,temporary_binding_epoch,restored_slots,active_state,active_epoch,active_members,active_binding_epoch,stale_inverse,unchanged\n"<<refused_result<<','<<refused_initial.state<<','<<refused_initial.epoch<<','<<refused_initial.applied<<','<<refused_initial.failure<<','<<empty<<','<<refused_initial.bindings[0].epoch<<','<<restored_slots<<','<<active.state<<','<<active.epoch<<','<<bound<<','<<active.bindings[0].epoch<<','<<stale<<','<<same<<'\n';
#endif
 }
 if(compiled){int result=operation(-2,8,0,fds[1][0]);controls<<"exclusive-replacement-binding,"<<result<<','<<-EBUSY<<','<<(result==-EBUSY)<<'\n';controls.flush();need(result==-EBUSY,"exclusive replacement binding");}
#ifdef RT_MULTIPLE_COMPONENTS
 secondary.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,1);secondary.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';secondary.operations.flush();return result;},journal);
#endif
#ifdef RT_BUSYBOX_ALLOCATOR
 allocator_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,2);allocator_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';allocator_group.operations.flush();return result;});
#endif
#ifdef RT_BUSYBOX_WAIT
 wait_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,3);wait_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';wait_group.operations.flush();return result;});
#endif
#ifdef RT_BUSYBOX_FAULT
 fault_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,4);fault_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';fault_group.operations.flush();return result;});
#endif
#ifdef RT_BUSYBOX_SIGABI
 sigabi_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,5);sigabi_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';sigabi_group.operations.flush();return result;});
 sigabi_group.observe_libc_restore();
#ifdef RT_BUSYBOX_TRACEFS
 tracefs_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,6);tracefs_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';tracefs_group.operations.flush();return result;});
#ifdef RT_BUSYBOX_TIMESTAMP
 timestamp_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,7);timestamp_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';timestamp_group.operations.flush();return result;});
#ifdef RT_BUSYBOX_PENDING
 pending_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,
#ifdef RT_PENDING_LINK
8
#else
0
#endif
);pending_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';pending_group.operations.flush();return result;});
#ifdef RT_RANDOM_LINK
 random_link_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,9);random_link_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';random_link_group.operations.flush();return result;});
#endif
#endif
#ifdef RT_BUSYBOX_OWNER
 owner_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,0);owner_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';owner_group.operations.flush();return result;});
#endif
#endif
#endif
#endif
#ifdef RT_BUSYBOX_RANDOM
 random_group.prepare(manager,types,state,write,[&](int trial,unsigned op,unsigned index,unsigned fd,unsigned epoch){auto start=Clock::now();int result=call(op,index,fd,epoch,0);random_group.operations<<trial<<','<<op<<','<<result<<','<<ns(start)<<'\n';random_group.operations.flush();return result;});
#endif
#ifdef RT_STEPPED_UPDATE
#ifdef RT_RECOVERY_STEPS
 if(compiled){RecoverySteps recovery(manager,state,write,raw_call);recovery.run(fds[1]);}
#endif
 if(compiled)stepped->failure_prefixes(fds[1]);
#endif
#ifdef RT_BUSYBOX_SETUP
 std::ofstream type_cases("/output/type-cases.csv");type_cases<<"trial,index,mkdir_result,symlink_result,directory_type,symlink_type,target_type\n";
#endif
#ifdef RT_BUSYBOX_EXEC
 std::ofstream exec_cases("/output/exec-cases.csv");exec_cases<<"trial,index,stack_limit,argument_count,argument_bytes,exec_errno,wait_status\n";
 std::ofstream exec_times("/output/exec-times.csv");exec_times<<"trial,index,elapsed_ns\n";
#endif
#ifdef RT_BUSYBOX_MERGE
 std::ofstream merge_cases("/output/merge-cases.csv");merge_cases<<"trial,index,protect,restore,misaligned_errno,content_equal,unmap\n";
#endif
#ifdef RT_ANON_MEMBER
 anon_member.prepare();
#endif
 unsigned current=0;
 for(unsigned trial=0;trial<8;++trial){unsigned next=current^1;int rollback=0;ebpfos_tracing_set rolled={};
  if(compiled){ebpfos_tracing_set before={},after={};journal.read(&before,sizeof(before));int stale=operation(trial,6,0,0,0);journal.read(&after,sizeof(after));bool same=!memcmp(&before,&after,sizeof(before));controls<<"stale-group-epoch-"<<trial<<','<<stale<<','<<-ESTALE<<','<<(stale==-ESTALE&&same)<<'\n';failures+=stale!=-ESTALE||!same;}
  if(compiled){for(unsigned e=0;e<RT_ENTRY_COUNT;++e)state.next[e]=fds[next][e];state.next[1]=fds[next][0];write();rollback=operation(trial,6,0,0,trial+1);failures+=rollback!=-EINVAL;journal.read(&rolled,sizeof(rolled));failures+=rolled.epoch!=trial+1||rolled.state!=EBPFOS_TRACING_SET_IDLE||rolled.applied!=0;for(unsigned e=0;e<RT_ENTRY_COUNT;++e)failures+=rolled.bindings[e].program_fd!=(unsigned)fds[current][e];for(unsigned e=0;e<RT_ENTRY_COUNT;++e)state.next[e]=fds[next][e];write();}
  pid_t child=fork();need(child>=0,"BusyBox fork");if(!child){std::string output="/output/busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  auto held_before=read_held(current);go[trial].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);while(read_held(current).held_entered==held_before.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read_held(current).held_entered>held_before.held_entered,"old original call held");}
  auto start=Clock::now();int update=0;bool in_flight=compiled&&!done[trial].load();if(compiled){
#ifdef RT_ANON_MEMBER
   cpu_set_t previous,observer_cpu,publisher_cpu;CPU_ZERO(&observer_cpu);CPU_SET(2,&observer_cpu);CPU_ZERO(&publisher_cpu);CPU_SET(0,&publisher_cpu);need(!sched_getaffinity(0,sizeof(previous),&previous)&&!sched_setaffinity(0,sizeof(observer_cpu),&observer_cpu),"member observer CPU");
   sigset_t release,pending;sigemptyset(&release);sigaddset(&release,SIGRTMAX);need(!sigpending(&pending)&&!sigismember(&pending,SIGRTMAX),"member release starts clear");
   std::thread publisher([&](){need(!sched_setaffinity(0,sizeof(publisher_cpu),&publisher_cpu),"member publisher CPU");update=operation(trial,6,0,0,trial+1);});
   bool updating=false;auto deadline=Clock::now()+std::chrono::seconds(8);do{ebpfos_tracing_set live={};journal.read(&live,sizeof(live));updating=live.state==EBPFOS_TRACING_SET_UPDATING&&live.bindings[0].state==EBPFOS_TRACING_UPDATING;if(updating)break;std::this_thread::yield();}while(Clock::now()<deadline);
   bool still_held=read_held(current).held_completed==held_before.held_completed;need(!kill(getpid(),SIGRTMAX),"release original helper from independent CPU");publisher.join();need(sigwaitinfo(&release,nullptr)==SIGRTMAX&&!sigpending(&pending)&&!sigismember(&pending,SIGRTMAX),"consume member release");need(!sched_setaffinity(0,sizeof(previous),&previous),"restore member observer CPU");need(updating&&still_held,"group publication waits on original helper");anon_member.gate(current,trial);
#else
   update=operation(trial,6,0,0,trial+1);
#endif
  }long long update_ns=ns(start);workers[trial].join();failures+=held_results[trial]!=0||update!=0;
  auto held_after=read_held(current);if(compiled)failures+=!in_flight||held_after.held_entered!=held_before.held_entered+1||held_after.held_completed!=held_before.held_completed+1||held_after.first!=current+1||held_after.last!=current+1;
  int status=0;need(waitpid(child,&status,0)==child,"BusyBox wait");failures+=status!=0;
#ifdef RT_ANON_MEMBER
  anon_member.retire(current);
#endif
#ifdef RT_MULTIPLE_COMPONENTS
  secondary.switch_version(trial,journal);
#ifdef RT_BUSYBOX_ALLOCATOR
  allocator_group.switch_version(trial,journal,secondary.journal);
#ifdef RT_BUSYBOX_WAIT
  wait_group.switch_version(trial,journal,secondary.journal,allocator_group.journal);
#ifdef RT_BUSYBOX_FAULT
  fault_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal);
#ifdef RT_BUSYBOX_SIGABI
  sigabi_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal);
#ifdef RT_BUSYBOX_TRACEFS
  tracefs_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal);
#ifdef RT_BUSYBOX_TIMESTAMP
  timestamp_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal);
#ifdef RT_BUSYBOX_PENDING
#ifdef RT_PENDING_LINK
  pending_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal,timestamp_group.journal);
#ifdef RT_RANDOM_LINK
  random_link_group.switch_version(trial,journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal,timestamp_group.journal,pending_group.journal);
#endif
#else
  pending_group.cases(trial);pending_group.delivery(trial);pending_group.workload(trial);pending_group.snapshot(trial);
#endif
#endif
#ifdef RT_BUSYBOX_OWNER
  owner_group.cases(trial);owner_group.workload(trial);owner_group.snapshot(trial);
#endif
#endif
#endif
#endif
#endif
#endif
#endif
#ifdef RT_BUSYBOX_WHEEL
  secondary.terminal_cases(trial);
#endif
#endif
  for(unsigned i=0;i<32;++i){std::string path="/tmp/rt-fs/case-"+std::to_string(i);errno=0;int fd=open(path.c_str(),O_CREAT|O_RDWR|O_TRUNC,0600),error=fd<0?errno:0;char value[32],actual[32]={};int size=snprintf(value,sizeof(value),"trial %u item %u",trial,i);long written=fd<0 ? -1 : ::write(fd,value,size),got=-1;if(fd>=0){lseek(fd,0,SEEK_SET);got=::read(fd,actual,sizeof(actual));close(fd);unlink(path.c_str());}bool same=got==size&&!memcmp(value,actual,size);failures+=written!=size||!same;cases<<trial<<','<<i<<','<<written<<','<<got<<','<<same<<','<<error<<'\n';}
#ifdef RT_BUSYBOX_SETUP
  for(unsigned i=0;i<32;++i){std::string dir="/tmp/rt-fs/type-"+std::to_string(i),link=dir+"-link";int md=mkdir(dir.c_str(),0700),sl=symlink("input",link.c_str());struct stat ds={},ls={},ts={};need(!lstat(dir.c_str(),&ds)&&!lstat(link.c_str(),&ls)&&!stat(link.c_str(),&ts),"live inode types");failures+=md||sl||!S_ISDIR(ds.st_mode)||!S_ISLNK(ls.st_mode)||!S_ISREG(ts.st_mode);type_cases<<trial<<','<<i<<','<<md<<','<<sl<<','<<(ds.st_mode&S_IFMT)<<','<<(ls.st_mode&S_IFMT)<<','<<(ts.st_mode&S_IFMT)<<'\n';need(!unlink(link.c_str())&&!rmdir(dir.c_str()),"type cleanup");}type_cases.flush();
#endif
#ifdef RT_BUSYBOX_EXEC
  // Real execve calls exercise the argument-space bound at three stack limits.
  // A close-on-exec pipe distinguishes successful exec from its actual errno.
  for(unsigned i=0;i<32;++i){
   unsigned limits[]={128*1024,1024*1024,8*1024*1024};unsigned lengths[]={64,4096,8192,8192,2,2},numbers[]={1,8,32,128,17000,40000};
   unsigned limit=limits[(i/6)%3],length=lengths[i%6],number=numbers[i%6];
   std::string argument(length-1,'x');std::vector<char *> args={const_cast<char *>("busybox"),const_cast<char *>("true")};for(unsigned n=0;n<number;++n)args.push_back(argument.data());args.push_back(nullptr);
   auto exec_start=Clock::now();int pipefd[2];need(!pipe2(pipefd,O_CLOEXEC),"exec result pipe");pid_t pid=fork();need(pid>=0,"exec case fork");
   if(!pid){close(pipefd[0]);struct rlimit stack={limit,limit};if(setrlimit(RLIMIT_STACK,&stack))_exit(125);char *env[]={nullptr};execve("/bin/busybox",args.data(),env);int error=errno;if(::write(pipefd[1],&error,sizeof(error))!=(long)sizeof(error))_exit(126);_exit(127);}
   close(pipefd[1]);int error=0;long got=::read(pipefd[0],&error,sizeof(error));close(pipefd[0]);int status=0;need(waitpid(pid,&status,0)==pid,"exec case wait");
   need(got==0||got==(long)sizeof(error),"exec result length");bool success=got==0&&status==0,refused=got==(long)sizeof(error)&&error==E2BIG&&status==(127<<8);failures+=!success&&!refused;
   exec_times<<trial<<','<<i<<','<<ns(exec_start)<<'\n';
   exec_cases<<trial<<','<<i<<','<<limit<<','<<number<<','<<number*length<<','<<error<<','<<status<<'\n';
  }exec_cases.flush();exec_times.flush();
#endif
#ifdef RT_BUSYBOX_MERGE
  // Real anonymous mappings split and merge under mprotect, retaining data.
  for(unsigned i=0;i<32;++i){
   auto *area=(volatile unsigned char *)mmap(nullptr,6*4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);need(area!=MAP_FAILED,"merge mapping");
   for(unsigned page=0;page<6;++page)area[page*4096]=(unsigned char)(trial*32+i+page);
   unsigned first=1+i%3,pages=1+i%2;void *middle=(void *)(area+first*4096);
   int protected_result=mprotect(middle,pages*4096,i%2?PROT_READ:PROT_NONE);
   int restored=mprotect(middle,pages*4096,PROT_READ|PROT_WRITE);
   errno=0;int invalid=mprotect((void *)(area+1),4096,PROT_READ),error=invalid<0?errno:0;
   bool same=true;for(unsigned page=0;page<6;++page)same&=area[page*4096]==(unsigned char)(trial*32+i+page);
   int unmapped=munmap((void *)area,6*4096);failures+=protected_result||restored||error!=EINVAL||!same||unmapped;
   merge_cases<<trial<<','<<i<<','<<protected_result<<','<<restored<<','<<error<<','<<same<<','<<unmapped<<'\n';
  }merge_cases.flush();
#endif
  Observation retired[RT_ENTRY_COUNT];for(unsigned e=0;e<RT_ENTRY_COUNT;++e)retired[e]=read(current,e);
  auto ordinary_start=Clock::now();
  for(unsigned i=0;i<256;++i){
#ifdef RT_BUSYBOX_SETUP
void *area=mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);need(area!=MAP_FAILED,"ordinary mmap");*(volatile char *)area=1;need(!munmap(area,4096),"ordinary munmap");
#else
int fd=open("/tmp/rt-fs/ordinary",O_CREAT|O_RDWR,0600);need(fd>=0,"ordinary open");close(fd);
#endif
}
  call_times<<trial<<",256,"<<ns(ordinary_start)<<'\n';call_times.flush();
  if(compiled)for(unsigned e=0;e<RT_ENTRY_COUNT;++e){auto now=read(current,e);failures+=memcmp(&now,&retired[e],sizeof(now))!=0;}
  ebpfos_tracing_set final={};if(compiled){journal.read(&final,sizeof(final));failures+=final.epoch!=trial+2||final.state!=EBPFOS_TRACING_SET_IDLE;}
  trials<<trial<<','<<current+1<<','<<next+1<<','<<in_flight<<','<<update<<','<<update_ns<<','<<final.epoch<<','<<final.state<<','<<rollback<<','<<rolled.epoch<<','<<rolled.applied<<','<<held_after.first<<','<<held_after.last<<'\n';trials.flush();
  for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e){auto x=read(v,e);counts<<trial<<','<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.bad<<','<<x.held_entered<<','<<x.held_completed<<','<<x.first<<','<<x.last<<','<<x.work
#ifdef RT_BUSYBOX_SETUP
 <<','<<x.busybox
#else
 <<','<<0
#endif
 <<'\n';if(compiled){
#ifdef RT_BUSYBOX_SCHED
  // Scheduler entries remain active on other CPUs while this map is read.
  // Their conserved totals are checked only after the final synchronous inverse.
  if(e>=3)failures+=x.bad;else
#endif
  failures+=x.entered!=x.completed||x.entered!=x.zero+x.nonzero||x.bad;}}
#ifdef RT_MULTIPLE_COMPONENTS
  secondary.check_retired(trial);
#endif
  counts.flush();
#ifdef RT_ANON_MEMBER
  anon_member.cases(trial);anon_member.snapshot(trial);
#endif
  current=next;
 }
#ifdef RT_LIFECYCLE
 std::ofstream lifecycles("/output/lifecycles.csv"), lifecycle_cases("/output/lifecycle-cases.csv"), lifecycle_counts("/output/lifecycle-counts.csv"), guards("/output/lifecycle-guards.csv");
 lifecycles<<"trial,old_version,new_version,held_in_flight,removed_while_held,first_inverse_ns,remove_ns,epoch_before,absent_epoch,reactivated_epoch,partial_applied,failed_bind,rollback_state,rollback_epoch,held_first,held_last,live_file_equal\n";
 lifecycle_cases<<"trial,index,write_count,read_count,content_equal,open_error\n";
 lifecycle_counts<<"trial,phase,version,entry,entered,completed,bad\n";
 guards<<"trial,name,result,expected,unchanged\n";
 auto capture=[&](unsigned trial,const char *phase){for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e){auto x=read(v,e);lifecycle_counts<<trial<<','<<phase<<','<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.bad<<'\n';failures+=compiled&&(x.entered!=x.completed||x.bad);}};
 auto guarded=[&](unsigned trial,const char *name,unsigned op,unsigned epoch,int expected){ebpfos_tracing_set before={},after={};journal.read(&before,sizeof(before));int r=operation(100+trial,op,0,0,epoch);journal.read(&after,sizeof(after));bool same=!memcmp(&before,&after,sizeof(before));guards<<trial<<','<<name<<','<<r<<','<<expected<<','<<same<<'\n';guards.flush();failures+=r!=expected||!same;};
 for(unsigned trial=0;trial<8;++trial){
  unsigned wi=8+trial,next=current^1;ebpfos_tracing_set before={},partial={},absent={},rolled={},rebound={};
  if(compiled)journal.read(&before,sizeof(before));
  // Retain one actual open file across removal and reactivation. Its source
  // mode update has completed; neither inverse may restore an older file.
  int live=open("/tmp/rt-fs/live",O_CREAT|O_RDWR|O_TRUNC,0600);need(live>=0,"live file open");const char initial[]="before removal";need(::write(live,initial,sizeof(initial))==(long)sizeof(initial),"live initial write");
  auto held_before=read_held(current);go[wi].store(true);
  if(compiled){auto deadline=Clock::now()+std::chrono::seconds(5);while(read_held(current).held_entered==held_before.held_entered&&Clock::now()<deadline)std::this_thread::yield();need(read_held(current).held_entered==held_before.held_entered+1,"inverse old callback entered");}
  bool in_flight=compiled&&!done[wi].load(),removed_while_held=false;long long inverse_ns=0,remove_ns=0;int failed_bind=0;
  if(compiled){
   need(!operation(100+trial,10,0,0,before.epoch),"group inverse begin");auto start=Clock::now();int result=-1;
   std::thread inverse([&](){result=operation(100+trial,11,0,0,before.epoch);});
   auto deadline=Clock::now()+std::chrono::seconds(5);
   while(Clock::now()<deadline){
    auto a=read_held(current);int fd=open("/tmp/rt-fs/probe",O_CREAT|O_RDWR,0600);need(fd>=0,"inverse entry probe");close(fd);auto b=read_held(current);
    if(a.entered==b.entered){removed_while_held=!done[wi].load();break;}
    std::this_thread::yield();
   }
   inverse.join();inverse_ns=ns(start);need(!result,"first actual registration inverse");
   journal.read(&partial,sizeof(partial));failures+=partial.state!=EBPFOS_TRACING_SET_REMOVING||partial.applied!=1||partial.epoch!=before.epoch||partial.bindings[2].state!=EBPFOS_TRACING_EMPTY;
   failures+=partial.bindings[0].state!=EBPFOS_TRACING_BOUND||partial.bindings[1].state!=EBPFOS_TRACING_BOUND;
   guarded(trial,"update-during-removal",6,before.epoch,-EBUSY);
   guarded(trial,"bind-during-removal",12,before.epoch,-EBUSY);
   guarded(trial,"duplicate-remove-begin",10,before.epoch,-EBUSY);
   guarded(trial,"stale-remove-step",11,before.epoch-1,-ESTALE);
   need(!operation(100+trial,11,0,0,before.epoch),"second registration inverse");need(!operation(100+trial,11,0,0,before.epoch),"third registration inverse");remove_ns=ns(start);
   journal.read(&absent,sizeof(absent));failures+=absent.state!=EBPFOS_TRACING_SET_ABSENT||absent.applied||absent.epoch!=before.epoch+1;
   for(unsigned e=0;e<RT_ENTRY_COUNT;++e)failures+=absent.bindings[e].state!=EBPFOS_TRACING_EMPTY||absent.bindings[e].link_fd||absent.bindings[e].program_fd;
   guarded(trial,"delayed-finished-step",11,before.epoch,-ESTALE);
  }
  workers[wi].join();auto held_after=read_held(current);failures+=held_results[wi]!=0;
  if(compiled)failures+=!in_flight||!removed_while_held||held_after.first!=current+1||held_after.last!=current+1||held_after.held_completed!=held_before.held_completed+1;
  capture(trial,"absent-before");Observation stopped[2][RT_ENTRY_COUNT];for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e)stopped[v][e]=read(v,e);
  pid_t child=fork();need(child>=0,"absent BusyBox fork");if(!child){std::string output="/output/lifecycle-busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  int status=0;need(waitpid(child,&status,0)==child,"absent BusyBox wait");failures+=status!=0;
  for(unsigned i=0;i<32;++i){std::string path="/tmp/rt-fs/removed-"+std::to_string(i);errno=0;int fd=open(path.c_str(),O_CREAT|O_RDWR|O_TRUNC,0600),error=fd<0?errno:0;char value[32],actual[32]={};int size=snprintf(value,sizeof(value),"absent %u item %u",trial,i);long written=fd<0 ? -1 : ::write(fd,value,size),got=-1;if(fd>=0){lseek(fd,0,SEEK_SET);got=::read(fd,actual,sizeof(actual));close(fd);unlink(path.c_str());}bool same=got==size&&!memcmp(value,actual,size);failures+=written!=size||!same;lifecycle_cases<<trial<<','<<i<<','<<written<<','<<got<<','<<same<<','<<error<<'\n';}
  // Completed I/O during absence must survive reactivation.
  const char later[]="after removal";need(lseek(live,0,SEEK_SET)==0,"live file rewind");need(::write(live,later,sizeof(later))==(long)sizeof(later),"live progress write");
  if(compiled)for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e){auto now=read(v,e);failures+=memcmp(&now,&stopped[v][e],sizeof(now))!=0;}
  capture(trial,"absent-after");
  pid_t rollback_child=fork();need(rollback_child>=0,"rollback BusyBox fork");if(!rollback_child){std::string output="/output/lifecycle-rollback-busybox-"+std::to_string(trial)+".stdout";if(!freopen(output.c_str(),"w",stdout))_exit(3);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(3);}
  if(compiled){
   for(unsigned e=0;e<RT_ENTRY_COUNT;++e)state.next[e]=fds[next][e];state.next[1]=fds[next][0];write();
   failed_bind=operation(100+trial,12,0,0,absent.epoch);journal.read(&rolled,sizeof(rolled));failures+=failed_bind!=-EBUSY||rolled.state!=EBPFOS_TRACING_SET_ABSENT||rolled.applied||rolled.epoch!=absent.epoch;
   for(unsigned e=0;e<RT_ENTRY_COUNT;++e)failures+=rolled.bindings[e].state!=EBPFOS_TRACING_EMPTY||rolled.bindings[e].link_fd||rolled.bindings[e].program_fd;
   for(unsigned e=0;e<RT_ENTRY_COUNT;++e)state.next[e]=fds[next][e];write();need(!operation(100+trial,12,0,0,absent.epoch),"whole group reactivation");journal.read(&rebound,sizeof(rebound));
   failures+=rebound.state!=EBPFOS_TRACING_SET_IDLE||rebound.epoch!=before.epoch+2;
   for(unsigned e=0;e<RT_ENTRY_COUNT;++e)failures+=rebound.bindings[e].state!=EBPFOS_TRACING_BOUND||rebound.bindings[e].program_fd!=(unsigned)fds[next][e]||rebound.bindings[e].epoch<=before.bindings[e].epoch;
   guarded(trial,"old-incarnation-remove",10,before.epoch,-ESTALE);guarded(trial,"absent-incarnation-remove",10,absent.epoch,-ESTALE);guarded(trial,"old-incarnation-bind",12,absent.epoch,-ESTALE);
  }
  need(waitpid(rollback_child,&status,0)==rollback_child,"rollback BusyBox wait");failures+=status!=0;capture(trial,"reactivated");
  char actual[sizeof(later)]={};need(lseek(live,0,SEEK_SET)==0,"live file final rewind");bool live_equal=::read(live,actual,sizeof(actual))==(long)sizeof(actual)&&!memcmp(actual,later,sizeof(later));failures+=!live_equal;close(live);unlink("/tmp/rt-fs/live");
  auto active=read_held(next);int fd=open("/tmp/rt-fs/reactivated",O_CREAT|O_RDWR,0600);need(fd>=0,"reactivated source open");close(fd);if(compiled)failures+=read_held(next).completed!=active.completed+1;
  lifecycles<<trial<<','<<current+1<<','<<next+1<<','<<in_flight<<','<<removed_while_held<<','<<inverse_ns<<','<<remove_ns<<','<<before.epoch<<','<<absent.epoch<<','<<rebound.epoch<<','<<partial.applied<<','<<failed_bind<<','<<rolled.state<<','<<rolled.epoch<<','<<held_after.first<<','<<held_after.last<<','<<live_equal<<'\n';lifecycles.flush();lifecycle_cases.flush();lifecycle_counts.flush();current=next;
 }
 if(compiled){ebpfos_tracing_set last={};journal.read(&last,sizeof(last));need(!operation(108,10,0,0,last.epoch),"final group inverse begin");for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(!operation(108,11,0,0,last.epoch),"final group inverse step");for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(!operation(108,5,e,fds[v][e]),"source descriptor close");}
 std::ofstream("/output/lifecycle-verdict.csv")<<"implementation,removals,reactivations,partial_bind_rollbacks,absent_cases,absent_workloads,failures\n"<<(compiled?"compiled":"native")<<','<<(compiled?9:0)<<','<<(compiled?8:0)<<','<<(compiled?8:0)<<",256,8,"<<failures<<'\n';

#else
#ifdef RT_MULTIPLE_COMPONENTS
#ifdef RT_BUSYBOX_ALLOCATOR
#ifdef RT_BUSYBOX_WAIT
#ifdef RT_BUSYBOX_FAULT
#ifdef RT_BUSYBOX_RANDOM
 random_group.finish();
#endif
#ifdef RT_BUSYBOX_SIGABI
#ifdef RT_BUSYBOX_TRACEFS
#ifdef RT_BUSYBOX_TIMESTAMP
#ifdef RT_BUSYBOX_OWNER
 owner_group.finish();
#endif
#ifdef RT_BUSYBOX_PENDING
#ifdef RT_PENDING_LINK
#ifdef RT_RANDOM_LINK
 random_link_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal,timestamp_group.journal,pending_group.journal);
#endif
 pending_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal,timestamp_group.journal);
#else
 pending_group.finish();
#endif
#endif
 timestamp_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal,tracefs_group.journal);
#endif
 tracefs_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal,sigabi_group.journal);
#endif
 sigabi_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal,fault_group.journal);
#endif
 fault_group.remove(journal,secondary.journal,allocator_group.journal,wait_group.journal);
#endif
 wait_group.remove(journal,secondary.journal,allocator_group.journal);
#endif
 allocator_group.remove(journal,secondary.journal);
#endif
 secondary.remove(journal);
#endif
 if(compiled){ebpfos_tracing_set last={};journal.read(&last,sizeof(last));
#ifdef RT_BUSYBOX_SETUP
 need(!operation(8,10,0,0,last.epoch),"group inverse begin");for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(!operation(8,11,0,0,last.epoch),"group inverse step");
#else
 for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(!operation(8,4,e,0,last.bindings[e].epoch),"registration inverse");
#endif
for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e)need(!operation(8,5,e,fds[v][e]),"source descriptor close");}
#ifdef RT_ANON_MEMBER
 anon_member.finish(journal);
#endif
#ifdef RT_BUSYBOX_SCHED
 std::ofstream final_counts("/output/final-counts.csv");final_counts<<"version,entry,entered,completed,zero,nonzero,bad,work,busybox\n";
 for(unsigned v=0;v<2;++v)for(unsigned e=0;e<RT_ENTRY_COUNT;++e){auto x=read(v,e);final_counts<<v+1<<','<<symbols[e]<<','<<x.entered<<','<<x.completed<<','<<x.zero<<','<<x.nonzero<<','<<x.bad<<','<<x.work<<','<<x.busybox<<'\n';if(compiled)failures+=x.entered!=x.completed||x.entered!=x.zero+x.nonzero||x.bad;}
#endif
#ifdef RT_BUSYBOX_LOAD
 if(!compiled){bpf_link__destroy(sample_link);rt_pelt_samples samples={};sample_memory.read(&samples,sizeof(samples));need(samples.seen>=RT_PELT_SAMPLES,"native scalar samples");std::ofstream output("/output/pelt-samples.csv");output<<"periods,d1,d3,result\n";for(unsigned i=0;i<RT_PELT_SAMPLES;++i){auto r=samples.records[i];need(r.complete==1,"completed native scalar record");output<<r.periods<<','<<r.d1<<','<<r.d3<<','<<r.result<<'\n';}}
 else{
  std::vector<rt_pelt_sample> samples;std::ifstream input("/oracle-samples.csv");std::string line;need((bool)std::getline(input,line),"native scalar table header");while(std::getline(input,line)){rt_pelt_sample r={};need(sscanf(line.c_str(),"%llu,%u,%u,%u",&r.periods,&r.d1,&r.d3,&r.result)==4,"native scalar row");samples.push_back(r);}need(samples.size()==RT_PELT_SAMPLES,"native scalar table count");
  std::ofstream results("/output/pelt-replay.csv");results<<"version,index,periods,d1,d3,native_result,compiled_result,equal\n";
  for(unsigned v=0;v<2;++v){std::string label="v"+std::to_string(v+1)+"-pelt-replay";auto *program=diagnostic(v,"rt_pelt_replay",label.c_str());for(unsigned i=0;i<samples.size();++i){auto r=samples[i];unsigned expected=r.result;r.result=0;bpf_test_run_opts opts={};opts.sz=sizeof(opts);opts.ctx_in=&r;opts.ctx_size_in=sizeof(r);need(!bpf_prog_test_run_opts(bpf_program__fd(program),&opts)&&!opts.retval,"scalar replay");bool equal=r.result==expected;failures+=!equal;results<<v+1<<','<<i<<','<<r.periods<<','<<r.d1<<','<<r.d3<<','<<expected<<','<<r.result<<','<<equal<<'\n';}}
 }
 for(auto *object:sample_objects)bpf_object__close(object);
#endif
 #endif
#ifdef RT_BUSYBOX_SETUP
 for(unsigned i=0;i<WORKERS;++i)if(held_areas[i])need(!munmap(held_areas[i],4096),"retained mapping cleanup");
#endif
 std::ofstream("/output/verdict.csv")<<"implementation,explicit_cases,workloads,switches,rollbacks,failures\n"<<(compiled?"compiled":"native")<<",256,8,"<<(compiled?8:0)<<','<<(compiled?8:0)<<','<<failures<<'\n';btf__free(types);for(auto *o:objects)bpf_object__close(o);bpf_object__close(manager);return failures?1:0;
}
