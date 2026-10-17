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
static void sleeping(const Info &i,unsigned count,unsigned interrupted) {
 require(i.readers==1 && i.entries==2 && i.active==count && i.waiters==count && i.registered &&
         !i.queued && i.interrupts==interrupted && i.last_interrupt==(interrupted ? -512 : 0),"entered-readers-still-waiting");
}
static Info wait_readers(int writer,const std::atomic<int> *tids,unsigned count,unsigned interrupted,int remaining=-1) {
 const auto start=now();
 for (;;) {
  const auto i=info(writer);
  bool tasks=true;
  for (unsigned t=0;t<2;t++) if (remaining<0 || t==unsigned(remaining)) {
   const int tid=tids[t].load(std::memory_order_acquire); tasks &= tid>0 && asleep(tid);
  }
  if (i.readers==1 && i.entries==2 && i.active==count && i.waiters==count && i.registered && tasks) {
   sleeping(i,count,interrupted); return i;
  }
  require(now()-start<1000000000ULL,"sleep-state-timeout"); require(usleep(100)==0,"wait-sleep-state");
 }
}

int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcycletwo",O_RDWR); require(control>=0,"open-control");
 struct sigaction action{}; action.sa_handler=handle_signal; sigemptyset(&action.sa_mask);
 require(sigaction(SIGUSR1,&action,nullptr)==0,"signal-no-restart");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned selected=0;selected<2;selected++)
 for (unsigned last=0;last<2;last++) for (unsigned first_finish=0;first_finish<2;first_finish++)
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
  char expected[2][32],data[2][32]{};
  for (unsigned stage=0;stage<2;stage++) for (unsigned j=0;j<32;j++) expected[stage][j]=char((index*17+stage*83+j)%201);
  std::atomic<int> tids[2]{}; std::atomic<bool> done[2]{};
  int64_t rc[2]{}; int errors[2]{}; uint64_t started[2]{},ended[2]{};
  std::thread readers[2]; signals=0;
  for (unsigned t=0;t<2;t++) readers[t]=std::thread([&,t] {
   view(3-selected_view); tids[t].store(int(syscall(SYS_gettid)),std::memory_order_release);
   started[t]=now(); errno=0; rc[t]=read(objects[selected].reader,data[t],32); errors[t]=errno; ended[t]=now();
   done[t].store(true,std::memory_order_release);
  });
  const auto initial=wait_readers(objects[selected].writer,tids,2,0);
  for (unsigned i=0;i<2;i++) {
   require(close(objects[i].reader)==0,"source-reader-close"); errno=0;
   require(fcntl(objects[i].reader,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
   require(close(sockets[i][0])==0,"sender-close");
  }
  const auto closed=info(objects[selected].writer); sleeping(closed,2,0);
  view(3-selected_view); require(close(sockets[1-last][1])==0,"first-receiver-close");
  const auto root_before=gc_info(control); const auto root_trigger_ns=trigger();
  const auto root_wait_ns=wait_gc(control,root_before.finished);
  const auto root_start=now(); require(usleep(30000)==0,"hold-rooted-cycle"); const auto root_hold_ns=now()-root_start;
  const Info root[2]={info(objects[0].writer),info(objects[1].writer)};
  sleeping(root[selected],2,0); idle_alive(root[1-selected]);
  require(!done[0].load(std::memory_order_acquire) && !done[1].load(std::memory_order_acquire),"rooted-reader-completed");
  const auto root_after=gc_info(control);
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   sleeping(after_collect[selected],2,0);
   require(!done[0].load(std::memory_order_acquire) && !done[1].load(std::memory_order_acquire),"collection-completed-reader");
   if (observed_gc.finished>before_collect.finished && after_collect[1-selected].readers) return_with_peer_alive=1;
   if (!after_collect[1-selected].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished); const auto after_gc=gc_info(control);
  const auto hold_start=now(); require(usleep(30000)==0,"hold-two-readers"); const auto hold_ns=now()-hold_start;
  const auto held=info(objects[selected].writer); sleeping(held,2,0);
  const auto first_wake=now();
  if (!first_finish) require(write(objects[selected].writer,expected[0],32)==32,"first-data-wake");
  else require(pthread_kill(readers[repeat].native_handle(),SIGUSR1)==0,"first-signal-wake");
  while (!done[0].load(std::memory_order_acquire) && !done[1].load(std::memory_order_acquire)) {
   require(now()-first_wake<1000000000ULL,"first-return-timeout"); require(usleep(100)==0,"wait-first-return");
  }
  const unsigned winner=done[0].load(std::memory_order_acquire) ? 0 : 1, remaining=1-winner;
  require(!done[remaining].load(std::memory_order_acquire),"both-finished-on-first-wake"); readers[winner].join();
  unsigned first_bad=0;
  if (first_finish) require(winner==repeat && rc[winner]==-1 && errors[winner]==EINTR && signals==1,"first-interrupted-result");
  else {
   first_bad=rc[winner]!=32 || std::memcmp(data[winner],expected[0],rc[winner]==32 ? 32 : 0);
   require(rc[winner]==32 && !errors[winner] && !first_bad && !signals,"first-data-result");
  }
  const auto mid=wait_readers(objects[selected].writer,tids,1,first_finish,int(remaining));
  const auto mid_start=now(); require(usleep(30000)==0,"hold-remaining-reader"); const auto mid_hold_ns=now()-mid_start;
  const auto mid_held=info(objects[selected].writer); sleeping(mid_held,1,first_finish);
  require(!done[remaining].load(std::memory_order_acquire),"remaining-read-completed");
  const auto second_wake=now(); require(write(objects[selected].writer,expected[1],32)==32,"second-data-wake");
  while (!done[remaining].load(std::memory_order_acquire)) {
   require(now()-second_wake<1000000000ULL,"second-return-timeout"); require(usleep(100)==0,"wait-second-return");
  }
  readers[remaining].join();
  const unsigned second_bad=rc[remaining]!=32 || std::memcmp(data[remaining],expected[1],rc[remaining]==32 ? 32 : 0);
  require(rc[remaining]==32 && !errors[remaining] && !second_bad && signals==int(first_finish),"second-data-result");
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && final[i].entries==2*unsigned(i==selected) && !final[i].active &&
           !final[i].waiters && !final[i].registered && final[i].interrupts==unsigned(i==selected && first_finish) &&
           final[i].last_interrupt==(i==selected && first_finish ? -512 : 0) && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active,"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u selected_index=%u last_receiver=%u first_finish=%u repeat=%u task_view=%u selected_view=%u first_tid=%d second_tid=%d initial_readers=%u initial_entries=%u initial_active=%u initial_waiters=%u initial_registered=%u closed_readers=%u closed_active=%u closed_waiters=%u root_trigger_ns=%llu root_return_wait_ns=%llu root_gc_returns=%llu root_hold_ns=%llu root_first_readers=%u root_second_readers=%u last_close_ns=%llu collect_trigger_ns=%llu collect_observed_ns=%llu collect_polls=%u return_observed_with_peer_alive=%u collect_return_wait_ns=%llu collector_returns=%llu collector_total_ns=%llu collector_last_ns=%llu collector_missed=%u after_collect_first_readers=%u after_collect_second_readers=%u after_collect_entries=%u after_collect_active=%u after_collect_waiters=%u after_collect_registered=%u hold_ns=%llu held_active=%u held_waiters=%u winner=%u first_rc=%lld first_errno=%d first_bad=%u first_read_elapsed_ns=%llu first_wake_to_return_ns=%llu mid_readers=%u mid_entries=%u mid_active=%u mid_waiters=%u mid_registered=%u mid_interrupts=%u mid_hold_ns=%llu mid_held_readers=%u mid_held_entries=%u mid_held_active=%u mid_held_waiters=%u mid_held_registered=%u second_rc=%lld second_errno=%d second_bad=%u second_read_elapsed_ns=%llu second_wake_to_return_ns=%llu signals=%d final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u final_interrupts=%u final_last_interrupt=%d\n",
   index,first,3-first,selected,last,first_finish,repeat,3-selected_view,selected_view,tids[0].load(),tids[1].load(),
   initial.readers,initial.entries,initial.active,initial.waiters,initial.registered,closed.readers,closed.active,closed.waiters,
   (unsigned long long)root_trigger_ns,(unsigned long long)root_wait_ns,(unsigned long long)(root_after.finished-root_before.finished),
   (unsigned long long)root_hold_ns,root[0].readers,root[1].readers,(unsigned long long)last_close_ns,(unsigned long long)collect_trigger_ns,
   (unsigned long long)collect_observed_ns,collect_polls,return_with_peer_alive,(unsigned long long)collect_return_wait_ns,
   (unsigned long long)(after_gc.finished-before_collect.finished),(unsigned long long)(after_gc.total_ns-before_collect.total_ns),
   (unsigned long long)after_gc.last_ns,after_gc.missed,after_collect[0].readers,after_collect[1].readers,after_collect[selected].entries,
   after_collect[selected].active,after_collect[selected].waiters,after_collect[selected].registered,(unsigned long long)hold_ns,
   held.active,held.waiters,winner,(long long)rc[winner],errors[winner],first_bad,(unsigned long long)(ended[winner]-started[winner]),
   (unsigned long long)(ended[winner]-first_wake),mid.readers,mid.entries,mid.active,mid.waiters,mid.registered,mid.interrupts,
   (unsigned long long)mid_hold_ns,mid_held.readers,mid_held.entries,mid_held.active,mid_held.waiters,mid_held.registered,
   (long long)rc[remaining],errors[remaining],second_bad,(unsigned long long)(ended[remaining]-started[remaining]),
   (unsigned long long)(ended[remaining]-second_wake),int(signals),final[0].readers,final[1].readers,final[0].entries,final[1].entries,
   final[selected].interrupts,final[selected].last_interrupt);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
