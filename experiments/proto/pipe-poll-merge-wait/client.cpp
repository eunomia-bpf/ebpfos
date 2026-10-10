#include <atomic>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <utility>
#include <fcntl.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x8c1, PARKED=0x8c2, FRESH=0x8c3, HELD=0x8c4, JOINED=0x8c5, FINISH=0x8c6;
struct BufferState { int64_t offset, len, flags, refs, tag; };
struct Snapshot {
 int64_t ring_size, max_usage, head, tail, slots, bytes, poll_usage, waiters;
 int64_t state, on_cpu, nvcsw, entry_retained, function_retained, private_retained;
 int64_t task_matches, file_matches, exclusive, key, triggered, observed_ns;
 BufferState buffers[2];
};
struct Record {
 int64_t index, seed_request_bytes, fresh_request_bytes, hold_ms, repeat, rfd, wfd, ffd, poll_tid;
 int64_t files_distinct, pipe_shared, ops_equal, original_nonblock, fresh_nonblock;
 Snapshot initial, parked, fresh, held, joined;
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
static void sleeping(const Snapshot &s) {
 require(s.waiters==1 && s.state==1 && s.on_cpu==0 && s.entry_retained==1 && s.function_retained==1 && s.private_retained==1 && s.task_matches==1 && s.file_matches==1 && s.exclusive==0 && s.key==284,"native-poll-registration");
}
int main() {
 const int control=open("/dev/px1pollmergewait",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,total_bytes=0,merged=0,rejected=0;
 for (unsigned seed:{1U,7U,4096U}) for (unsigned request:{1U,7U})
 for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,8192)==8192,"capacity");
  const int fresh_fd=open(("/proc/self/fd/"+std::to_string(fds[1])).c_str(),O_WRONLY|O_NONBLOCK|O_CLOEXEC);
  require(fresh_fd>=0,"fresh-open");
  const std::string prefix(4096,'#'), seed_data(seed,'B'), fresh_data(request,'D');
  require(write(fds[1],prefix.data(),prefix.size())==4096,"prefix-write");
  require(write(fds[1],seed_data.data(),seed_data.size())==int(seed),"seed-write");
  Record r{};r.index=index;r.seed_request_bytes=seed;r.fresh_request_bytes=request;r.hold_ms=hold_ms;r.repeat=repeat;r.rfd=fds[0];r.wfd=fds[1];r.ffd=fresh_fd;
  invoke(control,BEGIN,r);
  require(r.files_distinct==1 && r.pipe_shared==1 && r.ops_equal==1 && r.original_nonblock==0 && r.fresh_nonblock==1,"independent-nonblocking-file");
  std::atomic<int64_t> tid{0}; std::atomic<unsigned> done{0};
  int64_t poll_begin=0,poll_end=0; int poll_result=0,poll_errno=0,poll_mask=0;unsigned poll_calls=0,poll_returns=0;
  std::thread poller([&] {
   pollfd fd{fds[1],POLLOUT|POLLWRNORM,0};
   poll_begin=now();tid.store(syscall(SYS_gettid),std::memory_order_release);
   poll_calls++;errno=0;poll_result=poll(&fd,1,2000);poll_errno=poll_result<0 ? errno : 0;poll_returns++;
   poll_mask=fd.revents;poll_end=now();done.store(1,std::memory_order_release);
  });
  while (!(r.poll_tid=tid.load(std::memory_order_acquire))) std::this_thread::yield();
  invoke(control,PARKED,r);sleeping(r.parked);require(done.load(std::memory_order_acquire)==0,"poll-parked");
  errno=0;const auto fresh_begin=now();const auto fresh_result=write(fresh_fd,fresh_data.data(),fresh_data.size());
  const int fresh_errno=fresh_result<0 ? errno : 0;const auto fresh_end=now();
  const bool room=seed<4096;
  require(room ? fresh_result==int(request) && fresh_errno==0 : fresh_result==-1 && fresh_errno==EAGAIN,"fresh-result");
  invoke(control,FRESH,r);sleeping(r.fresh);const auto done_after_fresh=done.load(std::memory_order_acquire);
  require(done_after_fresh==0,"poll-still-waiting-after-write");
  const auto hold_begin=now();timespec hold{0,long(hold_ms)*1000000};require(nanosleep(&hold,nullptr)==0,"hold");const auto hold_end=now();
  invoke(control,HELD,r);sleeping(r.held);const auto done_after_hold=done.load(std::memory_order_acquire);
  require(done_after_hold==0,"poll-still-waiting-after-hold");
  const int original_flags=fcntl(fds[1],F_GETFL);require(original_flags==O_WRONLY,"original-blocking");
  const auto release_begin=now();const auto first=read_exact(fds[0],4096);const auto release_end=now();
  require(first==prefix,"release-history");poller.join();const auto joined_ns=now();
  require(poll_calls==1 && poll_returns==1 && poll_result==1 && poll_errno==0 && poll_mask==(POLLOUT|POLLWRNORM),"one-native-poll-return");
  invoke(control,JOINED,r);require(r.joined.waiters==0 && r.joined.slots==1,"registration-removed");
  require(close(fresh_fd)==0 && close(fds[1])==0,"writer-close");
  const auto drain_begin=now();const auto out=first+drain(fds[0]);const auto drain_end=now();
  require(out==prefix+seed_data+(room ? fresh_data : ""),"complete-history");
  require(close(fds[0])==0,"reader-close");invoke(control,FINISH,r);
  std::string row="PX1_ROW";auto add=[&](const std::string &name,int64_t value){row+=" "+name+"="+std::to_string(value);};
  add("index",index);add("seed_request_bytes",seed);add("fresh_request_bytes",request);add("hold_ms",hold_ms);add("repeat",repeat);add("poll_tid",r.poll_tid);
  add("files_distinct",r.files_distinct);add("pipe_shared",r.pipe_shared);add("ops_equal",r.ops_equal);add("original_nonblock",r.original_nonblock);add("fresh_nonblock",r.fresh_nonblock);
  const Snapshot states[]={r.initial,r.parked,r.fresh,r.held,r.joined};const char *names[]={"initial","parked","fresh","held","joined"};
  for (unsigned j=0;j<5;j++) {
   const auto &s=states[j];const auto p=std::string(names[j])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"poll_usage",s.poll_usage},{"waiters",s.waiters},
    {"state",s.state},{"on_cpu",s.on_cpu},{"nvcsw",s.nvcsw},{"entry_retained",s.entry_retained},{"function_retained",s.function_retained},{"private_retained",s.private_retained},{"task_matches",s.task_matches},{"file_matches",s.file_matches},{"exclusive",s.exclusive},{"key",s.key},{"triggered",s.triggered},{"observed_ns",s.observed_ns}}) add(p+v.first,v.second);
   for (unsigned i=0;i<2;i++) {
    const auto &b=s.buffers[i];const auto bp=p+"buffer"+std::to_string(i)+"_";
    for (const auto &v:{std::pair<const char*,int64_t>{"offset",b.offset},{"len",b.len},{"flags",b.flags},{"refs",b.refs},{"tag",b.tag}}) add(bp+v.first,v.second);
   }
  }
  auto interval=[&](const std::string &name,int64_t begin,int64_t end){add(name+"_begin_ns",begin);add(name+"_end_ns",end);add(name+"_ns",end-begin);};
  interval("poll",poll_begin,poll_end);interval("fresh_write",fresh_begin,fresh_end);interval("hold",hold_begin,hold_end);interval("release",release_begin,release_end);interval("drain",drain_begin,drain_end);
  add("joined_ns",joined_ns);add("poll_calls",poll_calls);add("poll_returns",poll_returns);add("poll_result",poll_result);add("poll_errno",poll_errno);add("poll_mask",poll_mask);
  add("done_after_fresh",done_after_fresh);add("done_after_hold",done_after_hold);add("fresh_result",fresh_result);add("fresh_errno",fresh_errno);add("original_flags",original_flags);
  add("received_bytes",out.size());add("eof",1);add("history_errors",0);
  std::puts(row.c_str());std::fflush(stdout);total_bytes+=out.size();merged+=room;rejected+=!room;
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u polls=24 fresh_attempts=24 merged=%u rejected=%u received_bytes=%u status=pass\n",index,merged,rejected,total_bytes);std::fflush(stdout);
}
