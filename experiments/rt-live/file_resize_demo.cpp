// SPDX-License-Identifier: GPL-2.0-only
// Per-task memory/file versions share an inode across shrink and regrow.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include "task_view_derive.h"
#include <sched.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <sys/resource.h>
struct SplitShared {
 std::atomic<unsigned> start{0},selected[2]{{0},{0}},sources_closed{0},split{0},resize_ready[2]{{0},{0}},shrunk{0},fault_checked[2]{{0},{0}},grown{0};
 std::atomic<unsigned> written[2]{{0},{0}},checked[2]{{0},{0}},cursor{0};
 std::atomic<unsigned> done[2]{{0},{0}},restored[2]{{0},{0}},finish[2]{{0},{0}},errors[2]{{0},{0}};
};
static constexpr unsigned split_rounds=64,split_pages=4,split_bytes=split_pages*4096;
static constexpr unsigned long uname26=0x20000;
static long policy_query(){return syscall(SYS_personality,0xffffffffUL);}
static int policy_uname(unsigned long policy){struct utsname u{};return !syscall(SYS_uname,&u)&&((strncmp(u.release,"2.6.",4)==0)==bool(policy&uname26));}
template<class Predicate> static bool split_await(Predicate predicate){for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;}
static int split_busybox(unsigned group,Loaded &manager){
 pid_t p=fork();if(!p){close(manager);std::string name="/output/group"+std::to_string(group)+".busybox.log";int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(40);::close(fd);
  execl("/bin/busybox","busybox","sh","-c","set -e; d=/tmp/split-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do echo split-table > \"$d/a\"; cp \"$d/a\" \"$d/b\"; cmp \"$d/a\" \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);
 }int status=0;return p>0&&waitpid(p,&status,0)==p&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:1;
}
static int split_child(unsigned g,int command,int backing,int original,int target,int *derived,
 SplitShared *s,bool compiled,rt_task_component_views &component,Loaded &parent){
 if(!split_await([&]{return s->start.load();}))return 20;
 auto manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g)):Loaded{};if(compiled&&manager.rc)return 21;
 std::ofstream out("/output/group"+std::to_string(g)+".checks.csv");out<<"group,round,kind,result,expected,pass\n";int errors=0;
 auto check=[&](unsigned round,const std::string &kind,long got,long expected){bool ok=got==expected;out<<g<<','<<round<<','<<kind<<','<<got<<','<<expected<<','<<ok<<'\n';errors+=!ok;};
 check(0,"setpgid",setpgid(0,0),0);check(0,"process-group",getpgrp()==getpid(),1);
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 22;
 check(0,"select-derived",compiled?rt_task_view_select(manager.object,derived[g]):0,0);s->selected[g].store(1);
 if(!split_await([&]{return s->selected[1-g].load();}))return 23;
 // The two workers still share the original descriptor table. One designated
 // closer releases its source/probe-independent producer copies exactly once.
 if(!g){component.close_producers();for(int i=0;i<2;++i)if(derived[i]>=0)::close(derived[i]);close(parent);s->sources_closed.store(1);}
 if(!split_await([&]{return s->sources_closed.load();}))return 24;
 errno=0;long paused=syscall(SYS_pause);check(0,"pause-interrupted",paused==-1&&errno==EINTR,1);
 errno=0;long invalid=syscall(SYS_unshare,1UL<<63);check(0,"invalid-unshare",invalid==-1&&errno==EINVAL,1);
 if(!g){check(0,"unshare-files",syscall(SYS_unshare,CLONE_FILES),0);s->split.store(1);}else if(!split_await([&]{return s->split.load();}))return 25;
 unsigned long initial=policy_query();check(0,"initial-policy",initial,0);unsigned long policy=g?0:uname26;
 struct stat a{},b{};if(fstat(backing,&a)||fstat(original,&b))return 26;
 for(unsigned round=0;round<split_rounds;++round){
  check(round,"policy-previous",syscall(SYS_personality,policy),round?policy:initial);
  check(round,"policy-query",policy_query(),policy);check(round,"policy-uname",policy_uname(policy),1);
  check(round,"local-dup3",dup3(g?original:backing,target,g?0:O_CLOEXEC)==target,1);
  check(round,"local-fdflags",fcntl(target,F_GETFD),g?0:FD_CLOEXEC);struct stat actual{};
  check(round,"target-stat",fstat(target,&actual),0);check(round,"target-identity",actual.st_dev==(g?b.st_dev:a.st_dev)&&actual.st_ino==(g?b.st_ino:a.st_ino),1);
  auto *common=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0),*local=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ,MAP_SHARED|(!compiled&&!g?MAP_POPULATE:0),target,0);
  check(round,"mmap-common",common!=MAP_FAILED,1);check(round,"mmap-local",local!=MAP_FAILED,1);if(common==MAP_FAILED||local==MAP_FAILED)return 27;
  for(unsigned page=0;page<split_pages;++page)common[page*4096+g*64]=1+round+96*g;
  s->written[g].store(round+1,std::memory_order_release);if(!split_await([&]{return s->written[1-g].load(std::memory_order_acquire)>=round+1;}))return 28;
  if(!g){check(round,"set-shared-cursor",lseek(backing,round+1,SEEK_SET),round+1);s->cursor.store(round+1);}else if(!split_await([&]{return s->cursor.load()>=round+1;}))return 29;
  check(round,"shared-ofd-cursor",lseek(backing,0,SEEK_CUR),round+1);check(round,"local-ofd-cursor",lseek(target,0,SEEK_CUR),g?0:round+1);
  for(unsigned page=0;page<split_pages;++page)for(unsigned peer=0;peer<2;++peer){std::string key=std::to_string(page)+"-"+std::to_string(peer);unsigned expected=1+round+96*peer;
   check(round,"common-byte-"+key,common[page*4096+peer*64],expected);check(round,"local-byte-"+key,local[page*4096+peer*64],g?90:expected);
  }
  check(round,"munmap-common",munmap(common,split_bytes),0);check(round,"munmap-local",munmap(local,split_bytes),0);
  s->checked[g].store(round+1,std::memory_order_release);if(!split_await([&]{return s->checked[1-g].load(std::memory_order_acquire)>=round+1;}))return 30;
 }
 // Both address spaces keep two aliases while either version resizes the
 // same inode. Workload barriers quiesce accesses during the destructive step.
 auto *resize_a=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 auto *resize_b=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ,MAP_SHARED|(!compiled&&!g?MAP_POPULATE:0),backing,0);
 check(split_rounds,"resize-alias-a",resize_a!=MAP_FAILED,1);check(split_rounds,"resize-alias-b",resize_b!=MAP_FAILED,1);
 if(resize_a==MAP_FAILED||resize_b==MAP_FAILED)return 40;
 std::vector<unsigned char> resize_snapshot(resize_a,resize_a+split_bytes);
 errno=0;long invalid_fd=syscall(SYS_ftruncate,-1,4096);check(split_rounds,"truncate-invalid-fd",invalid_fd==-1&&errno==EBADF,1);
 errno=0;long negative=syscall(SYS_ftruncate,backing,-1L);check(split_rounds,"truncate-negative",negative==-1&&errno==EINVAL,1);
 int readonly=open(("/proc/self/fd/"+std::to_string(backing)).c_str(),O_RDONLY|O_CLOEXEC);check(split_rounds,"readonly-open",readonly>=0,1);if(readonly<0)return 41;
 errno=0;long denied=syscall(SYS_ftruncate,readonly,4096);check(split_rounds,"truncate-readonly",denied==-1&&errno==EINVAL,1);::close(readonly);
 s->resize_ready[g].store(1);if(!split_await([&]{return s->resize_ready[1-g].load();}))return 42;
 if(!g){check(split_rounds,"truncate-shrink",syscall(SYS_ftruncate,backing,split_bytes/2),0);s->shrunk.store(1);}
 if(!split_await([&]{return s->shrunk.load();}))return 43;
 struct stat resized{};check(split_rounds,"shrunk-stat",fstat(backing,&resized),0);check(split_rounds,"shrunk-size",resized.st_size,split_bytes/2);
 check(split_rounds,"shrunk-prefix-a",memcmp(resize_a,resize_snapshot.data(),split_bytes/2),0);check(split_rounds,"shrunk-prefix-b",memcmp(resize_b,resize_snapshot.data(),split_bytes/2),0);
 check(split_rounds,"shrink-keeps-ofd-cursor",lseek(backing,0,SEEK_CUR),split_rounds);
 struct rlimit no_core{0,0};check(split_rounds,"disable-core",setrlimit(RLIMIT_CORE,&no_core),0);pid_t fault=fork();
 if(!fault){volatile unsigned char value=resize_b[split_bytes-1];_exit(value==255?2:3);}
 int fault_status=0;check(split_rounds,"tail-child-reaped",fault>0&&waitpid(fault,&fault_status,0)==fault,1);check(split_rounds,"tail-sigbus",WIFSIGNALED(fault_status)&&WTERMSIG(fault_status)==SIGBUS,1);
 s->fault_checked[g].store(1);if(!split_await([&]{return s->fault_checked[1-g].load();}))return 44;
 if(g){check(split_rounds,"truncate-regrow",syscall(SYS_ftruncate,backing,split_bytes),0);s->grown.store(1);}
 if(!split_await([&]{return s->grown.load();}))return 45;
 check(split_rounds,"regrown-stat",fstat(backing,&resized),0);check(split_rounds,"regrown-size",resized.st_size,split_bytes);
 unsigned char zeros[4096]={};for(unsigned page=2;page<split_pages;++page){check(split_rounds,"regrown-zero-a-"+std::to_string(page),memcmp(resize_a+page*4096,zeros,4096),0);check(split_rounds,"regrown-zero-b-"+std::to_string(page),memcmp(resize_b+page*4096,zeros,4096),0);}
 check(split_rounds,"regrow-keeps-ofd-cursor",lseek(backing,0,SEEK_CUR),split_rounds);
 // A fork inherits both the selected graph and the task-local policy. Its
 // opposite policy must not modify the parent's field or shared file state.
 int receipt[2];if(pipe2(receipt,O_CLOEXEC))return 33;pid_t child=fork();
 if(!child){long values[4]={policy_query(),syscall(SYS_personality,policy^uname26),policy_query(),policy_uname(policy^uname26)};ssize_t n=write(receipt[1],values,sizeof(values));_exit(n==sizeof(values)?0:1);}
 if(child<0)return 34;long values[4]={-1,-1,-1,-1};check(split_rounds,"fork-receipt",read(receipt[0],values,sizeof(values)),sizeof(values));int status=0;check(split_rounds,"fork-reaped",waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),1);
 check(split_rounds,"fork-inherited-policy",values[0],policy);check(split_rounds,"fork-previous-policy",values[1],policy);check(split_rounds,"fork-changed-policy",values[2],policy^uname26);check(split_rounds,"fork-policy-uname",values[3],1);
 check(split_rounds,"parent-policy-preserved",policy_query(),policy);::close(receipt[0]);::close(receipt[1]);
 check(split_rounds,"busybox",split_busybox(g,manager),0);out.flush();s->done[g].store(1);
 char word=0;if(read(command,&word,1)!=1||word!='R')return 31;
 check(split_rounds,"restore-native",compiled?rt_task_view_select(manager.object,-1):0,0);
 struct stat actual{};check(split_rounds,"restored-stat",fstat(target,&actual),0);check(split_rounds,"split-persists",actual.st_ino==(g?b.st_ino:a.st_ino)&&actual.st_dev==(g?b.st_dev:a.st_dev),1);
 // Restoring code preserves the committed truncate effects. Only the
 // original snapshot owner explicitly restores the destroyed tail bytes.
 if(!g){unsigned char zeros[4096]={};check(split_rounds,"native-binding-keeps-zero-tail",memcmp(resize_b+8192,zeros,4096),0);check(split_rounds,"explicit-tail-inverse",pwrite(backing,resize_snapshot.data()+8192,8192,8192),8192);}
 check(split_rounds,"snapshot-restored-a",memcmp(resize_a,resize_snapshot.data(),split_bytes),0);check(split_rounds,"snapshot-restored-b",memcmp(resize_b,resize_snapshot.data(),split_bytes),0);
 check(split_rounds,"inverse-keeps-ofd-cursor",lseek(backing,0,SEEK_CUR),split_rounds);check(split_rounds,"resize-unmap-a",munmap(resize_a,split_bytes),0);check(split_rounds,"resize-unmap-b",munmap(resize_b,split_bytes),0);
 check(split_rounds,"policy-persists-after-native",policy_query(),policy);check(split_rounds,"uname-persists-after-native",policy_uname(policy),1);check(split_rounds,"native-policy-restore",syscall(SYS_personality,initial),policy);check(split_rounds,"native-policy-restored",policy_query(),initial);
 check(split_rounds,"restored-fdflags",fcntl(target,F_GETFD),g?0:FD_CLOEXEC);check(split_rounds,"restored-shared-cursor",lseek(backing,0,SEEK_CUR),split_rounds);
 out.flush();s->restored[g].store(1);if(!split_await([&]{return s->finish[g].load();}))return 32;
 close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=strcmp(argv[1],"original")!=0,immediate=!strcmp(argv[1],"immediate"),observed=!strcmp(argv[1],"compiled")||immediate;int errors=0;
 Loaded manager{};rt_task_component_views component;int derived[2]={-1,-1};
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open_range(manager,"/task-components.json",0,8,immediate,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}
  std::vector<rt_task_graph_export> base[2],updates;for(auto &p:component.programs){rt_task_graph_export e{p.id,p.native_id,p.compiled_id};if(p.version<2)base[p.version].push_back(e);else updates.push_back(e);}
  if(base[0].size()!=10||base[1].size()!=10||updates.size()!=6)return 5;
  for(unsigned g=0;g<2;++g){derived[g]=rt_task_view_derive(manager.object,base[g],updates,1600+g);if(derived[g]<0){std::ofstream("/output/derive-error")<<derived[g];return 6;}std::ofstream("/output/derived"+std::to_string(g)+".fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(derived[g]));}
 }
 auto *s=new(mmap(nullptr,sizeof(SplitShared),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))SplitShared{};
 int backing=syscall(SYS_memfd_create,"shared-A",0),original=syscall(SYS_memfd_create,"local-B",0);if(backing<0||original<0||ftruncate(backing,split_bytes)||ftruncate(original,split_bytes))return 7;
 for(unsigned page=0;page<split_pages;++page)for(unsigned g=0;g<2;++g){unsigned char value=90;if(pwrite(original,&value,1,page*4096+g*64)!=1)return 8;}
 int target=fcntl(original,F_DUPFD_CLOEXEC,0),commands[2][2];if(target<0)return 9;for(auto &p:commands)if(pipe2(p,O_CLOEXEC))return 10;
 pid_t pids[2];for(unsigned g=0;g<2;++g){pids[g]=syscall(SYS_clone,CLONE_FILES|SIGCHLD,0,0,0,0);if(!pids[g]){int result=split_child(g,commands[g][0],backing,original,target,derived,s,compiled,component,manager);s->errors[g].store(result);_exit(result?10:0);}if(pids[g]<0)return 11;}
 // Later observer descriptors exist only in this private parent table; neither
 // tested worker can inherit them when it splits its own descriptor table.
 if(syscall(SYS_unshare,CLONE_FILES))return 12;
 if(observed&&!immediate){int rc=component.attach_observers();if(rc){std::ofstream("/output/observe-error")<<rc;return 13;}}
 s->start.store(1);if(!split_await([&]{return s->sources_closed.load();}))return 14;
 component.close_producers();for(int fd:derived)if(fd>=0)::close(fd);close(manager);
 std::ofstream sleeping_out("/output/sleeping.csv");sleeping_out<<"group,pid,sleeping_pause,bpf_stack\n";
 for(unsigned g=0;g<2;++g){std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack),bpf=stack.find("bpf_prog_")!=std::string::npos;
  std::ofstream("/output/group"+std::to_string(g)+".stack")<<stack;sleeping_out<<g<<','<<pids[g]<<','<<ok<<','<<bpf<<'\n';errors+=!ok||bpf!=compiled;
 }
 for(pid_t pid:pids)if(kill(pid,SIGUSR1))return 15;
 if(!split_await([&]{return s->done[0].load()&&s->done[1].load();}))return 16;
 std::ofstream policies("/output/policies.csv");policies<<"stage,group,pid,policy,expected,pass\n";
 std::ofstream tables("/output/tables.csv");tables<<"stage,group,pid,fd,same_expected_inode,position,expected_position,cloexec,expected_cloexec,pass\n";
 auto table_check=[&](const char *stage){struct stat a{},b{};fstat(backing,&a);fstat(original,&b);
  for(unsigned g=0;g<3;++g){pid_t pid=g<2?pids[g]:getpid();std::string path="/proc/"+std::to_string(pid)+"/fd/"+std::to_string(target);struct stat actual{};
   bool same=!stat(path.c_str(),&actual)&&actual.st_ino==(g?b.st_ino:a.st_ino)&&actual.st_dev==(g?b.st_dev:a.st_dev);
   auto info=contents("/proc/"+std::to_string(pid)+"/fdinfo/"+std::to_string(target));std::ofstream("/output/"+std::string(stage)+"-g"+std::to_string(g)+".fdinfo")<<info;
   std::istringstream input(info);std::string key;unsigned long position=~0UL,flags=~0UL;while(input>>key){if(key=="pos:")input>>std::dec>>position;else if(key=="flags:")input>>std::oct>>flags;else{std::string rest;std::getline(input,rest);}}
   unsigned expected_position=g?0:split_rounds,cloexec=!!(flags&O_CLOEXEC),expected_cloexec=g==1?0:1;bool ok=same&&position==expected_position&&cloexec==expected_cloexec;
   auto text=contents("/proc/"+std::to_string(pid)+"/personality");std::istringstream policy_input(text);unsigned long actual_policy=~0UL;policy_input>>std::hex>>actual_policy;unsigned long expected_policy=!strcmp(stage,"selected")&&!g?uname26:0;bool policy_ok=actual_policy==expected_policy;policies<<stage<<','<<g<<','<<pid<<','<<actual_policy<<','<<expected_policy<<','<<policy_ok<<'\n';errors+=!policy_ok;policies.flush();
   tables<<stage<<','<<g<<','<<pid<<','<<target<<','<<same<<','<<position<<','<<expected_position<<','<<cloexec<<','<<expected_cloexec<<','<<ok<<'\n';errors+=!ok;
  }tables.flush();
 };
 table_check("selected");
 std::ofstream counts("/output/observed.csv");counts<<"pid,slot,calls\n";if(component.counts>=0){struct Key{unsigned pid,slot;}key{},next{};bool initial=true;while(!bpf_map_get_next_key(component.counts,initial?nullptr:&key,&next)){key=next;initial=false;unsigned long long value=0;if(!bpf_map_lookup_elem(component.counts,&key,&value))counts<<key.pid<<','<<key.slot<<','<<value<<'\n';}}counts.flush();
 component.detach_observers();
 std::ofstream leases("/output/leases.csv");leases<<"stage,version,slot,function,program_id,expected_live,live,pass\n";
 auto lease_check=[&](const char *stage,unsigned restored,bool reaped=false){for(auto &p:component.programs){bool wanted=immediate&&!reaped||restored==0||restored==1&&p.version!=0;int live=-1;for(unsigned n=0;n<5000;++n){live=component.alive(p);if(live==int(wanted))break;usleep(1000);}bool ok=live==int(wanted);errors+=!ok;leases<<stage<<','<<p.version<<','<<p.slot<<','<<p.function<<','<<p.id<<','<<wanted<<','<<live<<','<<ok<<'\n';}leases.flush();};
 lease_check("selected-no-parent-producers-or-observers",0);
 for(unsigned g=0;g<2;++g){char restore='R';if(write(commands[g][1],&restore,1)!=1||!split_await([&]{return s->restored[g].load();}))return 17;lease_check(g?"both-native-tasks-live":"first-native-peer-selected",g+1);}
 table_check("both-native");
 for(unsigned g=0;g<2;++g){s->finish[g].store(1);int status=0;bool reaped=waitpid(pids[g],&status,0)==pids[g];unsigned n=s->errors[g].load();errors+=n;if(!reaped||!WIFEXITED(status)||(WEXITSTATUS(status)&&!n))++errors;if(immediate)lease_check(g?"both-tables-reaped":"first-table-reaped",2,g==1);}
 for(auto &pair:commands)for(int fd:pair)::close(fd);::close(target);::close(backing);::close(original);munmap(s,sizeof(SplitShared));
 std::ofstream("/output/summary.csv")<<"errors,groups,derived_exports,loaded_graphs,rounds,observed,immediate\n"<<errors<<",2,16,"<<component.programs.size()<<','<<split_rounds<<','<<observed<<','<<immediate<<'\n';return errors?1:0;
}
