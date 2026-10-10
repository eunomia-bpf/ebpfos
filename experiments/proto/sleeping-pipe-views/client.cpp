#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <fcntl.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info { uint32_t view, queued, writers, waiters, registered; };
struct Report { int64_t rc; uint64_t ended; uint32_t bad, view; };
static uint64_t now() {
 return std::chrono::duration_cast<std::chrono::nanoseconds>(
  std::chrono::steady_clock::now().time_since_epoch()).count();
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
static Info wait_reader(int fd,pid_t pid) {
 const auto deadline=now()+2000000000ULL;
 while (now()<deadline) {
  auto i=info(fd);
  if (i.waiters==1 && i.registered && asleep(pid)) return i;
  usleep(1000);
 }
 fail("reader-not-asleep");
}
static Report receive(int fd) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,2000)==1 && (p.revents&POLLIN),"reader-report-timeout");
 Report r{}; require(read(fd,&r,sizeof(r))==sizeof(r),"reader-report"); return r;
}
int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1sleepipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create-old");
  const int alias=dup(object.writer); require(alias>=0,"dup-writer");
  char payload[32]; for (unsigned j=0;j<sizeof(payload);j++) payload[j]=char((index*17+j)%251);
  int reports[2]; require(pipe(reports)==0,"report-pipe");
  const pid_t child=fork(); require(child>=0,"fork");
  if (!child) {
   close(reports[0]); close(control); close(object.writer); close(alias);
   view(3-creator);
   const auto binding=info(object.reader);
   char data[32]; const auto n=read(object.reader,data,sizeof(data));
   Report first{n,now(),uint32_t(n!=32 || std::memcmp(data,payload,n==32 ? 32 : 0)),binding.view};
   require(write(reports[1],&first,sizeof(first))==sizeof(first),"data-report");
   const auto eof=read(object.reader,data,sizeof(data));
   Report last{eof,now(),uint32_t(eof!=0),info(object.reader).view};
   require(write(reports[1],&last,sizeof(last))==sizeof(last),"eof-report");
   close(object.reader); close(reports[1]); _exit(first.bad || last.bad ? 1 : 0);
  }
  close(reports[1]); close(object.reader);
  auto start=now(); const auto initial=wait_reader(alias,child); const auto first_wait=now()-start;
  view(3-creator); Pair fresh{}; require(ioctl(control,CREATE,&fresh)==0,"create-new");
  const auto new_binding=info(fresh.reader);
  char check[32];
  require(write(fresh.writer,payload,sizeof(payload))==32 && read(fresh.reader,check,sizeof(check))==32 &&
          !std::memcmp(check,payload,32),"fresh-roundtrip");
  close(fresh.writer); close(fresh.reader);
  const auto retained=info(alias);
  const auto write_start=now(); require(write(object.writer,payload,sizeof(payload))==32,"wake-write");
  const auto data=receive(reports[0]);
  start=now(); const auto eof_wait=wait_reader(alias,child); const auto second_wait=now()-start;
  close(object.writer); const auto after_alias=info(alias);
  pollfd p{reports[0],POLLIN,0}; start=now(); const int premature=poll(&p,1,30); const auto quiet=now()-start;
  require(premature==0,"premature-eof");
  const auto final_close=now(); close(alias); const auto eof=receive(reports[0]);
  int status=0; require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-exit");
  close(reports[0]);
  require(initial.view==creator && initial.writers==1 && initial.queued==0 &&
          retained.view==creator && new_binding.view==3-creator && data.view==creator && eof.view==creator &&
          data.rc==32 && !data.bad && eof.rc==0 && !eof.bad && after_alias.writers==1 &&
          after_alias.waiters==1 && after_alias.registered && after_alias.queued==0,"case-verdict");
  std::printf("PX1_ROW index=%u creator_view=%u reader_task_view=%u changed_view=%u retained_view=%u new_view=%u initial_waiters=%u initial_writers=%u eof_waiters=%u after_alias_writers=%u eof_before_last_close=%d quiet_ns=%llu payload_bytes=%lld payload_bad=%u write_to_read_ns=%llu last_close_to_eof_ns=%llu first_wait_ns=%llu second_wait_ns=%llu reader_pid=%d child_status=%d eof_rc=%lld\n",
   index,creator,3-creator,3-creator,retained.view,new_binding.view,initial.waiters,initial.writers,
   eof_wait.waiters,after_alias.writers,premature,(unsigned long long)quiet,(long long)data.rc,data.bad,
   (unsigned long long)(data.ended-write_start),(unsigned long long)(eof.ended-final_close),
   (unsigned long long)first_wait,(unsigned long long)second_wait,child,status,(long long)eof.rc);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index);
 return 0;
}
