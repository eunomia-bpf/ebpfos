// SPDX-License-Identifier: GPL-2.0-only
// Grow mixed per-process file views with all independently callable VFS arrivals.
#define RT_TASK_SLEEPING_NO_MAIN
#include "task_sleeping_demo.cpp"
#include "task_view_derive.h"
#include "task_view_effects.h"
#include "file_snapshot.h"
#include <sched.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <sys/resource.h>
#include <linux/falloc.h>
#include <pthread.h>
#include <asm/prctl.h>
#include "file_handover.h"
#include "file_owner_fork.h"
#include "file_snapshot_fork.h"
struct SplitShared {
 std::atomic<unsigned> start{0},selected[2]{{0},{0}},sources_closed{0},split{0},resize_ready[2]{{0},{0}},shrunk{0},fault_checked[2]{{0},{0}},grown{0};
 std::atomic<unsigned> selection_stage{0},suspend_ready[2]{{0},{0}},exits_done[2]{{0},{0}};
 std::atomic<unsigned> append_requested{0},append_set{0},append_repair{0},append_cleared{0};
 std::atomic<unsigned> written[2]{{0},{0}},checked[2]{{0},{0}},cursor{0};
 std::atomic<unsigned> done[2]{{0},{0}},restored[2]{{0},{0}},finish[2]{{0},{0}},errors[2]{{0},{0}};
};
static constexpr unsigned split_rounds=64,split_pages=4,split_bytes=split_pages*4096;
struct ResizeEffect {int fd;rt_file_snapshot *snapshot;unsigned undo_calls=0;
 static int undo(void *p){auto &e=*(ResizeEffect*)p;++e.undo_calls;return e.snapshot->restore();}};
// Fault only the cold transport: execution succeeds, but userspace cannot
// read its reply. The stock manager and selected call path stay unchanged.
static Loaded split_write_only_manager(){
 Loaded out;out.object=bpf_object__open_file("/task-manager.o",nullptr);out.rc=libbpf_get_error(out.object);if(out.rc)return out;
 auto *map=bpf_object__find_map_by_name(out.object,"task_requests");
 out.rc=bpf_map__set_map_flags(map,bpf_map__map_flags(map)|BPF_F_WRONLY);if(out.rc)return out;
 auto *program=bpf_object__find_program_by_name(out.object,"task_control");
 out.rc=bpf_program__set_flags(program,BPF_F_SLEEPABLE);if(out.rc)return out;
 std::vector<char> log(16<<20);bpf_program__set_log_buf(program,log.data(),log.size());bpf_program__set_log_level(program,1);
 out.rc=bpf_object__load(out.object);std::ofstream("/output/write-only-manager.verifier")<<log.data();
 std::ofstream("/output/write-only-manager.csv")<<"map_flags,load_rc\n"<<bpf_map__map_flags(map)<<','<<out.rc<<'\n';
 if(!out.rc)out.fd=bpf_program__fd(program);return out;
}
static constexpr unsigned long uname26=0x20000;
static long policy_query(){return syscall(SYS_personality,0xffffffffUL);}
static int policy_uname(unsigned long policy){struct utsname u{};return !syscall(SYS_uname,&u)&&((strncmp(u.release,"2.6.",4)==0)==bool(policy&uname26));}
template<class Predicate> static bool split_await(Predicate predicate){for(unsigned n=0;!predicate();++n){if(n==100000)return false;usleep(100);}return true;}
// A process-shared receipt survives either thread-only or group exit. This
// records real lifecycle results;it is not an inverse or process-death journal.
struct ExitReceipt {
 std::atomic<unsigned> ready{0},thread_exited{0};
 int kind,backing;off_t offset;pid_t tid=0;
 long identity=-1,byte=-1;int joined=0,main_survived=0,asleep=0,bpf_stack=0;
 unsigned long expected_gs=0;int gs_inherited=0,gs_changed=0,main_gs_kept=0;
};
static void *split_exit_thread(void *argument){
 auto &r=*(ExitReceipt*)argument;r.tid=syscall(SYS_gettid);r.identity=syscall(SYS_getuid);
 unsigned char byte=0;r.byte=pread(r.backing,&byte,1,r.offset)==1?byte:-1;
 unsigned long inherited=0,changed=0,private_base=(unsigned long)&r;
 r.gs_inherited=!syscall(SYS_arch_prctl,ARCH_GET_GS,&inherited)&&inherited==r.expected_gs;
 r.gs_changed=!syscall(SYS_arch_prctl,ARCH_SET_GS,private_base)&&!syscall(SYS_arch_prctl,ARCH_GET_GS,&changed)&&changed==private_base;
 r.ready.store(1);
 if(!r.kind){r.thread_exited.store(1);syscall(SYS_exit,41);_exit(124);}
 for(;;)syscall(SYS_pause);
}
static int split_busybox(unsigned group,Loaded &manager){
 pid_t p=fork();if(!p){close(manager);std::string name="/output/group"+std::to_string(group)+".busybox.log";int fd=open(name.c_str(),O_CREAT|O_TRUNC|O_WRONLY,0600);if(fd<0||dup2(fd,1)<0)_exit(40);::close(fd);
  setenv("RT_GROUP",std::to_string(group).c_str(),1);
  execl("/bin/busybox","busybox","sh","-c","set -e; receipts=/output/busybox-callers-g$RT_GROUP.csv; echo applet,pid > \"$receipts\"; record() { app=$1; shift; /bin/busybox \"$app\" \"$@\" & p=$!; echo \"$app,$p\" >> \"$receipts\"; wait \"$p\"; }; d=/tmp/split-$$; mkdir -p \"$d\"; i=0; while [ \"$i\" -lt 8 ]; do echo split-table > \"$d/a\"; record fallocate -l 16384 \"$d/a\"; cp \"$d/a\" \"$d/b\"; record sync \"$d/a\"; record sync -d \"$d/b\"; cmp \"$d/a\" \"$d/b\"; rm \"$d/b\"; i=$((i+1)); done; rm \"$d/a\"; rmdir \"$d\"; echo busybox-ok",nullptr);_exit(41);
 }std::ofstream("/output/busybox-shell-g"+std::to_string(group)+".csv")<<"group,pid\n"<<group<<','<<p<<'\n';int status=0;return p>0&&waitpid(p,&status,0)==p&&WIFEXITED(status)&&!WEXITSTATUS(status)?0:1;
}
static int split_child(unsigned g,int command,int backing,int original,int target,int *derived,
 SplitShared *s,bool compiled,rt_task_component_views &component,Loaded &parent){
 if(!split_await([&]{return s->start.load();}))return 20;
 auto manager=compiled?load("/task-manager.o",nullptr,nullptr,"/output/manager-g"+std::to_string(g)):Loaded{};if(compiled&&manager.rc)return 21;
 Loaded blocked{},write_only{};
 if(compiled&&!g){blocked=load("/task-manager.o",nullptr,nullptr,"/output/blocked-manager");if(blocked.rc)return 51;
  write_only=split_write_only_manager();if(write_only.rc)return 52;}
 std::ofstream out("/output/group"+std::to_string(g)+".checks.csv");out<<"group,round,kind,result,expected,pass\n";int errors=0;
 auto check=[&](unsigned round,const std::string &kind,long got,long expected){bool ok=got==expected;out<<g<<','<<round<<','<<kind<<','<<got<<','<<expected<<','<<ok<<'\n';errors+=!ok;};
 cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(g+1,&cpus);check(0,"bind-workload-cpu",sched_setaffinity(0,sizeof(cpus),&cpus),0);
 int group_count=getgroups(0,nullptr);if(group_count<0)return 55;
 std::vector<gid_t> original_groups(group_count);if(getgroups(group_count,original_groups.data())!=group_count)return 56;
 check(0,"setpgid",setpgid(0,0),0);check(0,"process-group",getpgrp()==getpid(),1);
 struct sigaction action{};action.sa_handler=signal_handler;sigemptyset(&action.sa_mask);if(sigaction(SIGUSR1,&action,nullptr))return 22;
 unsigned long initial_fs=0,initial_gs=0;
 check(0,"threadbase-native-fs",syscall(SYS_arch_prctl,ARCH_GET_FS,&initial_fs),0);
 check(0,"threadbase-native-gs",syscall(SYS_arch_prctl,ARCH_GET_GS,&initial_gs),0);
 rt_task_view_owner owner=RT_TASK_VIEW_OWNER_INITIALIZER;
 rt_task_view_effect_trial effect=RT_TASK_VIEW_EFFECT_TRIAL_INITIALIZER;
 check(0,"select-derived",compiled?rt_task_view_select(manager.object,derived[g]):0,0);s->selected[g].store(1);
 if(!split_await([&]{return s->selected[1-g].load();}))return 23;
 // Split the shared descriptor table before creating private journal leases.
 errno=0;long invalid=syscall(SYS_unshare,1UL<<63);check(0,"invalid-unshare",invalid==-1&&errno==EINVAL,1);
 if(!g){check(0,"unshare-files",syscall(SYS_unshare,CLONE_FILES),0);s->split.store(1);}else if(!split_await([&]{return s->split.load();}))return 25;
 check(0,"owner-initialize",compiled?rt_task_view_owner_init(&owner,manager.object):0,0);
 check(0,"owner-select",compiled?rt_task_view_owner_choose(&owner,manager.object,derived[g]):0,0);
 int handover_candidate=compiled?fcntl(derived[1-g],F_DUPFD_CLOEXEC,0):-1;
 check(0,"handover-candidate",compiled?handover_candidate>=0:1,1);
 component.close_producers();for(int i=0;i<2;++i)if(derived[i]>=0)::close(derived[i]);close(parent);s->sources_closed.fetch_add(1);
 if(!split_await([&]{return s->sources_closed.load()==2;}))return 24;
 errno=0;long paused=syscall(SYS_pause);check(0,"pause-interrupted",paused==-1&&errno==EINTR,1);
 unsigned long desired_gs=(unsigned long)s+8*g,got_gs=0;
 check(0,"threadbase-set-gs",syscall(SYS_arch_prctl,ARCH_SET_GS,desired_gs),0);
 check(0,"threadbase-get-gs",syscall(SYS_arch_prctl,ARCH_GET_GS,&got_gs),0);check(0,"threadbase-gs-selected",got_gs==desired_gs,1);
 errno=0;check(0,"threadbase-bad-pointer",syscall(SYS_arch_prctl,ARCH_GET_GS,(void*)1)==-1&&errno==EFAULT,1);
 errno=0;check(0,"threadbase-bad-code",syscall(SYS_arch_prctl,-1,0)==-1&&errno==EINVAL,1);
 // These original arch syscall bodies are configured ENOSYS implementations.
 // Exercise their actual entries without claiming enabled port-I/O support.
 errno=0;check(0,"threadbase-ioperm-disabled",syscall(SYS_ioperm,0,0,0)==-1&&errno==ENOSYS,1);
 errno=0;check(0,"threadbase-iopl-disabled",syscall(SYS_iopl,0)==-1&&errno==ENOSYS,1);
 split_handover(g,backing,compiled,manager.object,&owner,handover_candidate,check);
 if(handover_candidate>=0)::close(handover_candidate);
 split_owner_fork(g,compiled,manager.object,&owner,check);
 split_snapshot_fork(g,check);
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
  unsigned long fs=0,gs=0;check(round,"threadbase-fs-read",syscall(SYS_arch_prctl,ARCH_GET_FS,&fs),0);check(round,"threadbase-fs-preserved",fs==initial_fs,1);
  check(round,"threadbase-gs-read",syscall(SYS_arch_prctl,ARCH_GET_GS,&gs),0);check(round,"threadbase-gs-preserved",gs==desired_gs,1);
  uid_t ruid=-1,euid=-1,suid=-1;gid_t rgid=-1,egid=-1,sgid=-1;
  check(round,"arrival-getresuid",syscall(SYS_getresuid,&ruid,&euid,&suid),0);
  check(round,"arrival-ruid",ruid,0);check(round,"arrival-euid",euid,0);check(round,"arrival-suid",suid,0);
  check(round,"arrival-getresgid",syscall(SYS_getresgid,&rgid,&egid,&sgid),0);
  check(round,"arrival-rgid",rgid,0);check(round,"arrival-egid",egid,0);check(round,"arrival-sgid",sgid,0);
  std::vector<gid_t> groups(group_count);check(round,"arrival-getgroups-count",syscall(SYS_getgroups,0,nullptr),group_count);
  check(round,"arrival-getgroups-copy",syscall(SYS_getgroups,group_count,groups.data()),group_count);check(round,"arrival-groups-equal",groups==original_groups,1);
  unsigned cpu=~0u,node=~0u;check(round,"arrival-getcpu",syscall(SYS_getcpu,&cpu,&node,nullptr),0);
  check(round,"arrival-cpu",cpu,g+1);check(round,"arrival-node",node,0);check(round,"arrival-getcpu-optional",syscall(SYS_getcpu,nullptr,nullptr,nullptr),0);
  unsigned long mask=0;errno=0;check(round,"arrival-sigsuspend-invalid-size",syscall(SYS_rt_sigsuspend,&mask,0)==-1&&errno==EINVAL,1);
  check(round,"allocate-keep-size",syscall(SYS_fallocate,backing,FALLOC_FL_KEEP_SIZE,0,split_bytes),0);
  check(round,"file-fsync",syscall(SYS_fsync,backing),0);check(round,"file-fdatasync",syscall(SYS_fdatasync,backing),0);
  check(round,"file-sync-range",syscall(SYS_sync_file_range,backing,0,split_bytes,0),0);
  check(round,"file-chown-unchanged",syscall(SYS_fchown,backing,-1,-1),0);
  check(round,"shared-ofd-cursor",lseek(backing,0,SEEK_CUR),round+1);check(round,"local-ofd-cursor",lseek(target,0,SEEK_CUR),g?0:round+1);
  for(unsigned page=0;page<split_pages;++page)for(unsigned peer=0;peer<2;++peer){std::string key=std::to_string(page)+"-"+std::to_string(peer);unsigned expected=1+round+96*peer;
   check(round,"common-byte-"+key,common[page*4096+peer*64],expected);check(round,"local-byte-"+key,local[page*4096+peer*64],g?90:expected);
  }
  check(round,"munmap-common",munmap(common,split_bytes),0);check(round,"munmap-local",munmap(local,split_bytes),0);
  s->checked[g].store(round+1,std::memory_order_release);if(!split_await([&]{return s->checked[1-g].load(std::memory_order_acquire)>=round+1;}))return 30;
 }
 // Block the supervisor's signal before publishing readiness. The syscall
 // atomically installs the empty mask;the supervisor observes its actual
 // blocked native entry before sending SIGUSR1. No timer facility is required.
 sigset_t suspend_set,old_mask;sigemptyset(&suspend_set);sigaddset(&suspend_set,SIGUSR1);
 check(split_rounds,"arrival-suspend-block",sigprocmask(SIG_BLOCK,&suspend_set,&old_mask),0);
 s->suspend_ready[g].store(1);out.flush();unsigned long empty_mask=0;
 errno=0;long suspended=syscall(SYS_rt_sigsuspend,&empty_mask,sizeof(empty_mask));
 check(split_rounds,"arrival-sigsuspend-interrupted",suspended==-1&&errno==EINTR,1);
 check(split_rounds,"arrival-suspend-mask-restore",sigprocmask(SIG_SETMASK,&old_mask,nullptr),0);
 errno=0;check(split_rounds,"arrival-getresuid-invalid",syscall(SYS_getresuid,(void*)1,(void*)1,(void*)1)==-1&&errno==EFAULT,1);
 errno=0;check(split_rounds,"arrival-getresgid-invalid",syscall(SYS_getresgid,(void*)1,(void*)1,(void*)1)==-1&&errno==EFAULT,1);
 errno=0;check(split_rounds,"arrival-getgroups-negative",syscall(SYS_getgroups,-1,nullptr)==-1&&errno==EINVAL,1);
 // Exercise both noreturn contracts on a real multithreaded child. Raw
 // exit kills only the helper thread;exit_group kills a blocked helper too.
 std::ofstream exits("/output/exit-callers-g"+std::to_string(g)+".csv");
 exits<<"group,kind,iteration,pid,tid,expected_status,status,joined,main_survived,thread_asleep,bpf_stack,identity,byte,gs_inherited,gs_changed,main_gs_kept,wait_status,signal,pass\n";
 for(unsigned kind=0;kind<2;++kind)for(unsigned i=0;i<8;++i){
  auto *r=new(mmap(nullptr,sizeof(ExitReceipt),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0))ExitReceipt{};
  r->kind=kind;r->backing=backing;r->expected_gs=desired_gs;r->offset=1024+g*64+kind*16+i;unsigned char value=80+g*32+kind*8+i;
  check(split_rounds,"exit-shared-byte-set",pwrite(backing,&value,1,r->offset),1);
  int expected_status=17+g+kind;pid_t child=fork();
  if(!child){pthread_t thread;if(pthread_create(&thread,nullptr,split_exit_thread,r))_exit(120);
   if(!split_await([&]{return r->ready.load();}))_exit(121);
   if(!kind){r->joined=pthread_join(thread,nullptr)==0;r->main_survived=1;unsigned long main_gs=0;r->main_gs_kept=!syscall(SYS_arch_prctl,ARCH_GET_GS,&main_gs)&&main_gs==r->expected_gs;_exit(expected_status);}
   std::string stat,call,stack;r->asleep=sleeping(r->tid,stat,call,stack);r->bpf_stack=stack.find("bpf_prog_")!=std::string::npos;
   unsigned long main_gs=0;r->main_gs_kept=!syscall(SYS_arch_prctl,ARCH_GET_GS,&main_gs)&&main_gs==r->expected_gs;
   syscall(SYS_exit_group,expected_status);_exit(122);
  }
  int status=0;bool reaped=child>0&&waitpid(child,&status,0)==child;
  check(split_rounds,"exit-child-reaped",reaped,1);check(split_rounds,"exit-status",reaped&&WIFEXITED(status)?WEXITSTATUS(status):-1,expected_status);
  check(split_rounds,"exit-thread-observed",r->ready.load()&&r->tid>0,1);
  check(split_rounds,"threadbase-helper-inherited",r->gs_inherited,1);check(split_rounds,"threadbase-helper-private",r->gs_changed,1);check(split_rounds,"threadbase-main-private",r->main_gs_kept,1);
  unsigned long parent_gs=0;check(split_rounds,"threadbase-parent-read",syscall(SYS_arch_prctl,ARCH_GET_GS,&parent_gs),0);check(split_rounds,"threadbase-parent-private",parent_gs==desired_gs,1);
  check(split_rounds,"exit-thread-identity",r->identity,0);check(split_rounds,"exit-thread-shared-byte",r->byte,value);
  check(split_rounds,"exit-contract",kind?r->asleep:r->joined&&r->main_survived&&r->thread_exited.load(),1);
  check(split_rounds,"exit-blocked-frame",kind?r->bpf_stack==int(compiled):1,1);
  struct stat vanished{};check(split_rounds,"exit-thread-gone",stat(("/proc/"+std::to_string(r->tid)).c_str(),&vanished)==-1&&errno==ENOENT,1);
  unsigned char after=0;check(split_rounds,"exit-effect-read",pread(backing,&after,1,r->offset),1);check(split_rounds,"exit-effect-persists",after,value);
  check(split_rounds,"exit-keeps-shared-offset",lseek(backing,0,SEEK_CUR),split_rounds);
  bool ok=reaped&&WIFEXITED(status)&&WEXITSTATUS(status)==expected_status&&r->ready.load()&&r->identity==0&&r->byte==value&&(kind?r->asleep:r->joined&&r->main_survived)&&(!kind||r->bpf_stack==int(compiled));
  exits<<g<<','<<(kind?"exit_group":"exit")<<','<<i<<','<<child<<','<<r->tid<<','<<expected_status<<','<<(reaped&&WIFEXITED(status)?WEXITSTATUS(status):-1)<<','<<r->joined<<','<<r->main_survived<<','<<r->asleep<<','<<r->bpf_stack<<','<<r->identity<<','<<r->byte<<','<<r->gs_inherited<<','<<r->gs_changed<<','<<r->main_gs_kept<<','<<status<<','<<(reaped&&WIFSIGNALED(status)?WTERMSIG(status):0)<<','<<ok<<'\n';exits.flush();
  munmap(r,sizeof(ExitReceipt));
 }
 // Every child write must finish before either process captures a full-file
 // snapshot. Quiescing only the later inverse would leave unequal snapshots.
 s->exits_done[g].store(1);if(!split_await([&]{return s->exits_done[1-g].load();}))return 59;
 // Both address spaces keep two aliases while either version resizes the
 // same inode. Workload barriers quiesce accesses during the destructive step.
 auto *resize_a=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ|PROT_WRITE,MAP_SHARED,backing,0);
 auto *resize_b=(unsigned char*)mmap(nullptr,split_bytes,PROT_READ,MAP_SHARED|(!compiled&&!g?MAP_POPULATE:0),backing,0);
 check(split_rounds,"resize-alias-a",resize_a!=MAP_FAILED,1);check(split_rounds,"resize-alias-b",resize_b!=MAP_FAILED,1);
 if(resize_a==MAP_FAILED||resize_b==MAP_FAILED)return 40;
 std::vector<unsigned char> resize_snapshot(resize_a,resize_a+split_bytes);
 errno=0;check(split_rounds,"allocate-invalid-fd",syscall(SYS_fallocate,-1,FALLOC_FL_KEEP_SIZE,0,4096)==-1&&errno==EBADF,1);
 errno=0;check(split_rounds,"allocate-invalid-mode",syscall(SYS_fallocate,backing,-1,0,4096)==-1&&errno==EOPNOTSUPP,1);
 errno=0;check(split_rounds,"fsync-invalid-fd",syscall(SYS_fsync,-1)==-1&&errno==EBADF,1);
 errno=0;check(split_rounds,"fdatasync-invalid-fd",syscall(SYS_fdatasync,-1)==-1&&errno==EBADF,1);
 errno=0;check(split_rounds,"sync-range-invalid-fd",syscall(SYS_sync_file_range,-1,0,4096,0)==-1&&errno==EBADF,1);
 errno=0;check(split_rounds,"sync-range-invalid-flags",syscall(SYS_sync_file_range,backing,0,4096,-1)==-1&&errno==EINVAL,1);
 errno=0;check(split_rounds,"chown-invalid-fd",syscall(SYS_fchown,-1,-1,-1)==-1&&errno==EBADF,1);
 errno=0;long invalid_fd=syscall(SYS_ftruncate,-1,4096);check(split_rounds,"truncate-invalid-fd",invalid_fd==-1&&errno==EBADF,1);
 errno=0;long negative=syscall(SYS_ftruncate,backing,-1L);check(split_rounds,"truncate-negative",negative==-1&&errno==EINVAL,1);
 int readonly=open(("/proc/self/fd/"+std::to_string(backing)).c_str(),O_RDONLY|O_CLOEXEC);check(split_rounds,"readonly-open",readonly>=0,1);if(readonly<0)return 41;
 errno=0;long denied=syscall(SYS_ftruncate,readonly,4096);check(split_rounds,"truncate-readonly",denied==-1&&errno==EINVAL,1);::close(readonly);
 s->resize_ready[g].store(1);if(!split_await([&]{return s->resize_ready[1-g].load();}))return 42;
 rt_file_snapshot snapshot;ResizeEffect resize_effect{backing,&snapshot};int snapshot_source=-1;
 if(!g){
  // The capture owns one whole-file inverse. It rejects append-mode OFDs and
  // incomplete snapshots before any code/effect trial is armed.
  int flags=fcntl(backing,F_GETFL);check(split_rounds,"append-set",fcntl(backing,F_SETFL,flags|O_APPEND),0);
  check(split_rounds,"append-snapshot-refused",snapshot.capture(backing,split_bytes),-EOPNOTSUPP);
  check(split_rounds,"append-clear",fcntl(backing,F_SETFL,flags),0);
  check(split_rounds,"short-snapshot-refused",snapshot.capture(backing,split_bytes-1),-EFBIG);
  snapshot_source=dup(backing);check(split_rounds,"snapshot-source-open",snapshot_source>=0,1);
  check(split_rounds,"snapshot-capture",snapshot.capture(snapshot_source,split_bytes),0);
  check(split_rounds,"snapshot-source-close",::close(snapshot_source),0);
  check(split_rounds,"snapshot-source-reused",dup3(original,snapshot_source,O_CLOEXEC)==snapshot_source,1);
  check(split_rounds,"snapshot-complete-size",snapshot.size(),split_bytes);
  check(split_rounds,"snapshot-double-capture-refused",snapshot.capture(backing,split_bytes),-EBUSY);
  int candidate=compiled?fcntl(owner.current,F_DUPFD_CLOEXEC,0):-1;
  check(split_rounds,"effect-previous-native",compiled?rt_task_view_owner_close(&owner,manager.object):0,0);
  check(split_rounds,"effect-owner-initialize",compiled?rt_task_view_owner_init(&owner,manager.object):0,0);
  auto apply=[](void *p)->int{return syscall(SYS_ftruncate,*(int*)p,split_bytes/2)?-errno:0;};
  check(split_rounds,"truncate-shrink",compiled?rt_task_view_effect_begin(&effect,&owner,manager.object,candidate,
   [](void *p)->int{return syscall(SYS_ftruncate,((ResizeEffect*)p)->fd,split_bytes/2)?-errno:0;},
   ResizeEffect::undo,&resize_effect):apply(&backing),0);
  if(candidate>=0)::close(candidate);s->shrunk.store(1);
 }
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
 // The peer can legitimately alter shared OFD flags between attempts. It
 // stops mutating them before acknowledging each cold rollback checkpoint.
 if(g){
  if(!split_await([&]{return s->append_requested.load();}))return 47;
  int flags=fcntl(backing,F_GETFL);check(split_rounds,"peer-flags-readable",flags>=0,1);
  check(split_rounds,"peer-append-set",fcntl(backing,F_SETFL,flags|O_APPEND),0);s->append_set.store(1);
  if(!split_await([&]{return s->append_repair.load();}))return 48;
  check(split_rounds,"peer-append-clear",fcntl(backing,F_SETFL,flags),0);s->append_cleared.store(1);
 }

 char word=0;if(read(command,&word,1)!=1||word!='R')return 31;
 // A real RLIMIT_FSIZE produces a successful 12KiB prefix followed by
 // EFBIG. The inverse must keep its cursor and candidate lease for retry.
 if(!g){
  struct rlimit saved{},limited{};check(split_rounds,"fsize-read",getrlimit(RLIMIT_FSIZE,&saved),0);limited=saved;limited.rlim_cur=12288;
  struct sigaction ignore{},old{};ignore.sa_handler=SIG_IGN;sigemptyset(&ignore.sa_mask);
  check(split_rounds,"fsize-ignore-signal",sigaction(SIGXFSZ,&ignore,&old),0);
  check(split_rounds,"fsize-limit",setrlimit(RLIMIT_FSIZE,&limited),0);
  check(split_rounds,"partial-inverse-refused",compiled?rt_task_view_effect_finish(&effect,manager.object,0):snapshot.restore(),-EFBIG);
  check(split_rounds,"inverse-prefix",snapshot.restored(),12288);
  check(split_rounds,"inverse-prefix-alias-a",memcmp(resize_a,resize_snapshot.data(),12288),0);
  check(split_rounds,"inverse-prefix-alias-b",memcmp(resize_b,resize_snapshot.data(),12288),0);
  unsigned char zero[4096]={};check(split_rounds,"inverse-tail-pending",memcmp(resize_b+12288,zero,4096),0);
  check(split_rounds,"failed-inverse-keeps-offset",lseek(backing,0,SEEK_CUR),split_rounds);
  check(split_rounds,"failed-inverse-retains-trial",compiled?effect.active&&owner.active&&owner.current>=0&&effect.undone==0:1,1);
  check(split_rounds,"failed-inverse-refuses-commit",compiled?rt_task_view_effect_finish(&effect,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  pid_t copy=fork();
  if(!copy){int result=compiled?rt_task_view_effect_finish(&effect,manager.object,0):-EXDEV;_exit(result==-EXDEV?0:1);}
  int status=0;check(split_rounds,"fork-journal-refused",copy>0&&waitpid(copy,&status,0)==copy&&WIFEXITED(status)&&!WEXITSTATUS(status),1);
  check(split_rounds,"fork-keeps-inverse-prefix",snapshot.restored(),12288);
  check(split_rounds,"fsize-repair",setrlimit(RLIMIT_FSIZE,&saved),0);
  s->append_requested.store(1);if(!split_await([&]{return s->append_set.load();}))return 49;
  check(split_rounds,"shared-peer-append",!!(fcntl(backing,F_GETFL)&O_APPEND),1);
  check(split_rounds,"append-inverse-refused",compiled?rt_task_view_effect_finish(&effect,manager.object,0):snapshot.restore(),-EOPNOTSUPP);
  check(split_rounds,"append-inverse-prefix",snapshot.restored(),12288);
  check(split_rounds,"append-inverse-refused-again",compiled?rt_task_view_effect_finish(&effect,manager.object,0):snapshot.restore(),-EOPNOTSUPP);
  struct stat append_state{};check(split_rounds,"append-refusal-stat",fstat(backing,&append_state),0);check(split_rounds,"append-refusal-size",append_state.st_size,split_bytes);
  check(split_rounds,"append-prefix-unchanged-a",memcmp(resize_a,resize_snapshot.data(),12288),0);
  check(split_rounds,"append-prefix-unchanged-b",memcmp(resize_b,resize_snapshot.data(),12288),0);
  check(split_rounds,"append-tail-still-pending",memcmp(resize_b+12288,zero,4096),0);
  check(split_rounds,"append-refusal-keeps-offset",lseek(backing,0,SEEK_CUR),split_rounds);
  check(split_rounds,"append-refusal-retains-trial",compiled?effect.active&&owner.active&&owner.current>=0&&!effect.undone:1,1);
  check(split_rounds,"append-refusal-blocks-commit",compiled?rt_task_view_effect_finish(&effect,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  s->append_repair.store(1);if(!split_await([&]{return s->append_cleared.load();}))return 50;
  check(split_rounds,"shared-peer-cleared",!!(fcntl(backing,F_GETFL)&O_APPEND),0);

  // Complete the file inverse, then fail selection before dispatch. Both
  // address spaces remain quiescent and all four aliases see restored bytes.
  check(split_rounds,"selection-freeze-request",compiled?bpf_map_freeze(bpf_object__find_map_fd_by_name(blocked.object,"task_requests")):0,0);
  unsigned undo_before=resize_effect.undo_calls;
  check(split_rounds,"selection-pre-dispatch-refused",compiled?rt_task_view_effect_finish(&effect,blocked.object,0):(snapshot.restore()? -EIO:-EPERM),-EPERM);
  check(split_rounds,"selection-inverse-complete",snapshot.restored(),split_bytes);
  check(split_rounds,"selection-inverse-once",compiled?resize_effect.undo_calls-undo_before:1,1);
  check(split_rounds,"selection-pending-journal",compiled?effect.active&&effect.undone&&!effect.applied&&owner.active&&!owner.published&&owner.previous==-1&&fcntl(owner.current,F_GETFD)>=0:1,1);
  check(split_rounds,"selection-complete-alias-a",memcmp(resize_a,resize_snapshot.data(),split_bytes),0);
  check(split_rounds,"selection-complete-alias-b",memcmp(resize_b,resize_snapshot.data(),split_bytes),0);
  check(split_rounds,"selection-keeps-offset",lseek(backing,0,SEEK_CUR),split_rounds);
  check(split_rounds,"selection-pending-commit-refused",compiled?rt_task_view_effect_finish(&effect,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  check(split_rounds,"selection-pending-close-refused",compiled?rt_task_view_owner_close(&owner,manager.object):-EBUSY,-EBUSY);
  s->selection_stage.store(1);errno=0;long first_pause=syscall(SYS_pause);
  check(split_rounds,"selection-pre-dispatch-pause",first_pause==-1&&errno==EINTR,1);
  // Now selection actually restores native code, but its acknowledgement is
  // lost. Keep the completed inverse and candidate lease until an explicit retry.
  check(split_rounds,"selection-reply-lost",compiled?rt_task_view_effect_finish(&effect,write_only.object,0):-EPERM,-EPERM);
  check(split_rounds,"selection-no-second-inverse",compiled?resize_effect.undo_calls-undo_before:1,1);
  check(split_rounds,"selection-lost-reply-journal",compiled?effect.active&&effect.undone&&owner.active&&!owner.published&&fcntl(owner.current,F_GETFD)>=0:1,1);
  check(split_rounds,"selection-lost-reply-commit-refused",compiled?rt_task_view_effect_finish(&effect,manager.object,1):-EOWNERDEAD,-EOWNERDEAD);
  s->selection_stage.store(2);errno=0;long second_pause=syscall(SYS_pause);
  check(split_rounds,"selection-lost-reply-pause",second_pause==-1&&errno==EINTR,1);
  check(split_rounds,"inverse-retry",compiled?rt_task_view_effect_finish(&effect,manager.object,0):0,0);
  check(split_rounds,"selection-retry-no-inverse",compiled?resize_effect.undo_calls-undo_before:1,1);
  check(split_rounds,"selection-retry-inverse-total",compiled?resize_effect.undo_calls:4,4);
  close(write_only);close(blocked);
  check(split_rounds,"inverse-completed-prefix",snapshot.restored(),split_bytes);
  unsigned char unrelated=0;check(split_rounds,"reused-source-byte-read",pread(snapshot_source,&unrelated,1,0),1);check(split_rounds,"reused-source-untouched",unrelated,90);
  check(split_rounds,"reused-source-close",::close(snapshot_source),0);
  check(split_rounds,"inverse-journal-disarmed",compiled?!effect.active&&!owner.active&&owner.current<0:1,1);
  check(split_rounds,"fsize-restore-signal",sigaction(SIGXFSZ,&old,nullptr),0);
  // With code already restored, separately exercise the inverse's length
  // frontier: an actual forbidden growth must leave the byte cursor at zero.
  rt_file_snapshot length_snapshot;check(split_rounds,"length-snapshot-capture",length_snapshot.capture(backing,split_bytes),0);
  check(split_rounds,"length-shrink-native",ftruncate(backing,8192),0);
  check(split_rounds,"length-ignore-signal",sigaction(SIGXFSZ,&ignore,&old),0);
  check(split_rounds,"length-limit",setrlimit(RLIMIT_FSIZE,&limited),0);
  check(split_rounds,"length-inverse-refused",length_snapshot.restore(),-EFBIG);
  check(split_rounds,"length-failure-prefix",length_snapshot.restored(),0);
  struct stat pending{};check(split_rounds,"length-pending-stat",fstat(backing,&pending),0);check(split_rounds,"length-pending-size",pending.st_size,8192);
  check(split_rounds,"length-repair",setrlimit(RLIMIT_FSIZE,&saved),0);
  check(split_rounds,"length-inverse-retry",length_snapshot.restore(),0);
  check(split_rounds,"length-complete-prefix",length_snapshot.restored(),split_bytes);
  check(split_rounds,"length-complete-stat",fstat(backing,&pending),0);check(split_rounds,"length-complete-size",pending.st_size,split_bytes);
  check(split_rounds,"length-restore-signal",sigaction(SIGXFSZ,&old,nullptr),0);
 }
 check(split_rounds,"restore-native",compiled?rt_task_view_owner_close(&owner,manager.object):0,0);
 unsigned long restored_gs=0;check(split_rounds,"threadbase-after-code-restore",syscall(SYS_arch_prctl,ARCH_GET_GS,&restored_gs),0);check(split_rounds,"threadbase-state-kept",restored_gs==desired_gs,1);
 check(split_rounds,"threadbase-restore-gs",syscall(SYS_arch_prctl,ARCH_SET_GS,initial_gs),0);
 check(split_rounds,"threadbase-final-gs-read",syscall(SYS_arch_prctl,ARCH_GET_GS,&restored_gs),0);check(split_rounds,"threadbase-final-gs",restored_gs==initial_gs,1);
 struct stat actual{};check(split_rounds,"restored-stat",fstat(target,&actual),0);check(split_rounds,"split-persists",actual.st_ino==(g?b.st_ino:a.st_ino)&&actual.st_dev==(g?b.st_dev:a.st_dev),1);
 check(split_rounds,"snapshot-restored-a",memcmp(resize_a,resize_snapshot.data(),split_bytes),0);check(split_rounds,"snapshot-restored-b",memcmp(resize_b,resize_snapshot.data(),split_bytes),0);
 check(split_rounds,"inverse-keeps-ofd-cursor",lseek(backing,0,SEEK_CUR),split_rounds);check(split_rounds,"resize-unmap-a",munmap(resize_a,split_bytes),0);check(split_rounds,"resize-unmap-b",munmap(resize_b,split_bytes),0);
 check(split_rounds,"policy-persists-after-native",policy_query(),policy);check(split_rounds,"uname-persists-after-native",policy_uname(policy),1);check(split_rounds,"native-policy-restore",syscall(SYS_personality,initial),policy);check(split_rounds,"native-policy-restored",policy_query(),initial);
 check(split_rounds,"restored-fdflags",fcntl(target,F_GETFD),g?0:FD_CLOEXEC);check(split_rounds,"restored-shared-cursor",lseek(backing,0,SEEK_CUR),split_rounds);
 out.flush();s->restored[g].store(1);if(!split_await([&]{return s->finish[g].load();}))return 32;
 close(manager);return errors;
}
int main(int argc,char **argv){
 if(argc!=2)return 2;bool compiled=strcmp(argv[1],"original")!=0,immediate=!strcmp(argv[1],"immediate"),observed=!strcmp(argv[1],"compiled")||immediate;int errors=0;
 Loaded manager{};rt_task_component_views component;int derived[2]={-1,-1};unsigned exports=0;
 if(compiled){manager=load("/task-manager.o",nullptr,nullptr,"/output/manager");if(manager.rc)return 3;
  int rc=component.open_eligible_range(manager,"/task-components.json",8,~0u,LoadContext::syscall);if(rc){std::ofstream("/output/intake-error")<<rc;return 4;}
  rc=component.open_range(manager,"/task-components.json",0,8,immediate,true,0,LoadContext::syscall);if(rc){std::ofstream("/output/open-error")<<rc;return 4;}
  std::vector<rt_task_graph_export> base[2],updates;for(auto &p:component.programs){rt_task_graph_export e{p.id,p.native_id,p.compiled_id};if(p.version<2)base[p.version].push_back(e);else updates.push_back(e);}
  if(base[0].size()!=10||base[1].size()!=10||updates.empty())return 5;
  exports=base[0].size()+updates.size();
  std::ofstream merge_controls("/output/merge-controls.csv");merge_controls<<"group,kind,result,expected,pass\n";
  auto reject=[&](unsigned g,const char *kind,const std::vector<rt_task_graph_export>&sources,const std::vector<rt_task_graph_export>&changes,int expected){int result=rt_task_view_derive(manager.object,sources,changes,1890+g);bool ok=result==expected;merge_controls<<g<<','<<kind<<','<<result<<','<<expected<<','<<ok<<'\n';errors+=!ok;if(result>=0)::close(result);};
  for(unsigned g=0;g<2;++g){auto duplicate=base[g];duplicate.push_back(duplicate.front());reject(g,"duplicate-sources",duplicate,updates,-ENOTUNIQ);
   duplicate=updates;duplicate.push_back(duplicate.front());reject(g,"duplicate-updates",base[g],duplicate,-ENOTUNIQ);
   auto invalid=base[g];invalid.front().native_function=0;reject(g,"invalid-native-function",invalid,updates,-EINVAL);
   derived[g]=rt_task_view_derive(manager.object,base[g],updates,1900+g);if(derived[g]<0){std::ofstream("/output/derive-error")<<derived[g];return 6;}std::ofstream("/output/derived"+std::to_string(g)+".fdinfo")<<contents("/proc/self/fdinfo/"+std::to_string(derived[g]));}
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
 s->start.store(1);if(!split_await([&]{return s->sources_closed.load()==2;}))return 14;
 component.close_producers();for(int fd:derived)if(fd>=0)::close(fd);close(manager);
 std::ofstream sleeping_out("/output/sleeping.csv");sleeping_out<<"group,pid,sleeping_pause,bpf_stack\n";
 for(unsigned g=0;g<2;++g){std::string stat,call,stack;bool ok=sleeping(pids[g],stat,call,stack),bpf=stack.find("bpf_prog_")!=std::string::npos;
  std::ofstream("/output/group"+std::to_string(g)+".stack")<<stack;sleeping_out<<g<<','<<pids[g]<<','<<ok<<','<<bpf<<'\n';errors+=!ok||bpf!=compiled;
 }
 for(pid_t pid:pids)if(kill(pid,SIGUSR1))return 15;
 std::ofstream suspension("/output/sigsuspend.csv");suspension<<"group,pid,sleeping_sigsuspend,bpf_stack,expected_bpf,pass\n";
 for(unsigned g=0;g<2;++g){if(!split_await([&]{return s->suspend_ready[g].load();}))return 57;
  bool asleep=false;std::string stack;
  for(unsigned n=0;n<10000;++n){auto base="/proc/"+std::to_string(pids[g]);auto stat=contents(base+"/stat"),call=contents(base+"/syscall");auto at=stat.rfind(')');std::istringstream input(call);long number=-1;
   if(at!=std::string::npos&&stat.size()>at+2&&stat[at+2]=='S'&&(input>>number)&&number==SYS_rt_sigsuspend){asleep=true;stack=contents(base+"/stack");break;}usleep(1000);}
  bool bpf=stack.find("bpf_prog_")!=std::string::npos,expected=compiled&&std::any_of(component.programs.begin(),component.programs.end(),[](const auto &p){return p.function=="__x64_sys_rt_sigsuspend";});
  std::ofstream("/output/sigsuspend-g"+std::to_string(g)+".stack")<<stack;bool ok=asleep&&bpf==expected;suspension<<g<<','<<pids[g]<<','<<asleep<<','<<bpf<<','<<expected<<','<<ok<<'\n';suspension.flush();errors+=!ok;
  if(kill(pids[g],SIGUSR1))return 58;
 }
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
 std::ofstream pending("/output/pending-selection.csv");pending<<"stage,pid,sleeping_pause,bpf_stack,expected_bpf,pass\n";
 for(unsigned g=0;g<2;++g){char restore='R';if(write(commands[g][1],&restore,1)!=1)return 17;
  if(!g)for(unsigned stage=1;stage<=2;++stage){
   if(!split_await([&]{return s->selection_stage.load()==stage;}))return 53;
   std::string stat,call,stack;bool asleep=sleeping(pids[g],stat,call,stack),bpf=stack.find("bpf_prog_")!=std::string::npos,expected=compiled&&stage==1,ok=asleep&&bpf==expected;
   std::ofstream("/output/pending-selection-"+std::to_string(stage)+".stack")<<stack;
   pending<<stage<<','<<pids[g]<<','<<asleep<<','<<bpf<<','<<expected<<','<<ok<<'\n';pending.flush();errors+=!ok;
   lease_check(stage==1?"inverse-complete-selection-not-dispatched":"inverse-complete-native-selected-reply-lost",0);
   if(kill(pids[g],SIGUSR1))return 54;
  }
  if(!split_await([&]{return s->restored[g].load();}))return 17;
  lease_check(g?"both-native-tasks-live":"first-native-peer-selected",g+1);
 }
 table_check("both-native");
 for(unsigned g=0;g<2;++g){s->finish[g].store(1);int status=0;bool reaped=waitpid(pids[g],&status,0)==pids[g];unsigned n=s->errors[g].load();errors+=n;if(!reaped||!WIFEXITED(status)||(WEXITSTATUS(status)&&!n))++errors;if(immediate)lease_check(g?"both-tables-reaped":"first-table-reaped",2,g==1);}
 for(auto &pair:commands)for(int fd:pair)::close(fd);::close(target);::close(backing);::close(original);munmap(s,sizeof(SplitShared));
 std::ofstream("/output/summary.csv")<<"errors,groups,derived_exports,loaded_graphs,rounds,observed,immediate\n"<<errors<<",2,"<<exports<<','<<component.programs.size()<<','<<split_rounds<<','<<observed<<','<<immediate<<'\n';return errors?1:0;
}
