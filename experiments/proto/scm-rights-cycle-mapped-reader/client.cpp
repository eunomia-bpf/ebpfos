#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <sys/mman.h>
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
 uint32_t vmas, faults, fault_view, stores, release_vmas;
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

static uint32_t mapped_word(const void *base,unsigned offset) {
 return *reinterpret_cast<const volatile uint32_t *>(static_cast<const char *>(base)+offset);
}
static unsigned check_mapping(const void *base,unsigned layout,const unsigned char *expected) {
 const auto *bytes=static_cast<const volatile unsigned char *>(base);
 unsigned bad=mapped_word(base,layout==1 ? 0 : 36)!=(layout==1 ? 0x1122aabbU : 0x3344aabbU);
 bad+=mapped_word(base,layout==1 ? 4 : 32)!=layout;
 for (unsigned j=0;j<32;j++) bad+=bytes[(layout==1 ? 8 : 0)+j]!=expected[j];
 return bad;
}
static void mapped_alive(const Info &i,unsigned layout,unsigned faults,unsigned stores) {
 idle_alive(i);
 require(i.view==layout && i.vmas==1 && i.faults==faults && i.fault_view==(faults ? layout : 0) && i.stores==stores,"original-mapping-alive");
}

int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcyclemapped",O_RDWR); require(control>=0,"open-control");
 const auto page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned selected=0;selected<2;selected++)
 for (unsigned last=0;last<2;last++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  Pair objects[2]{}; int sockets[2][2];
  for (unsigned i=0;i<2;i++) {
   view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create");
   require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets[i])==0,"cycle-socketpair");
  }
  const unsigned selected_view=selected ? 3-first : first;
  unsigned char initial[32],updated[32];
  for (unsigned j=0;j<32;j++) { initial[j]=0x40+selected_view; updated[j]=(index*17+j)%201; }
  view(3-selected_view);
  const auto map_start=now(); void *mapping=mmap(nullptr,page_size,PROT_READ,MAP_SHARED,objects[selected].reader,0);
  const auto mmap_ns=now()-map_start; require(mapping!=MAP_FAILED,"map-original-reader");
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) { const auto start=now(); prefault_bad=check_mapping(mapping,selected_view,initial); prefault_ns=now()-start; }
  require(!prefault_bad,"initial-mapped-layout");
  const auto before_queue=info(objects[selected].writer); mapped_alive(before_queue,selected_view,prefault,0);
  for (unsigned i=0;i<2;i++) {
   const int files[]={sockets[1-i][1],objects[i].reader}; send_files(sockets[i][0],char(index*2+i),files,2);
  }
  for (unsigned i=0;i<2;i++) {
   require(close(objects[i].reader)==0,"source-reader-close"); errno=0;
   require(fcntl(objects[i].reader,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
   require(close(sockets[i][0])==0,"sender-close");
  }
  require(close(sockets[1-last][1])==0,"first-receiver-close");
  const auto root_before=gc_info(control); const auto root_trigger_ns=trigger();
  const auto root_wait_ns=wait_gc(control,root_before.finished);
  const auto root_start=now(); require(usleep(30000)==0,"hold-rooted-cycle"); const auto root_hold_ns=now()-root_start;
  const Info root[2]={info(objects[0].writer),info(objects[1].writer)};
  mapped_alive(root[selected],selected_view,prefault,0); idle_alive(root[1-selected]);
  require(!root[1-selected].vmas && !root[1-selected].faults,"unmapped-peer"); const auto root_after=gc_info(control);
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   mapped_alive(after_collect[selected],selected_view,prefault,0);
   if (observed_gc.finished>before_collect.finished && after_collect[1-selected].readers) return_with_peer_alive=1;
   if (!after_collect[1-selected].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished); const auto after_gc=gc_info(control);
  const auto touch_start=now(); const unsigned initial_bad=check_mapping(mapping,selected_view,initial); const auto touch_ns=now()-touch_start;
  require(!initial_bad,"mapped-layout-after-collection");
  const auto after_touch=info(objects[selected].writer); mapped_alive(after_touch,selected_view,1,0);
  const auto store_start=now(); require(ioctl(objects[selected].writer,0x704,updated)==0,"update-original-page"); const auto store_ns=now()-store_start;
  const auto update_start=now(); const unsigned update_bad=check_mapping(mapping,selected_view,updated); const auto update_read_ns=now()-update_start;
  require(!update_bad,"mapped-update-visible");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-original-mapping"); const auto hold_ns=now()-hold_start;
  const auto held=info(objects[selected].writer); mapped_alive(held,selected_view,1,1);
  const unsigned held_bad=check_mapping(mapping,selected_view,updated); require(!held_bad,"mapped-payload-retained");
  const auto unmap_start=now(); require(munmap(mapping,page_size)==0,"unmap-original-reader"); const auto unmap_ns=now()-unmap_start;
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].vmas && !final[i].queued && !final[i].entries && !final[i].active &&
           !final[i].waiters && !final[i].registered && !final[i].interrupts && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active && !final[i].release_vmas &&
           final[i].faults==unsigned(i==selected) && final[i].stores==unsigned(i==selected),"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u selected_index=%u last_receiver=%u prefault=%u task_view=%u selected_view=%u mmap_ns=%llu prefault_ns=%llu prefault_bad=%u before_queue_readers=%u before_queue_vmas=%u before_queue_faults=%u root_trigger_ns=%llu root_return_wait_ns=%llu root_gc_returns=%llu root_hold_ns=%llu root_first_readers=%u root_second_readers=%u root_vmas=%u root_faults=%u last_close_ns=%llu collect_trigger_ns=%llu collect_observed_ns=%llu collect_polls=%u return_observed_with_peer_alive=%u collect_return_wait_ns=%llu collector_returns=%llu collector_total_ns=%llu collector_last_ns=%llu collector_missed=%u after_collect_first_readers=%u after_collect_second_readers=%u after_collect_vmas=%u after_collect_faults=%u initial_bad=%u touch_ns=%llu after_touch_vmas=%u after_touch_faults=%u after_touch_fault_view=%u store_ns=%llu update_read_ns=%llu update_bad=%u hold_ns=%llu held_readers=%u held_vmas=%u held_faults=%u held_stores=%u held_bad=%u unmap_ns=%llu final_first_readers=%u final_second_readers=%u final_first_vmas=%u final_second_vmas=%u final_first_faults=%u final_second_faults=%u final_first_stores=%u final_second_stores=%u final_first_release_vmas=%u final_second_release_vmas=%u\n",
   index,first,3-first,selected,last,prefault,3-selected_view,selected_view,(unsigned long long)mmap_ns,(unsigned long long)prefault_ns,prefault_bad,
   before_queue.readers,before_queue.vmas,before_queue.faults,(unsigned long long)root_trigger_ns,(unsigned long long)root_wait_ns,
   (unsigned long long)(root_after.finished-root_before.finished),(unsigned long long)root_hold_ns,root[0].readers,root[1].readers,
   root[selected].vmas,root[selected].faults,(unsigned long long)last_close_ns,(unsigned long long)collect_trigger_ns,
   (unsigned long long)collect_observed_ns,collect_polls,return_with_peer_alive,(unsigned long long)collect_return_wait_ns,
   (unsigned long long)(after_gc.finished-before_collect.finished),(unsigned long long)(after_gc.total_ns-before_collect.total_ns),
   (unsigned long long)after_gc.last_ns,after_gc.missed,after_collect[0].readers,after_collect[1].readers,after_collect[selected].vmas,
   after_collect[selected].faults,initial_bad,(unsigned long long)touch_ns,after_touch.vmas,after_touch.faults,after_touch.fault_view,
   (unsigned long long)store_ns,(unsigned long long)update_read_ns,update_bad,(unsigned long long)hold_ns,held.readers,held.vmas,
   held.faults,held.stores,held_bad,(unsigned long long)unmap_ns,final[0].readers,final[1].readers,final[0].vmas,final[1].vmas,
   final[0].faults,final[1].faults,final[0].stores,final[1].stores,final[0].release_vmas,final[1].release_vmas);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
