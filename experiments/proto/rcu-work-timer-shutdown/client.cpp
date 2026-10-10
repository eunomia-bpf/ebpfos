#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x8f1,HELD=0x8f2,STOP_TIMER=0x8f3,RELEASE_WORK=0x8f4,OBSERVED=0x8f5,FINISH=0x8f6;
struct Snapshot {
 int64_t timer_pending,timer_function,work_busy,work_function,rcu_calls,work_calls,work_returns,timer_calls;
 int64_t state,on_cpu,waiters,task_matches,entry_retained,function_retained,gate_open,observed_ns;
};
struct Record {
 int64_t index,mode,hold_ms,repeat,early_cancel_result,early_cancel_begin_ns,early_cancel_end_ns;
 int64_t initial_arm_result,pre_shutdown_result,pre_shutdown_begin_ns,pre_shutdown_end_ns;
 int64_t root_queue_begin_ns,root_queue_end_ns,rcu_begin_ns,rcu_end_ns,rcu_softirq,rcu_in_task,queue_work_result;
 int64_t barrier_begin_ns,barrier_end_ns,work_begin_ns,work_end_ns,worker_tid,work_in_task,work_preempt,work_irq_disabled;
 int64_t stop_result,stop_begin_ns,stop_end_ns,release_ns,cancel_result,cancel_begin_ns,cancel_end_ns;
 int64_t rearm_result,rearm_begin_ns,rearm_end_ns,rearm_pending,rearm_function;
 int64_t cleanup_result,cleanup_begin_ns,cleanup_end_ns;
 Snapshot before_root,parked,held,stopped,after_cancel,observed,cleaned;
};
[[noreturn]] static void fail(const char *s) { std::printf("PX1_FAIL stage=%s errno=%d\n",s,errno);std::fflush(stdout);std::exit(1); }
static void require(bool b,const char *s) { if (!b) fail(s); }
static int64_t now() { timespec t{};require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void invoke(int fd,unsigned cmd,Record &r) { require(ioctl(fd,cmd,&r)==0,"control"); }
static void parked(const Snapshot &s) { require(s.rcu_calls==1 && s.work_calls==1 && s.work_returns==0 && s.timer_calls==0 && s.work_busy==2 && s.work_function==1 && s.state==2 && s.on_cpu==0 && s.waiters==1 && s.task_matches==1 && s.entry_retained==1 && s.function_retained==1 && s.gate_open==0,"parked-work"); }
static void hold(unsigned ms) { timespec t{0,long(ms)*1000000};require(nanosleep(&t,nullptr)==0,"hold"); }
int main() {
 const int control=open("/dev/px1shutdown",O_RDWR|O_CLOEXEC);require(control>=0,"open");unsigned index=0;
 for (unsigned mode:{0U,1U,2U}) for (unsigned ms:{3U,20U}) for (unsigned repeat=0;repeat<4;repeat++,index++) {
  Record r{};r.index=index;r.mode=mode;r.hold_ms=ms;r.repeat=repeat;invoke(control,BEGIN,r);parked(r.parked);
  const auto hold_begin=now();hold(ms);const auto hold_end=now();invoke(control,HELD,r);parked(r.held);
  invoke(control,STOP_TIMER,r);parked(r.stopped);require(r.stopped.timer_pending==0,"stopped-timer");
  invoke(control,RELEASE_WORK,r);
  const unsigned pending=mode==0;
  require(r.after_cancel.timer_pending==pending && r.after_cancel.timer_function==pending && r.after_cancel.work_busy==0 && r.after_cancel.work_returns==1 && r.after_cancel.timer_calls==0 && r.after_cancel.waiters==0,"rearm-after-stop");
  const auto observe_begin=now();hold(ms);const auto observe_end=now();invoke(control,OBSERVED,r);
  require(r.observed.timer_pending==pending && r.observed.work_calls==1 && r.observed.work_returns==1 && r.observed.timer_calls==0 && r.cleaned.timer_pending==0 && r.cleaned.timer_function==0,"observed-and-cleaned");
  invoke(control,FINISH,r);
  std::string row="PX1_ROW";auto add=[&](const std::string &k,int64_t v){row+=" "+k+"="+std::to_string(v);};
  const int64_t values[]={r.index,r.mode,r.hold_ms,r.repeat,r.early_cancel_result,r.early_cancel_begin_ns,r.early_cancel_end_ns,r.initial_arm_result,r.pre_shutdown_result,r.pre_shutdown_begin_ns,r.pre_shutdown_end_ns,
   r.root_queue_begin_ns,r.root_queue_end_ns,r.rcu_begin_ns,r.rcu_end_ns,r.rcu_softirq,r.rcu_in_task,r.queue_work_result,r.barrier_begin_ns,r.barrier_end_ns,r.work_begin_ns,r.work_end_ns,r.worker_tid,r.work_in_task,r.work_preempt,r.work_irq_disabled,
   r.stop_result,r.stop_begin_ns,r.stop_end_ns,r.release_ns,r.cancel_result,r.cancel_begin_ns,r.cancel_end_ns,r.rearm_result,r.rearm_begin_ns,r.rearm_end_ns,r.rearm_pending,r.rearm_function,r.cleanup_result,r.cleanup_begin_ns,r.cleanup_end_ns};
  const char *keys[]={"index","mode","hold_ms","repeat","early_cancel_result","early_cancel_begin_ns","early_cancel_end_ns","initial_arm_result","pre_shutdown_result","pre_shutdown_begin_ns","pre_shutdown_end_ns",
   "root_queue_begin_ns","root_queue_end_ns","rcu_begin_ns","rcu_end_ns","rcu_softirq","rcu_in_task","queue_work_result","barrier_begin_ns","barrier_end_ns","work_begin_ns","work_end_ns","worker_tid","work_in_task","work_preempt","work_irq_disabled",
   "stop_result","stop_begin_ns","stop_end_ns","release_ns","cancel_result","cancel_begin_ns","cancel_end_ns","rearm_result","rearm_begin_ns","rearm_end_ns","rearm_pending","rearm_function","cleanup_result","cleanup_begin_ns","cleanup_end_ns"};
  for (unsigned i=0;i<sizeof(values)/sizeof(values[0]);i++) add(keys[i],values[i]);
  const Snapshot snapshots[]={r.before_root,r.parked,r.held,r.stopped,r.after_cancel,r.observed,r.cleaned};const char *stages[]={"before_root","parked","held","stopped","after_cancel","observed","cleaned"};
  for (unsigned i=0;i<7;i++) { const auto &s=snapshots[i];const auto p=std::string(stages[i])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"timer_pending",s.timer_pending},{"timer_function",s.timer_function},{"work_busy",s.work_busy},{"work_function",s.work_function},{"rcu_calls",s.rcu_calls},{"work_calls",s.work_calls},{"work_returns",s.work_returns},{"timer_calls",s.timer_calls},{"state",s.state},{"on_cpu",s.on_cpu},{"waiters",s.waiters},{"task_matches",s.task_matches},{"entry_retained",s.entry_retained},{"function_retained",s.function_retained},{"gate_open",s.gate_open},{"observed_ns",s.observed_ns}}) add(p+v.first,v.second);
  }
  add("hold_begin_ns",hold_begin);add("hold_end_ns",hold_end);add("observe_begin_ns",observe_begin);add("observe_end_ns",observe_end);std::puts(row.c_str());std::fflush(stdout);
 }
 require(close(control)==0,"close");std::printf("PX1_CLIENT cases=%u rcu_callbacks=24 work_callbacks=24 timer_callbacks=0 status=pass\n",index);std::fflush(stdout);
}
