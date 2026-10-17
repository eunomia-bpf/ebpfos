// SPDX-License-Identifier: GPL-2.0-only
#define main rt_ondemand_unused_main
#include "../ondemand_switch.cpp"
#undef main
#include "../task_views_client.h"
#include "worker.h"
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/socket.h>
#include <sched.h>
#include <elf.h>
#include <sys/auxv.h>
#include <time.h>
// Resolve the immutable vDSO once before CLONE_VM. This diagnostic image has
// CONFIG_POSIX_TIMERS=n; raw CLOCK_MONOTONIC_RAW returns EINVAL although
// its vDSO clock works. Workers never use errno or shared libc state.
static int prepare_clock(){
 auto base=getauxval(AT_SYSINFO_EHDR);if(!base)return -1;
 auto *e=(Elf64_Ehdr*)base;auto *ph=(Elf64_Phdr*)(base+e->e_phoff);Elf64_Dyn *dynamic=nullptr;
 for(unsigned i=0;i<e->e_phnum;++i)if(ph[i].p_type==PT_DYNAMIC)dynamic=(Elf64_Dyn*)(base+ph[i].p_vaddr);
 if(!dynamic)return -1;const char *strings=nullptr;Elf64_Sym *symbols=nullptr;unsigned *hash=nullptr;
 for(auto *d=dynamic;d->d_tag!=DT_NULL;++d){
  if(d->d_tag==DT_STRTAB)strings=(char*)(base+d->d_un.d_ptr);
  if(d->d_tag==DT_SYMTAB)symbols=(Elf64_Sym*)(base+d->d_un.d_ptr);
  if(d->d_tag==DT_HASH)hash=(unsigned*)(base+d->d_un.d_ptr);
 }
 if(!strings||!symbols||!hash)return -1;
 for(unsigned i=0;i<hash[1];++i)if(!strcmp(strings+symbols[i].st_name,"__vdso_clock_gettime")){
  rt_mm_clock=(int(*)(int,void*))(base+symbols[i].st_value);timespec t{};return rt_mm_clock(CLOCK_MONOTONIC_RAW,&t);
 }return -1;
}
#ifndef RT_MM_DEMO_MAIN
#define RT_MM_DEMO_MAIN main
#endif
int RT_MM_DEMO_MAIN(int argc,char **argv){
 if(argc!=3)return 2;if(prepare_clock())return 16;bool oracle=!strcmp(argv[1],"native"),observed=strstr(argv[2],"observed"),functional=strstr(argv[2],"functional");
 const char *name="__x64_sys_mmap";int views[4]={-1,-1,-1,-1},errors=0,counts=-1;
 Loaded manager{},controllers[2]{};std::vector<unsigned> ids;std::vector<bpf_object*> observers;std::vector<bpf_link*> links;
 std::ofstream admission("/output/admission.csv");admission<<"version,load_rc,compiled_id,native_id,target\n";
 if(!oracle){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  auto *btf=btf__parse("/sys/kernel/btf/vmlinux",nullptr);if(libbpf_get_error(btf))return 4;
  for(unsigned v=0;v<4;++v){
   std::string prefix="/output/v"+std::to_string(v),file="/v"+std::to_string(v)+".o";
   auto p=load(file.c_str(),name,"/fields.tsv",prefix);int cid=p.rc?-1:btf__find_by_name_kind(bpf_object__btf(p.object),name,BTF_KIND_FUNC),nid=btf__find_by_name_kind(btf,name,BTF_KIND_FUNC);auto address=cid>0?target(p,cid,prefix):0;
   admission<<v<<','<<p.rc<<','<<cid<<','<<nid<<','<<address<<'\n';admission.flush();if(p.rc||cid<0||nid<0||!address)return 5;
   bpf_prog_info info{};unsigned size=sizeof(info);if(bpf_obj_get_info_by_fd(p.fd,&info,&size))return 6;ids.push_back(info.id);
   if(observed){auto *o=bpf_object__open_file("/observer.o",nullptr);if(libbpf_get_error(o))return 7;
    if(counts>=0&&bpf_map__reuse_fd(bpf_object__find_map_by_name(o,"calls"),counts))return 8;
    bpf_map *m;bpf_object__for_each_map(m,o){size_t n=0;auto *data=bpf_map__initial_value(m,&n);if(data&&bpf_map__is_internal(m)&&n==sizeof(v))bpf_map__set_initial_value(m,&v,n);}
    auto *b=bpf_object__next_program(o,nullptr);int rc=bpf_program__set_attach_target(b,p.fd,name);if(!rc)rc=bpf_object__load(o);if(rc)return 9;
    auto *link=bpf_program__attach(b);if(libbpf_get_error(link))return 10;links.push_back(link);observers.push_back(o);if(counts<0)counts=dup(bpf_map__fd(bpf_object__find_map_by_name(o,"calls")));
   }
   rt_task_request request{};request.operation=1;request.count=1;request.generation=100+v;request.sources[0]={(unsigned)p.fd,(unsigned)nid,(unsigned)cid};views[v]=rt_task_view_request(manager.object,&request);close(p);if(views[v]<0)return 11;
  }
  btf__free(btf);
  for(unsigned g=0;g<2;++g){controllers[g]=load("/task-manager.o",nullptr,nullptr,"/output/group"+std::to_string(g));if(controllers[g].rc)return 12;}
 }
 int backing=syscall(SYS_memfd_create,"shared-mm-compatibility",0),sockets[2];
 if(backing<0||ftruncate(backing,65536))return 13;
 errno=0;int socket_rc=socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets),socket_error=errno;
 std::ofstream("/output/setup.csv")<<"operation,result,errno\n"<<"socketpair,"<<socket_rc<<','<<socket_error<<'\n';
 if(!socket_rc){for(int fd:sockets)::close(fd);}sockets[0]=sockets[1]=-1;
 auto *shared=new(mmap(nullptr,sizeof(rt_mm_shared),3,MAP_SHARED|MAP_ANONYMOUS,-1,0))rt_mm_shared{};
 rt_mm_worker workers[2]{};void *stacks[2];pid_t children[2];
 // Both processes share the actual mm and VMA tree, while clone duplicates
 // their descriptor tables. No C++/libc state is touched by either worker.
 for(unsigned g=0;g<2;++g){
  stacks[g]=mmap(nullptr,1<<20,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_STACK,-1,0);if(stacks[g]==MAP_FAILED)return 14;
  workers[g].group=g;workers[g].oracle=oracle;workers[g].backing=backing;workers[g].socket=sockets[g];workers[g].shared=shared;workers[g].functional=functional;
  for(unsigned v=0;v<4;++v)workers[g].views[v]=views[v];
  if(!oracle){workers[g].manager_map=bpf_object__find_map_fd_by_name(controllers[g].object,"task_requests");workers[g].manager_program=bpf_program__fd(bpf_object__find_program_by_name(controllers[g].object,"task_control"));}
 }
 // Avoid allocating libc output streams or mutating libc state until both
 // CLONE_VM workers have returned. They use only raw native syscalls.
 for(unsigned g=0;g<2;++g){children[g]=clone(rt_mm_worker_run,(char*)stacks[g]+(1<<20),CLONE_VM|SIGCHLD,&workers[g]);if(children[g]<0)return 15;}
 int statuses[2]={-1,-1};for(unsigned g=0;g<2;++g){if(waitpid(children[g],&statuses[g],0)!=children[g]||!WIFEXITED(statuses[g])||WEXITSTATUS(statuses[g]))++errors;}
 std::ofstream outcome("/output/groups.csv");outcome<<"group,pid,wait_status,errors,rows\n";
 std::ofstream checks("/output/checks.csv");checks<<"pid,pgid,group,phase,version,kind,input,expected,result,pass\n";
 for(unsigned g=0;g<2;++g){outcome<<g<<','<<children[g]<<','<<statuses[g]<<','<<shared->errors[g]<<','<<shared->count[g]<<'\n';errors+=shared->errors[g];
  for(unsigned n=0;n<std::min(shared->count[g],(unsigned)RT_MM_CASES);++n){auto &r=shared->rows[g][n];checks<<r.pid<<','<<r.pgid<<','<<r.group<<','<<r.phase<<','<<r.version<<','<<r.kind<<','<<r.input<<','<<r.expected<<','<<r.result<<','<<r.pass<<'\n';}
  munmap(stacks[g],1<<20);close(controllers[g]);
 }
 for(auto *l:links)bpf_link__destroy(l);
 std::ofstream calls("/output/observed.csv");calls<<"pid,slot,calls\n";
 if(counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool first=true;while(!bpf_map_get_next_key(counts,first?nullptr:&key,&next)){key=next;first=false;unsigned long long n=0;if(!bpf_map_lookup_elem(counts,&key,&n))calls<<key.pid<<','<<key.slot<<','<<n<<'\n';}::close(counts);}
 for(auto *o:observers)bpf_object__close(o);for(int v:views)if(v>=0)::close(v);close(manager);
 for(int s:sockets)::close(s);::close(backing);munmap(shared,sizeof(*shared));
 std::ofstream released("/output/released.csv");released<<"program_id,released\n";
 for(unsigned id:ids){bool gone=false;for(unsigned n=0;n<200;++n){int fd=bpf_prog_get_fd_by_id(id);if(fd<0){gone=errno==ENOENT;break;}::close(fd);usleep(1000);}released<<id<<','<<gone<<'\n';errors+=!gone;}
 std::ofstream("/output/summary.csv")<<"errors,groups,exports,versions,observed,clone_vm\n"<<errors<<",2,1,4,"<<observed<<",1\n";
 return errors?1:0;
}
