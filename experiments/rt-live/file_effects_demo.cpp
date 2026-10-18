// SPDX-License-Identifier: GPL-2.0-only
// Bounded caller-quiesced rollback on real file-table, page and VMA aliases.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include "task_view_derive.h"
#include "task_view_effects.h"
#include <sched.h>
#include <sys/stat.h>
struct FileShared {
 std::atomic<unsigned> ready[2]{{0},{0}},go{0},selected[2]{{0},{0}};
 std::atomic<unsigned> written[2]{{0},{0}},checked[2]{{0},{0}},cursor{0};
 std::atomic<unsigned> prepared[2]{{0},{0}},snapshot{0},stage[2]{{0},{0}},done[2]{{0},{0}};
 std::atomic<unsigned> restored[2]{{0},{0}},finish{0},errors[2]{{0},{0}};
 std::atomic<int> derived[2]{{-1},{-1}},owner_fd[2]{{-1},{-1}};
 std::atomic<uintptr_t> mapping[2]{{0},{0}};
};
static constexpr unsigned file_rounds=64,file_pages=4,file_bytes=file_pages*4096;
template<class Predicate> static bool file_await(Predicate predicate){
 for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;
}
struct FileEffect {
 unsigned group;int backing,target,backup=-1,flags=0;unsigned char *mapping;
 off_t offset=0;unsigned char byte=0;unsigned remaining=0,applies=0,undos=0;
 bool fail_apply=false,fail_undo=false;
 unsigned char *new_alias=nullptr;
};
static int effect_capture(FileEffect &e){
 e.backup=fcntl(e.target,F_DUPFD_CLOEXEC,0);if(e.backup<0)return -errno;
 e.flags=fcntl(e.target,F_GETFD);if(e.flags<0)return -errno;
 e.offset=lseek(e.backing,0,SEEK_CUR);if(e.offset<0)return -errno;
 e.byte=e.mapping[e.group*64];return 0;
}
static int effect_apply(void *argument){
 auto &e=*(FileEffect*)argument;++e.applies;
 if(dup3(e.backing,e.target,0)<0)return -errno;e.remaining|=1;
 e.new_alias=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ,MAP_SHARED,e.target,0);
 if(e.new_alias==MAP_FAILED){e.new_alias=nullptr;return -errno;}e.remaining|=16;
 unsigned char value=224+e.group;if(pwrite(e.backing,&value,1,e.group*64)!=1)return errno?-errno:-EIO;e.remaining|=2;
 if(lseek(e.backing,e.offset+4096,SEEK_SET)<0)return -errno;e.remaining|=4;
 if(mprotect(e.mapping,4096,PROT_READ))return -errno;e.remaining|=8;
 return e.fail_apply?-EIO:0;
}
static int effect_undo(void *argument){
 auto &e=*(FileEffect*)argument;++e.undos;
 if(e.remaining&8){if(mprotect(e.mapping,4096,PROT_READ|PROT_WRITE))return -errno;e.remaining&=~8u;}
 if(e.remaining&4){if(lseek(e.backing,e.offset,SEEK_SET)<0)return -errno;e.remaining&=~4u;}
 if(e.remaining&16){if(munmap(e.new_alias,file_bytes))return -errno;e.new_alias=nullptr;e.remaining&=~16u;}
 if(e.fail_undo){e.fail_undo=false;return -EAGAIN;}
 if(e.remaining&2){if(pwrite(e.backing,&e.byte,1,e.group*64)!=1)return errno?-errno:-EIO;e.remaining&=~2u;}
 if(e.remaining&1){if(dup3(e.backup,e.target,e.flags&FD_CLOEXEC?O_CLOEXEC:0)<0)return -errno;e.remaining&=~1u;}
 if(e.backup>=0){::close(e.backup);e.backup=-1;}return 0;
}
static int file_busybox(unsigned group,Loaded &manager){
 pid_t p=fork();if(!p){close(manager);std::string name="/output/group"+std::to_string(group)+".busybox.log";
  int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(40);::close(fd);
  execl("/bin/busybox","busybox","sh","-c","set -e; d=/tmp/file-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do echo file-effects > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);
 }int status=0;return p>0&&waitpid(p,&status,0)==p&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:1;
}
static int file_child(unsigned g,int command,int backing,int original,int target,FileShared *s,
                      bool compiled,rt_task_component_views &component){
 setpgid(0,0);auto manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g)):Loaded{};
 if(compiled&&manager.rc)return 20;
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 21;
 std::ofstream out("/output/group"+std::to_string(g)+".checks.csv");out<<"group,round,kind,result,expected,pass\n";int errors=0;
 auto check=[&](unsigned round,const std::string &kind,long got,long expected){bool ok=got==expected;out<<g<<','<<round<<','<<kind<<','<<got<<','<<expected<<','<<ok<<'\n';errors+=!ok;};
 auto owner=rt_task_view_owner RT_TASK_VIEW_OWNER_INITIALIZER;
 if(compiled){check(0,"owner-init",rt_task_view_owner_init(&owner,manager.object),0);check(0,"select-base",rt_task_view_owner_choose(&owner,manager.object,component.views[g]),0);}
 s->ready[g].store(1);if(!file_await([&]{return s->go.load();}))return 22;
 errno=0;long paused=syscall(SYS_pause);check(0,"pause-interrupted",paused==-1&&errno==EINTR,1);
 char word=0;if(read(command,&word,1)!=1||word!='D')return 23;
 check(0,"select-derived",compiled?rt_task_view_owner_choose(&owner,manager.object,s->derived[g].load()):0,0);
 s->owner_fd[g].store(owner.current);s->selected[g].store(1);if(!file_await([&]{return s->selected[1-g].load();}))return 24;
 for(unsigned round=0;round<file_rounds;++round){
  check(round,"dup3-shared",dup3(backing,target,g?0:O_CLOEXEC)==target,1);
  check(round,"descriptor-flags",fcntl(target,F_GETFD),g?0:FD_CLOEXEC);
  struct stat a{},b{};check(round,"target-fstat",fstat(target,&a),0);check(round,"backing-fstat",fstat(backing,&b),0);
  check(round,"same-inode",a.st_ino==b.st_ino&&a.st_dev==b.st_dev&&a.st_size==file_bytes,1);
  auto *first=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,target,0);
  auto *second=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
  check(round,"mmap-target",first!=MAP_FAILED,1);check(round,"mmap-backing",second!=MAP_FAILED,1);if(first==MAP_FAILED||second==MAP_FAILED)return 25;
  for(unsigned page=0;page<file_pages;++page)first[page*4096+g*64]=1+round+96*g;
  s->written[g].store(round+1,std::memory_order_release);if(!file_await([&]{return s->written[1-g].load(std::memory_order_acquire)>=round+1;}))return 26;
  if(!g){check(round,"set-shared-cursor",lseek(target,round+1,SEEK_SET),round+1);s->cursor.store(round+1);}else if(!file_await([&]{return s->cursor.load()>=round+1;}))return 27;
  check(round,"alias-cursor",lseek(backing,0,SEEK_CUR),round+1);check(round,"target-cursor",lseek(target,0,SEEK_CUR),round+1);
  for(unsigned page=0;page<file_pages;++page)for(unsigned peer=0;peer<2;++peer){
   std::string key=std::to_string(page)+"-"+std::to_string(peer);unsigned expected=1+round+96*peer;
   check(round,"target-byte-"+key,first[page*4096+peer*64],expected);check(round,"backing-byte-"+key,second[page*4096+peer*64],expected);
  }
  check(round,"munmap-target",munmap(first,file_bytes),0);check(round,"munmap-backing",munmap(second,file_bytes),0);
  s->checked[g].store(round+1,std::memory_order_release);if(!file_await([&]{return s->checked[1-g].load(std::memory_order_acquire)>=round+1;}))return 28;
 }
 check(file_rounds,"reset-target",dup3(original,target,O_CLOEXEC)==target,1);
 auto *mapping=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 check(file_rounds,"journal-mmap",mapping!=MAP_FAILED,1);if(mapping==MAP_FAILED)return 29;
 s->mapping[g].store((uintptr_t)mapping);s->prepared[g].store(1);
 if(!file_await([&]{return s->prepared[1-g].load();}))return 30;
 // Retain the peer's old view before its successful trial releases that lease.
 int candidate=!compiled?-1:(!g?fcntl(s->owner_fd[1].load(),F_DUPFD_CLOEXEC,0):s->owner_fd[0].load());
 if(compiled&&candidate<0)return 31;if(!g)s->snapshot.store(1);
 if(read(command,&word,1)!=1||word!='T')return 32;
 FileEffect effect{g,backing,target,-1,0,mapping};effect.fail_apply=!g;effect.fail_undo=!g;
 check(file_rounds,"effect-capture",effect_capture(effect),0);
 auto trial=rt_task_view_effect_trial RT_TASK_VIEW_EFFECT_TRIAL_INITIALIZER;
 int rc=compiled?rt_task_view_effect_begin(&trial,&owner,manager.object,candidate,effect_apply,effect_undo,&effect):effect_apply(&effect);
 check(file_rounds,"apply-result",rc,g?0:-EIO);check(file_rounds,"apply-progress",effect.remaining,31);
 check(file_rounds,"new-alias-byte",effect.new_alias?effect.new_alias[g*64]:-1,224+g);
 if(compiled&&!g)::close(candidate);
 if(!g){
  check(file_rounds,"commit-incomplete",compiled?rt_task_view_effect_finish(&trial,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  rc=compiled?rt_task_view_effect_finish(&trial,manager.object,0):effect_undo(&effect);
  check(file_rounds,"partial-undo-result",rc,-EAGAIN);check(file_rounds,"partial-undo-progress",effect.remaining,3);
  check(file_rounds,"partial-alias-retired",effect.new_alias==nullptr,1);
  check(file_rounds,"commit-after-undo",compiled?rt_task_view_effect_finish(&trial,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  if(compiled)std::ofstream("/output/group0-partial.fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(owner.current));
  out.flush();s->stage[g].store(2);if(read(command,&word,1)!=1||word!='F')return 33;
  rc=compiled?rt_task_view_effect_finish(&trial,manager.object,0):effect_undo(&effect);
  check(file_rounds,"resume-undo",rc,0);check(file_rounds,"undo-progress",effect.remaining,0);check(file_rounds,"undo-calls",effect.undos,2);
 }else{
  check(file_rounds,"commit",compiled?rt_task_view_effect_finish(&trial,manager.object,1):0,0);
  ::close(effect.backup);effect.backup=-1;
 }
 check(file_rounds,"backup-released",effect.backup,-1);
 check(file_rounds,"apply-calls",effect.applies,1);
 if(compiled)std::ofstream("/output/group"+std::to_string(g)+"-finished.fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(owner.current));
 s->owner_fd[g].store(owner.current);out.flush();s->stage[g].store(3);
 if(!file_await([&]{return s->stage[1-g].load()==3;}))return 34;
 check(file_rounds,"busybox",file_busybox(g,manager),0);out.flush();s->done[g].store(1);
 if(read(command,&word,1)!=1||word!='R')return 35;
 check(file_rounds,"restore-native",compiled?rt_task_view_owner_close(&owner,manager.object):0,0);
 check(file_rounds,"committed-peer-byte",mapping[64],225);check(file_rounds,"rolled-back-byte",mapping[0],64);
 if(g)check(file_rounds,"committed-alias-after-restore",effect.new_alias[64],225);
 out.flush();s->restored[g].store(1);if(!file_await([&]{return s->finish.load();}))return 36;
 if(effect.new_alias)munmap(effect.new_alias,file_bytes);munmap(mapping,file_bytes);close(manager);return errors;
}
static std::string permission(pid_t pid,uintptr_t address){
 std::istringstream input(contents("/proc/"+std::to_string(pid)+"/maps"));std::string line;
 while(std::getline(input,line)){unsigned long begin=0,end=0;char flags[5]{};if(sscanf(line.c_str(),"%lx-%lx %4s",&begin,&end,flags)==3&&address>=begin&&address<end)return flags;}return "missing";
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=strcmp(argv[1],"original")!=0,observed=!strcmp(argv[1],"compiled");int errors=0;
 Loaded manager{};rt_task_component_views component;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;int rc=component.open_range(manager,"/task-components.json",0,2,observed,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}}
 auto *s=new(mmap(nullptr,sizeof(FileShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))FileShared{};
 int backing=syscall(SYS_memfd_create,"effects-A",0),original=syscall(SYS_memfd_create,"effects-B",0);
 if(backing<0||original<0||ftruncate(backing,file_bytes)||ftruncate(original,file_bytes))return 5;
 auto *a=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0),*b=(unsigned char*)mmap(nullptr,file_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);if(a==MAP_FAILED||b==MAP_FAILED)return 6;
 int commands[2][2],target[2];for(unsigned g=0;g<2;++g){if(pipe2(commands[g],O_CLOEXEC))return 7;target[g]=fcntl(original,F_DUPFD_CLOEXEC,0);if(target[g]<0)return 8;}
 pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);if(!pids[g]){int result=file_child(g,commands[g][0],backing,original,target[g],s,compiled,component);s->errors[g].store(result);_exit(result?10:0);}if(pids[g]<0)return 9;}
 if(!file_await([&]{return s->ready[0].load()&&s->ready[1].load();}))return 10;
 component.close_producers();s->go.store(1);std::ofstream sleeping_out("/output/sleeping.csv");sleeping_out<<"group,pid,sleeping_pause,bpf_stack\n";
 for(unsigned g=0;g<2;++g){std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack),bpf=stack.find("bpf_prog_")!=std::string::npos;std::ofstream("/output/group"+std::to_string(g)+".stack")<<stack;sleeping_out<<g<<','<<pids[g]<<','<<ok<<','<<bpf<<'\n';errors+=!ok||bpf!=compiled;}
 int derived[2]={-1,-1};if(compiled){
  int rc=component.open_range(manager,"/task-components.json",2,3,observed,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/new-open-error")<<rc;return 11;}
  std::vector<rt_task_graph_export> base[2],updates;for(auto &p:component.programs){rt_task_graph_export entry{p.id,p.native_id,p.compiled_id};if(p.version<2)base[p.version].push_back(entry);else updates.push_back(entry);}
  if(base[0].size()!=10||base[1].size()!=10||updates.size()!=3)return 12;
  for(unsigned g=0;g<2;++g){derived[g]=rt_task_view_derive(manager.object,base[g],updates,1300+g);if(derived[g]<0){std::ofstream("/output/derive-error")<<derived[g];return 13;}std::ofstream("/output/derived"+std::to_string(g)+".fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(derived[g]));}component.close_producers();
 }
 auto send=[&](unsigned g,char word){return write(commands[g][1],&word,1)==1;};
 for(unsigned g=0;g<2;++g){s->derived[g].store(derived[g]);if(!send(g,'D')||kill(pids[g],SIGUSR1))return 14;}
 if(!file_await([&]{return s->snapshot.load()&&s->prepared[0].load()&&s->prepared[1].load();}))return 15;
 for(int fd:derived)if(fd>=0)::close(fd);
 std::ofstream graph("/output/graph.csv");graph<<"stage,kind,result,expected,pass\n";
 auto check=[&](const char *stage,const std::string &kind,long got,long expected){bool ok=got==expected;graph<<stage<<','<<kind<<','<<got<<','<<expected<<','<<ok<<'\n';errors+=!ok;};
 auto graph_check=[&](const char *stage,bool committed,bool partial){
  struct stat ba{},bb{},ta{},tb{};fstat(backing,&ba);fstat(original,&bb);fstat(target[0],&ta);fstat(target[1],&tb);
  check(stage,"target0-inode",ta.st_ino==(partial?ba.st_ino:bb.st_ino),1);check(stage,"target1-inode",tb.st_ino==(committed?ba.st_ino:bb.st_ino),1);
  check(stage,"target0-flags",fcntl(target[0],F_GETFD),partial?0:FD_CLOEXEC);check(stage,"target1-flags",fcntl(target[1],F_GETFD),committed?0:FD_CLOEXEC);
  check(stage,"shared-cursor",lseek(backing,0,SEEK_CUR),committed?4160:64);
  for(unsigned alias=0;alias<2;++alias)for(unsigned g=0;g<2;++g)check(stage,"alias"+std::to_string(alias)+"-byte"+std::to_string(g),(alias?b:a)[g*64],g?(committed?225:160):(partial?224:64));
  for(unsigned g=0;g<2;++g){auto flags=permission(pids[g],s->mapping[g].load());check(stage,"mapping"+std::to_string(g)+"-permissions",flags==(g&&committed?"r--s":"rw-s"),1);}
  graph.flush();
 };
 graph_check("before-effects",false,false);
 if(!send(1,'T')||!file_await([&]{return s->stage[1].load()==3;}))return 16;graph_check("peer-committed",true,false);
 if(!send(0,'T')||!file_await([&]{return s->stage[0].load()==2;}))return 17;graph_check("inverse-partial",true,true);
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,slot,function,program_id,expected_live,live,pass\n";
 auto lease_check=[&](const char *stage,unsigned phase){for(auto &p:component.programs){bool wanted=phase==0||phase<3&&p.version!=1;int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(live==int(wanted))break;usleep(1000);}bool ok=live==int(wanted);errors+=!ok;leases<<stage<<','<<p.version<<','<<p.slot<<','<<p.function<<','<<p.id<<','<<wanted<<','<<live<<','<<ok<<'\n';}leases.flush();};
 // Probe-free arm establishes task/journal-only ownership at this checkpoint.
 if(!observed)lease_check("partial-inverse-task-journals-only",0);
 if(!send(0,'F')||!file_await([&]{return s->done[0].load()&&s->done[1].load();}))return 18;graph_check("rollback-keeps-peer-commit",true,false);
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool initial=true;while(!bpf_map_get_next_key(component.counts,initial?nullptr:&key,&next)){key=next;initial=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}
 counts.flush();for(unsigned v=0;v<5;++v)component.detach(v);lease_check("rollback-retires-unselected-peer-code",1);
 for(unsigned g=0;g<2;++g){if(!send(g,'R')||!file_await([&]{return s->restored[g].load();}))return 19;lease_check(g?"both-native-tasks-live":"first-native-peer-selected",g+2);}
 graph_check("bindings-native-effects-persist",true,false);s->finish.store(1);
 for(unsigned g=0;g<2;++g){int status=0;bool reaped=waitpid(pids[g],&status,0)==pids[g];unsigned child_errors=s->errors[g].load();errors+=child_errors;if(!reaped||!WIFEXITED(status)||(WEXITSTATUS(status)&&!child_errors))++errors;for(int fd:commands[g])::close(fd);::close(target[g]);}
 close(manager);munmap(a,file_bytes);munmap(b,file_bytes);::close(backing);::close(original);munmap(s,sizeof(FileShared));
 std::ofstream("/output/summary.csv")<<"errors,groups,base_exports,derived_exports,loaded_graphs,rounds,observed\n"<<errors<<",2,10,13,"<<component.programs.size()<<','<<file_rounds<<','<<observed<<'\n';return errors?1:0;
}
