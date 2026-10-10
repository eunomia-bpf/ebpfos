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

struct Report { uint64_t elapsed_ns; uint32_t stage,bad,error,returned; };
static void report(int fd,unsigned stage,unsigned bad=0,uint64_t elapsed=0,unsigned error=0,unsigned returned=0) {
 const Report r{elapsed,stage,bad,error,returned};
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
static int after_exec(char **argv) {
 const int reports=std::atoi(argv[2]),gate=std::atoi(argv[3]);
 const uint64_t started=std::strtoull(argv[4],nullptr,10);
 view(std::atoi(argv[5]));
 report(reports,2,0,now()-started);
 // The old address space is gone. Stay alive until the parent inspects the
 // old object, so its release cannot be attributed to process exit.
 await_gate(gate,5); report(reports,5);
 require(close(gate)==0 && close(reports)==0,"new-image-pipe-close"); return 0;
}
struct Row {
 std::string text="PX1_ROW";
 void add(const char *key,uint64_t value) {
  char field[96]; const int n=std::snprintf(field,sizeof(field)," %s=%llu",key,(unsigned long long)value);
  require(n>0 && size_t(n)<sizeof(field),"row-field-size"); text+=field;
 }
};

int main(int argc,char **argv) {
 setbuf(stdout,nullptr);
 if (argc==6 && !std::strcmp(argv[1],"--after-exec")) return after_exec(argv);
 require(argc==1,"arguments");
 char absent[]="/px1-map-exec-missing",invalid[]="/px1-map-exec-invalid";
 require(access(absent,F_OK)==-1 && errno==ENOENT,"missing-path");
 const int invalid_fd=open(invalid,O_WRONLY|O_CREAT|O_EXCL,0700); require(invalid_fd>=0,"invalid-file-create");
 const char invalid_text[]="PX1 unsupported executable format\n";
 require(write(invalid_fd,invalid_text,sizeof(invalid_text)-1)==ssize_t(sizeof(invalid_text)-1),"invalid-file-write");
 require(close(invalid_fd)==0,"invalid-file-close");
 const int control=open("/dev/px1scmcycleexecmap",O_RDWR); require(control>=0,"open-control");
 const auto page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned selected=0;selected<2;selected++)
 for (unsigned child_prefault=0;child_prefault<2;child_prefault++) for (unsigned outcome=0;outcome<3;outcome++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const unsigned last=repeat;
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
  const auto before_queue=info(objects[selected].writer); mapped_alive(before_queue,selected_view,1,0,0);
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
  mapped_alive(root[selected],selected_view,1,0,0); idle_alive(root[1-selected]);
  require(!root[1-selected].vmas && !root[1-selected].faults,"unmapped-peer"); const auto root_after=gc_info(control);
  const auto close_start=now(); require(close(sockets[last][1])==0,"last-receiver-close"); const auto last_close_ns=now()-close_start;
  // Fork cannot inherit a Unix socket root or reader descriptor: all closed.
  int reports[2],gates[2]; require(pipe(reports)==0 && pipe(gates)==0,"child-control-pipes");
  const auto fork_start=now(); const pid_t child=fork(); const auto fork_ns=now()-fork_start;
  require(child>=0,"fork-mapping");
  if (!child) {
   require(close(reports[0])==0 && close(gates[1])==0,"child-unused-pipes");
   for (unsigned i=0;i<2;i++) require(close(objects[i].writer)==0,"child-writer-close");
   require(close(control)==0,"child-control-close");
   // The two protocol ends must survive exec; no reader descriptor survives.
   require(fcntl(reports[1],F_GETFD)==0 && fcntl(gates[0],F_GETFD)==0,"protocol-fds-survive-exec");
   report(reports[1],0);
   await_gate(gates[0],1); uint64_t elapsed=0; unsigned bad=0;
   if (child_prefault) { const auto start=now(); bad=check_mapping(mapping,selected_view,initial); elapsed=now()-start; }
   report(reports[1],1,bad,elapsed);
   await_gate(gates[0],2);
   char reportarg[16],gatearg[16],startarg[32],viewarg[16];
   std::snprintf(reportarg,sizeof(reportarg),"%d",reports[1]);
   std::snprintf(gatearg,sizeof(gatearg),"%d",gates[0]);
   std::snprintf(viewarg,sizeof(viewarg),"%u",3-selected_view);
   char success[]="/client",mode[]="--after-exec";
   char *path=outcome==0 ? success : outcome==1 ? absent : invalid;
   char *args[]={path,mode,reportarg,gatearg,startarg,viewarg,nullptr};
   const auto started=now(); std::snprintf(startarg,sizeof(startarg),"%llu",(unsigned long long)started);
   const int rc=execve(path,args,environ); const unsigned error=errno; elapsed=now()-started;
   require(outcome && rc==-1 && error==unsigned(outcome==1 ? ENOENT : ENOEXEC),"exec-error");
   report(reports[1],2,0,elapsed,error,1);
   await_gate(gates[0],3); auto start=now(); bad=check_mapping(mapping,selected_view,initial);
   report(reports[1],3,bad,now()-start);
   await_gate(gates[0],4); start=now(); bad=check_mapping(mapping,selected_view,updated);
   report(reports[1],4,bad,now()-start);
   await_gate(gates[0],5); start=now(); require(munmap(mapping,page_size)==0,"child-unmap");
   report(reports[1],5,0,now()-start);
   require(close(gates[0])==0 && close(reports[1])==0,"child-pipe-close"); _exit(0);
  }
  require(close(reports[1])==0 && close(gates[0])==0,"parent-unused-pipes");
  const auto ready_start=now(); receive(reports[0],0); const auto ready_wait_ns=now()-ready_start;
  const auto inherited=info(objects[selected].writer); mapped_alive(inherited,selected_view,2,0,0);
  const auto before_collect=gc_info(control); const auto collect_start=now(); const auto collect_trigger_ns=trigger();
  unsigned collect_polls=0,return_with_peer_alive=0; Info after_collect[2];
  for (;;) {
   const auto observed_gc=gc_info(control);
   for (unsigned i=0;i<2;i++) after_collect[i]=info(objects[i].writer);
   mapped_alive(after_collect[selected],selected_view,2,0,0);
   if (observed_gc.finished>before_collect.finished && after_collect[1-selected].readers) return_with_peer_alive=1;
   if (!after_collect[1-selected].readers) break;
   require(now()-collect_start<1000000000ULL,"peer-reader-release-timeout");
   require(usleep(100)==0,"observe-collection"); collect_polls++;
  }
  const auto collect_observed_ns=now()-collect_start;
  const auto collect_return_wait_ns=wait_gc(control,before_collect.finished); const auto after_gc=gc_info(control);
  const auto parent_unmap_start=now(); require(munmap(mapping,page_size)==0,"parent-unmap"); const auto parent_unmap_ns=now()-parent_unmap_start;
  const auto parent_gone=info(objects[selected].writer); mapped_alive(parent_gone,selected_view,1,0,0);
  send_gate(gates[1],1); const auto prefaulted=receive(reports[0],1);
  const auto before_exec=info(objects[selected].writer); mapped_alive(before_exec,selected_view,1,child_prefault,0);
  const auto exec_start=now(); send_gate(gates[1],2); const auto executed=receive(reports[0],2); const auto trigger_to_exec_report_ns=now()-exec_start;
  require(executed.returned==unsigned(outcome!=0) && executed.error==unsigned(outcome==0 ? 0 : outcome==1 ? ENOENT : ENOEXEC),"exec-outcome-report");
  const auto after_exec=info(objects[selected].writer);
  if (outcome) mapped_alive(after_exec,selected_view,1,child_prefault,0);
  else require(!after_exec.readers && !after_exec.vmas && after_exec.faults==child_prefault && !after_exec.release_vmas,"exec-released-mapping");
  const auto held_start=now(); require(usleep(30000)==0,"hold-child-after-exec"); const auto held_ns=now()-held_start;
  const auto held=info(objects[selected].writer);
  require(held.readers==unsigned(outcome!=0) && held.vmas==unsigned(outcome!=0) && held.faults==child_prefault,"post-exec-holder");
  Report touched{},updated_report{}; Info after_touch=held; uint64_t store_ns=0;
  if (outcome) {
   send_gate(gates[1],3); touched=receive(reports[0],3);
   after_touch=info(objects[selected].writer); mapped_alive(after_touch,selected_view,1,1,0);
   const auto store_start=now(); require(ioctl(objects[selected].writer,0x704,updated)==0,"update-original-page"); store_ns=now()-store_start;
   send_gate(gates[1],4); updated_report=receive(reports[0],4);
   mapped_alive(info(objects[selected].writer),selected_view,1,1,1);
  }
  send_gate(gates[1],5); const auto unmapped=receive(reports[0],5);
  int status=0; const auto reap_start=now(); require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-exit"); const auto reap_ns=now()-reap_start;
  require(close(gates[1])==0 && close(reports[0])==0,"parent-pipe-close");
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].vmas && !final[i].queued && !final[i].entries && !final[i].active &&
           !final[i].waiters && !final[i].registered && !final[i].interrupts && !final[i].release_waiters &&
           !final[i].release_registered && !final[i].release_active && !final[i].release_vmas &&
           final[i].faults==(i==selected ? outcome ? 1 : child_prefault : 0) && final[i].stores==unsigned(i==selected && outcome),"final-clean-release");
   require(close(objects[i].writer)==0,"writer-close");
  }
  Row row;
  row.add("index",index); row.add("first_view",first); row.add("second_view",3-first);
  row.add("selected_index",selected); row.add("last_receiver",last); row.add("child_prefault",child_prefault); row.add("outcome",outcome);
  row.add("task_view",3-selected_view); row.add("selected_view",selected_view);
  row.add("mmap_ns",mmap_ns); row.add("before_queue_readers",before_queue.readers); row.add("before_queue_vmas",before_queue.vmas); row.add("before_queue_faults",before_queue.faults);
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
  row.add("child_prefault_ns",prefaulted.elapsed_ns); row.add("child_prefault_bad",prefaulted.bad);
  row.add("before_exec_readers",before_exec.readers); row.add("before_exec_vmas",before_exec.vmas); row.add("before_exec_faults",before_exec.faults);
  row.add("exec_returned",executed.returned); row.add("exec_errno",executed.error); row.add("exec_report_elapsed_ns",executed.elapsed_ns); row.add("trigger_to_exec_report_ns",trigger_to_exec_report_ns);
  row.add("after_exec_readers",after_exec.readers); row.add("after_exec_vmas",after_exec.vmas); row.add("after_exec_faults",after_exec.faults); row.add("after_exec_release_vmas",after_exec.release_vmas);
  row.add("held_ns",held_ns); row.add("held_readers",held.readers); row.add("held_vmas",held.vmas); row.add("held_faults",held.faults);
  row.add("child_initial_bad",touched.bad); row.add("child_touch_ns",touched.elapsed_ns); row.add("after_touch_vmas",after_touch.vmas);
  row.add("after_touch_faults",after_touch.faults); row.add("after_touch_fault_view",after_touch.fault_view); row.add("store_ns",store_ns);
  row.add("child_update_ns",updated_report.elapsed_ns); row.add("child_update_bad",updated_report.bad); row.add("child_unmap_ns",unmapped.elapsed_ns);
  row.add("child_unmap_bad",unmapped.bad); row.add("reap_ns",reap_ns); row.add("child_exit",WEXITSTATUS(status));
  row.add("final_first_readers",final[0].readers); row.add("final_second_readers",final[1].readers);
  row.add("final_first_vmas",final[0].vmas); row.add("final_second_vmas",final[1].vmas);
  row.add("final_first_faults",final[0].faults); row.add("final_second_faults",final[1].faults);
  row.add("final_first_stores",final[0].stores); row.add("final_second_stores",final[1].stores);
  row.add("final_first_release_vmas",final[0].release_vmas); row.add("final_second_release_vmas",final[1].release_vmas);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0 && unlink(invalid)==0,"control-close-and-invalid-unlink");
 std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
