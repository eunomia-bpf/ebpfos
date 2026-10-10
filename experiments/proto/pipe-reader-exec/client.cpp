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
 uint32_t stage; int32_t tid, fd_flags, fd_errno; uint32_t view;
 int64_t bytes; uint32_t bad; uint64_t ended, read_ns, close_ns;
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
static bool task_present(int tid) {
 char path[64]; std::snprintf(path,sizeof(path),"/proc/%d/stat",tid); return access(path,F_OK)==0;
}
static bool asleep(int tid) {
 char path[64],text[512]; std::snprintf(path,sizeof(path),"/proc/%d/stat",tid);
 FILE *f=std::fopen(path,"r"); if (!f) return false;
 const bool ok=std::fgets(text,sizeof(text),f); std::fclose(f);
 const char *p=ok ? std::strrchr(text,')') : nullptr;
 return p && p[1]==' ' && p[2]=='S';
}
static Info wait_reader(int fd,int tid,unsigned entries,unsigned interrupts) {
 const auto deadline=now()+2000000000ULL;
 while (now()<deadline) {
  auto i=info(fd);
  if (i.entries==entries && i.interrupts==interrupts && i.active==1 && i.waiters==1 && i.registered && asleep(tid)) return i;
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
static void payload(char *data,unsigned index) { for (unsigned j=0;j<32;j++) data[j]=char((index*17+j)%201); }

static int after_exec(char **argv) {
 const int reader=std::atoi(argv[2]), reports=std::atoi(argv[3]), go=std::atoi(argv[4]);
 const unsigned creator=std::atoi(argv[5]), cloexec=std::atoi(argv[6]), index=std::atoi(argv[7]);
 view(3-creator);
 Message ready{}; ready.stage=2; ready.tid=syscall(SYS_gettid);
 errno=0; ready.fd_flags=fcntl(reader,F_GETFD); ready.fd_errno=errno;
 require(cloexec ? ready.fd_flags==-1 && ready.fd_errno==EBADF : ready.fd_flags==0,"exec-fd-status");
 if (!cloexec) {
  const auto i=info(reader); ready.view=i.view;
  require(i.view==creator && i.entries==1 && i.interrupts==1 && i.last_interrupt==-512 &&
          i.readers==1 && !i.active && !i.waiters && !i.registered,"exec-retained-object");
 }
 ready.ended=now(); send(reports,ready);
 gate(go);
 Message done{}; done.stage=3; done.tid=ready.tid;
 if (!cloexec) {
  char data[32],expected[32]; payload(expected,index);
  const auto start=now(); done.bytes=read(reader,data,32); done.ended=now(); done.read_ns=done.ended-start;
  done.bad=done.bytes!=32 || std::memcmp(data,expected,done.bytes==32 ? 32 : 0);
  done.view=info(reader).view;
  require(done.bytes==32 && !done.bad && done.view==creator,"exec-read-payload");
  const auto close_start=now(); require(close(reader)==0,"exec-reader-close");
  done.close_ns=now()-close_start;
 }
 send(reports,done);
 gate(go); close(reports); close(go); return 0;
}

int main(int argc,char **argv) {
 setbuf(stdout,nullptr);
 if (argc==8 && !std::strcmp(argv[1],"--after-exec")) return after_exec(argv);
 require(argc==1,"arguments");
 const int control=open("/dev/px1execpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned cloexec=0;cloexec<=1;cloexec++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create");
  int reports[2],go[2]; require(!pipe(reports) && !pipe(go),"control-pipes");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(object.writer); close(control); close(reports[0]); close(go[1]);
   require(fcntl(object.reader,F_SETFD,cloexec ? FD_CLOEXEC : 0)==0,"reader-cloexec");
   char fdarg[16],reportarg[16],goarg[16],viewarg[16],flagarg[16],indexarg[16];
   std::snprintf(fdarg,sizeof(fdarg),"%d",object.reader);
   std::snprintf(reportarg,sizeof(reportarg),"%d",reports[1]);
   std::snprintf(goarg,sizeof(goarg),"%d",go[0]);
   std::snprintf(viewarg,sizeof(viewarg),"%u",creator);
   std::snprintf(flagarg,sizeof(flagarg),"%u",cloexec);
   std::snprintf(indexarg,sizeof(indexarg),"%u",index);
   char path[]="/client", mode[]="--after-exec";
   char *args[]={path,mode,fdarg,reportarg,goarg,viewarg,flagarg,indexarg,nullptr};
   std::thread reader([&] {
    view(3-creator); Message ready{}; ready.stage=1; ready.tid=syscall(SYS_gettid);
    ready.view=info(object.reader).view; ready.fd_flags=fcntl(object.reader,F_GETFD); send(reports[1],ready);
    char byte; Message unexpected{}; unexpected.stage=99; unexpected.bytes=read(object.reader,&byte,1);
    send(reports[1],unexpected); syscall(SYS_exit_group,99);
   });
   gate(go[0]); execve(path,args,environ); fail("execve");
  }
  close(reports[1]); close(go[0]); close(object.reader);
  const auto ready=receive(reports[0],1); const auto initial=wait_reader(object.writer,ready.tid,1,0);
  require(ready.view==creator && ready.fd_flags==int(cloexec ? FD_CLOEXEC : 0),"initial-reader");
  const auto start=now(); release_gate(go[1]); const auto image=receive(reports[0],2);
  const auto held=info(object.writer); const unsigned old_task_present=task_present(ready.tid);
  require(image.tid==child && !old_task_present && held.entries==1 && held.interrupts==1 &&
          held.last_interrupt==-512 && !held.active && !held.waiters && !held.registered &&
          held.readers==1-cloexec && held.writers==1 && !held.queued,"exec-unwound-reader");
  release_gate(go[1]); Info new_wait{}; uint64_t wake_start=0;
  if (!cloexec) {
   new_wait=wait_reader(object.writer,image.tid,2,1);
   char data[32]; payload(data,index); wake_start=now(); require(write(object.writer,data,32)==32,"wake-exec-reader");
  }
  const auto done=receive(reports[0],3); const auto released=info(object.writer);
  require(!released.readers && !released.active && !released.waiters && !released.registered &&
          !released.release_waiters && !released.release_registered && !released.release_active &&
          released.entries==2-cloexec && released.interrupts==1,"exec-reader-release-clean");
  release_gate(go[1]); int status=0; pid_t reaped;
  do { reaped=waitpid(child,&status,0); } while (reaped<0 && errno==EINTR);
  require(reaped==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"waitpid");
  char unexpected[16]; const auto extra=read(reports[0],unexpected,sizeof(unexpected)); require(extra==0,"extra-report");
  close(object.writer); close(reports[0]); close(go[1]);
  std::printf("PX1_ROW index=%u object_view=%u cloexec=%u reader_task_view=%u old_reader_tid=%d exec_tid=%d initial_fd_flags=%d initial_entries=%u initial_waiters=%u initial_registered=%u initial_active=%u trigger_to_image_ns=%llu image_fd_flags=%d image_fd_errno=%d image_fd_view=%u old_task_present=%u held_entries=%u held_interrupts=%u last_interrupt=%d held_readers=%u held_waiters=%u held_registered=%u held_active=%u held_writers=%u new_wait_entries=%u new_waiters=%u new_registered=%u new_active=%u bytes_read=%lld payload_bad=%u read_fd_view=%u write_to_read_ns=%llu read_ns=%llu reader_close_ns=%llu final_entries=%u final_readers=%u release_waiters=%u release_registered=%u release_active=%u exit_status=%d extra_report_bytes=%lld\n",
   index,creator,cloexec,3-creator,ready.tid,image.tid,ready.fd_flags,initial.entries,initial.waiters,
   initial.registered,initial.active,(unsigned long long)(image.ended-start),image.fd_flags,image.fd_errno,image.view,
   old_task_present,held.entries,held.interrupts,held.last_interrupt,held.readers,held.waiters,held.registered,
   held.active,held.writers,new_wait.entries,new_wait.waiters,new_wait.registered,new_wait.active,(long long)done.bytes,
   done.bad,done.view,(unsigned long long)(cloexec ? 0 : done.ended-wake_start),(unsigned long long)done.read_ns,(unsigned long long)done.close_ns,
   released.entries,released.readers,released.release_waiters,released.release_registered,released.release_active,
   status,(long long)extra);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
