#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <csignal>
#include <fcntl.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info { uint32_t view, queued, writers, waiters, registered, entries, interrupts; int32_t last_interrupt; };
struct Report { int64_t rc; uint64_t ended; uint32_t kind, error, bad, view, signals; };
static int ack_fd=-1;
static volatile sig_atomic_t signal_seen=0;
static uint64_t now() {
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
}
static void handler(int) {
 const int saved=errno;
 signal_seen=1;
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 const uint64_t stamp=uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
 const auto rc=write(ack_fd,&stamp,sizeof(stamp)); (void)rc;
 errno=saved;
}
[[noreturn]] static void fail(const char *stage) {
 std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1);
}
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static void view(unsigned v) { require(prctl(PR_SET_NAME,v==1 ? "px1-a" : "px1-b")==0,"set-view"); }
static Info info(int fd) { Info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }
static bool asleep(pid_t pid) {
 char path[64],text[512]; std::snprintf(path,sizeof(path),"/proc/%d/stat",pid);
 FILE *f=std::fopen(path,"r"); if (!f) return false;
 const bool ok=std::fgets(text,sizeof(text),f); std::fclose(f);
 const char *p=ok ? std::strrchr(text,')') : nullptr;
 return p && p[1]==' ' && p[2]=='S';
}
static Info wait_reader(int fd,pid_t pid,unsigned entries,unsigned interrupts) {
 const auto deadline=now()+2000000000ULL;
 while (now()<deadline) {
  auto i=info(fd);
  if (i.entries==entries && i.interrupts==interrupts && i.waiters==1 && i.registered && asleep(pid)) return i;
  usleep(1000);
 }
 fail("reader-not-asleep");
}
static void receive_bytes(int fd,void *out,size_t len) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,2000)==1 && (p.revents&POLLIN),"report-timeout");
 require(read(fd,out,len)==ssize_t(len),"report-read");
}
static Report receive(int fd) { Report r{}; receive_bytes(fd,&r,sizeof(r)); return r; }
static void report(int fd,const Report &r) { require(write(fd,&r,sizeof(r))==sizeof(r),"report-write"); }
int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1signalpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned restart=0;restart<=1;restart++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create-old");
  char payload[32]; for (unsigned j=0;j<sizeof(payload);j++) payload[j]=char((index*17+j)%251);
  int reports[2],acks[2],go[2]; require(!pipe(reports) && !pipe(acks) && !pipe(go),"control-pipes");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(reports[0]); close(acks[0]); close(go[1]); close(control); close(object.writer);
   view(3-creator); ack_fd=acks[1]; signal_seen=0;
   struct sigaction action{}; action.sa_handler=handler; action.sa_flags=restart ? SA_RESTART : 0;
   sigemptyset(&action.sa_mask); require(sigaction(SIGUSR1,&action,nullptr)==0,"sigaction");
   char data[32]; errno=0; auto n=read(object.reader,data,sizeof(data)); const int error=errno;
   if (!restart) {
    report(reports[1],Report{n,now(),0,uint32_t(error),uint32_t(n!=-1 || error!=EINTR),info(object.reader).view,uint32_t(signal_seen)});
    char byte=0; require(read(go[0],&byte,1)==1,"retry-gate");
    n=read(object.reader,data,sizeof(data));
   }
   Report first{n,now(),1,0,uint32_t(n!=32 || std::memcmp(data,payload,n==32 ? 32 : 0)),info(object.reader).view,uint32_t(signal_seen)};
   report(reports[1],first);
   const auto eof=read(object.reader,data,sizeof(data));
   Report last{eof,now(),2,0,uint32_t(eof!=0),info(object.reader).view,uint32_t(signal_seen)};
   report(reports[1],last);
   close(object.reader); close(reports[1]); close(acks[1]); close(go[0]); _exit(first.bad || last.bad ? 1 : 0);
  }
  close(reports[1]); close(acks[1]); close(go[0]); close(object.reader);
  const auto initial=wait_reader(object.writer,child,1,0);
  view(3-creator); Pair fresh{}; require(ioctl(control,CREATE,&fresh)==0,"create-new");
  const auto new_binding=info(fresh.reader);
  char check[32]; require(write(fresh.writer,payload,32)==32 && read(fresh.reader,check,32)==32 && !std::memcmp(check,payload,32),"fresh-roundtrip");
  close(fresh.writer); close(fresh.reader);
  const auto signal_start=now(); require(kill(child,SIGUSR1)==0,"send-signal");
  uint64_t handler_stamp=0; receive_bytes(acks[0],&handler_stamp,sizeof(handler_stamp));
  uint64_t interrupt_ns=0; unsigned user_eintr=0; Info after_signal{};
  if (!restart) {
   const auto interrupted=receive(reports[0]);
   require(interrupted.kind==0 && !interrupted.bad && interrupted.rc==-1 && interrupted.error==EINTR && interrupted.signals==1 && interrupted.view==creator,"EINTR-verdict");
   interrupt_ns=interrupted.ended-signal_start; user_eintr=1;
   after_signal=info(object.writer);
   require(after_signal.waiters==0 && !after_signal.registered && after_signal.entries==1,"wait-cleanup");
   char byte=0; require(write(go[1],&byte,1)==1,"retry-release");
  }
  const auto rewait=wait_reader(object.writer,child,2,1);
  if (restart) after_signal=rewait;
  const auto rewait_ns=now()-signal_start;
  pollfd p{reports[0],POLLIN,0}; const auto quiet_start=now(); const int early=poll(&p,1,30); const auto quiet_ns=now()-quiet_start;
  require(early==0,"early-data-return");
  const auto write_start=now(); require(write(object.writer,payload,32)==32,"wake-write"); const auto data=receive(reports[0]);
  const auto eof_wait=wait_reader(object.writer,child,3,1);
  const auto close_start=now(); close(object.writer); const auto eof=receive(reports[0]);
  int status=0; require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-exit");
  close(reports[0]); close(acks[0]); close(go[1]);
  require(initial.view==creator && after_signal.view==creator && rewait.view==creator && eof_wait.view==creator && new_binding.view==3-creator &&
   after_signal.interrupts==1 && after_signal.last_interrupt==-512 && data.kind==1 && data.rc==32 && !data.bad && data.view==creator && data.signals==1 &&
   eof.kind==2 && eof.rc==0 && !eof.bad && eof.view==creator && eof.signals==1,"case-verdict");
  std::printf("PX1_ROW index=%u creator_view=%u restart=%u reader_view=%u changed_view=%u new_view=%u first_entries=%u after_signal_entries=%u after_signal_waiters=%u after_signal_registered=%u interrupted_waits=%u kernel_interrupt_rc=%d user_eintr=%u signal_count=%u early_data_returned=%d quiet_ns=%llu signal_to_handler_ns=%llu signal_to_interrupt_ns=%llu signal_to_rewait_ns=%llu data_entries=%u eof_entries=%u payload_bytes=%lld payload_bad=%u write_to_read_ns=%llu close_to_eof_ns=%llu child_status=%d eof_rc=%lld\n",
   index,creator,restart,data.view,3-creator,new_binding.view,initial.entries,after_signal.entries,after_signal.waiters,after_signal.registered,
   after_signal.interrupts,after_signal.last_interrupt,user_eintr,data.signals,early,(unsigned long long)quiet_ns,
   (unsigned long long)(handler_stamp-signal_start),(unsigned long long)interrupt_ns,(unsigned long long)rewait_ns,rewait.entries,eof_wait.entries,
   (long long)data.rc,data.bad,(unsigned long long)(data.ended-write_start),(unsigned long long)(eof.ended-close_start),status,(long long)eof.rc);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index);
 return 0;
}
