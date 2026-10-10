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
constexpr unsigned BEGIN=0x861, PARK=0x862, RESIZED=0x863, HELD=0x864, JOIN=0x865, FINISH=0x866;
struct Snapshot {
 int64_t ring_size, max_usage, nr_accounted, user_accounted, head, tail, slots, bytes, ring_changed;
 int64_t waiters, worker_waiters, entry_retained, function_retained, task_state, on_cpu, completed, nvcsw;
 int64_t offset0, len0, flags0, refs0, id0, ops0_retained;
 int64_t offset1, len1, flags1, refs1, id1, ops1_retained;
 int64_t offset2, len2, flags2, refs2, id2, ops2_retained;
 int64_t observed_ns;
};
struct Record {
 int64_t index, progress, path, tail_bytes, hold_ms, repeat, wfd, rfd;
 int64_t total_write, write_result, write_calls, write_returns, worker_pid, errors;
 int64_t write_begin_ns, write_end_ns, write_ns;
 Snapshot parked, resized, held, joined;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void invoke(int fd,unsigned cmd,Record &r) { require(ioctl(fd,cmd,&r)==0,"control"); }
static std::string read_exact(int fd,size_t size) {
 char buffer[8192]; std::string out;
 while (out.size()<size) { const auto n=read(fd,buffer,size-out.size()); require(n>0,"read-exact"); out.append(buffer,size_t(n)); }
 return out;
}
static std::string drain(int fd) {
 char buffer[8192]; std::string out;
 for (;;) { const auto n=read(fd,buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) return out; out.append(buffer,size_t(n)); }
}
static void waiting(const Snapshot &s) {
 require(s.waiters==1 && s.worker_waiters==1 && s.entry_retained==1 && s.function_retained==1,"original-wait-entry");
 require(s.task_state==1 && s.on_cpu==0 && s.completed==0,"sleeping-write");
}
int main() {
 const int control=open("/dev/px1resizewait",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, grown_without_read=0, retained_waits=0, received_bytes=0;
 for (unsigned progress=0;progress<2;progress++) for (unsigned path=0;path<3;path++)
 for (unsigned tail_bytes:{1U,7U}) for (unsigned hold_ms:{3U,20U})
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,8192)==8192,"initial-capacity");
  const std::string prefix(8192,progress ? 'Q' : '#');
  if (!progress) require(write(fds[1],prefix.data(),prefix.size())==ssize_t(prefix.size()),"prefill");
  Record r{}; r.index=index; r.progress=progress; r.path=path; r.tail_bytes=tail_bytes;
  r.hold_ms=hold_ms; r.repeat=repeat; r.wfd=fds[1]; r.rfd=fds[0];
  invoke(control,BEGIN,r); invoke(control,PARK,r); waiting(r.parked);
  require(r.parked.ring_size==2 && r.parked.slots==2 && r.parked.bytes==8192,"full-before-resize");
  const unsigned requested=path==0 ? 4096 : path==1 ? 8192 : 16384;
  errno=0; const auto resize_begin_ns=now(); const int resize_result=fcntl(fds[1],F_SETPIPE_SZ,requested);
  const int resize_errno=resize_result<0 ? errno : 0; const auto resize_end_ns=now();
  require(path ? resize_result==int(requested) && resize_errno==0 : resize_result==-1 && resize_errno==EBUSY,"resize-verdict");
  invoke(control,RESIZED,r);
  require(r.resized.ring_changed==int(path!=0),"array-replacement");
  require(r.resized.ring_size==(path==2 ? 4 : 2),"resized-capacity");
  if (path<2) waiting(r.resized);
  else require(r.resized.completed==1 && r.resized.waiters==0,"grown-write-completed");
  const auto hold_begin_ns=now(); timespec hold{0,long(hold_ms)*1000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto hold_end_ns=now();
  invoke(control,HELD,r);
  if (path<2) waiting(r.held);
  else require(r.held.completed==1 && r.held.waiters==0,"grown-stays-completed");
  std::string first; int64_t release_begin_ns=0,release_end_ns=0;
  if (path<2) {
   release_begin_ns=now(); first=read_exact(fds[0],4096); release_end_ns=now();
   require(first==prefix.substr(0,4096),"release-history");
  }
  invoke(control,JOIN,r);
  require(r.write_calls==1 && r.write_returns==1 && r.write_result==r.total_write && !r.errors,"one-native-write");
  invoke(control,FINISH,r);
  require(close(fds[1])==0,"writer-close");
  std::string tail; for (unsigned i=0;i<tail_bytes;i++) tail+=char('A'+i);
  const auto drain_begin_ns=now(); const auto out=first+drain(fds[0]); const auto drain_end_ns=now();
  require(out==prefix+tail,"complete-history"); require(close(fds[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(progress); FIELD(path); FIELD(tail_bytes); FIELD(hold_ms); FIELD(repeat);
  FIELD(total_write); FIELD(write_result); FIELD(write_calls); FIELD(write_returns); FIELD(worker_pid); FIELD(errors);
  FIELD(write_begin_ns); FIELD(write_end_ns); FIELD(write_ns);
#undef FIELD
  const Snapshot states[]={r.parked,r.resized,r.held,r.joined}; const char *names[]={"parked","resized","held","joined"};
  for (unsigned i=0;i<4;i++) {
   const auto &s=states[i]; const std::string name=std::string(names[i])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"nr_accounted",s.nr_accounted},{"user_accounted",s.user_accounted},
    {"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"ring_changed",s.ring_changed},
    {"waiters",s.waiters},{"worker_waiters",s.worker_waiters},{"entry_retained",s.entry_retained},{"function_retained",s.function_retained},
    {"task_state",s.task_state},{"on_cpu",s.on_cpu},{"completed",s.completed},{"nvcsw",s.nvcsw},
    {"offset0",s.offset0},{"len0",s.len0},{"flags0",s.flags0},{"refs0",s.refs0},{"id0",s.id0},{"ops0_retained",s.ops0_retained},
    {"offset1",s.offset1},{"len1",s.len1},{"flags1",s.flags1},{"refs1",s.refs1},{"id1",s.id1},{"ops1_retained",s.ops1_retained},
    {"offset2",s.offset2},{"len2",s.len2},{"flags2",s.flags2},{"refs2",s.refs2},{"id2",s.id2},{"ops2_retained",s.ops2_retained},
    {"observed_ns",s.observed_ns}}) add(name+v.first,v.second);
  }
  add("resize_requested",requested); add("resize_result",resize_result); add("resize_errno",resize_errno);
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("resize",resize_begin_ns,resize_end_ns); interval("hold",hold_begin_ns,hold_end_ns);
  interval("release",release_begin_ns,release_end_ns); interval("drain",drain_begin_ns,drain_end_ns);
  add("reader_release_bytes",first.size()); add("received_bytes",out.size()); add("eof",1); add("history_errors",0);
  std::puts(row.c_str()); std::fflush(stdout);
  grown_without_read+=path==2; retained_waits+=path<2; received_bytes+=out.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u grown_without_read=%u retained_waits=%u received_bytes=%u status=pass\n",index,grown_without_read,retained_waits,received_bytes); std::fflush(stdout);
}
