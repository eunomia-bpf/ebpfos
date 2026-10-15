// SPDX-License-Identifier: GPL-2.0-only
// Generic ELF preparation, request transport and observations. All descriptor
// ownership, publication, quiescence and removal policy executes in compiled C.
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
#include <chrono>
#include <fcntl.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>
#include "manager.h"
#include "../../tools/componentizer/idioms/field_authority.h"
#include "../rt-component-runtime/time_transport.h"
using Clock=std::chrono::steady_clock;
static bool put(const std::string &path,const std::string &value) {
 int fd=open(path.c_str(),O_WRONLY|O_TRUNC);if(fd<0)return false;
 bool ok=write(fd,value.data(),value.size())==(ssize_t)value.size();close(fd);return ok;
}
static std::string get(const std::string &path) {
 std::ifstream file(path);return std::string(std::istreambuf_iterator<char>(file),{});
}
static pid_t workload(const char *phase) {
 pid_t pid=fork();if(pid)return pid;
 std::string path=std::string(phase)+".stdout";int fd=open(path.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);
 if(fd<0)_exit(6);dup2(fd,1);close(fd);execl("/bin/busybox","busybox","sh","/workload",(char *)nullptr);_exit(7);
}
static int finish(pid_t pid) {int status=0;if(pid<0||waitpid(pid,&status,0)!=pid)return -errno;return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);}
int main(int argc,char **argv) {
 if(argc!=5)return 2;bool prepareOnly=!strcmp(argv[1],"prepare");bool compiled=prepareOnly||!strcmp(argv[1],"compiled");
 if(!compiled&&strcmp(argv[1],"native"))return 2;std::string symbol=argv[2],inputs=argv[3];
 mkdir(argv[4],0700);if(chdir(argv[4]))return 3;
 std::ofstream report("result.csv"),operations("operations.csv"),programs("programs.csv"),checks("checks.csv");
 checks<<"check,pass\n";
 bool protocol=true;
 auto check=[&](const char *name,bool value){checks<<name<<','<<value<<'\n';checks.flush();protocol &= value;};
 report<<"function,stage,result,calls_v1,calls_v2,workload_v1,workload_v2,update_during_workload,graph_enabled,workload_timed,stats_disabled_timing\n";
 operations<<"operation,epoch,result,nanoseconds\n";
 programs<<"version,program_id,attach_btf_id,instructions,jit_bytes,calls,run_time_ns\n";
 mkdir("/trace",0700);mount("tracefs","/trace","tracefs",0,nullptr);
 put("/trace/tracing_on","0");put("/trace/current_tracer","nop");bool filtered=put("/trace/set_graph_function",symbol);
 put("/trace/max_graph_depth","1");put("/trace/options/funcgraph-duration","1");put("/trace/options/funcgraph-tail","1");
 bool graph=false;
 int stats=bpf_enable_stats(BPF_STATS_RUN_TIME);
 struct bpf_object *manager=nullptr,*objects[2]={};int manager_fd=-1,fds[2]={-1,-1};
 Blob prepared,binding,batch,codes;struct live_prepared input={};
 auto *image=btf__load_vmlinux_btf();if(libbpf_get_error(image))return 3;
 int target=btf__find_by_name_kind(image,symbol.c_str(),BTF_KIND_FUNC);
 auto load=[&](const char *path,const char *logfile)->bpf_object * {
  std::vector<char> log(16<<20);bpf_object_open_opts opts={};opts.sz=sizeof(opts);
  opts.kernel_log_buf=log.data();opts.kernel_log_size=log.size();opts.kernel_log_level=2;
  auto *object=bpf_object__open_file(path,&opts);if(libbpf_get_error(object))return nullptr;
  int result=bpf_object__load(object);std::ofstream(logfile)<<log.data();
  if(result){bpf_object__close(object);return nullptr;}return object;
 };
 auto invoke=[&](unsigned operation,unsigned fd,ebpfos_u64 epoch) {
  ebpfos_native_function_request request={epoch,operation,fd,BPF_TRACE_REPLACE,0};
  bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&request;run.ctx_size_in=sizeof(request);
  auto start=Clock::now();int result=bpf_prog_test_run_opts(manager_fd,&run);
  if(result||run.retval)request.result=result?result:(int)run.retval;
  operations<<operation<<','<<epoch<<','<<request.result<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count()<<'\n';operations.flush();return request.result;
 };
 auto state=[&](){ebpfos_tracing_binding value={};if(compiled)binding.read(&value,sizeof(value));return value;};
 auto preparation=[&](){ebpfos_program_batch value={};if(compiled)batch.read(&value,sizeof(value));return value;};
 auto cleanup=[&]() {
  if(compiled&&manager_fd>=0) {
   auto current=state();if(current.state!=EBPFOS_TRACING_EMPTY)invoke(EBPFOS_NATIVE_FUNCTION_REMOVE,0,current.epoch);
   struct live_code_owner owners[2];codes.read(owners,sizeof(owners));
   for(unsigned index=0;index<2;++index)if(owners[index].owned)invoke(LIVE_CLOSE,index,owners[index].epoch);
   invoke(LIVE_RELEASE,0,preparation().epoch);
  }
  for(auto *object:objects)bpf_object__close(object);bpf_object__close(manager);btf__free(image);if(stats>=0)close(stats);
 };
 auto failed=[&](const char *stage,int error){report<<symbol<<','<<stage<<','<<error<<",0,0,-1,-1,0,"<<graph<<",-1,0\n";report.flush();cleanup();return 0;};
 if(compiled) {
  manager=load("/manager.o","manager-verifier.log");if(!manager)return failed("manager_load",-1);
  manager_fd=bpf_program__fd(bpf_object__find_program_by_name(manager,"live_manager"));
  auto *map=bpf_object__find_map_by_name(manager,".bss");
  prepared.locate(manager,map,".bss","live_prepared",sizeof(input));binding.locate(manager,map,".bss","live_binding",sizeof(ebpfos_tracing_binding));
  batch.locate(manager,map,".bss","live_programs",sizeof(ebpfos_program_batch));codes.locate(manager,map,".bss","live_code",2*sizeof(live_code_owner));
  if(target<1)return failed("native_btf",target);
  for(unsigned version=0;version<2;++version) {
   std::string path=inputs+"/candidate"+std::to_string(version+1)+".o";
   objects[version]=bpf_object__open_file(path.c_str(),nullptr);if(libbpf_get_error(objects[version])){objects[version]=nullptr;return failed("object_open",-errno);}
   bpf_map *map;bpf_object__for_each_map(map,objects[version])if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
   int result=bpf_object__prepare(objects[version]);if(result)return failed("object_prepare",result);
   auto *program=bpf_object__find_program_by_name(objects[version],"ebpfos_live_entry");if(!program)return failed("entry_missing",-2);
   if(bpf_program__insn_cnt(program)>EBPFOS_LIVE_MAX_INSNS||bpf_program__func_info_cnt(program)>EBPFOS_LIVE_MAX_FUNCTIONS)return failed("prepared_storage",-28);
   std::vector<char> log(16<<20);input={};
   input.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(objects[version])),bpf_program__func_info_cnt(program),(unsigned)log.size(),2,(unsigned long)log.data()};
   input.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};
   memcpy(input.instructions,bpf_program__insns(program),input.description.instructions*sizeof(bpf_insn));memcpy(input.functions,bpf_program__func_info(program),input.description.functions*sizeof(bpf_func_info));
   std::string table=inputs+"/fields"+std::to_string(version+1)+".tsv";ebpfos_field_authority *authority=nullptr;
   result=ebpfos_field_authority_open(table.c_str(),&authority);if(result)return failed("field_table",result);
   bpf_prog_load_opts options={};options.sz=sizeof(options);options.func_info=bpf_program__func_info(program);options.func_info_cnt=input.description.functions;options.func_info_rec_size=sizeof(bpf_func_info);
   result=ebpfos_field_authority_prepare(bpf_object__btf(objects[version]),&options,authority);
   if(!result&&options.ebpfos_field_access_cnt>EBPFOS_LIVE_MAX_FIELDS)result=-28;
   if(!result){input.field_count=options.ebpfos_field_access_cnt;if(input.field_count)memcpy(input.fields,options.ebpfos_field_accesses,input.field_count*sizeof(input.fields[0]));}
   ebpfos_field_authority_close(authority);if(result)return failed("field_binding",result);
   prepared.write(&input,sizeof(input));fds[version]=invoke(LIVE_LOAD,0,preparation().epoch);
   std::ofstream("entry"+std::to_string(version+1)+"-verifier.log")<<log.data();if(fds[version]<0)return failed("entry_load",fds[version]);
  }
  if(prepareOnly){report<<symbol<<",entry_verified,0,0,0,-1,-1,0,0\n";report.flush();cleanup();return 0;}
  // Handoff from preparation to the live-code owner before publication.
  auto old_preparation=preparation().epoch;
  for(int version=1;version>=0;--version)if(invoke(LIVE_TAKE,version,preparation().epoch)<0)return failed("code_handoff",-1);
  check("handoff drains preparation ownership",preparation().count==0);
  check("stale preparation cleanup refused",invoke(LIVE_RELEASE,0,old_preparation)==-ESTALE);
  int result=invoke(EBPFOS_NATIVE_FUNCTION_BIND,fds[0],state().epoch);if(result<0)return failed("bind",result);
  struct live_code_owner owners[2];codes.read(owners,sizeof(owners));
  check("active program close refused",invoke(LIVE_CLOSE,0,owners[0].epoch)==-EBUSY);
  check("stale code update refused",invoke(EBPFOS_NATIVE_FUNCTION_UPDATE,fds[1],0)==-ESTALE);
 }
 // Observation must not change whether publication succeeds. In particular,
 // register the code before asking ftrace to observe that same entry.
 graph=!prepareOnly&&filtered&&put("/trace/current_tracer","function_graph");
 put("/trace/trace","");put("/trace/tracing_on","1");pid_t first=workload("v1");usleep(5000);
 siginfo_t child={};bool in_flight=first>0&&!waitid(P_PID,first,&child,WEXITED|WNOHANG|WNOWAIT)&&!child.si_pid;int update=0;
 if(compiled)update=invoke(EBPFOS_NATIVE_FUNCTION_UPDATE,fds[1],state().epoch);
 int first_result=finish(first);put("/trace/tracing_on","0");std::ofstream("graph-v1.txt")<<get("/trace/trace");
 if(compiled)check("stale removal preserves current version",invoke(EBPFOS_NATIVE_FUNCTION_REMOVE,0,1)==-ESTALE);
 put("/trace/trace","");put("/trace/tracing_on","1");int second_result=finish(workload("v2"));put("/trace/tracing_on","0");std::ofstream("graph-v2.txt")<<get("/trace/trace");
 unsigned long long calls[2]={};
 if(compiled)for(unsigned version=0;version<2;++version) {
  bpf_prog_info info={};unsigned size=sizeof(info);if(!bpf_prog_get_info_by_fd(fds[version],&info,&size)) {
   calls[version]=info.run_cnt;programs<<version+1<<','<<info.id<<','<<info.attach_btf_id<<','<<info.xlated_prog_len/8<<','<<info.jited_prog_len<<','<<info.run_cnt<<','<<info.run_time_ns<<'\n';
  }
 }
 // Establish execution counts above, then remove BPF accounting from an
 // additional steady-v2 workload. The published binding is unchanged. Both
 // guests retain the same whole-call function-graph observer. No body-only
 // program run-time counter is used as the source call cost.
 bool stats_disabled=stats>=0&&close(stats)==0;stats=-1;
 check("timing excludes BPF statistics",stats_disabled);
 unsigned long long timing_counts[2]={};
 if(compiled)for(unsigned version=0;version<2;++version) {
  bpf_prog_info info={};unsigned size=sizeof(info);
  check("timing counter snapshot available",!bpf_prog_get_info_by_fd(fds[version],&info,&size));
  timing_counts[version]=info.run_cnt;
 }
 put("/trace/trace","");put("/trace/tracing_on","1");
 int timed_result=finish(workload("timed"));put("/trace/tracing_on","0");
 std::ofstream("graph-timed.txt")<<get("/trace/trace");
 check("timed workload succeeds",timed_result==0);
 if(compiled)for(unsigned version=0;version<2;++version) {
  bpf_prog_info info={};unsigned size=sizeof(info);
  check("timing counters remain unchanged",!bpf_prog_get_info_by_fd(fds[version],&info,&size)&&info.run_cnt==timing_counts[version]);
 }
 stats=bpf_enable_stats(BPF_STATS_RUN_TIME);
 check("retirement counters enabled",stats>=0);
 if(compiled) {
  check("current removal completes",invoke(EBPFOS_NATIVE_FUNCTION_REMOVE,0,state().epoch)==0);
  bpf_prog_info before[2]={};
  for(unsigned version=0;version<2;++version){unsigned size=sizeof(before[version]);check("removed program still owned",bpf_prog_get_info_by_fd(fds[version],&before[version],&size)==0);}
  int restored=finish(workload("restored"));check("native workload succeeds after removal",restored==0);
  for(unsigned version=0;version<2;++version){bpf_prog_info after={};unsigned size=sizeof(after);check("retired program count stops",!bpf_prog_get_info_by_fd(fds[version],&after,&size)&&after.run_cnt==before[version].run_cnt);}
 } else check("native workload succeeds after removal",finish(workload("restored"))==0);
 cleanup();
 if(compiled)for(unsigned version=0;version<2;++version){
  bpf_prog_info info={};unsigned size=sizeof(info);
  check("retired program info unavailable",bpf_prog_get_info_by_fd(fds[version],&info,&size)==-EBADFD);
  check("retired descriptor closed",fcntl(fds[version],F_GETFD)<0&&errno==EBADF);
 }
 report<<symbol<<",completed,"<<(protocol?update:-EPROTO)<<','<<calls[0]<<','<<calls[1]<<','<<first_result<<','<<second_result<<','<<in_flight<<','<<graph<<','<<timed_result<<','<<stats_disabled<<'\n';report.flush();
 put("/trace/current_tracer","nop");return 0;
}
