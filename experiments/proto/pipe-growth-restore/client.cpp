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
constexpr unsigned BEGIN=0x871, PARK=0x872, GROWN=0x873, RESTORED=0x874, GRACE=0x875, READOUT=0x876, RETRY=0x877, FINISH=0x878;
struct Buffer { int64_t offset,len,flags,refs,id,ops_retained; };
struct Snapshot {
 int64_t ring_size,max_usage,nr_accounted,user_accounted,head,tail,slots,bytes,ring_changed;
 int64_t waiters,worker_waiters,task_state,on_cpu,worker_completed;
 int64_t cached,cache0_id,cache0_refs,cache1_id,cache1_refs;
 Buffer buffers[3]; int64_t observed_ns;
};
struct Record {
 int64_t index,mode,tail_bytes,hold_ms,repeat,wfd,rfd;
 int64_t total_write,write_result,write_calls,write_returns,worker_pid,errors;
 int64_t write_begin_ns,write_end_ns,write_ns,grace_begin_ns,grace_end_ns;
 Snapshot seed,grown,restored,grace,readout,retry,done;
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
int main() {
 const int control=open("/dev/px1growthrestore",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,rejected=0,controls_restored=0,received_bytes=0;
 for (unsigned mode=0;mode<3;mode++) for (unsigned tail_bytes:{1U,7U,4096U})
 for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,8192)==8192,"initial-capacity");
  const std::string prefix(8192,mode==2 ? 'Q' : '#');
  if (mode!=2) require(write(fds[1],prefix.data(),prefix.size())==ssize_t(prefix.size()),"prefill");
  Record r{}; r.index=index; r.mode=mode; r.tail_bytes=tail_bytes; r.hold_ms=hold_ms;
  r.repeat=repeat; r.wfd=fds[1]; r.rfd=fds[0]; invoke(control,BEGIN,r); invoke(control,PARK,r);
  require(r.seed.ring_size==2 && r.seed.slots==2 && r.seed.bytes==8192,"full-before-growth");
  if (mode) require(r.seed.waiters==1 && r.seed.worker_waiters==1 && r.seed.task_state==1 && r.seed.on_cpu==0,"parked-native-write");
  else require(r.seed.waiters==0 && r.write_calls==0,"no-writer-control");
  const auto growth_begin_ns=now(); errno=0; const int growth_result=fcntl(fds[1],F_SETPIPE_SZ,16384);
  const int growth_errno=growth_result<0 ? errno : 0; const auto growth_end_ns=now();
  require(growth_result==16384 && !growth_errno,"grow"); invoke(control,GROWN,r);
  require(r.grown.ring_changed==1 && r.grown.ring_size==4 && r.grown.slots==(mode ? 3 : 2),"grown-occupancy");
  require(r.grown.waiters==0 && r.write_calls==int(mode!=0) && r.write_returns==int(mode!=0) && r.write_result==r.total_write,"original-write-returned");
  const auto hold_begin_ns=now(); timespec hold{0,long(hold_ms)*1000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto hold_end_ns=now();
  const auto restore_begin_ns=now(); errno=0; const int restore_result=fcntl(fds[1],F_SETPIPE_SZ,8192);
  const int restore_errno=restore_result<0 ? errno : 0; const auto restore_end_ns=now();
  require(mode ? restore_result==-1 && restore_errno==EBUSY : restore_result==8192 && restore_errno==0,"restore-verdict");
  invoke(control,RESTORED,r);
  require(r.restored.ring_changed==int(mode==0) && r.restored.ring_size==(mode ? 4 : 2),"restored-capacity");
  invoke(control,GRACE,r);
  require(r.grace.slots==r.grown.slots && r.grace.bytes==r.grown.bytes && r.grace.ring_changed==0,"grace-keeps-new-output");
  const auto read_begin_ns=now(); const auto first=read_exact(fds[0],4096); const auto read_end_ns=now();
  require(first==prefix.substr(0,4096),"first-history"); invoke(control,READOUT,r);
  const auto retry_begin_ns=now(); errno=0; const int retry_result=fcntl(fds[1],F_SETPIPE_SZ,8192);
  const int retry_errno=retry_result<0 ? errno : 0; const auto retry_end_ns=now();
  require(retry_result==8192 && !retry_errno,"restore-after-read"); invoke(control,RETRY,r);
  require(r.retry.ring_size==2 && r.retry.ring_changed==1 && r.retry.slots==(mode ? 2 : 1),"retry-state");
  require(close(fds[1])==0,"writer-close");
  const auto drain_begin_ns=now(); const auto out=first+drain(fds[0]); const auto drain_end_ns=now();
  std::string tail; if (mode) for (unsigned i=0;i<tail_bytes;i++) tail+=char('A'+i%26);
  require(out==prefix+tail,"complete-history"); invoke(control,FINISH,r);
  require(!r.errors,"probe-verdict"); require(close(fds[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(mode); FIELD(tail_bytes); FIELD(hold_ms); FIELD(repeat);
  FIELD(total_write); FIELD(write_result); FIELD(write_calls); FIELD(write_returns); FIELD(worker_pid); FIELD(errors);
  FIELD(write_begin_ns); FIELD(write_end_ns); FIELD(write_ns);
#undef FIELD
  const Snapshot states[]={r.seed,r.grown,r.restored,r.grace,r.readout,r.retry,r.done};
  const char *names[]={"seed","grown","restored","grace","readout","retry","done"};
  for (unsigned i=0;i<7;i++) {
   const auto &s=states[i]; const std::string name=std::string(names[i])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"nr_accounted",s.nr_accounted},{"user_accounted",s.user_accounted},
    {"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"ring_changed",s.ring_changed},
    {"waiters",s.waiters},{"worker_waiters",s.worker_waiters},{"task_state",s.task_state},{"on_cpu",s.on_cpu},{"worker_completed",s.worker_completed},
    {"cached",s.cached},{"cache0_id",s.cache0_id},{"cache0_refs",s.cache0_refs},{"cache1_id",s.cache1_id},{"cache1_refs",s.cache1_refs},
    {"observed_ns",s.observed_ns}}) add(name+v.first,v.second);
   for (unsigned b=0;b<3;b++) {
    const auto &v=s.buffers[b]; const auto number=std::to_string(b);
    add(name+"offset"+number,v.offset); add(name+"len"+number,v.len); add(name+"flags"+number,v.flags);
    add(name+"refs"+number,v.refs); add(name+"id"+number,v.id); add(name+"ops"+number+"_retained",v.ops_retained);
   }
  }
  add("growth_result",growth_result); add("growth_errno",growth_errno); add("restore_result",restore_result); add("restore_errno",restore_errno);
  add("retry_result",retry_result); add("retry_errno",retry_errno);
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("growth",growth_begin_ns,growth_end_ns); interval("hold",hold_begin_ns,hold_end_ns);
  interval("restore",restore_begin_ns,restore_end_ns); interval("grace",r.grace_begin_ns,r.grace_end_ns);
  interval("read",read_begin_ns,read_end_ns); interval("retry",retry_begin_ns,retry_end_ns); interval("drain",drain_begin_ns,drain_end_ns);
  add("reader_first_bytes",first.size()); add("received_bytes",out.size()); add("eof",1); add("history_errors",0);
  std::puts(row.c_str()); std::fflush(stdout);
  rejected+=mode!=0; controls_restored+=mode==0; received_bytes+=out.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u rejected=%u controls_restored=%u retries=%u received_bytes=%u status=pass\n",index,rejected,controls_restored,index,received_bytes); std::fflush(stdout);
}
