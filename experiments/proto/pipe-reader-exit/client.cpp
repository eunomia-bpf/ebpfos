#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <thread>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info {
 uint32_t view, queued, writers, waiters, registered, entries, interrupts;
 int32_t last_interrupt;
 uint32_t readers, active, release_waiters, release_registered, release_active;
};
struct Ready { int32_t tid; uint32_t view; };
static uint64_t now() {
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
}
[[noreturn]] static void fail(const char *stage) {
 std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1);
}
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static void view(unsigned v) { require(prctl(PR_SET_NAME,v==1 ? "px1-a" : "px1-b")==0,"set-view"); }
static Info info(int fd) { Info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }
static bool asleep(int tid) {
 char path[64],text[512]; std::snprintf(path,sizeof(path),"/proc/%d/stat",tid);
 FILE *f=std::fopen(path,"r"); if (!f) return false;
 const bool ok=std::fgets(text,sizeof(text),f); std::fclose(f);
 const char *p=ok ? std::strrchr(text,')') : nullptr;
 return p && p[1]==' ' && p[2]=='S';
}
static Info wait_reader(int fd,int tid) {
 const auto deadline=now()+2000000000ULL;
 while (now()<deadline) {
  auto i=info(fd);
  if (i.entries==1 && !i.interrupts && i.active==1 && i.waiters==1 && i.registered && asleep(tid)) return i;
  usleep(1000);
 }
 fail("reader-not-asleep");
}
int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1exitpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned fatal=0;fatal<=1;fatal++)
 for (unsigned alias=0;alias<=1;alias++) for (unsigned repeat=0;repeat<3;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create");
  int reports[2],go[2]; require(!pipe(reports) && !pipe(go),"control-pipes");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(object.writer); close(control); close(reports[0]); close(go[1]);
   std::thread reader([&] {
    view(3-creator); Ready ready{int32_t(syscall(SYS_gettid)),info(object.reader).view};
    require(write(reports[1],&ready,sizeof(ready))==sizeof(ready),"ready-write");
    char byte; const auto n=read(object.reader,&byte,1);
    // Neither group exit nor SIGKILL should deliver this read to user space.
    require(write(reports[1],&n,sizeof(n))==sizeof(n),"unexpected-return-report");
    syscall(SYS_exit_group,99);
   });
   char byte; require(read(go[0],&byte,1)==1,"exit-command");
   syscall(SYS_exit_group,17);
   _exit(98);
  }
  close(reports[1]); close(go[0]);
  if (!alias) close(object.reader);
  Ready ready{}; pollfd p{reports[0],POLLIN,0};
  require(poll(&p,1,2000)==1 && (p.revents&POLLIN),"ready-timeout");
  require(read(reports[0],&ready,sizeof(ready))==sizeof(ready),"ready-read");
  const auto initial=wait_reader(object.writer,ready.tid);
  const auto start=now(); char byte=0;
  if (fatal) require(kill(child,SIGKILL)==0,"kill");
  else require(write(go[1],&byte,1)==1,"exit-release");
  int status=0; pid_t reaped;
  do { reaped=waitpid(child,&status,0); } while (reaped<0 && errno==EINTR);
  const auto reaped_at=now(); require(reaped==child,"waitpid");
  const auto after=info(object.writer);
  char unexpected[16]; const auto report_bytes=read(reports[0],unexpected,sizeof(unexpected));
  require(report_bytes==0,"read-returned-to-user");
  require(fatal ? WIFSIGNALED(status) && WTERMSIG(status)==SIGKILL :
                 WIFEXITED(status) && WEXITSTATUS(status)==17,"exit-status");
  require(ready.view==creator && initial.view==creator && initial.readers==1 && initial.writers==1 &&
          after.entries==1 && after.interrupts==1 && after.last_interrupt==-512 &&
          !after.active && !after.waiters && !after.registered && after.readers==alias &&
          !after.queued && after.writers==1,"exit-cleanup");
  const auto alias_start=now(); if (alias) close(object.reader);
  const auto alias_ns=alias ? now()-alias_start : 0;
  const auto released=info(object.writer);
  require(!released.readers && !released.release_waiters && !released.release_registered &&
          !released.release_active,"reader-release-clean");
  close(object.writer); close(reports[0]); close(go[1]);
  std::printf("PX1_ROW index=%u object_view=%u fatal_signal=%u parent_alias=%u reader_task_view=%u reader_tid=%d initial_entries=%u initial_readers=%u initial_writers=%u initial_waiters=%u initial_registered=%u initial_active=%u exit_status=%d trigger_to_reap_ns=%llu after_entries=%u after_interrupts=%u last_interrupt=%d after_readers=%u after_waiters=%u after_registered=%u after_active=%u after_writers=%u report_bytes=%lld alias_close_ns=%llu final_readers=%u release_waiters=%u release_registered=%u release_active=%u\n",
   index,creator,fatal,alias,3-creator,ready.tid,initial.entries,initial.readers,initial.writers,
   initial.waiters,initial.registered,initial.active,status,(unsigned long long)(reaped_at-start),
   after.entries,after.interrupts,after.last_interrupt,after.readers,after.waiters,after.registered,
   after.active,after.writers,(long long)report_bytes,(unsigned long long)alias_ns,released.readers,
   released.release_waiters,released.release_registered,released.release_active);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
