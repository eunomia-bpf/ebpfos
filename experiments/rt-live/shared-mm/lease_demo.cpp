// SPDX-License-Identifier: GPL-2.0-only
#define RT_MM_DEMO_MAIN rt_mm_existing_demo
#include "demo.cpp"
#undef RT_MM_DEMO_MAIN
#include "lease_worker.h"
#include <sys/prctl.h>
#include "../task_components.h"
static bool await(unsigned *value){
 for(unsigned n=0;n<10000;++n){if(__atomic_load_n(value,__ATOMIC_ACQUIRE))return true;usleep(1000);}return false;
}
static void proceed(unsigned *value){__atomic_store_n(value,1,__ATOMIC_RELEASE);}
int main(int argc,char **argv){
 if(argc!=3||prepare_clock()||prctl(PR_SET_CHILD_SUBREAPER,1))return 2;
 bool oracle=!strcmp(argv[1],"native"),observed=strstr(argv[2],"observed");
 int errors=0;Loaded manager{},controllers[2]{};rt_task_component_views component;
 if(oracle){std::ofstream("/output/admission.csv")<<"version,function,slot,load_rc,compiled_id,native_id,target\n";
  std::ofstream("/output/view-refusals.csv")<<"version,exports,invalid_index,result\n";}
 if(!oracle){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open(manager,"/task-components.json",observed,true);if(rc){std::ofstream("/output/view-load-error")<<rc;return 4;}
  if(component.views.size()!=4)return 5;
  for(unsigned g=0;g<2;++g){controllers[g]=load("/task-manager.o",nullptr,nullptr,"/output/group"+std::to_string(g));if(controllers[g].rc)return 12;}
 }
 auto *s=new(mmap(nullptr,sizeof(rt_mm_lease_shared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))rt_mm_lease_shared{};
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
 component.close_producers();::close(backing);close(manager);
 if(!oracle){expect("all_producers_closed",0,false);expect("all_producers_closed",1,false);expect("selected_tasks_only",2,true);expect("selected_tasks_only",3,true);}
 proceed(&s->proceed[0]);int status[3]={-1,-1,-1};
 if(waitpid(children[0],&status[0],0)!=children[0]||status[0])++errors;
 if(!await(&s->child_pid))return 17;
 if(!oracle){expect("creator_exited_fork_child_waiting",2,true);expect("other_group_waiting",3,true);}
 proceed(&s->proceed[1]);if(!await(&s->child_called))return 18;
 // Observers pin their attachment targets. Remove both link and object before
 // testing disappearance, so probes cannot stand in for a task-owned lease.
 detach(2);proceed(&s->proceed[2]);
 if(waitpid(s->child_pid,&status[1],0)!=(pid_t)s->child_pid||status[1])++errors;
 if(!oracle){expect("final_fork_child_exited",2,false);expect("surviving_group_only",3,true);}
 proceed(&s->proceed[3]);if(!await(&s->survivor_called))return 19;
 detach(3);proceed(&s->proceed[4]);
 if(waitpid(children[1],&status[2],0)!=children[1]||status[2])++errors;
 if(!oracle)expect("survivor_restored_native",3,false);
 std::ofstream groups("/output/groups.csv");groups<<"role,pid,wait_status\n";
 groups<<"creator,"<<children[0]<<','<<status[0]<<"\nfork_descendant,"<<s->child_pid<<','<<status[1]<<"\nsurvivor,"<<children[1]<<','<<status[2]<<'\n';
 std::ofstream checks("/output/checks.csv");checks<<"pid,pgid,group,phase,version,kind,input,expected,result,pass\n";
 for(unsigned g=0;g<2;++g){errors+=s->calls.errors[g];
  for(unsigned n=0;n<std::min(s->calls.count[g],(unsigned)RT_MM_CASES);++n){auto &r=s->calls.rows[g][n];checks<<r.pid<<','<<r.pgid<<','<<r.group<<','<<r.phase<<','<<r.version<<','<<r.kind<<','<<r.input<<','<<r.expected<<','<<r.result<<','<<r.pass<<'\n';}
  munmap(stacks[g],1<<20);close(controllers[g]);
 }
 std::ofstream calls("/output/observed.csv");calls<<"pid,slot,calls\n";
 if(component.counts>=0){int counts=component.counts;struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}}
 std::ofstream("/output/summary.csv")<<"errors,groups,fork_descendants,clone_vm,new_timing_samples\n"<<errors<<",2,1,1,0\n";
 munmap(s,sizeof(*s));return errors?1:0;
}
