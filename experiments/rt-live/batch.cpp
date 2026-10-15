// SPDX-License-Identifier: GPL-2.0-only
// ELF/BTF transport and observations for a compiled C owner of every binding.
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
#include "batch_manager.h"
#include "../../tools/componentizer/idioms/field_authority.h"
#include "../rt-component-runtime/time_transport.h"
using Clock=std::chrono::steady_clock;
static bool put(const std::string &path,const std::string &value) {
 int fd=open(path.c_str(),O_WRONLY|O_TRUNC);if(fd<0)return false;
 bool ok=write(fd,value.data(),value.size())==(ssize_t)value.size();close(fd);return ok;
}
static std::string get(const std::string &path) {
 std::ifstream f(path);return std::string(std::istreambuf_iterator<char>(f),{});
}
static pid_t workload(const char *phase,unsigned rounds,bool untilStop=false) {
 pid_t p=fork();if(p)return p;
 std::string output=std::string(phase)+".stdout";int fd=open(output.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);
 if(fd<0)_exit(6);dup2(fd,1);close(fd);
 std::string script="i=0; while ";
 script+=untilStop?"[ ! -e /tmp/live-batch-stop ] || [ \"$i\" -lt 2 ]":"[ \"$i\" -lt "+std::to_string(rounds)+" ]";
 script+="; do /bin/busybox sh /workload || exit $?; i=$((i+1)); done; echo \"$i\" > "+std::string(phase)+".rounds";
 execl("/bin/busybox","busybox","sh","-c",script.c_str(),(char *)nullptr);_exit(7);
}
static int finish(pid_t p) {int status=0;if(p<0||waitpid(p,&status,0)!=p)return -errno;return WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);}
int main(int argc,char **argv) {
 if(argc!=6)return 2;bool compiled=!strcmp(argv[1],"compiled");if(!compiled&&strcmp(argv[1],"native"))return 2;
 std::ifstream list(argv[2]);std::vector<std::string> ids,symbols;std::string id,symbol;
 while(list>>id>>symbol){ids.push_back(id);symbols.push_back(symbol);}
 if(ids.empty()||ids.size()>EBPFOS_LIVE_MEMBER_CAPACITY)return 2;
 std::string bundle=argv[3];unsigned replay=std::strtoul(argv[5],nullptr,10);
 mkdir(argv[4],0700);if(chdir(argv[4]))return 3;
 std::ofstream checks("checks.csv"),operations("operations.csv"),functions("functions.csv"),result("result.csv");
 checks<<"check,pass\n";operations<<"operation,epoch,result,nanoseconds\n";
 functions<<"function,bind_result,active,calls_v1,calls_v2,retired_v1,retired_v2\n";
 result<<"stage,result,selected,published,peak_concurrent,executed,both_versions,switch_rounds,workload_v1,workload_switch,workload_v2,workload_timed,workload_restored\n";
 bool protocol=true;auto check=[&](const std::string &name,bool value){checks<<name<<','<<value<<'\n';checks.flush();protocol&=value;};
 auto fail=[&](const char *stage,int error){result<<stage<<','<<error<<','<<ids.size()<<",0,0,0,0,0,-1,-1,-1,-1,-1\n";result.flush();return 4;};
 mkdir("/trace",0700);mount("tracefs","/trace","tracefs",0,nullptr);put("/trace/tracing_on","0");put("/trace/current_tracer","nop");
 std::string filter;for(auto &s:symbols)filter+=s+'\n';bool filtered=put("/trace/set_graph_function",filter);
 put("/trace/max_graph_depth","1");put("/trace/options/funcgraph-duration","1");put("/trace/options/funcgraph-tail","1");
 int stats=bpf_enable_stats(BPF_STATS_RUN_TIME);
 bpf_object *manager=nullptr;std::vector<bpf_object *> objects;int manager_fd=-1;
 Blob prepared,membersBlob,planBlob,groupBlob,programsBlob;
 std::vector<live_batch_member> members(EBPFOS_LIVE_MEMBER_CAPACITY);
 std::vector<live_batch_plan> plan(EBPFOS_LIVE_MEMBER_CAPACITY);
 live_batch_group group={};ebpfos_program_batch programs={};
 auto refresh=[&](){if(compiled){membersBlob.read(members.data(),members.size()*sizeof(members[0]));groupBlob.read(&group,sizeof(group));programsBlob.read(&programs,sizeof(programs));}};
 auto invoke=[&](unsigned op,unsigned member,unsigned value,ebpfos_u64 epoch){
  live_batch_request input={{epoch,op,value,BPF_TRACE_REPLACE,0},member};bpf_test_run_opts run={};run.sz=sizeof(run);run.ctx_in=&input;run.ctx_size_in=sizeof(input);
  auto start=Clock::now();int error=bpf_prog_test_run_opts(manager_fd,&run);if(error||run.retval)input.call.result=error?error:(int)run.retval;
  operations<<op<<','<<epoch<<','<<input.call.result<<','<<std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count()<<'\n';operations.flush();refresh();return input.call.result;
 };
 auto *image=btf__load_vmlinux_btf();if(libbpf_get_error(image))return fail("native_btf",-1);
 if(compiled) {
  std::vector<char> log(16<<20);bpf_object_open_opts options={};options.sz=sizeof(options);options.kernel_log_buf=log.data();options.kernel_log_size=log.size();options.kernel_log_level=2;
  manager=bpf_object__open_file("/manager.o",&options);if(libbpf_get_error(manager))return fail("manager_open",-errno);
  int error=bpf_object__load(manager);std::ofstream("manager-verifier.log")<<log.data();if(error)return fail("manager_load",error);
  manager_fd=bpf_program__fd(bpf_object__find_program_by_name(manager,"live_batch_manager"));auto *map=bpf_object__find_map_by_name(manager,".bss");
  prepared.locate(manager,map,".bss","live_batch_prepared",sizeof(live_prepared));membersBlob.locate(manager,map,".bss","live_members",members.size()*sizeof(members[0]));
  planBlob.locate(manager,map,".bss","live_plan",plan.size()*sizeof(plan[0]));groupBlob.locate(manager,map,".bss","live_group",sizeof(group));programsBlob.locate(manager,map,".bss","live_batch_programs",sizeof(programs));refresh();
  for(unsigned i=0;i<ids.size();++i) {
   int target=btf__find_by_name_kind(image,symbols[i].c_str(),BTF_KIND_FUNC);if(target<1)return fail("target_btf",target);
   for(unsigned v=0;v<2;++v) {
    std::string prefix=bundle+"/"+ids[i]+"/";auto *object=bpf_object__open_file((prefix+"candidate"+std::to_string(v+1)+".o").c_str(),nullptr);
    if(libbpf_get_error(object))return fail("entry_open",-errno);objects.push_back(object);
    bpf_map *map;bpf_object__for_each_map(map,object)if(bpf_map__is_internal(map))bpf_map__set_map_flags(map,bpf_map__map_flags(map)&~BPF_F_MMAPABLE);
    if((error=bpf_object__prepare(object)))return fail("entry_prepare",error);
    auto *program=bpf_object__find_program_by_name(object,"ebpfos_live_entry");if(!program)return fail("entry_missing",-2);
    if(bpf_program__insn_cnt(program)>EBPFOS_LIVE_MAX_INSNS||bpf_program__func_info_cnt(program)>EBPFOS_LIVE_MAX_FUNCTIONS)return fail("entry_storage",-28);
    struct live_prepared input={};std::vector<char> entrylog(16<<20);
    input.description={(unsigned)BPF_PROG_TYPE_TRACING,BPF_F_EBPFOS_COMPONENT,(unsigned)bpf_program__insn_cnt(program),(unsigned)btf__fd(bpf_object__btf(object)),bpf_program__func_info_cnt(program),(unsigned)entrylog.size(),2,(unsigned long)entrylog.data()};
    input.attachment={BPF_TRACE_REPLACE,(unsigned)target,0};
    memcpy(input.instructions,bpf_program__insns(program),input.description.instructions*sizeof(bpf_insn));memcpy(input.functions,bpf_program__func_info(program),input.description.functions*sizeof(bpf_func_info));
    ebpfos_field_authority *authority=nullptr;error=ebpfos_field_authority_open((prefix+"fields"+std::to_string(v+1)+".tsv").c_str(),&authority);if(error)return fail("field_table",error);
    bpf_prog_load_opts opts={};opts.sz=sizeof(opts);opts.func_info=bpf_program__func_info(program);opts.func_info_cnt=input.description.functions;opts.func_info_rec_size=sizeof(bpf_func_info);
    error=ebpfos_field_authority_prepare(bpf_object__btf(object),&opts,authority);
    if(!error&&opts.ebpfos_field_access_cnt>EBPFOS_LIVE_MAX_FIELDS)error=-28;
    if(!error){input.field_count=opts.ebpfos_field_access_cnt;if(input.field_count)memcpy(input.fields,opts.ebpfos_field_accesses,input.field_count*sizeof(input.fields[0]));}
    ebpfos_field_authority_close(authority);if(error)return fail("field_binding",error);
    prepared.write(&input,sizeof(input));int fd=invoke(LIVE_LOAD,i,0,programs.epoch);
    std::ofstream(ids[i]+"-v"+std::to_string(v+1)+"-verifier.log")<<entrylog.data();if(fd<0)return fail("entry_load",fd);
   }
   for(int v=1;v>=0;--v)if(invoke(LIVE_TAKE,i,v,programs.epoch)<0)return fail("code_handoff",-1);
   plan[i]={i,1};
  }
  check("all preparations transferred",programs.count==0);
  planBlob.write(plan.data(),plan.size()*sizeof(plan[0]));
  if(invoke(LIVE_GROUP_BIND,0,0,group.epoch)<0)return fail("group_bind",-1);
  check("active code cannot close",invoke(LIVE_GROUP_CLOSE,0,0,group.epoch)==-EBUSY);
 }
 unsigned published=compiled?group.published:0;std::vector<bool> active(ids.size());std::vector<int> bindResult(ids.size());std::vector<unsigned> fds(ids.size()*2);
 for(unsigned i=0;i<ids.size();++i){active[i]=compiled&&members[i].binding.state==EBPFOS_TRACING_BOUND;bindResult[i]=compiled?members[i].result:0;for(unsigned v=0;v<2;++v)fds[2*i+v]=members[i].code[v].fd;}
 bool graph=filtered&&put("/trace/current_tracer","function_graph");check("whole-cohort call observation enabled",graph);
 put("/trace/trace","");put("/trace/tracing_on","1");int v1=finish(workload("v1",1));put("/trace/tracing_on","0");std::ofstream("graph-v1.txt")<<get("/trace/trace");
 unlink("/tmp/live-batch-stop");put("/trace/trace","");put("/trace/tracing_on","1");pid_t child=workload("switch",replay,compiled);usleep(5000);
 if(compiled) {
  std::vector<unsigned> bound;for(unsigned i=0;i<ids.size();++i)if(active[i])bound.push_back(i);
  if(bound.size()>1) {
   unsigned bad=bound[bound.size()/2],other=bound.front();if(other==bad)other=bound.back();
   plan[bad].member=other;planBlob.write(plan.data(),plan.size()*sizeof(plan[0]));auto old=group.epoch;
   check("wrong target refuses and rolls back",invoke(LIVE_GROUP_UPDATE,0,0,old)<0&&group.phase==LIVE_GROUP_BOUND&&group.rollback_error==0&&group.changed==0);
   for(unsigned i:bound)check(symbols[i]+" rollback restores original binding",members[i].binding.program_fd==members[i].code[0].fd);
   plan[bad].member=bad;planBlob.write(plan.data(),plan.size()*sizeof(plan[0]));
   check("stale group update refused",invoke(LIVE_GROUP_UPDATE,0,0,old)==-ESTALE);
  }
  check("whole group changes to second version",invoke(LIVE_GROUP_UPDATE,0,0,group.epoch)==0);
  for(unsigned i=0;i<ids.size();++i)if(active[i])check(symbols[i]+" second version bound",members[i].binding.program_fd==members[i].code[1].fd);
  siginfo_t status={};check("BusyBox remains alive through group updates",child>0&&!waitid(P_PID,child,&status,WEXITED|WNOHANG|WNOWAIT)&&!status.si_pid);
  int fd=open("/tmp/live-batch-stop",O_CREAT|O_WRONLY,0600);if(fd>=0)close(fd);
 }
 int switching=finish(child);put("/trace/tracing_on","0");std::ofstream("graph-switch.txt")<<get("/trace/trace");unsigned rounds=std::strtoul(get("switch.rounds").c_str(),nullptr,10);
 put("/trace/trace","");put("/trace/tracing_on","1");int v2=finish(workload("v2",1));put("/trace/tracing_on","0");std::ofstream("graph-v2.txt")<<get("/trace/trace");
 std::vector<unsigned long long> calls(ids.size()*2),before(ids.size()*2),after(ids.size()*2);
 auto counts=[&](std::vector<unsigned long long> &values){if(compiled)for(unsigned i=0;i<fds.size();++i){bpf_prog_info info={};unsigned size=sizeof(info);check("owned program info "+std::to_string(i),!bpf_prog_get_info_by_fd(fds[i],&info,&size));values[i]=info.run_cnt;}};
 counts(calls);check("timing excludes BPF statistics",stats>=0&&close(stats)==0);stats=-1;counts(before);
 put("/trace/trace","");put("/trace/tracing_on","1");int timed=finish(workload("timed",1));put("/trace/tracing_on","0");std::ofstream("graph-timed.txt")<<get("/trace/trace");counts(after);
 if(compiled)for(unsigned i=0;i<fds.size();++i)check("timing counter frozen "+std::to_string(i),before[i]==after[i]);
 stats=bpf_enable_stats(BPF_STATS_RUN_TIME);check("retirement counters enabled",stats>=0);
 if(compiled)check("all bindings removed",invoke(LIVE_GROUP_REMOVE,0,0,group.epoch)==0&&group.published==0);
 counts(before);int restored=finish(workload("restored",1));counts(after);
 unsigned executing=0,both=0;
 for(unsigned i=0;i<ids.size();++i) {
  bool stopped[2]={before[2*i]==after[2*i],before[2*i+1]==after[2*i+1]};
  if(compiled){check(symbols[i]+" retired first version stops",stopped[0]);check(symbols[i]+" retired second version stops",stopped[1]);}
  executing+=calls[2*i]+calls[2*i+1]>0;both+=calls[2*i]>0&&calls[2*i+1]>0;
  functions<<symbols[i]<<','<<bindResult[i]<<','<<active[i]<<','<<calls[2*i]<<','<<calls[2*i+1]<<','<<stopped[0]<<','<<stopped[1]<<'\n';
 }
 if(compiled){check("all program ownership released",invoke(LIVE_GROUP_CLOSE,0,0,group.epoch)==0);for(unsigned fd:fds)check("retired descriptor closed "+std::to_string(fd),fcntl(fd,F_GETFD)<0&&errno==EBADF);}
 check("all workloads succeed",v1==0&&switching==0&&v2==0&&timed==0&&restored==0);
 result<<"completed,"<<(protocol?0:-EPROTO)<<','<<ids.size()<<','<<published<<','<<published<<','<<executing<<','<<both<<','<<rounds<<','<<v1<<','<<switching<<','<<v2<<','<<timed<<','<<restored<<'\n';result.flush();
 for(auto *object:objects)bpf_object__close(object);bpf_object__close(manager);btf__free(image);if(stats>=0)close(stats);put("/trace/current_tracer","nop");return protocol?0:5;
}
