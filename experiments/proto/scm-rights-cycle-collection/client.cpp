#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info {
 uint32_t view, queued, writers, waiters, registered, entries, interrupts;
 int32_t last_interrupt;
 uint32_t readers, active, release_waiters, release_registered, release_active;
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

static void idle_alive(const Info &i) {
 require(i.readers==1 && !i.entries && !i.active && !i.queued && !i.waiters && !i.registered && !i.interrupts,"idle-reader-alive");
}

static void send_files(int socket,char tag,const int *fds,unsigned count) {
 alignas(cmsghdr) char ancillary[CMSG_SPACE(2*sizeof(int))]{};
 iovec bytes{&tag,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
 message.msg_control=ancillary; message.msg_controllen=CMSG_SPACE(count*sizeof(int));
 auto *cmsg=CMSG_FIRSTHDR(&message); require(cmsg,"send-cmsg");
 cmsg->cmsg_level=SOL_SOCKET; cmsg->cmsg_type=SCM_RIGHTS; cmsg->cmsg_len=CMSG_LEN(count*sizeof(int));
 std::memcpy(CMSG_DATA(cmsg),fds,count*sizeof(int)); require(sendmsg(socket,&message,0)==1,"sendmsg");
}

struct GcInfo { uint64_t started,finished,total_ns,last_ns; uint32_t missed,pad; };
static GcInfo gc_info(int fd) { GcInfo s{}; require(ioctl(fd,0x703,&s)==0,"gc-info"); require(!s.missed,"missed-gc-probe"); return s; }
static uint64_t trigger() {
 const auto start=now(); int sockets[2];
 require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets)==0,"trigger-socketpair");
 require(close(sockets[0])==0 && close(sockets[1])==0,"trigger-release"); return now()-start;
}
static uint64_t wait_gc(int fd,uint64_t finished) {
 const auto start=now();
 while (gc_info(fd).finished<=finished) {
  require(now()-start<1000000000ULL,"gc-return-timeout"); require(usleep(100)==0,"wait-gc-return");
 }
 return now()-start;
}

int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcycle",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned last=0;last<2;last++)
 for (unsigned policy=0;policy<2;policy++) for (unsigned repeat=0;repeat<4;repeat++,index++) {
  Pair objects[2]{}; int sockets[2][2];
  for (unsigned i=0;i<2;i++) {
   view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create");
   require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets[i])==0,"cycle-socketpair");
  }
  for (unsigned i=0;i<2;i++) {
   const int files[]={sockets[1-i][1],objects[i].reader}; send_files(sockets[i][0],char(index*2+i),files,2);
  }
  for (unsigned i=0;i<2;i++) {
   require(close(objects[i].reader)==0,"source-reader-close"); errno=0;
   require(fcntl(objects[i].reader,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
   require(close(sockets[i][0])==0,"sender-close");
  }
  view(3-first); require(close(sockets[1-last][1])==0,"first-receiver-close");
  const auto root_before=gc_info(control); const auto root_trigger_ns=trigger();
  const auto root_wait_ns=wait_gc(control,root_before.finished);
  const auto root_hold_start=now(); require(usleep(30000)==0,"hold-rooted-cycle"); const auto root_hold_ns=now()-root_hold_start;
  const Info root[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: root) idle_alive(i);
  const auto root_after=gc_info(control); require(root_after.finished>root_before.finished,"rooted-collector-completed");
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  const Info immediate[2]={info(objects[0].writer),info(objects[1].writer)};
  Info pretrigger[2]={immediate[0],immediate[1]}; unsigned quiet_polls=0;
  const uint64_t quiet_requested_ns=policy==0 ? 30000000ULL : 0;
  const auto quiet_start=now(); uint64_t spontaneous_ns=0;
  if (!pretrigger[0].readers && !pretrigger[1].readers) spontaneous_ns=now()-close_start;
  while (now()-quiet_start<quiet_requested_ns && (pretrigger[0].readers || pretrigger[1].readers)) {
   require(usleep(100)==0,"quiet-observation"); quiet_polls++;
   for (unsigned i=0;i<2;i++) pretrigger[i]=info(objects[i].writer);
   if (!pretrigger[0].readers && !pretrigger[1].readers) spontaneous_ns=now()-close_start;
  }
  const auto quiet_elapsed_ns=now()-quiet_start; const auto before_collect=gc_info(control);
  const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  Info final[2]={info(objects[0].writer),info(objects[1].writer)}; unsigned collect_polls=0;
  while (final[0].readers || final[1].readers) {
   require(now()-collect_start<1000000000ULL,"cycle-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
   for (unsigned i=0;i<2;i++) final[i]=info(objects[i].writer);
  }
  const auto collect_observed_ns=now()-collect_start;
  uint64_t collect_return_wait_ns=0;
  if (pretrigger[0].readers || pretrigger[1].readers) collect_return_wait_ns=wait_gc(control,before_collect.finished);
  const auto after_collect=gc_info(control);
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && !final[i].entries && !final[i].active && !final[i].waiters &&
           !final[i].registered && !final[i].interrupts && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active,"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u task_view=%u last_receiver=%u policy=%u root_trigger_ns=%llu root_gc_return_wait_ns=%llu root_gc_returns=%llu root_gc_last_ns=%llu root_hold_ns=%llu root_first_readers=%u root_second_readers=%u last_close_ns=%llu immediate_first_readers=%u immediate_second_readers=%u quiet_requested_ns=%llu quiet_elapsed_ns=%llu quiet_polls=%u pretrigger_first_readers=%u pretrigger_second_readers=%u spontaneous_release_observed_ns=%llu quiet_gc_returns=%llu collect_trigger_ns=%llu collect_observed_ns=%llu collect_polls=%u collect_return_wait_ns=%llu collector_returns=%llu collector_total_ns=%llu collector_last_ns=%llu collector_missed=%u final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,3-first,last,policy,(unsigned long long)root_trigger_ns,(unsigned long long)root_wait_ns,
   (unsigned long long)(root_after.finished-root_before.finished),(unsigned long long)root_after.last_ns,
   (unsigned long long)root_hold_ns,root[0].readers,root[1].readers,(unsigned long long)last_close_ns,
   immediate[0].readers,immediate[1].readers,(unsigned long long)quiet_requested_ns,(unsigned long long)quiet_elapsed_ns,
   quiet_polls,pretrigger[0].readers,pretrigger[1].readers,(unsigned long long)spontaneous_ns,
   (unsigned long long)(before_collect.finished-root_after.finished),(unsigned long long)collect_trigger_ns,
   (unsigned long long)collect_observed_ns,collect_polls,(unsigned long long)collect_return_wait_ns,
   (unsigned long long)(after_collect.finished-before_collect.finished),
   (unsigned long long)(after_collect.total_ns-before_collect.total_ns),(unsigned long long)after_collect.last_ns,
   after_collect.missed,final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
