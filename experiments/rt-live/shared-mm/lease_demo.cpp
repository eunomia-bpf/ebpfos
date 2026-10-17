// SPDX-License-Identifier: GPL-2.0-only
#define RT_MM_DEMO_MAIN rt_mm_existing_demo
#include "demo.cpp"
#undef RT_MM_DEMO_MAIN
#include "lease_worker.h"
#include <sys/prctl.h>
static bool await(unsigned *value){
 for(unsigned n=0;n<10000;++n){if(__atomic_load_n(value,__ATOMIC_ACQUIRE))return true;usleep(1000);}return false;
}
static void proceed(unsigned *value){__atomic_store_n(value,1,__ATOMIC_RELEASE);}
int main(int argc,char **argv){
 if(argc!=3||prepare_clock()||prctl(PR_SET_CHILD_SUBREAPER,1))return 2;
 bool oracle=!strcmp(argv[1],"native"),observed=strstr(argv[2],"observed");
 const char *name="__x64_sys_mmap";int views[4]={-1,-1,-1,-1},counts=-1,errors=0;
 Loaded manager{},controllers[2]{};std::vector<unsigned> ids;
 bpf_object *observers[4]={};bpf_link *links[4]={};
 std::ofstream admission("/output/admission.csv");admission<<"version,load_rc,compiled_id,native_id,target\n";
 if(!oracle){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  auto *btf=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(btf))return 4;
  for(unsigned v=0;v<4;++v){
   std::string prefix="/output/v"+std::to_string(v),file="/v"+std::to_string(v)+".o";
   auto p=load(file.c_str(),name,"/fields.tsv",prefix);
   int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),name,BTF_KIND_FUNC),nid=btf__find_by_name_kind(btf,name,BTF_KIND_FUNC);
   auto address=cid>0?target(p,cid,prefix):0;
   admission<<v<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<'\n';admission.flush();if(p.rc||cid<0||nid<0||!address)return 5;
   bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 6;ids.push_back(info.id);
   if(observed&&v>=2){
    auto *o=bpf_object__open_file("/observer.o",nullptr);if(libbpf_get_error(o))return 7;
    if(counts>=0&&bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"calls"),counts))return 8;
    bpf_map *m;bpf_object__for_each_map(m,o){size_t n=0;auto *data=bpf_map__initial_value(m,&n);if(data&&bpf_map__is_internal(m)&&n==sizeof(v))bpf_map__set_initial_value(m,&v,n);}
    auto *b=bpf_object__next_program(o,nullptr);int rc=bpf_program__set_attach_target(b,p.fd,name);if(!rc)rc=bpf_object__load(o);if(rc)return 9;
    auto *link=bpf_program__attach(b);if(libbpf_get_error(link))return 10;
    observers[v]=o;links[v]=link;if(counts<0)counts=dup(bpf_map__fd(bpf_object__find_map_by_name(o,"calls")));
   }
   rt_task_request request{};request.operation=1;request.count=1;request.generation=200+v;
   request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};views[v]=rt_task_view_request(manager.object,&request);close(p);if(views[v]<0)return 11;
  }
  btf__free(btf);
  for(unsigned g=0;g<2;++g){controllers[g]=load("/task-manager.o",nullptr,nullptr,"/output/group"+std::to_string(g));if(controllers[g].rc)return 12;}
 }
 auto *s=new(mmap(nullptr,sizeof(rt_mm_lease_shared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))rt_mm_lease_shared{};
 int backing=syscall(SYS_memfd_create,"shared-mm-lease",0);if(backing<0||ftruncate(backing,65536))return 13;
 rt_mm_lease_worker workers[2]{};void *stacks[2];pid_t children[2];
 for(unsigned g=0;g<2;++g){
  stacks[g]=mmap(nullptr,1<<20,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[g]==MAP_FAILED)return 14;
  workers[g].lease=s;auto &w=workers[g].base;w.group=g;w.oracle=oracle;w.backing=backing;w.shared=&s->calls;w.functional=1;
  for(unsigned v=0;v<4;++v)w.views[v]=views[v];
  if(!oracle){w.manager_map=bpf_object__find_map_fd_by_name(controllers[g].object,"task_requests");w.manager_program=bpf_program__fd(bpf_object__find_program_by_name(controllers[g].object,"task_control"));}
 }
 for(unsigned g=0;g<2;++g){children[g]=clone(rt_mm_lease_run,(char*)stacks[g]+(1<<20),CLONE_VM|SIGCHLD,&workers[g]);if(children[g]<0)return 15;}
 // Allocate streams after workers launch; workers never use libc or shared
 // C++ state. Their own raw-syscall mappings occupy disjoint high addresses.
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,expected_alive,actual_alive,pass\n";
 auto alive=[&](unsigned v){int fd=bpf_prog_get_fd_by_id(ids[v]);if(fd>=0){::close(fd);return 1;}return errno==ENOENT?0:-errno;};
 auto expect=[&](const char *stage,unsigned v,bool want){
  int actual=-1;for(unsigned n=0;n<2000;++n){actual=alive(v);if(actual==want)break;usleep(1000);}
  bool good=actual==want;leases<<stage<<','<<v<<','<<want<<','<<actual<<','<<good<<'\n';leases.flush();errors+=!good;
 };
 auto detach=[&](unsigned v){if(links[v]){bpf_link__destroy(links[v]);links[v]=nullptr;}if(observers[v]){bpf_object__close(observers[v]);observers[v]=nullptr;}};
 if(!await(&s->closed[0])||!await(&s->closed[1]))return 16;
 for(int v:views)if(v>=0)::close(v);::close(backing);close(manager);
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
 if(counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}::close(counts);}
 std::ofstream("/output/summary.csv")<<"errors,groups,fork_descendants,clone_vm,new_timing_samples\n"<<errors<<",2,1,1,0\n";
 munmap(s,sizeof(*s));return errors?1:0;
}
