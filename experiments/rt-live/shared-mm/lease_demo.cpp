// SPDX-License-Identifier: GPL-2.0-only
#define RT_MM_DEMO_MAIN rt_mm_existing_demo
#include "demo.cpp"
#undef RT_MM_DEMO_MAIN
#include "lease_worker.h"
#include <sys/prctl.h>
#include <signal.h>
#include "../task_components.h"
static bool await(unsigned *value){
 for(unsigned n=0;n<10000;++n){if(__atomic_load_n(value,__ATOMIC_ACQUIRE))return true;usleep(1000);}return false;
}
static void proceed(unsigned *value){__atomic_store_n(value,1,__ATOMIC_RELEASE);}
int main(int argc,char **argv){
 if(argc!=3||prepare_clock()||prctl(PR_SET_CHILD_SUBREAPER,1))return 2;
 bool oracle=!strcmp(argv[1],"native"),observed=strstr(argv[2],"observed"),exec_mode=strstr(argv[2],"exec"),kill_mode=strstr(argv[2],"kill");
 if(exec_mode&&kill_mode)return 2;
 unsigned creator_version=strstr(argv[2],"specialization")?0:exec_mode||kill_mode?3:2;
 unsigned peer_version=strstr(argv[2],"specialization")?1:exec_mode||kill_mode?2:3;
 int errors=0;Loaded manager{},controllers[2]{};rt_task_component_views component;
 if(oracle){std::ofstream("/output/admission.csv")<<"version,function,slot,load_rc,compiled_id,native_id,target\n";
  std::ofstream("/output/view-refusals.csv")<<"version,exports,invalid_index,result\n";}
 if(!oracle){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open(manager,"/task-components.json",observed,true,kill_mode?0:2);if(rc){std::ofstream("/output/view-load-error")<<rc;return 4;}
  if(component.views.size()!=4)return 5;
  for(unsigned g=0;g<2;++g){controllers[g]=load("/task-manager.o",nullptr,nullptr,"/output/group"+std::to_string(g));if(controllers[g].rc)return 12;}
 }
 int control=-1,gate[2]={-1,-1};
 if(exec_mode){control=syscall(SYS_memfd_create,"exec-control",0);if(control<0||ftruncate(control,sizeof(rt_mm_lease_shared))||pipe(gate))return 20;}
 else if(kill_mode&&pipe(gate))return 20;
 auto *mapping=mmap(nullptr,sizeof(rt_mm_lease_shared),3,MAP_SHARED|(exec_mode?0:MAP_ANONYMOUS),control,0);if(mapping==MAP_FAILED)return 21;
 auto *s=new(mapping)rt_mm_lease_shared{};s->exec_mode=exec_mode;s->control_fd=control;s->gate_read=gate[0];
 s->kill_mode=kill_mode;s->creator_version=creator_version;s->peer_version=peer_version;
 int backing=syscall(SYS_memfd_create,"shared-mm-lease",0);if(backing<0||ftruncate(backing,65536))return 13;
 rt_mm_lease_worker workers[2]{};void *stacks[2];pid_t children[2];
 for(unsigned g=0;g<2;++g){
  stacks[g]=mmap(nullptr,1<<20,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[g]==MAP_FAILED)return 14;
  workers[g].lease=s;auto &w=workers[g].base;w.group=g;w.oracle=oracle;w.backing=backing;w.shared=&s->calls;w.functional=1;
  for(unsigned v=0;v<4;++v)w.views[v]=oracle?-1:component.views[v];
  if(!oracle){w.manager_map=bpf_object__find_map_fd_by_name(controllers[g].object,"task_requests");w.manager_program=bpf_program__fd(bpf_object__find_program_by_name(controllers[g].object,"task_control"));}
 }
 for(unsigned g=0;g<2;++g){children[g]=clone(rt_mm_lease_run,(char*)stacks[g]+(1<<20),CLONE_VM|SIGCHLD,&workers[g]);if(children[g]<0)return 15;}
 // Allocate streams after workers launch; workers never use libc or shared
 // C++ state. Their own raw-syscall mappings occupy disjoint high addresses.
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,function,expected_alive,actual_alive,pass\n";
 auto expect=[&](const char *stage,unsigned v,bool want){
  for(auto &p:component.programs)if(p.version==v){
   int actual=-1;for(unsigned n=0;n<2000;++n){actual=component.alive(p);if(actual==want)break;usleep(1000);}
   bool good=actual==want;leases<<stage<<','<<v<<','<<p.function<<','<<want<<','<<actual<<','<<good<<'\n';leases.flush();errors+=!good;
  }
 };
 auto detach=[&](unsigned v){component.detach(v);};
 if(!await(&s->closed[0])||!await(&s->closed[1]))return 16;
 component.close_producers();::close(backing);close(manager);if(exec_mode)::close(control);if(exec_mode||kill_mode)::close(gate[0]);
 if(!oracle){
  for(unsigned v=0;v<4;++v)if(v!=creator_version&&v!=peer_version){if(kill_mode)detach(v);expect(kill_mode?"unused_versions_retired":"all_producers_closed",v,false);}
  expect("selected_tasks_only",creator_version,true);expect("selected_tasks_only",peer_version,true);
 }
 proceed(&s->proceed[0]);int status[3]={-1,-1,-1};
 if(kill_mode){
  if(!await(&s->child_called))return 18;
  bool blocked=false;char state='?';long call=-1;unsigned long descriptor=0;
  for(unsigned attempt=0;attempt<10000;++attempt){
   std::ifstream stat("/proc/"+std::to_string(children[0])+"/stat");std::string line;std::getline(stat,line);auto end=line.rfind(')');
   if(end!=std::string::npos&&end+2<line.size())state=line[end+2];
   std::ifstream sys("/proc/"+std::to_string(children[0])+"/syscall");
   if(sys>>call>>std::hex>>descriptor){blocked=state=='S'&&call==SYS_read&&descriptor==(unsigned)gate[0];if(blocked)break;}
   usleep(1000);
  }
  errors+=!blocked;detach(creator_version);
  if(!oracle){expect("blocked_task_only_without_observers",creator_version,true);expect("other_group_before_kill",peer_version,true);}
  int killed=kill(children[0],SIGKILL),waited=waitpid(children[0],&status[0],0);
  bool good=blocked&&killed==0&&waited==children[0]&&WIFSIGNALED(status[0])&&WTERMSIG(status[0])==SIGKILL;errors+=!good;
  std::ofstream("/output/death.csv")<<"pid,state,syscall,descriptor,blocked_read,kill_rc,wait_status,signal,pass\n"<<children[0]<<','<<state<<','<<call<<','<<descriptor<<','<<blocked<<','<<killed<<','<<status[0]<<','<<(WIFSIGNALED(status[0])?WTERMSIG(status[0]):0)<<','<<good<<'\n';
  ::close(gate[1]);
 }else{
 if(waitpid(children[0],&status[0],0)!=children[0]||status[0])++errors;
 if(!await(&s->child_pid))return 17;
 if(!oracle){expect("creator_exited_fork_child_waiting",creator_version,true);expect("other_group_waiting",peer_version,true);}
 proceed(&s->proceed[1]);if(!await(&s->child_called))return 18;
 // Observers pin their attachment targets. Remove both link and object before
 // testing disappearance, so probes cannot stand in for a task-owned lease.
 if(exec_mode){
  char path[80],executable[160];snprintf(path,sizeof(path),"/proc/%u/exe",s->child_pid);int n=readlink(path,executable,sizeof(executable)-1);if(n>=0)executable[n]=0;
  bool good=n>=0&&!strcmp(executable,"/exec-worker"),blocked=false;char state='?';long call=-1;unsigned long descriptor=0;
  for(unsigned attempt=0;attempt<10000;++attempt){
   std::ifstream status_file("/proc/"+std::to_string(s->child_pid)+"/stat");std::string status_line;std::getline(status_file,status_line);auto end=status_line.rfind(')');
   if(end!=std::string::npos&&end+2<status_line.size())state=status_line[end+2];
   std::ifstream syscall_file("/proc/"+std::to_string(s->child_pid)+"/syscall");
   if(syscall_file>>call>>std::hex>>descriptor){blocked=state=='S'&&call==SYS_read&&descriptor==RT_MM_EXEC_GATE;if(blocked)break;}
   usleep(1000);
  }
  good&=blocked;errors+=!good;
  std::ofstream("/output/exec.csv")<<"pid,expected,actual,state,syscall,descriptor,blocked_read,pass\n"<<s->child_pid<<",/exec-worker,"<<(n>=0?executable:"readlink failed")<<','<<state<<','<<call<<','<<descriptor<<','<<blocked<<','<<good<<'\n';
 }
 detach(creator_version);
 if(exec_mode){if(!oracle){expect("exec_task_only_without_observers",creator_version,true);expect("other_group_during_exec",peer_version,true);}char ready='G';if(write(gate[1],&ready,1)!=1)++errors;::close(gate[1]);}
 else proceed(&s->proceed[2]);
 if(waitpid(s->child_pid,&status[1],0)!=(pid_t)s->child_pid||status[1])++errors;
 }
 if(!oracle){expect(kill_mode?"killed_task_released":"final_fork_child_exited",creator_version,false);expect("surviving_group_only",peer_version,true);}
 proceed(&s->proceed[3]);if(!await(&s->survivor_called))return 19;
 detach(peer_version);proceed(&s->proceed[4]);
 if(waitpid(children[1],&status[2],0)!=children[1]||status[2])++errors;
 if(!oracle)expect("survivor_restored_native",peer_version,false);
 std::ofstream groups("/output/groups.csv");groups<<"role,pid,wait_status\n";
 groups<<"creator,"<<children[0]<<','<<status[0]<<'\n';
 if(!kill_mode)groups<<"fork_descendant,"<<s->child_pid<<','<<status[1]<<'\n';
 groups<<"survivor,"<<children[1]<<','<<status[2]<<'\n';
 std::ofstream checks("/output/checks.csv");checks<<"pid,pgid,group,phase,version,kind,input,expected,result,pass\n";
 for(unsigned g=0;g<2;++g){errors+=s->calls.errors[g];
  for(unsigned n=0;n<std::min(s->calls.count[g],(unsigned)RT_MM_CASES);++n){auto &r=s->calls.rows[g][n];checks<<r.pid<<','<<r.pgid<<','<<r.group<<','<<r.phase<<','<<r.version<<','<<r.kind<<','<<r.input<<','<<r.expected<<','<<r.result<<','<<r.pass<<'\n';}
  munmap(stacks[g],1<<20);close(controllers[g]);
 }
 std::ofstream calls("/output/observed.csv");calls<<"pid,slot,calls\n";
 if(component.counts>=0){int counts=component.counts;struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}}
 std::ofstream("/output/summary.csv")<<"errors,groups,fork_descendants,clone_vm,new_timing_samples\n"<<errors<<",2,"<<(!kill_mode)<<",1,0\n";
 munmap(s,sizeof(*s));return errors?1:0;
}
