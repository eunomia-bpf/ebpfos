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
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcycleretained",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned kept=0;kept<2;kept++)
 for (unsigned last=0;last<2;last++) for (unsigned repeat=0;repeat<4;repeat++,index++) {
  Pair objects[2]{}; int sockets[2][2];
  for (unsigned i=0;i<2;i++) {
   view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create");
   require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets[i])==0,"cycle-socketpair");
  }
  const int kept_fd=fcntl(objects[kept].reader,F_DUPFD_CLOEXEC,0); require(kept_fd>=0,"retain-reader-copy");
  const int kept_flags=fcntl(kept_fd,F_GETFD); const unsigned kept_view=info(kept_fd).view;
  require(kept_flags==FD_CLOEXEC && kept_view==(kept ? 3-first : first),"retained-original-reader");
  for (unsigned i=0;i<2;i++) {
   const int files[]={sockets[1-i][1],objects[i].reader}; send_files(sockets[i][0],char(index*2+i),files,2);
  }
  for (unsigned i=0;i<2;i++) {
   require(close(objects[i].reader)==0,"source-reader-close"); errno=0;
   require(fcntl(objects[i].reader,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
   require(close(sockets[i][0])==0,"sender-close");
  }
  view(3-kept_view); require(close(sockets[1-last][1])==0,"first-receiver-close");
  const auto root_before=gc_info(control); const auto root_trigger_ns=trigger();
  const auto root_wait_ns=wait_gc(control,root_before.finished);
  const auto root_start=now(); require(usleep(30000)==0,"hold-rooted-cycle"); const auto root_hold_ns=now()-root_start;
  const Info root[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: root) idle_alive(i);
  const auto root_after=gc_info(control); require(root_after.finished>root_before.finished,"rooted-collector-return");
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   idle_alive(after_collect[kept]);
   if (observed_gc.finished>before_collect.finished && after_collect[1-kept].readers) return_with_peer_alive=1;
   if (!after_collect[1-kept].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished);
  const auto after_gc=gc_info(control);
  const int after_collect_flags=fcntl(kept_fd,F_GETFD); const auto after_collect_view=info(kept_fd).view;
  require(after_collect_flags==FD_CLOEXEC && after_collect_view==kept_view,"retained-method-after-collection");
  char expected[32],data[32]; for (unsigned j=0;j<32;j++) expected[j]=char((index*17+j)%201);
  require(write(objects[kept].writer,expected,32)==32,"write-retained-object");
  const auto read_start=now(); const auto data_bytes=read(kept_fd,data,32); const auto read_ns=now()-read_start;
  const unsigned data_bad=data_bytes!=32 || std::memcmp(data,expected,data_bytes==32 ? 32 : 0);
  require(data_bytes==32 && !data_bad,"retained-payload");
  const Info after_read[2]={info(objects[0].writer),info(objects[1].writer)};
  const auto hold_start=now(); require(usleep(30000)==0,"hold-retained-reader"); const auto hold_ns=now()-hold_start;
  const Info held[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(after_read[i].readers==unsigned(i==kept) && held[i].readers==unsigned(i==kept) &&
           held[i].entries==unsigned(i==kept) && !held[i].active && !held[i].waiters && !held[i].registered && !held[i].interrupts,"only-retained-reader-alive");
  }
  const auto kept_close_start=now(); require(close(kept_fd)==0,"last-retained-close"); const auto kept_close_ns=now()-kept_close_start;
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && final[i].entries==unsigned(i==kept) && !final[i].active && !final[i].waiters &&
           !final[i].registered && !final[i].interrupts && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active,"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u kept_index=%u last_receiver=%u task_view=%u kept_view=%u kept_fd=%d kept_flags=%d root_trigger_ns=%llu root_return_wait_ns=%llu root_gc_returns=%llu root_hold_ns=%llu root_first_readers=%u root_second_readers=%u last_close_ns=%llu collect_trigger_ns=%llu collect_observed_ns=%llu collect_polls=%u return_observed_with_peer_alive=%u collect_return_wait_ns=%llu collector_returns=%llu collector_total_ns=%llu collector_last_ns=%llu collector_missed=%u after_collect_first_readers=%u after_collect_second_readers=%u after_collect_first_entries=%u after_collect_second_entries=%u after_collect_kept_flags=%d after_collect_kept_view=%u data_bytes=%lld data_bad=%u read_ns=%llu after_read_first_readers=%u after_read_second_readers=%u hold_ns=%llu held_first_readers=%u held_second_readers=%u held_first_entries=%u held_second_entries=%u kept_close_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,kept,last,3-kept_view,kept_view,kept_fd,kept_flags,(unsigned long long)root_trigger_ns,
   (unsigned long long)root_wait_ns,(unsigned long long)(root_after.finished-root_before.finished),(unsigned long long)root_hold_ns,
   root[0].readers,root[1].readers,(unsigned long long)last_close_ns,(unsigned long long)collect_trigger_ns,
   (unsigned long long)collect_observed_ns,collect_polls,return_with_peer_alive,(unsigned long long)collect_return_wait_ns,
   (unsigned long long)(after_gc.finished-before_collect.finished),(unsigned long long)(after_gc.total_ns-before_collect.total_ns),
   (unsigned long long)after_gc.last_ns,after_gc.missed,after_collect[0].readers,after_collect[1].readers,
   after_collect[0].entries,after_collect[1].entries,after_collect_flags,after_collect_view,(long long)data_bytes,data_bad,
   (unsigned long long)read_ns,after_read[0].readers,after_read[1].readers,(unsigned long long)hold_ns,held[0].readers,held[1].readers,
   held[0].entries,held[1].entries,(unsigned long long)kept_close_ns,final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
