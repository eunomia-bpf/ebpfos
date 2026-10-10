#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <poll.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x8a1, GROWN=0x8a2, FRESH=0x8a3, HELD=0x8a4, JOIN=0x8a5, POLLED=0x8a6, VACANT=0x8a7, FINISH=0x8a8;
struct WaitState { int64_t state, on_cpu, entry_retained, function_retained, exclusive, nvcsw, rank; };
struct BufferState { int64_t offset, len, flags, refs, original_id, tag; };
struct Snapshot {
 int64_t ring_size, max_usage, nr_accounted, head, tail, slots, bytes, ring_changed, waiters, waiter_mask, done_mask, observed_ns, poll_usage;
 WaitState waits[3]; BufferState buffers[4];
};
struct WriterResult { int64_t pid, calls, returns, result, begin_ns, end_ns; };
struct Record {
 int64_t index, writers, chunk_bytes, fresh_bytes, hold_ms, repeat, wfd, rfd, ffd;
 int64_t files_distinct, pipe_shared, ops_equal, original_nonblock, fresh_nonblock;
 WriterResult workers[3]; Snapshot parked, grown, polled, fresh, held, joined, vacant;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
struct PollResult { int64_t result, original_mask, fresh_mask, begin_ns, end_ns; };
static PollResult ready(int original,int fresh,bool vacant) {
 pollfd fds[]={{original,POLLOUT|POLLWRNORM,0},{fresh,POLLOUT|POLLWRNORM,0}};
 const auto begin=now(); const int result=poll(fds,2,0); const auto end=now();
 const int expected=vacant ? POLLOUT|POLLWRNORM : 0;
 require(result==(vacant ? 2 : 0) && fds[0].revents==expected && fds[1].revents==expected,"slot-readiness");
 return {result,fds[0].revents,fds[1].revents,begin,end};
}
static void invoke(int fd,unsigned cmd,Record &r) {
 const int result=ioctl(fd,cmd,&r);
 if (result) std::printf("PX1_DIAGNOSTIC index=%lld cmd=%u grown_done=%lld grown_waiters=%lld grown_mask=%lld\n",
   static_cast<long long>(r.index),cmd,static_cast<long long>(r.grown.done_mask),static_cast<long long>(r.grown.waiters),static_cast<long long>(r.grown.waiter_mask));
 require(result==0,"control");
}
static std::string read_exact(int fd,size_t size) {
 char buffer[8192]; std::string out;
 while (out.size()<size) { const auto n=read(fd,buffer,size-out.size()); require(n>0,"read-exact"); out.append(buffer,size_t(n)); }
 return out;
}
static std::string drain(int fd) {
 char buffer[8192]; std::string out;
 for (;;) { const auto n=read(fd,buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) return out; out.append(buffer,size_t(n)); }
}
static void waiting(const Snapshot &s,unsigned writers,bool grown) {
 const unsigned mask=grown ? (writers==3 ? 4 : 0) : (1U<<writers)-1;
 require(s.waiters==(grown ? writers-2 : writers) && s.waiter_mask==mask && s.done_mask==(grown ? 3 : 0),"wait-and-completion-counts");
 for (unsigned i=0;i<writers;i++) if (mask&(1U<<i)) {
  const auto &w=s.waits[i];
  require(w.state==1 && w.on_cpu==0 && w.entry_retained==1 && w.function_retained==1 && w.exclusive==1,"original-sleeping-entry");
  require(w.rank==int(grown ? 1 : i+1),"observed-queue-order");
 }
}
int main() {
 const int control=open("/dev/px1mergepoll",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,total_bytes=0,merged=0,rejected=0;
 constexpr unsigned writers=3;
 for (unsigned chunk:{1U,7U,4096U}) for (unsigned fresh_bytes:{1U,7U})
 for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,8192)==8192,"initial-capacity");
  const auto path="/proc/self/fd/"+std::to_string(fds[1]);
  const int fresh_fd=open(path.c_str(),O_WRONLY|O_NONBLOCK|O_CLOEXEC); require(fresh_fd>=0,"open-fresh-writer");
  const std::string prefix(8192,'#'); require(write(fds[1],prefix.data(),prefix.size())==ssize_t(prefix.size()),"prefill");
  Record r{}; r.index=index; r.writers=writers; r.chunk_bytes=chunk; r.fresh_bytes=fresh_bytes;
  r.hold_ms=hold_ms; r.repeat=repeat; r.wfd=fds[1]; r.rfd=fds[0]; r.ffd=fresh_fd;
  invoke(control,BEGIN,r); waiting(r.parked,writers,false);
  require(r.files_distinct==1 && r.pipe_shared==1 && r.ops_equal==1 && r.original_nonblock==0 && r.fresh_nonblock==1,"independent-nonblocking-file");
  require(r.parked.ring_size==2 && r.parked.slots==2 && r.parked.bytes==8192,"initial-full-ring");
  const auto resize_begin=now(); const int resized=fcntl(fds[1],F_SETPIPE_SZ,16384); const auto resize_end=now();
  require(resized==16384,"growth"); invoke(control,GROWN,r); waiting(r.grown,writers,true);
  require(r.grown.ring_size==4 && r.grown.slots==4 && r.grown.bytes==8192+2*chunk,"two-slots-used");
  const auto poll_before=ready(fds[1],fresh_fd,false); invoke(control,POLLED,r); waiting(r.polled,writers,true);
  const std::string fresh_data(fresh_bytes,'D');
  errno=0; const auto fresh_begin=now(); const auto fresh_result=write(fresh_fd,fresh_data.data(),fresh_data.size());
  const int fresh_errno=fresh_result<0 ? errno : 0; const auto fresh_end=now();
  const bool room=chunk<4096;
  require(room ? fresh_result==int(fresh_bytes) && fresh_errno==0 : fresh_result==-1 && fresh_errno==EAGAIN,"fresh-merge-or-no-room");
  const auto poll_after=ready(fds[1],fresh_fd,false);
  invoke(control,FRESH,r); waiting(r.fresh,writers,true);
  const int original_flags_after_fresh=fcntl(fds[1],F_GETFL);
  require(original_flags_after_fresh>=0 && !(original_flags_after_fresh&O_NONBLOCK),"old-file-remains-blocking");
  require(r.fresh.head==4 && r.fresh.tail==0 && r.fresh.slots==4 && r.fresh.bytes==8192+2*chunk+(room ? fresh_bytes : 0),"fresh-uses-no-slot");
  const auto hold_begin=now(); timespec hold{0,long(hold_ms)*1000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto hold_end=now();
  invoke(control,HELD,r); waiting(r.held,writers,true);
  const auto release_begin=now(); const auto first=read_exact(fds[0],4096); const auto release_end=now();
  require(first==prefix.substr(0,4096),"release-history"); invoke(control,JOIN,r);
  for (unsigned i=0;i<writers;i++) require(r.workers[i].calls==1 && r.workers[i].returns==1 && r.workers[i].result==chunk,"one-write-per-worker");
  require(r.joined.done_mask==(1U<<writers)-1 && r.joined.waiters==0,"all-joined");
  const auto poll_joined=ready(fds[1],fresh_fd,false);
  const auto vacancy_begin=now(); const auto second=read_exact(fds[0],4096); const auto vacancy_end=now();
  require(second==prefix.substr(4096),"second-page-history");
  const auto poll_vacant=ready(fds[1],fresh_fd,true); invoke(control,VACANT,r);
  require(r.vacant.head==5 && r.vacant.tail==2 && r.vacant.slots==3 && r.vacant.waiters==0 && r.vacant.done_mask==7,"free-slot-control");
  require(close(fresh_fd)==0,"fresh-writer-close");
  require(close(fds[1])==0,"writer-close"); const auto drain_begin=now(); const auto out=first+second+drain(fds[0]); const auto drain_end=now();
  std::string expected=prefix+std::string(chunk,'A')+std::string(chunk,'B')+(room ? fresh_data : "")+std::string(chunk,'C');
  require(out==expected,"ordered-complete-history"); require(close(fds[0])==0,"reader-close"); invoke(control,FINISH,r);
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
  add("index",index); add("writers",writers); add("chunk_bytes",chunk); add("fresh_request_bytes",fresh_bytes); add("hold_ms",hold_ms); add("repeat",repeat);
  add("files_distinct",r.files_distinct); add("pipe_shared",r.pipe_shared); add("ops_equal",r.ops_equal); add("original_nonblock",r.original_nonblock); add("fresh_nonblock",r.fresh_nonblock);
  for (unsigned i=0;i<3;i++) {
   const auto &w=r.workers[i]; const auto p="worker"+std::to_string(i)+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"pid",w.pid},{"calls",w.calls},{"returns",w.returns},{"result",w.result},{"begin_ns",w.begin_ns},{"end_ns",w.end_ns}}) add(p+v.first,v.second);
  }
  const Snapshot states[]={r.parked,r.grown,r.polled,r.fresh,r.held,r.joined,r.vacant}; const char *names[]={"parked","grown","polled","fresh","held","joined","vacant"};
  for (unsigned j=0;j<7;j++) {
   const auto &s=states[j]; const auto p=std::string(names[j])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"nr_accounted",s.nr_accounted},
    {"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"ring_changed",s.ring_changed},
    {"waiters",s.waiters},{"waiter_mask",s.waiter_mask},{"done_mask",s.done_mask},{"observed_ns",s.observed_ns},{"poll_usage",s.poll_usage}}) add(p+v.first,v.second);
   for (unsigned i=0;i<3;i++) {
    const auto &w=s.waits[i]; const auto wp=p+"wait"+std::to_string(i)+"_";
    for (const auto &v:{std::pair<const char*,int64_t>{"state",w.state},{"on_cpu",w.on_cpu},{"entry_retained",w.entry_retained},
     {"function_retained",w.function_retained},{"exclusive",w.exclusive},{"nvcsw",w.nvcsw},{"rank",w.rank}}) add(wp+v.first,v.second);
   }
   for (unsigned i=0;i<4;i++) {
    const auto &b=s.buffers[i]; const auto bp=p+"buffer"+std::to_string(i)+"_";
    for (const auto &v:{std::pair<const char*,int64_t>{"offset",b.offset},{"len",b.len},{"flags",b.flags},{"refs",b.refs},{"original_id",b.original_id},{"tag",b.tag}}) add(bp+v.first,v.second);
   }
  }
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("resize",resize_begin,resize_end); interval("fresh_write",fresh_begin,fresh_end);
  const PollResult polls[]={poll_before,poll_after,poll_joined,poll_vacant};
  const char *poll_names[]={"before","after","joined","vacant"};
  for (unsigned j=0;j<4;j++) {
   const auto &p=polls[j]; const auto name=std::string("poll_")+poll_names[j];
   add(name+"_result",p.result); add(name+"_original_mask",p.original_mask); add(name+"_fresh_mask",p.fresh_mask);
   interval(name,p.begin_ns,p.end_ns);
  }
  interval("vacancy",vacancy_begin,vacancy_end);
  interval("hold",hold_begin,hold_end); interval("release",release_begin,release_end); interval("drain",drain_begin,drain_end);
  add("fresh_result",fresh_result); add("fresh_errno",fresh_errno); add("original_flags_after_fresh",original_flags_after_fresh);
  add("resize_result",resized); add("received_bytes",out.size()); add("eof",1); add("history_errors",0);
  std::puts(row.c_str()); std::fflush(stdout); total_bytes+=out.size(); merged+=room; rejected+=!room;
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u old_writes=72 fresh_attempts=24 merged=%u rejected=%u received_bytes=%u status=pass\n",index,merged,rejected,total_bytes); std::fflush(stdout);
}
