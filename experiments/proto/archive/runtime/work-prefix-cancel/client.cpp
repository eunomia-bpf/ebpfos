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
constexpr unsigned BEGIN=0x901,HELD=0x902,START_DRAIN=0x903,DRAIN_HELD=0x904,RELEASE_WORK=0x905,OBSERVED=0x906,FINISH=0x907;
struct Snapshot {
 int64_t timer_pending,timer_function,work_busy,work_function,rcu_calls,timer_calls,work_calls,work_returns;
 int64_t state,on_cpu,waiters,task_matches,entry_retained,function_retained,gate_open,drain_state,drain_on_cpu,drain_done,observed_ns,consumed_bytes,read_calls,content_errors;
};
struct Event { int64_t begin_ns,end_ns,tid,in_task,preempt,irq_disabled,rearm_result,rearm_pending,prefix_result,prefix_ns,suffix_result,suffix_ns; };
struct Record {
 int64_t index,mode,hold_ms,repeat,read_fd,width,root_queue_ns,rcu_begin_ns,rcu_end_ns,root_work_result,barrier_begin_ns,barrier_end_ns;
 int64_t arm_begin_ns,arm_end_ns,arm_result,timer_begin_ns,timer_end_ns,timer_work_result,timer_softirq,timer_in_task;
 int64_t stop_begin_ns,stop_end_ns,stop_result,drain_begin_ns,drain_end_ns,drain_result,release_ns,join_begin_ns,join_end_ns,join_result,overlap_errors;
 Event events[2]; Snapshot parked,queued,held,stopped,draining,drain_held,joined,observed;
};
[[noreturn]] static void fail(const char *s) { std::printf("PX1_FAIL stage=%s errno=%d\n",s,errno);std::fflush(stdout);std::exit(1); }
static void require(bool b,const char *s) { if (!b) fail(s); }
static int64_t now() { timespec t{};require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void hold(unsigned ms) { timespec t{0,long(ms)*1000000};require(nanosleep(&t,nullptr)==0,"hold"); }
static void invoke(int fd,unsigned cmd,Record &r) { require(ioctl(fd,cmd,&r)==0,"control"); }
static void asleep(const Snapshot &s,unsigned busy,unsigned timers) {
 require(s.work_busy==busy && s.rcu_calls==1 && s.timer_calls==timers && s.work_calls==1 && s.work_returns==0 && s.state==2 && s.on_cpu==0 && s.waiters==1 && s.task_matches==1 && s.entry_retained==1 && s.function_retained==1 && s.gate_open==0,"sleeping-first-work");
}
int main() {
 const int fd=open("/dev/px1prefixcancel",O_RDWR|O_CLOEXEC);require(fd>=0,"open");unsigned index=0,work_total=0;
 for (unsigned mode:{0U,1U}) for (unsigned width:{1U,7U,64U}) for (unsigned ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2];require(pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0,"pipe");
  std::string input;for (unsigned chunk=0;chunk<4;chunk++) input+=std::string(width,char('A'+chunk));
  require(write(pipefd[1],input.data(),input.size())==ssize_t(input.size()),"fill-pipe");require(close(pipefd[1])==0,"close-writer");
  Record r{};r.index=index;r.mode=mode;r.hold_ms=ms;r.repeat=repeat;r.read_fd=pipefd[0];r.width=width;invoke(fd,BEGIN,r);asleep(r.parked,2,0);asleep(r.queued,3,1);
  const auto hold_begin=now();hold(ms);const auto hold_end=now();invoke(fd,HELD,r);asleep(r.held,3,1);
  invoke(fd,START_DRAIN,r);asleep(r.stopped,3,1);asleep(r.draining,mode==0 ? 2 : 3,1);
  const auto drain_hold_begin=now();hold(ms);const auto drain_hold_end=now();invoke(fd,DRAIN_HELD,r);asleep(r.drain_held,mode==0 ? 2 : 3,1);
  require(r.drain_held.drain_done==0 && r.drain_held.drain_state==2 && r.drain_held.drain_on_cpu==0,"blocked-drain");
  require(r.drain_held.consumed_bytes==width && r.drain_held.read_calls==1 && r.drain_held.content_errors==0,"retained-prefix");
  invoke(fd,RELEASE_WORK,r);const unsigned expected=mode==0 ? 1 : 2;
  require(r.joined.work_calls==expected && r.joined.work_returns==expected && r.joined.work_busy==0 && r.joined.timer_pending==0 && r.joined.timer_function==0 && r.joined.waiters==0 && r.joined.drain_done==1 && r.drain_result==1 && r.join_result==0 && r.overlap_errors==0,"joined-drain");
  const auto observe_begin=now();hold(ms);const auto observe_end=now();invoke(fd,OBSERVED,r);
  require(r.observed.work_calls==expected && r.observed.work_returns==expected && r.observed.work_busy==0 && r.observed.timer_calls==1 && r.observed.timer_pending==0,"stable-after-drain");
  require(r.observed.consumed_bytes==2*width*expected && r.observed.read_calls==2*expected && r.observed.content_errors==0,"consumed-history");
  std::string residual;char bytes[256];int eof=0;
  for (;;) { const auto n=read(pipefd[0],bytes,sizeof(bytes));require(n>=0,"read-residual");if (!n) { eof=1;break; } residual.append(bytes,size_t(n)); }
  require(residual==(mode==0 ? input.substr(2*width) : std::string()),"residual-history");
  invoke(fd,FINISH,r);require(close(pipefd[0])==0,"close-reader");work_total+=expected;
  std::string row="PX1_ROW";auto add=[&](const std::string &k,int64_t v){row+=" "+k+"="+std::to_string(v);};
  const int64_t values[]={r.index,r.mode,r.hold_ms,r.repeat,r.read_fd,r.width,r.root_queue_ns,r.rcu_begin_ns,r.rcu_end_ns,r.root_work_result,r.barrier_begin_ns,r.barrier_end_ns,r.arm_begin_ns,r.arm_end_ns,r.arm_result,r.timer_begin_ns,r.timer_end_ns,r.timer_work_result,r.timer_softirq,r.timer_in_task,r.stop_begin_ns,r.stop_end_ns,r.stop_result,r.drain_begin_ns,r.drain_end_ns,r.drain_result,r.release_ns,r.join_begin_ns,r.join_end_ns,r.join_result,r.overlap_errors};
  const char *keys[]={"index","mode","hold_ms","repeat","read_fd","width","root_queue_ns","rcu_begin_ns","rcu_end_ns","root_work_result","barrier_begin_ns","barrier_end_ns","arm_begin_ns","arm_end_ns","arm_result","timer_begin_ns","timer_end_ns","timer_work_result","timer_softirq","timer_in_task","stop_begin_ns","stop_end_ns","stop_result","drain_begin_ns","drain_end_ns","drain_result","release_ns","join_begin_ns","join_end_ns","join_result","overlap_errors"};
  for (unsigned i=0;i<sizeof(values)/sizeof(values[0]);i++) add(keys[i],values[i]);
  for (unsigned i=0;i<2;i++) { const auto &e=r.events[i];const auto p="work"+std::to_string(i)+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"begin_ns",e.begin_ns},{"end_ns",e.end_ns},{"tid",e.tid},{"in_task",e.in_task},{"preempt",e.preempt},{"irq_disabled",e.irq_disabled},{"rearm_result",e.rearm_result},{"rearm_pending",e.rearm_pending},{"prefix_result",e.prefix_result},{"prefix_ns",e.prefix_ns},{"suffix_result",e.suffix_result},{"suffix_ns",e.suffix_ns}}) add(p+v.first,v.second);
  }
  const Snapshot states[]={r.parked,r.queued,r.held,r.stopped,r.draining,r.drain_held,r.joined,r.observed};const char *stages[]={"parked","queued","held","stopped","draining","drain_held","joined","observed"};
  for (unsigned i=0;i<8;i++) { const auto &s=states[i];const auto p=std::string(stages[i])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"timer_pending",s.timer_pending},{"timer_function",s.timer_function},{"work_busy",s.work_busy},{"work_function",s.work_function},{"rcu_calls",s.rcu_calls},{"timer_calls",s.timer_calls},{"work_calls",s.work_calls},{"work_returns",s.work_returns},{"state",s.state},{"on_cpu",s.on_cpu},{"waiters",s.waiters},{"task_matches",s.task_matches},{"entry_retained",s.entry_retained},{"function_retained",s.function_retained},{"gate_open",s.gate_open},{"drain_state",s.drain_state},{"drain_on_cpu",s.drain_on_cpu},{"drain_done",s.drain_done},{"observed_ns",s.observed_ns},{"consumed_bytes",s.consumed_bytes},{"read_calls",s.read_calls},{"content_errors",s.content_errors}}) add(p+v.first,v.second);
  }
  add("residual_bytes",residual.size());add("eof",eof);add("history_errors",0);
  add("hold_begin_ns",hold_begin);add("hold_end_ns",hold_end);add("drain_hold_begin_ns",drain_hold_begin);add("drain_hold_end_ns",drain_hold_end);add("observe_begin_ns",observe_begin);add("observe_end_ns",observe_end);std::puts(row.c_str());std::fflush(stdout);
 }
 require(close(fd)==0,"close");std::printf("PX1_CLIENT cases=%u rcu_callbacks=24 timer_callbacks=24 work_callbacks=%u status=pass\n",index,work_total);std::fflush(stdout);
}
