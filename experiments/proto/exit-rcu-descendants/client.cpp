#include <atomic>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <utility>
#include <fcntl.h>
#include <sched.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x8e1, ATTACH=0x8e2, JOINED=0x8e3, GRACE=0x8e4, HELD=0x8e5, DRAIN=0x8e6, FINISH=0x8e7;
struct Snapshot { int64_t state,on_cpu,enqueued,started,finished,observed_ns; };
struct Event { int64_t queued_ns,begin_ns,end_ns,cpu,softirq,in_task,preempt,irq_disabled,payload,payload_ok; };
struct Barrier { int64_t begin_ns,end_ns,before_enqueued,after_finished; };
struct Record {
 int64_t index,depth,hold_ms,repeat,tid,opened_tid,opens;
 int64_t release_begin_ns,release_end_ns,release_tid,release_mm_null,release_pf_exiting;
 int64_t gp_begin_ns,gp_end_ns,dead_polls,barriers,errors;
 Snapshot joined,dead,after_gp,held,after_barrier,drained;
 Event events[4]; Barrier waits[6];
};
[[noreturn]] static void fail(const char *s) { std::printf("PX1_FAIL stage=%s errno=%d\n",s,errno); std::fflush(stdout); std::exit(1); }
static void require(bool b,const char *s) { if (!b) fail(s); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void invoke(int fd,unsigned cmd,Record &r) { require(ioctl(fd,cmd,&r)==0,"control"); }
int main() {
 const int control=open("/dev/px1rcuexit",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 unsigned index=0,total_callbacks=0;
 for (unsigned depth:{1U,2U,4U}) for (unsigned hold_ms:{0U,3U,20U}) for (unsigned repeat=0;repeat<4;repeat++,index++) {
  Record r{}; r.index=index;r.depth=depth;r.hold_ms=hold_ms;r.repeat=repeat;invoke(control,BEGIN,r);
  int pipefd[2];require(pipe2(pipefd,O_CLOEXEC)==0,"barrier");std::atomic<int64_t> tid{0},private_fd{-1};
  std::thread child([&] {
   require(unshare(CLONE_FILES)==0,"unshare");const int fd=open("/dev/px1rcufile",O_RDWR|O_CLOEXEC);require(fd>=0,"open-private");
   private_fd.store(fd,std::memory_order_relaxed);tid.store(syscall(SYS_gettid),std::memory_order_release);
   char byte=0;require(read(pipefd[0],&byte,1)==1 && byte=='X',"trigger");
  });
  while (!(r.tid=tid.load(std::memory_order_acquire))) std::this_thread::yield();
  const auto private_number=private_fd.load(std::memory_order_relaxed);
  errno=0;const int parent_fd_result=fcntl(private_number,F_GETFD),parent_fd_errno=errno;
  require(parent_fd_result==-1 && parent_fd_errno==EBADF,"private-fd");invoke(control,ATTACH,r);
  const auto trigger_ns=now();require(write(pipefd[1],"X",1)==1,"trigger-write");
  const auto join_begin=now();child.join();const auto join_end=now();invoke(control,JOINED,r);
  require(r.dead.state==128 && r.dead.on_cpu==0,"final-task");invoke(control,GRACE,r);
  const auto hold_begin=now();if (hold_ms) { timespec hold{0,long(hold_ms)*1000000};require(nanosleep(&hold,nullptr)==0,"hold"); } const auto hold_end=now();
  invoke(control,HELD,r);invoke(control,DRAIN,r);
  require(r.drained.enqueued==depth && r.drained.started==depth && r.drained.finished==depth && r.errors==0,"drained-chain");
  require(r.release_tid==r.tid && r.release_mm_null==1 && r.release_pf_exiting==1,"exit-context");
  require(close(pipefd[0])==0 && close(pipefd[1])==0,"barrier-close");invoke(control,FINISH,r);total_callbacks+=depth;
  std::string row="PX1_ROW";auto add=[&](const std::string &k,int64_t v){row+=" "+k+"="+std::to_string(v);};
  for (const auto &v:{std::pair<const char*,int64_t>{"index",r.index},{"depth",r.depth},{"hold_ms",r.hold_ms},{"repeat",r.repeat},{"tid",r.tid},{"opened_tid",r.opened_tid},{"opens",r.opens},
   {"release_begin_ns",r.release_begin_ns},{"release_end_ns",r.release_end_ns},{"release_tid",r.release_tid},{"release_mm_null",r.release_mm_null},{"release_pf_exiting",r.release_pf_exiting},
   {"gp_begin_ns",r.gp_begin_ns},{"gp_end_ns",r.gp_end_ns},{"dead_polls",r.dead_polls},{"barriers",r.barriers},{"errors",r.errors},
   {"private_fd",private_number},{"parent_fd_result",parent_fd_result},{"parent_fd_errno",parent_fd_errno},{"trigger_ns",trigger_ns},{"join_begin_ns",join_begin},{"join_end_ns",join_end},{"hold_begin_ns",hold_begin},{"hold_end_ns",hold_end}}) add(v.first,v.second);
  const Snapshot states[]={r.joined,r.dead,r.after_gp,r.held,r.after_barrier,r.drained};const char *names[]={"joined","dead","after_gp","held","after_barrier","drained"};
  for (unsigned i=0;i<6;i++) { const auto &s=states[i];const auto p=std::string(names[i])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"state",s.state},{"on_cpu",s.on_cpu},{"enqueued",s.enqueued},{"started",s.started},{"finished",s.finished},{"observed_ns",s.observed_ns}}) add(p+v.first,v.second);
  }
  for (unsigned i=0;i<4;i++) { const auto &e=r.events[i];const auto p="cb"+std::to_string(i)+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"queued_ns",e.queued_ns},{"begin_ns",e.begin_ns},{"end_ns",e.end_ns},{"cpu",e.cpu},{"softirq",e.softirq},{"in_task",e.in_task},{"preempt",e.preempt},{"irq_disabled",e.irq_disabled},{"payload",e.payload},{"payload_ok",e.payload_ok}}) add(p+v.first,v.second);
  }
  for (unsigned i=0;i<6;i++) { const auto &b=r.waits[i];const auto p="barrier"+std::to_string(i)+"_";add(p+"begin_ns",b.begin_ns);add(p+"end_ns",b.end_ns);add(p+"before_enqueued",b.before_enqueued);add(p+"after_finished",b.after_finished); }
  std::puts(row.c_str());std::fflush(stdout);
 }
 require(close(control)==0,"close-control");std::printf("PX1_CLIENT cases=%u callbacks=%u status=pass\n",index,total_callbacks);std::fflush(stdout);
}
