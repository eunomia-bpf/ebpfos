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
#include <poll.h>
#include <sys/wait.h>
#include <string>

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
static void mapped_alive(const Info &i,unsigned layout,unsigned vmas,unsigned faults,unsigned stores) {
 idle_alive(i);
 require(i.view==layout && i.vmas==vmas && i.faults==faults &&
         i.fault_view==(faults ? layout : 0) && i.stores==stores,"original-mapping-alive");
}

struct Report { uint64_t elapsed_ns; uint32_t stage,bad; };
static void report(int fd,unsigned stage,unsigned bad=0,uint64_t elapsed=0) {
 const Report r{elapsed,stage,bad};
 require(write(fd,&r,sizeof(r))==ssize_t(sizeof(r)),"child-report");
}
static Report receive(int fd,unsigned stage) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,3000)==1 && (p.revents&POLLIN),"child-report-timeout");
 Report r{}; require(read(fd,&r,sizeof(r))==ssize_t(sizeof(r)) && r.stage==stage,"child-report-stage");
 require(!r.bad,"child-mapped-fields"); return r;
}
static void send_gate(int fd,unsigned stage) {
 const unsigned char command=stage; require(write(fd,&command,1)==1,"parent-gate");
}
static void await_gate(int fd,unsigned stage) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,3000)==1 && (p.revents&POLLIN),"parent-gate-timeout");
 unsigned char command=0; require(read(fd,&command,1)==1 && command==stage,"parent-gate-stage");
}
struct Row {
 std::string text="PX1_ROW";
 void add(const char *key,uint64_t value) {
  char field[96]; const int n=std::snprintf(field,sizeof(field)," %s=%llu",key,(unsigned long long)value);
  require(n>0 && size_t(n)<sizeof(field),"row-field-size"); text+=field;
 }
};

int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1scmcycleforkmap",O_RDWR); require(control>=0,"open-control");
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
  const auto before_queue=info(objects[selected].writer); mapped_alive(before_queue,selected_view,1,prefault,0);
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
  mapped_alive(root[selected],selected_view,1,prefault,0); idle_alive(root[1-selected]);
  require(!root[1-selected].vmas && !root[1-selected].faults,"unmapped-peer"); const auto root_after=gc_info(control);
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  // All Unix socket descriptors and source readers are already closed: fork
  // cannot accidentally add an external socket root or a numeric reader owner.
  int reports[2],gates[2]; require(pipe(reports)==0 && pipe(gates)==0,"child-control-pipes");
  const auto fork_start=now(); const pid_t child=fork(); const auto fork_ns=now()-fork_start;
  require(child>=0,"fork-mapping");
  if (!child) {
   require(close(reports[0])==0 && close(gates[1])==0,"child-unused-pipes");
   for (unsigned i=0;i<2;i++) require(close(objects[i].writer)==0,"child-writer-close");
   require(close(control)==0,"child-control-close");
   report(reports[1],0);
   await_gate(gates[0],1); auto start=now(); auto bad=check_mapping(mapping,selected_view,initial);
   report(reports[1],1,bad,now()-start);
   await_gate(gates[0],2); start=now(); bad=check_mapping(mapping,selected_view,updated);
   report(reports[1],2,bad,now()-start);
   await_gate(gates[0],3); start=now(); require(munmap(mapping,page_size)==0,"child-unmap");
   report(reports[1],3,0,now()-start);
   require(close(gates[0])==0 && close(reports[1])==0,"child-pipe-close"); _exit(0);
  }
  require(close(reports[1])==0 && close(gates[0])==0,"parent-unused-pipes");
  const auto ready_start=now(); receive(reports[0],0); const auto ready_wait_ns=now()-ready_start;
  const auto inherited=info(objects[selected].writer); mapped_alive(inherited,selected_view,2,prefault,0);
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   mapped_alive(after_collect[selected],selected_view,2,prefault,0);
   if (observed_gc.finished>before_collect.finished && after_collect[1-selected].readers) return_with_peer_alive=1;
   if (!after_collect[1-selected].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished); const auto after_gc=gc_info(control);
  const auto parent_unmap_start=now(); require(munmap(mapping,page_size)==0,"parent-unmap"); const auto parent_unmap_ns=now()-parent_unmap_start;
  const auto parent_gone=info(objects[selected].writer); mapped_alive(parent_gone,selected_view,1,prefault,0);
  const auto untouched_start=now(); require(usleep(30000)==0,"hold-child-before-touch"); const auto untouched_hold_ns=now()-untouched_start;
  const auto untouched=info(objects[selected].writer); mapped_alive(untouched,selected_view,1,prefault,0);
  send_gate(gates[1],1); const auto touched=receive(reports[0],1);
  const auto after_touch=info(objects[selected].writer);
  // This file mapping has neither anon_vma nor VM_COPY_ON_FORK: the child's
  // first access faults even if the parent installed its own translation.
  mapped_alive(after_touch,selected_view,1,prefault+1,0);
  const auto store_start=now(); require(ioctl(objects[selected].writer,0x704,updated)==0,"update-original-page"); const auto store_ns=now()-store_start;
  const auto held_start=now(); require(usleep(30000)==0,"hold-child-updated-page"); const auto held_ns=now()-held_start;
  const auto held=info(objects[selected].writer); mapped_alive(held,selected_view,1,prefault+1,1);
  send_gate(gates[1],2); const auto updated_report=receive(reports[0],2);
  send_gate(gates[1],3); const auto unmapped=receive(reports[0],3);
  int status=0; const auto reap_start=now(); require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-exit"); const auto reap_ns=now()-reap_start;
  require(close(gates[1])==0 && close(reports[0])==0,"parent-pipe-close");
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].vmas && !final[i].queued && !final[i].entries && !final[i].active &&
           !final[i].waiters && !final[i].registered && !final[i].interrupts && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active && !final[i].release_vmas &&
           final[i].faults==(i==selected ? prefault+1 : 0) && final[i].stores==unsigned(i==selected),"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  Row row;
  row.add("index",index); row.add("first_view",first); row.add("second_view",3-first);
  row.add("selected_index",selected); row.add("last_receiver",last); row.add("prefault",prefault);
  row.add("task_view",3-selected_view); row.add("selected_view",selected_view);
  row.add("mmap_ns",mmap_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad);
  row.add("before_queue_readers",before_queue.readers); row.add("before_queue_vmas",before_queue.vmas); row.add("before_queue_faults",before_queue.faults);
  row.add("root_trigger_ns",root_trigger_ns); row.add("root_return_wait_ns",root_wait_ns); row.add("root_gc_returns",root_after.finished-root_before.finished);
  row.add("root_hold_ns",root_hold_ns); row.add("root_first_readers",root[0].readers); row.add("root_second_readers",root[1].readers);
  row.add("last_close_ns",last_close_ns); row.add("fork_ns",fork_ns); row.add("ready_wait_ns",ready_wait_ns);
  row.add("inherited_readers",inherited.readers); row.add("inherited_vmas",inherited.vmas); row.add("inherited_faults",inherited.faults);
  row.add("collect_trigger_ns",collect_trigger_ns); row.add("collect_observed_ns",collect_observed_ns); row.add("collect_polls",collect_polls);
  row.add("return_observed_with_peer_alive",return_with_peer_alive); row.add("collect_return_wait_ns",collect_return_wait_ns);
  row.add("collector_returns",after_gc.finished-before_collect.finished); row.add("collector_total_ns",after_gc.total_ns-before_collect.total_ns);
  row.add("collector_last_ns",after_gc.last_ns); row.add("collector_missed",after_gc.missed);
  row.add("after_collect_first_readers",after_collect[0].readers); row.add("after_collect_second_readers",after_collect[1].readers);
  row.add("after_collect_vmas",after_collect[selected].vmas); row.add("after_collect_faults",after_collect[selected].faults);
  row.add("parent_unmap_ns",parent_unmap_ns); row.add("parent_gone_readers",parent_gone.readers); row.add("parent_gone_vmas",parent_gone.vmas); row.add("parent_gone_faults",parent_gone.faults);
  row.add("untouched_hold_ns",untouched_hold_ns); row.add("untouched_readers",untouched.readers); row.add("untouched_vmas",untouched.vmas); row.add("untouched_faults",untouched.faults);
  row.add("child_initial_bad",touched.bad); row.add("child_touch_ns",touched.elapsed_ns); row.add("after_touch_vmas",after_touch.vmas);
  row.add("after_touch_faults",after_touch.faults); row.add("after_touch_fault_view",after_touch.fault_view); row.add("store_ns",store_ns);
  row.add("held_ns",held_ns); row.add("held_readers",held.readers); row.add("held_vmas",held.vmas); row.add("held_faults",held.faults); row.add("held_stores",held.stores);
  row.add("child_update_ns",updated_report.elapsed_ns); row.add("child_update_bad",updated_report.bad); row.add("child_unmap_ns",unmapped.elapsed_ns);
  row.add("child_unmap_bad",unmapped.bad); row.add("reap_ns",reap_ns); row.add("child_exit",WEXITSTATUS(status));
  row.add("final_first_readers",final[0].readers); row.add("final_second_readers",final[1].readers);
  row.add("final_first_vmas",final[0].vmas); row.add("final_second_vmas",final[1].vmas);
  row.add("final_first_faults",final[0].faults); row.add("final_second_faults",final[1].faults);
  row.add("final_first_stores",final[0].stores); row.add("final_second_stores",final[1].stores);
  row.add("final_first_release_vmas",final[0].release_vmas); row.add("final_second_release_vmas",final[1].release_vmas);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
