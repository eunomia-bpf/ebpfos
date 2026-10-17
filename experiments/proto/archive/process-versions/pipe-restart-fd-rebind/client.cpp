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
struct Report { int64_t rc; uint64_t ended; uint32_t bad, view; };
struct Ack { uint64_t start, end; int32_t rc, error; };
static int ack_fd=-1, target_fd=-1, source_fd=-1, replace_fd=0;
static uint64_t now() {
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
}
static void handler(int) {
 const int saved=errno;
 Ack ack{now(),0,-1,0};
 if (replace_fd) {
  ack.rc=dup2(source_fd,target_fd);
  if (ack.rc<0) ack.error=errno;
 }
 ack.end=now();
 const auto rc=write(ack_fd,&ack,sizeof(ack)); (void)rc;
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
static uint64_t quiet(int fd) {
 pollfd p{fd,POLLIN,0}; const auto start=now();
 require(poll(&p,1,30)==0,"unselected-object-completed-read"); return now()-start;
}
int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1rebindpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned rebind=0;rebind<=1;rebind++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair old{}; require(ioctl(control,CREATE,&old)==0,"create-old");
  view(3-creator); Pair replacement{}; require(ioctl(control,CREATE,&replacement)==0,"create-replacement");
  const Pair selected=rebind ? replacement : old, unselected=rebind ? old : replacement;
  char old_bytes[32],new_bytes[32];
  for (unsigned j=0;j<32;j++) { old_bytes[j]=char((index*17+j)%101); new_bytes[j]=char(128+(index*17+j)%101); }
  const char *expected=rebind ? new_bytes : old_bytes, *unused=rebind ? old_bytes : new_bytes;
  int reports[2],acks[2]; require(!pipe(reports) && !pipe(acks),"control-pipes");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(reports[0]); close(acks[0]); close(control); close(old.writer); close(replacement.writer);
   view(3-creator); ack_fd=acks[1]; target_fd=old.reader; source_fd=replacement.reader; replace_fd=rebind;
   struct sigaction action{}; action.sa_handler=handler; action.sa_flags=SA_RESTART;
   sigemptyset(&action.sa_mask); require(sigaction(SIGUSR1,&action,nullptr)==0,"sigaction");
   char data[32]; const auto n=read(old.reader,data,sizeof(data));
   Report first{n,now(),uint32_t(n!=32 || std::memcmp(data,expected,n==32 ? 32 : 0)),info(old.reader).view}; report(reports[1],first);
   const auto eof=read(old.reader,data,sizeof(data));
   Report last{eof,now(),uint32_t(eof!=0),info(old.reader).view}; report(reports[1],last);
   close(old.reader); close(replacement.reader); close(reports[1]); close(acks[1]); _exit(first.bad || last.bad ? 1 : 0);
  }
  close(reports[1]); close(acks[1]);
  const auto initial=wait_reader(old.writer,child,1,0);
  const auto signal_start=now(); require(kill(child,SIGUSR1)==0,"send-signal");
  Ack ack{}; receive_bytes(acks[0],&ack,sizeof(ack));
  require(!ack.error && ack.rc==(rebind ? old.reader : -1),"dup2-verdict");
  const auto rewait=wait_reader(selected.writer,child,rebind ? 1 : 2,rebind ? 0 : 1);
  const auto rewait_ns=now()-signal_start;
  const auto old_after=info(old.writer), new_after=info(replacement.writer);
  require(old_after.entries==2-rebind && old_after.interrupts==1 && old_after.last_interrupt==-512 &&
          old_after.waiters==1-rebind && old_after.registered==1-rebind && new_after.entries==rebind &&
          new_after.interrupts==0 && new_after.waiters==rebind && new_after.registered==rebind,"lookup-verdict");
  require(write(unselected.writer,unused,32)==32,"unselected-write");
  const auto unused_state=info(unselected.writer);
  const auto wrong_write_quiet=quiet(reports[0]);
  const auto write_start=now(); require(write(selected.writer,expected,32)==32,"selected-write"); const auto data=receive(reports[0]);
  const auto eof_wait=wait_reader(selected.writer,child,rebind ? 2 : 3,rebind ? 0 : 1);
  close(unselected.writer); const auto wrong_close_quiet=quiet(reports[0]);
  const auto close_start=now(); close(selected.writer); const auto eof=receive(reports[0]);
  int status=0; require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-exit");
  char drained[32]; const auto drain=read(unselected.reader,drained,32);
  const unsigned drain_bad=drain!=32 || std::memcmp(drained,unused,drain==32 ? 32 : 0);
  const auto final_old=info(old.reader), final_new=info(replacement.reader);
  close(old.reader); close(replacement.reader); close(reports[0]); close(acks[0]);
  require(initial.view==creator && rewait.view==(rebind ? 3-creator : creator) &&
          unused_state.queued==32 && !unused_state.waiters && data.rc==32 && !data.bad && data.view==rewait.view &&
          eof.rc==0 && !eof.bad && eof.view==rewait.view && drain==32 && !drain_bad &&
          !final_old.waiters && !final_old.registered && !final_new.waiters && !final_new.registered,"case-verdict");
  std::printf("PX1_ROW index=%u old_view=%u rebind=%u replacement_view=%u reader_task_view=%u target_fd=%d source_fd=%d dup_rc=%d dup_error=%d dup_ns=%llu signal_to_handler_ns=%llu signal_to_rewait_ns=%llu old_entries_after=%u old_interrupts=%u old_interrupt_rc=%d old_waiters_after=%u new_entries_after=%u new_interrupts=%u new_waiters_after=%u returned_view=%u unselected_queued=%u wrong_write_quiet_ns=%llu selected_entries_eof=%u wrong_close_quiet_ns=%llu payload_bytes=%lld payload_bad=%u write_to_read_ns=%llu close_to_eof_ns=%llu drain_bytes=%lld drain_bad=%u final_old_waiters=%u final_new_waiters=%u child_status=%d eof_rc=%lld\n",
   index,creator,rebind,3-creator,3-creator,old.reader,replacement.reader,ack.rc,ack.error,
   (unsigned long long)(rebind ? ack.end-ack.start : 0),(unsigned long long)(ack.start-signal_start),(unsigned long long)rewait_ns,
   old_after.entries,old_after.interrupts,old_after.last_interrupt,old_after.waiters,new_after.entries,new_after.interrupts,new_after.waiters,
   data.view,unused_state.queued,(unsigned long long)wrong_write_quiet,eof_wait.entries,(unsigned long long)wrong_close_quiet,
   (long long)data.rc,data.bad,(unsigned long long)(data.ended-write_start),(unsigned long long)(eof.ended-close_start),
   (long long)drain,drain_bad,final_old.waiters,final_new.waiters,status,(long long)eof.rc);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index);
 return 0;
}
