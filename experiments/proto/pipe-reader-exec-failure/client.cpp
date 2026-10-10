#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <thread>
#include <fcntl.h>
#include <poll.h>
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
struct Message {
 uint32_t stage; int32_t tid, rc, error, fd_flags; uint32_t view;
 int64_t bytes; uint32_t bad; uint64_t ended, elapsed;
};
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
static void send(int fd,const Message &m) { require(write(fd,&m,sizeof(m))==sizeof(m),"message-write"); }
static Message receive(int fd,unsigned stage) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,2000)==1 && (p.revents&POLLIN),"message-timeout");
 Message m{}; require(read(fd,&m,sizeof(m))==sizeof(m) && m.stage==stage,"message-stage"); return m;
}
static void gate(int fd) { char b=0; require(read(fd,&b,1)==1,"gate-read"); }
static void release_gate(int fd) { char b=0; require(write(fd,&b,1)==1,"gate-write"); }
static uint64_t quiet(int fd) {
 pollfd p{fd,POLLIN,0}; const auto start=now();
 require(poll(&p,1,30)==0,"failed-exec-completed-read"); return now()-start;
}
static void payload(char *data,unsigned index) { for (unsigned j=0;j<32;j++) data[j]=char((index*17+j)%201); }

int main() {
 setbuf(stdout,nullptr);
 char absent[]="/px1-exec-missing", invalid[]="/px1-exec-invalid";
 require(access(absent,F_OK)==-1 && errno==ENOENT,"missing-path");
 const int invalid_fd=open(invalid,O_WRONLY|O_CREAT|O_EXCL,0700); require(invalid_fd>=0,"invalid-file-create");
 const char text[]="PX1 unsupported executable format\n";
 require(write(invalid_fd,text,sizeof(text)-1)==sizeof(text)-1,"invalid-file-write");
 require(close(invalid_fd)==0,"invalid-file-close");
 const int control=open("/dev/px1execfailpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned format=0;format<=1;format++)
 for (unsigned cloexec=0;cloexec<=1;cloexec++) for (unsigned repeat=0;repeat<3;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create");
  int reports[2],go[2]; require(!pipe(reports) && !pipe(go),"control-pipes");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(object.writer); close(control); close(reports[0]); close(go[1]); view(3-creator);
   require(fcntl(object.reader,F_SETFD,cloexec ? FD_CLOEXEC : 0)==0,"reader-cloexec");
   std::thread reader([&] {
    view(3-creator); Message ready{}; ready.stage=1; ready.tid=syscall(SYS_gettid);
    ready.view=info(object.reader).view; ready.fd_flags=fcntl(object.reader,F_GETFD); send(reports[1],ready);
    char data[32],expected[32]; payload(expected,index);
    Message done{}; done.stage=3; done.tid=ready.tid;
    const auto start=now(); done.bytes=read(object.reader,data,32); done.ended=now(); done.elapsed=done.ended-start;
    done.bad=done.bytes!=32 || std::memcmp(data,expected,done.bytes==32 ? 32 : 0);
    done.view=info(object.reader).view;
    require(done.bytes==32 && !done.bad && done.view==creator,"original-read-payload"); send(reports[1],done);
   });
   gate(go[0]);
   char *path=format ? invalid : absent; char *args[]={path,nullptr};
   Message failed{}; failed.stage=2; failed.tid=syscall(SYS_gettid);
   const auto start=now(); failed.rc=execve(path,args,environ); failed.error=errno; failed.elapsed=now()-start;
   require(failed.rc==-1 && failed.error==(format ? ENOEXEC : ENOENT),"exec-error");
   failed.fd_flags=fcntl(object.reader,F_GETFD); failed.view=info(object.reader).view;
   require(failed.fd_flags==int(cloexec ? FD_CLOEXEC : 0) && failed.view==creator,"failed-exec-retained-fd");
   failed.ended=now(); send(reports[1],failed);
   reader.join();
   Message joined{}; joined.stage=4; joined.fd_flags=fcntl(object.reader,F_GETFD); joined.view=info(object.reader).view;
   send(reports[1],joined); gate(go[0]);
   Message closed{}; closed.stage=5; const auto close_start=now(); require(close(object.reader)==0,"reader-close");
   closed.elapsed=now()-close_start; send(reports[1],closed);
   gate(go[0]); close(reports[1]); close(go[0]); _exit(0);
  }
  close(reports[1]); close(go[0]); close(object.reader);
  const auto ready=receive(reports[0],1); const auto initial=wait_reader(object.writer,ready.tid);
  require(ready.view==creator && ready.fd_flags==int(cloexec ? FD_CLOEXEC : 0),"initial-reader");
  const auto trigger=now(); release_gate(go[1]); const auto failed=receive(reports[0],2);
  const auto retained=wait_reader(object.writer,ready.tid); const auto quiet_ns=quiet(reports[0]);
  const auto still_waiting=wait_reader(object.writer,ready.tid);
  char data[32]; payload(data,index); const auto wake_start=now(); require(write(object.writer,data,32)==32,"wake-original-reader");
  const auto done=receive(reports[0],3), joined=receive(reports[0],4); const auto after=info(object.writer);
  require(failed.tid==child && ready.tid==done.tid && failed.view==creator && joined.view==creator &&
          failed.fd_flags==ready.fd_flags && joined.fd_flags==ready.fd_flags && retained.readers==1 &&
          still_waiting.readers==1 && after.readers==1 && after.entries==1 && !after.interrupts &&
          !after.active && !after.waiters && !after.registered && !after.queued &&
          done.bytes==32 && !done.bad && done.view==creator,"failed-exec-original-call");
  release_gate(go[1]); const auto closed=receive(reports[0],5); const auto released=info(object.writer);
  require(!released.readers && !released.release_waiters && !released.release_registered &&
          !released.release_active,"reader-release-clean");
  release_gate(go[1]); int status=0; pid_t reaped;
  do { reaped=waitpid(child,&status,0); } while (reaped<0 && errno==EINTR);
  require(reaped==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"waitpid");
  char extra[16]; const auto report_bytes=read(reports[0],extra,sizeof(extra)); require(report_bytes==0,"extra-report");
  close(object.writer); close(reports[0]); close(go[1]);
  std::printf("PX1_ROW index=%u object_view=%u format_failure=%u cloexec=%u reader_task_view=%u reader_tid=%d done_tid=%d exec_tid=%d initial_fd_flags=%d initial_entries=%u initial_waiters=%u initial_registered=%u initial_active=%u exec_rc=%d exec_errno=%d exec_ns=%llu trigger_to_failure_report_ns=%llu failed_fd_flags=%d failed_fd_view=%u retained_entries=%u retained_interrupts=%u retained_readers=%u retained_waiters=%u retained_registered=%u retained_active=%u quiet_ns=%llu still_entries=%u still_waiters=%u still_registered=%u still_active=%u bytes_read=%lld payload_bad=%u read_fd_view=%u write_to_read_ns=%llu read_ns=%llu joined_fd_flags=%d joined_fd_view=%u after_entries=%u after_interrupts=%u after_readers=%u after_waiters=%u after_registered=%u after_active=%u reader_close_ns=%llu final_readers=%u release_waiters=%u release_registered=%u release_active=%u exit_status=%d extra_report_bytes=%lld\n",
   index,creator,format,cloexec,3-creator,ready.tid,done.tid,failed.tid,ready.fd_flags,initial.entries,
   initial.waiters,initial.registered,initial.active,failed.rc,failed.error,(unsigned long long)failed.elapsed,
   (unsigned long long)(failed.ended-trigger),failed.fd_flags,failed.view,retained.entries,retained.interrupts,
   retained.readers,retained.waiters,retained.registered,retained.active,(unsigned long long)quiet_ns,
   still_waiting.entries,still_waiting.waiters,still_waiting.registered,still_waiting.active,
   (long long)done.bytes,done.bad,done.view,(unsigned long long)(done.ended-wake_start),(unsigned long long)done.elapsed,
   joined.fd_flags,joined.view,after.entries,after.interrupts,after.readers,after.waiters,after.registered,after.active,
   (unsigned long long)closed.elapsed,released.readers,released.release_waiters,released.release_registered,
   released.release_active,status,(long long)report_bytes);
 }
 close(control); require(unlink(invalid)==0,"invalid-file-unlink");
 std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
