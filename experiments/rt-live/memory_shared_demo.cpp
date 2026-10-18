// SPDX-License-Identifier: GPL-2.0-only
// Two immutable memory views share graphs and file-backed pages, then retire
// independently. This is a bounded same-source compatibility experiment.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include "task_view_derive.h"
#include <sched.h>
#include <sys/stat.h>
#ifndef SYS_mseal
#define SYS_mseal 462 // x86-64 syscall number; the guest and objects are x86-64.
#endif

struct MemoryShared {
 std::atomic<unsigned> ready[2]{{0},{0}},go{0},selected[2]{{0},{0}};
 std::atomic<unsigned> written[2]{{0},{0}},checked[2]{{0},{0}},done[2]{{0},{0}};
 std::atomic<unsigned> restored[2]{{0},{0}},finish{0};
 std::atomic<unsigned> errors[2]{{0},{0}};
 std::atomic<int> derived[2]{{-1},{-1}};
};
static constexpr unsigned pages=4,rounds=64,bytes=pages*4096;
template<class Predicate> static bool memory_await(Predicate predicate){
 for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;
}
static int memory_busybox(unsigned group,Loaded &manager){
 pid_t p=fork();if(!p){
  close(manager);std::string name="/output/group"+std::to_string(group)+".busybox.log";
  int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(40);::close(fd);
  execl("/bin/busybox","busybox","sh","-c","set -e; d=/tmp/memory-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do echo shared-memory > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);
 }
 int status=0;return p>0&&waitpid(p,&status,0)==p&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:1;
}
static int memory_child(unsigned g,int command,int backing,MemoryShared *shared,
                        bool compiled,rt_task_component_views &component){
 setpgid(0,0); // CLONE_FILES: only the parent closes producer/observer FDs.
 auto manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g)):Loaded{};
 if(compiled&&manager.rc)return 20;
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);
 if(sigaction(SIGUSR1,&action,nullptr))return 21;
 std::ofstream out("/output/group"+std::to_string(g)+".checks.csv");
 out<<"group,round,kind,result,expected,pass\n";int errors=0;
 auto check=[&](unsigned round,const std::string &kind,long got,long expected){
  bool ok=got==expected;out<<g<<','<<round<<','<<kind<<','<<got<<','<<expected<<','<<ok<<'\n';errors+=!ok;
 };
 check(0,"select-base",compiled?rt_task_view_select(manager.object,component.views[g]):0,0);
 shared->ready[g].store(1);if(!memory_await([&]{return shared->go.load();}))return 22;
 // mmap is already selected before the cold component growth.
 void *initial=mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 check(0,"base-mmap",initial!=MAP_FAILED,1);if(initial!=MAP_FAILED)check(0,"base-munmap",munmap(initial,bytes),0);
 errno=0;long paused=syscall(SYS_pause);check(0,"pause-interrupted",paused==-1&&errno==EINTR,1);
 char word=0;if(read(command,&word,1)!=1||word!='D')return 23;
 int derived=shared->derived[g].load();check(0,"derived-descriptor",derived>=0,compiled);
 check(0,"select-derived",compiled?rt_task_view_select(manager.object,derived):0,0);
 shared->selected[g].store(1);
 if(!memory_await([&]{return shared->selected[1-g].load();}))return 24;
 struct stat before{},after{};check(0,"initial-fstat",fstat(backing,&before),0);
 for(unsigned round=0;round<rounds;++round){
  auto *first=(unsigned char*)mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
  auto *second=(unsigned char*)mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
  check(round,"mmap-first",first!=MAP_FAILED,1);check(round,"mmap-second",second!=MAP_FAILED,1);
  if(first==MAP_FAILED||second==MAP_FAILED)return 25;
  unsigned char value=1+round+96*g;
  for(unsigned page=0;page<pages;++page)first[page*4096+g*64]=value;
  shared->written[g].store(round+1,std::memory_order_release);
  if(!memory_await([&]{return shared->written[1-g].load(std::memory_order_acquire)>=round+1;}))return 26;
  // Native mprotect remains an oracle operation, not a compiled-view export.
  check(round,"readonly-first",mprotect(first,bytes,PROT_READ),0);
  check(round,"readonly-second",mprotect(second,bytes,PROT_READ),0);
  for(unsigned page=0;page<pages;++page)for(unsigned owner=0;owner<2;++owner){
   unsigned expected=1+round+96*owner;std::string key=std::to_string(page)+"-"+std::to_string(owner);
   check(round,"readonly-first-"+key,first[page*4096+owner*64],expected);
   check(round,"readonly-second-"+key,second[page*4096+owner*64],expected);
  }
  errno=0;long invalid=syscall(SYS_mseal,first+1,bytes-1,0);
  check(round,"unaligned-refusal",invalid==-1&&errno==EINVAL,1);
  errno=0;invalid=syscall(SYS_mseal,first,bytes,1);
  check(round,"invalid-flags-refusal",invalid==-1&&errno==EINVAL,1);
  check(round,"restore-write-first",mprotect(first,bytes,PROT_READ|PROT_WRITE),0);
  check(round,"restore-write-second",mprotect(second,bytes,PROT_READ|PROT_WRITE),0);
  check(round,"munmap-first",munmap(first,bytes),0);check(round,"munmap-second",munmap(second,bytes),0);
  shared->checked[g].store(round+1,std::memory_order_release);
  if(!memory_await([&]{return shared->checked[1-g].load(std::memory_order_acquire)>=round+1;}))return 27;
 }
 check(rounds,"final-fstat",fstat(backing,&after),0);
 check(rounds,"same-inode",before.st_dev==after.st_dev&&before.st_ino==after.st_ino,1);
 check(rounds,"same-size",after.st_size,bytes);check(rounds,"busybox",memory_busybox(g,manager),0);
 // Sealing owns this VMA, not the shared inode/pages or another mm's aliases.
 auto *sealed=(unsigned char*)mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 check(rounds,"seal-mmap",sealed!=MAP_FAILED,1);if(sealed==MAP_FAILED)return 30;
 check(rounds,"seal",syscall(SYS_mseal,sealed,bytes,0),0);
 errno=0;int refused=munmap(sealed,bytes);check(rounds,"sealed-unmap-refused",refused==-1&&errno==EPERM,1);
 errno=0;refused=mprotect(sealed,bytes,PROT_READ);check(rounds,"sealed-protect-refused",refused==-1&&errno==EPERM,1);
 out.flush();shared->done[g].store(1);
 if(read(command,&word,1)!=1||word!='R')return 28;
 check(rounds,"restore",compiled?rt_task_view_select(manager.object,-1):0,0);out.flush();
 errno=0;refused=munmap(sealed,bytes);check(rounds,"restored-seal-persists",refused==-1&&errno==EPERM,1);
 for(unsigned page=0;page<pages;++page)for(unsigned owner=0;owner<2;++owner)
  check(rounds,"restored-shared-byte-"+std::to_string(page)+"-"+std::to_string(owner),sealed[page*4096+owner*64],rounds+96*owner);
 out.flush();shared->errors[g].store(errors);
 shared->restored[g].store(1);if(!memory_await([&]{return shared->finish.load();}))return 29;
 close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=strcmp(argv[1],"original")!=0,observed=!strcmp(argv[1],"compiled");
 Loaded manager{};rt_task_component_views component;int errors=0;
 if(compiled){
  manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open_range(manager,"/task-components.json",0,2,observed,true,0,LoadContext::syscall);
  if(rc){std::ofstream("/output/open-error")<<rc;return 4;}
 }
 auto *shared=new(mmap(nullptr,sizeof(MemoryShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))MemoryShared{};
 int backing=syscall(SYS_memfd_create,"two-memory-views",0);if(backing<0||ftruncate(backing,bytes))return 5;
 auto *first=(unsigned char*)mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 auto *second=(unsigned char*)mmap(nullptr,bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 if(first==MAP_FAILED||second==MAP_FAILED)return 6;
 int commands[2][2];for(auto &pair:commands)if(pipe2(pair,O_CLOEXEC))return 7;
 pid_t pids[2];for(unsigned g=0;g<2;++g){
  pids[g]=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);
  if(!pids[g]){int result=memory_child(g,commands[g][0],backing,shared,compiled,component);shared->errors[g].store(result);_exit(result?10:0);}
  if(pids[g]<0)return 8;
 }
 if(!memory_await([&]{return shared->ready[0].load()&&shared->ready[1].load();}))return 9;
 component.close_producers();shared->go.store(1);
 std::ofstream witnesses("/output/sleeping.csv");witnesses<<"group,pid,sleeping_pause,bpf_stack\n";
 for(unsigned g=0;g<2;++g){
  std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack),bpf=stack.find("bpf_prog_")!=std::string::npos;
  std::ofstream("/output/group"+std::to_string(g)+".stack")<<stack;
  witnesses<<g<<','<<pids[g]<<','<<ok<<','<<bpf<<'\n';errors+=!ok||bpf!=compiled;
 }
 int derived[2]={-1,-1};
 if(compiled){
  int rc=component.open_range(manager,"/task-components.json",2,2,observed,true,0,LoadContext::syscall);
  if(rc){std::ofstream("/output/new-open-error")<<rc;return 10;}
  std::vector<rt_task_graph_export> bases[2],updates;
  for(auto &program:component.programs){
   rt_task_graph_export entry{program.id,program.native_id,program.compiled_id};
   if(program.version<2)bases[program.version].push_back(entry);else updates.push_back(entry);
  }
  if(bases[0].size()!=10||bases[1].size()!=10||updates.size()!=2)return 11;
  std::ofstream controls("/output/derive-controls.csv");controls<<"group,result,expected,pass\n";
  for(unsigned g=0;g<2;++g){
   auto bad=updates;bad.back().compiled_function=0;
   int refused=rt_task_view_derive(manager.object,bases[g],bad,1100+g);
   controls<<g<<','<<refused<<','<<-EPROTOTYPE<<','<<(refused==-EPROTOTYPE)<<'\n';
   if(refused>=0)::close(refused);errors+=refused!=-EPROTOTYPE;
   derived[g]=rt_task_view_derive(manager.object,bases[g],updates,1200+g);
   if(derived[g]<0){std::ofstream("/output/derive-error")<<g<<','<<derived[g];return 12;}
   std::ofstream("/output/derived"+std::to_string(g)+".fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(derived[g]));
  }
  component.close_producers();
 }
 for(unsigned g=0;g<2;++g){shared->derived[g].store(derived[g]);char word='D';if(write(commands[g][1],&word,1)!=1||kill(pids[g],SIGUSR1))return 13;}
 if(!memory_await([&]{return shared->done[0].load()&&shared->done[1].load();}))return 14;
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";
 if(component.counts>=0){
  struct Key{unsigned pid,slot;}key{},next{};bool initial=true;
  while(!bpf_map_get_next_key(component.counts,initial?nullptr:&key,&next)){
   key=next;initial=false;unsigned long long value=0;
   if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';
  }
 }
 counts.flush();for(int fd:derived)if(fd>=0)::close(fd);
 for(unsigned v=0;v<4;++v)component.detach(v);
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,slot,function,program_id,expected_live,live,pass\n";
 auto lease_check=[&](const char *stage,unsigned restored){
  for(auto &program:component.programs){
   bool wanted=restored==0||(restored==1&&program.version!=0);int live=-1;
   for(unsigned n=0;n<5000;++n){live=component.alive(program);if(live==int(wanted))break;usleep(1000);}
   bool ok=live==int(wanted);errors+=!ok;
   leases<<stage<<','<<program.version<<','<<program.slot<<','<<program.function<<','<<program.id<<','<<wanted<<','<<live<<','<<ok<<'\n';
  }leases.flush();
 };
 lease_check("two-derived-tasks-only",0);
 for(unsigned g=0;g<2;++g){
  char restore='R';if(write(commands[g][1],&restore,1)!=1||!memory_await([&]{return shared->restored[g].load();}))return 15;
  lease_check(g?"both-restored-tasks-live":"first-restored-shared-graphs-live",g+1);
 }
 std::ofstream aliases("/output/aliases.csv");aliases<<"alias,page,group,result,expected,pass\n";
 unsigned alias=0;for(auto *mapping:{first,second}){
  for(unsigned page=0;page<pages;++page)for(unsigned g=0;g<2;++g){
   unsigned got=mapping[page*4096+g*64],expected=rounds+96*g;bool ok=got==expected;errors+=!ok;
   aliases<<alias<<','<<page<<','<<g<<','<<got<<','<<expected<<','<<ok<<'\n';
  }++alias;
 }
 shared->finish.store(1);
 for(unsigned g=0;g<2;++g){
  int status=0;bool reaped=waitpid(pids[g],&status,0)==pids[g];unsigned child_errors=shared->errors[g].load();
  errors+=child_errors;if(!reaped||!WIFEXITED(status)||(WEXITSTATUS(status)&&!child_errors))++errors;
  for(int fd:commands[g])::close(fd);
 }
 close(manager);munmap(first,bytes);munmap(second,bytes);::close(backing);munmap(shared,sizeof(MemoryShared));
 std::ofstream("/output/summary.csv")<<"errors,groups,base_exports,derived_exports,memory_exports,loaded_graphs,rounds,observed\n"<<errors<<",2,10,12,3,"<<component.programs.size()<<','<<rounds<<','<<observed<<'\n';
 return errors?1:0;
}
