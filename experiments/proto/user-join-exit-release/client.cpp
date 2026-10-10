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
constexpr unsigned BEGIN=0x8d1, ATTACH=0x8d2, JOINED=0x8d3, FIRST_GP=0x8d4, HELD=0x8d5, RELEASE=0x8d6, FINISH=0x8d7;
struct Snapshot {
 int64_t state, on_cpu, nvcsw, calls, returns, callback_begin_ns, callback_end_ns;
 int64_t callback_tid, in_task, mm_null, pf_exiting, rcu_depth, gate_open;
 int64_t waiters, task_matches, entry_retained, function_retained, observed_ns;
};
struct Record {
 int64_t index, paused, hold_ms, repeat, tid, opened_tid, opens, add_task_ref;
 int64_t first_gp_begin_ns, first_gp_end_ns, release_ns, dead_begin_ns, dead_end_ns, dead_polls;
 int64_t second_gp_begin_ns, second_gp_end_ns;
 Snapshot attached, joined, before_gp, after_gp, held, dead, after_second_gp;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno);std::fflush(stdout);std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{};require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void invoke(int fd,unsigned cmd,Record &r) { require(ioctl(fd,cmd,&r)==0,"control"); }
static void paused(const Snapshot &s,int64_t tid) {
 require(s.calls==1 && s.returns==0 && s.callback_tid==tid && s.in_task==1 && s.mm_null==1 && s.pf_exiting==1 && s.rcu_depth==0 && s.gate_open==0,"active-exit-release");
 require(s.state==2 && s.on_cpu==0 && s.waiters==1 && s.task_matches==1 && s.entry_retained==1 && s.function_retained==1,"retained-exit-wait");
}
static void dead(const Snapshot &s,int64_t tid) {
 require(s.state==128 && s.on_cpu==0 && s.calls==1 && s.returns==1 && s.callback_tid==tid && s.in_task==1 && s.mm_null==1 && s.pf_exiting==1 && s.rcu_depth==0 && s.gate_open==1 && s.waiters==0,"final-task-exit");
}
int main() {
 const int control=open("/dev/px1joinexit",O_RDWR|O_CLOEXEC);require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned pause:{0U,1U}) for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<6;repeat++,index++) {
  Record r{};r.index=index;r.paused=pause;r.hold_ms=hold_ms;r.repeat=repeat;invoke(control,BEGIN,r);
  int barrier[2];require(pipe2(barrier,O_CLOEXEC)==0,"barrier");
  std::atomic<int64_t> tid{0},private_fd{-1};std::atomic<unsigned> user_done{0};
  int64_t body_begin=0,body_end=0;
  std::thread child([&] {
   body_begin=now();require(unshare(CLONE_FILES)==0,"unshare-files");
   const int fd=open("/dev/px1exitfile",O_RDWR|O_CLOEXEC);require(fd>=0,"private-exit-file");
   private_fd.store(fd,std::memory_order_relaxed);tid.store(syscall(SYS_gettid),std::memory_order_release);
   char byte=0;require(read(barrier[0],&byte,1)==1 && byte=='X',"exit-trigger");
   body_end=now();user_done.store(1,std::memory_order_release);
   /* Leave fd open: the unshared native file table owns its final release. */
  });
  while (!(r.tid=tid.load(std::memory_order_acquire))) std::this_thread::yield();
  const auto exit_fd=private_fd.load(std::memory_order_relaxed);
  errno=0;const int parent_fd_result=fcntl(exit_fd,F_GETFD);const int parent_fd_errno=parent_fd_result<0 ? errno : 0;
  require(parent_fd_result==-1 && parent_fd_errno==EBADF,"private-file-not-in-parent-table");
  invoke(control,ATTACH,r);require(r.opens==1 && r.opened_tid==r.tid && r.add_task_ref==1,"retained-worker");
  const auto trigger_begin=now();require(write(barrier[1],"X",1)==1,"trigger-write");const auto trigger_end=now();
  const auto join_begin=now();child.join();const auto join_end=now();require(user_done.load(std::memory_order_acquire)==1,"user-thread-done");
  invoke(control,JOINED,r);invoke(control,FIRST_GP,r);
  if (pause) { paused(r.before_gp,r.tid);paused(r.after_gp,r.tid); }
  const auto hold_begin=now();timespec hold{0,long(hold_ms)*1000000};require(nanosleep(&hold,nullptr)==0,"hold");const auto hold_end=now();
  invoke(control,HELD,r);if (pause) paused(r.held,r.tid);
  invoke(control,RELEASE,r);dead(r.dead,r.tid);dead(r.after_second_gp,r.tid);
  require(close(barrier[0])==0 && close(barrier[1])==0,"barrier-close");invoke(control,FINISH,r);
  std::string row="PX1_ROW";auto add=[&](const std::string &name,int64_t value){row+=" "+name+"="+std::to_string(value);};
  add("index",index);add("paused",pause);add("hold_ms",hold_ms);add("repeat",repeat);add("tid",r.tid);add("opened_tid",r.opened_tid);add("opens",r.opens);add("add_task_ref",r.add_task_ref);
  add("private_fd",exit_fd);add("parent_fd_result",parent_fd_result);add("parent_fd_errno",parent_fd_errno);add("user_done",1);
  const Snapshot states[]={r.attached,r.joined,r.before_gp,r.after_gp,r.held,r.dead,r.after_second_gp};
  const char *names[]={"attached","joined","before_gp","after_gp","held","dead","after_second_gp"};
  for (unsigned j=0;j<7;j++) {
   const auto &s=states[j];const auto p=std::string(names[j])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"state",s.state},{"on_cpu",s.on_cpu},{"nvcsw",s.nvcsw},{"calls",s.calls},{"returns",s.returns},{"callback_begin_ns",s.callback_begin_ns},{"callback_end_ns",s.callback_end_ns},
    {"callback_tid",s.callback_tid},{"in_task",s.in_task},{"mm_null",s.mm_null},{"pf_exiting",s.pf_exiting},{"rcu_depth",s.rcu_depth},{"gate_open",s.gate_open},
    {"waiters",s.waiters},{"task_matches",s.task_matches},{"entry_retained",s.entry_retained},{"function_retained",s.function_retained},{"observed_ns",s.observed_ns}}) add(p+v.first,v.second);
  }
  auto interval=[&](const std::string &name,int64_t begin,int64_t end){add(name+"_begin_ns",begin);add(name+"_end_ns",end);add(name+"_ns",end-begin);};
  interval("body",body_begin,body_end);interval("trigger",trigger_begin,trigger_end);interval("join",join_begin,join_end);interval("hold",hold_begin,hold_end);
  interval("first_gp",r.first_gp_begin_ns,r.first_gp_end_ns);interval("dead_wait",r.dead_begin_ns,r.dead_end_ns);interval("second_gp",r.second_gp_begin_ns,r.second_gp_end_ns);
  add("release_ns",r.release_ns);add("dead_polls",r.dead_polls);add("case_errors",0);
  std::puts(row.c_str());std::fflush(stdout);
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u paused=12 controls=12 user_joins=24 callbacks=24 first_graces=24 second_graces=24 status=pass\n",index);std::fflush(stdout);
}
