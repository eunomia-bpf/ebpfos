#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <atomic>
#include <thread>
#include <signal.h>
#include <pthread.h>
#include <sys/syscall.h>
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

static volatile sig_atomic_t signals;
static void handle_signal(int) { signals++; }
static bool asleep(int tid) {
 char path[64],text[512]; std::snprintf(path,sizeof(path),"/proc/%d/stat",tid);
 FILE *f=std::fopen(path,"r"); if (!f) return false;
 const bool ok=std::fgets(text,sizeof(text),f); std::fclose(f);
 const char *p=ok ? std::strrchr(text,')') : nullptr;
 return p && p[1]==' ' && p[2]=='S';
}
static void sleeping(const Info &i) {
 require(i.readers==1 && i.entries==1 && i.active==1 && i.waiters==1 && i.registered &&
         !i.queued && !i.interrupts,"entered-reader-still-waiting");
}
static void wait_reader(int writer,const std::atomic<int> &tid) {
 const auto start=now();
 for (;;) {
  const auto i=info(writer); const int task=tid.load(std::memory_order_acquire);
  if (task && i.readers==1 && i.entries==1 && i.active==1 && i.waiters==1 && i.registered && asleep(task)) {
   sleeping(i); return;
  }
  require(now()-start<1000000000ULL,"initial-sleep-timeout"); require(usleep(100)==0,"wait-initial-reader");
 }
}

int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcyclesleep",O_RDWR); require(control>=0,"open-control");
 struct sigaction action{}; action.sa_handler=handle_signal; sigemptyset(&action.sa_mask);
 require(sigaction(SIGUSR1,&action,nullptr)==0,"signal-no-restart");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned selected=0;selected<2;selected++)
 for (unsigned last=0;last<2;last++) for (unsigned finish=0;finish<2;finish++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  Pair objects[2]{}; int sockets[2][2];
  for (unsigned i=0;i<2;i++) {
   view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create");
   require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets[i])==0,"cycle-socketpair");
  }
  for (unsigned i=0;i<2;i++) {
   const int files[]={sockets[1-i][1],objects[i].reader}; send_files(sockets[i][0],char(index*2+i),files,2);
  }
  const unsigned selected_view=selected ? 3-first : first;
  char expected[32],data[32]{}; for (unsigned j=0;j<32;j++) expected[j]=char((index*17+j)%201);
  std::atomic<int> tid{0}; std::atomic<bool> done{false};
  int64_t read_rc=0; int read_errno=0; uint64_t read_started=0,read_ended=0;
  signals=0;
  std::thread reader([&] {
   view(3-selected_view); tid.store(int(syscall(SYS_gettid)),std::memory_order_release);
   read_started=now(); errno=0; read_rc=read(objects[selected].reader,data,32); read_errno=errno; read_ended=now();
   done.store(true,std::memory_order_release);
  });
  wait_reader(objects[selected].writer,tid);
  for (unsigned i=0;i<2;i++) {
   require(close(objects[i].reader)==0,"source-reader-close"); errno=0;
   require(fcntl(objects[i].reader,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
   require(close(sockets[i][0])==0,"sender-close");
  }
  const auto closed=info(objects[selected].writer); sleeping(closed);
  view(3-selected_view); require(close(sockets[1-last][1])==0,"first-receiver-close");
  const auto root_before=gc_info(control); const auto root_trigger_ns=trigger();
  const auto root_wait_ns=wait_gc(control,root_before.finished);
  const auto root_start=now(); require(usleep(30000)==0,"hold-rooted-cycle"); const auto root_hold_ns=now()-root_start;
  const Info root[2]={info(objects[0].writer),info(objects[1].writer)};
  sleeping(root[selected]); idle_alive(root[1-selected]); require(!done.load(std::memory_order_acquire),"rooted-reader-completed");
  const auto root_after=gc_info(control);
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   sleeping(after_collect[selected]); require(!done.load(std::memory_order_acquire),"collection-completed-reader");
   if (observed_gc.finished>before_collect.finished && after_collect[1-selected].readers) return_with_peer_alive=1;
   if (!after_collect[1-selected].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished); const auto after_gc=gc_info(control);
  const auto hold_start=now(); require(usleep(30000)==0,"hold-sleeping-reader"); const auto hold_ns=now()-hold_start;
  const Info held[2]={info(objects[0].writer),info(objects[1].writer)};
  sleeping(held[selected]); require(!held[1-selected].readers && !done.load(std::memory_order_acquire),"only-entered-reader-alive");
  const auto wake_start=now();
  if (!finish) require(write(objects[selected].writer,expected,32)==32,"wake-with-original-data");
  else require(pthread_kill(reader.native_handle(),SIGUSR1)==0,"interrupt-original-reader");
  while (!done.load(std::memory_order_acquire)) {
   require(now()-wake_start<1000000000ULL,"read-return-timeout"); require(usleep(100)==0,"wait-read-return");
  }
  reader.join();
  const unsigned data_bad=finish ? 0 : unsigned(read_rc!=32 || std::memcmp(data,expected,read_rc==32 ? 32 : 0));
  require(finish ? (read_rc==-1 && read_errno==EINTR && signals==1) : (read_rc==32 && !read_errno && !data_bad && !signals),"read-result");
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && final[i].entries==unsigned(i==selected) && !final[i].active &&
           !final[i].waiters && !final[i].registered && final[i].interrupts==unsigned(i==selected && finish) &&
           final[i].last_interrupt==(i==selected && finish ? -512 : 0) && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active,"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u selected_index=%u last_receiver=%u finish=%u task_view=%u selected_view=%u reader_tid=%d closed_readers=%u closed_entries=%u closed_active=%u closed_waiters=%u closed_registered=%u root_trigger_ns=%llu root_return_wait_ns=%llu root_gc_returns=%llu root_hold_ns=%llu root_first_readers=%u root_second_readers=%u last_close_ns=%llu collect_trigger_ns=%llu collect_observed_ns=%llu collect_polls=%u return_observed_with_peer_alive=%u collect_return_wait_ns=%llu collector_returns=%llu collector_total_ns=%llu collector_last_ns=%llu collector_missed=%u after_collect_first_readers=%u after_collect_second_readers=%u after_collect_entries=%u after_collect_active=%u after_collect_waiters=%u after_collect_registered=%u hold_ns=%llu held_first_readers=%u held_second_readers=%u held_entries=%u held_active=%u held_waiters=%u held_registered=%u read_rc=%lld read_errno=%d signals=%d data_bad=%u read_elapsed_ns=%llu wake_to_return_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u final_interrupts=%u final_last_interrupt=%d\n",
   index,first,3-first,selected,last,finish,3-selected_view,selected_view,tid.load(),closed.readers,closed.entries,closed.active,closed.waiters,closed.registered,
   (unsigned long long)root_trigger_ns,(unsigned long long)root_wait_ns,(unsigned long long)(root_after.finished-root_before.finished),
   (unsigned long long)root_hold_ns,root[0].readers,root[1].readers,(unsigned long long)last_close_ns,(unsigned long long)collect_trigger_ns,
   (unsigned long long)collect_observed_ns,collect_polls,return_with_peer_alive,(unsigned long long)collect_return_wait_ns,
   (unsigned long long)(after_gc.finished-before_collect.finished),(unsigned long long)(after_gc.total_ns-before_collect.total_ns),
   (unsigned long long)after_gc.last_ns,after_gc.missed,after_collect[0].readers,after_collect[1].readers,after_collect[selected].entries,
   after_collect[selected].active,after_collect[selected].waiters,after_collect[selected].registered,(unsigned long long)hold_ns,
   held[0].readers,held[1].readers,held[selected].entries,held[selected].active,held[selected].waiters,held[selected].registered,
   (long long)read_rc,read_errno,int(signals),data_bad,(unsigned long long)(read_ended-read_started),(unsigned long long)(read_ended-wake_start),
   final[0].readers,final[1].readers,final[0].entries,final[1].entries,final[selected].interrupts,final[selected].last_interrupt);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
