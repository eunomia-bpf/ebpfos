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
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info { uint32_t view, queued, writers, waiters, registered, entries, interrupts; int32_t last_interrupt; uint32_t readers; };
struct Ready { int32_t tid; uint32_t view; };
struct Report { int64_t rc; uint64_t ended, elapsed; uint32_t bad, fd_view; };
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
static Info wait_reader(int fd,int tid,unsigned entries) {
 const auto deadline=now()+2000000000ULL;
 while (now()<deadline) {
  auto i=info(fd);
  if (i.entries==entries && !i.interrupts && i.waiters==1 && i.registered && asleep(tid)) return i;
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
 require(poll(&p,1,30)==0,"wrong-object-completed-read"); return now()-start;
}
int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1inflightpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned rebind=0;rebind<=1;rebind++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair old{}; require(ioctl(control,CREATE,&old)==0,"create-old");
  view(3-creator); Pair replacement{}; require(ioctl(control,CREATE,&replacement)==0,"create-new");
  const Pair selected=rebind ? replacement : old, unselected=rebind ? old : replacement;
  char first_bytes[32],new_bytes[32],second_old[32];
  for (unsigned j=0;j<32;j++) {
   first_bytes[j]=char((index*17+j)%101); new_bytes[j]=char(128+(index*17+j)%101); second_old[j]=char(101+j%20);
  }
  const char *second_expected=rebind ? new_bytes : second_old;
  int reports[2],go[2]; require(!pipe(reports) && !pipe(go),"control-pipes");
  std::thread reader([&] {
   view(3-creator); Ready ready{int32_t(syscall(SYS_gettid)),info(old.reader).view};
   require(write(reports[1],&ready,sizeof(ready))==sizeof(ready),"ready-write");
   char data[32]; auto start=now(); auto n=read(old.reader,data,32); auto end=now();
   report(reports[1],Report{n,end,end-start,uint32_t(n!=32 || std::memcmp(data,first_bytes,n==32 ? 32 : 0)),info(old.reader).view});
   char byte=0; require(read(go[0],&byte,1)==1,"second-entry-gate");
   start=now(); n=read(old.reader,data,32); end=now();
   report(reports[1],Report{n,end,end-start,uint32_t(n!=32 || std::memcmp(data,second_expected,n==32 ? 32 : 0)),info(old.reader).view});
   const auto eof=read(old.reader,data,32); end=now();
   report(reports[1],Report{eof,end,0,uint32_t(eof!=0),info(old.reader).view});
  });
  Ready ready{}; receive_bytes(reports[0],&ready,sizeof(ready));
  const auto initial=wait_reader(old.writer,ready.tid,1);
  const auto dup_start=now(); const int dup_rc=rebind ? dup2(replacement.reader,old.reader) : -1;
  const auto dup_ns=rebind ? now()-dup_start : 0;
  require(dup_rc==(rebind ? old.reader : -1),"dup2");
  const auto old_held=info(old.writer), new_held=info(replacement.writer), fd_after=info(old.reader);
  require(old_held.entries==1 && old_held.readers==1 && old_held.waiters==1 && old_held.registered &&
          !old_held.interrupts && !new_held.entries && !new_held.waiters,"entered-read-retained");
  require(write(replacement.writer,new_bytes,32)==32,"new-object-prefill");
  const auto before_first_quiet=quiet(reports[0]);
  const auto wake_start=now(); require(write(old.writer,first_bytes,32)==32,"old-object-wake");
  const auto first=receive(reports[0]);
  const auto old_after=info(old.writer), new_after=info(replacement.writer);
  require(old_after.entries==1 && old_after.readers==1-rebind && !old_after.waiters && !old_after.registered &&
          !old_after.interrupts && !new_after.entries && new_after.queued==32,"old-file-release");
  if (!rebind) require(write(old.writer,second_old,32)==32,"control-second-payload");
  char byte=0; require(write(go[1],&byte,1)==1,"second-entry-release"); const auto second=receive(reports[0]);
  const auto eof_wait=wait_reader(selected.writer,ready.tid,rebind ? 2 : 3);
  const auto old_eof=info(old.writer), new_eof=info(replacement.writer);
  close(unselected.writer); const auto before_eof_quiet=quiet(reports[0]);
  const auto close_start=now(); close(selected.writer); const auto eof=receive(reports[0]);
  reader.join();
  int64_t drain=0; unsigned drain_bad=0;
  if (!rebind) {
   char data[32]; drain=read(replacement.reader,data,32); drain_bad=drain!=32 || std::memcmp(data,new_bytes,drain==32 ? 32 : 0);
  }
  require(ready.view==creator && initial.view==creator && fd_after.view==(rebind ? 3-creator : creator) &&
          first.rc==32 && !first.bad && first.fd_view==fd_after.view && second.rc==32 && !second.bad && second.fd_view==fd_after.view &&
          eof.rc==0 && !eof.bad && eof.fd_view==fd_after.view && old_eof.entries==3-2*rebind && new_eof.entries==2*rebind &&
          !old_eof.interrupts && !new_eof.interrupts && !drain_bad,"case-verdict");
  close(old.reader); close(replacement.reader); close(reports[0]); close(reports[1]); close(go[0]); close(go[1]);
  std::printf("PX1_ROW index=%u old_view=%u rebind=%u new_view=%u reader_task_view=%u reader_tid=%d target_fd=%d source_fd=%d dup_rc=%d dup_ns=%llu fd_view_after_dup=%u old_held_entries=%u old_held_readers=%u old_held_waiters=%u new_held_entries=%u before_first_quiet_ns=%llu first_bytes=%lld first_bad=%u first_fd_view_after=%u old_readers_after_first=%u old_entries_after_first=%u new_queued_after_first=%u new_entries_after_first=%u old_write_to_first_ns=%llu second_bytes=%lld second_bad=%u second_fd_view=%u second_read_ns=%llu old_entries_eof=%u new_entries_eof=%u selected_waiters_eof=%u before_eof_quiet_ns=%llu close_to_eof_ns=%llu old_interrupts=%u new_interrupts=%u drain_bytes=%lld drain_bad=%u eof_rc=%lld\n",
   index,creator,rebind,3-creator,3-creator,ready.tid,old.reader,replacement.reader,dup_rc,(unsigned long long)dup_ns,fd_after.view,
   old_held.entries,old_held.readers,old_held.waiters,new_held.entries,(unsigned long long)before_first_quiet,
   (long long)first.rc,first.bad,first.fd_view,old_after.readers,old_after.entries,new_after.queued,new_after.entries,
   (unsigned long long)(first.ended-wake_start),(long long)second.rc,second.bad,second.fd_view,(unsigned long long)second.elapsed,
   old_eof.entries,new_eof.entries,eof_wait.waiters,(unsigned long long)before_eof_quiet,(unsigned long long)(eof.ended-close_start),
   old_eof.interrupts,new_eof.interrupts,(long long)drain,drain_bad,(long long)eof.rc);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
