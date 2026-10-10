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
constexpr unsigned SNAP=0x841, START=0x842, FINISH=0x843, GRACE=0x844;
struct Snapshot {
 int64_t rfd, ring_size, max_usage, nr_accounted, head, tail, slots, bytes, ring_changed, ops_in_ring;
 int64_t offset0, len0, flags0, refs0, id0, offset1, len1, flags1, refs1, id1;
 int64_t cached, cache0_id, cache0_refs, cache1_id, cache1_refs;
 int64_t grace_begin_ns, grace_end_ns;
};
[[noreturn]] static void fail(const char *stage) {
 std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1);
}
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() {
 timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");
 return int64_t(t.tv_sec)*1000000000+t.tv_nsec;
}
static Snapshot inspect(int control,int fd,unsigned cmd=SNAP) {
 Snapshot s{}; s.rfd=fd; require(ioctl(control,cmd,&s)==0,"snapshot"); return s;
}
static std::string read_exact(int fd,size_t bytes) {
 char buffer[8192]; std::string result;
 while (result.size()<bytes) {
  const auto n=read(fd,buffer,bytes-result.size()); require(n>0,"warm-read");
  result.append(buffer,size_t(n));
 }
 return result;
}
static std::string drain(int fd) {
 char buffer[8192]; std::string result;
 for (;;) {
  const auto n=read(fd,buffer,sizeof(buffer)); require(n>=0,"drain");
  if (!n) return result;
  result.append(buffer,size_t(n));
 }
}
static void retained(const Snapshot &s,unsigned warm_pages) {
 require(s.slots==0 && s.bytes==0 && s.ops_in_ring==0 && s.cached==warm_pages,"empty-cache-count");
 require(s.cache0_id==1 && s.cache0_refs==1,"first-cache-retained");
 require(s.cache1_id==(warm_pages==2 ? 2 : 0) && s.cache1_refs==(warm_pages==2 ? 1 : 0),"second-cache-retained");
}
int main() {
 const int control=open("/dev/px1ringcache",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, resize_calls=0, two_cached_one_slot=0, received_bytes=0;
 for (unsigned warm_pages:{1U,2U}) for (unsigned path=0;path<4;path++)
 for (unsigned rewrite_size:{1U,7U,4096U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,8192)==8192,"initial-capacity");
  const int flags=fcntl(fds[1],F_GETFL); require(flags>=0 && !(flags&O_DIRECT),"ordinary-writer");
  const std::string warm(warm_pages*4096,'#'), rewrite(rewrite_size,'N');
  require(write(fds[1],warm.data(),warm.size())==ssize_t(warm.size()),"warm-write");
  Snapshot states[7]{}; states[0]=inspect(control,fds[0],START);
  require(read_exact(fds[0],warm.size())==warm,"warm-history");
  states[1]=inspect(control,fds[0]); retained(states[1],warm_pages);
  const unsigned request1=path==0 ? 8192 : path==2 ? 16384 : 4096;
  const auto resize1_begin_ns=now(); const int result1=fcntl(fds[1],F_SETPIPE_SZ,request1); const auto resize1_end_ns=now();
  require(result1==int(request1),"resize-first"); states[2]=inspect(control,fds[0]); retained(states[2],warm_pages);
  require(states[2].ring_changed==1 && states[2].ring_size==request1/4096 && states[2].head==0 && states[2].tail==0,"ring-first-replaced");
  unsigned request2=0; int result2=0; int64_t resize2_begin_ns=0,resize2_end_ns=0;
  if (path==3) {
   request2=16384; resize2_begin_ns=now(); result2=fcntl(fds[1],F_SETPIPE_SZ,request2); resize2_end_ns=now();
   require(result2==int(request2),"resize-second");
  }
  states[3]=inspect(control,fds[0]); retained(states[3],warm_pages);
  require(states[3].ring_changed==int(path==3),"ring-second-change");
  const auto grace_call_begin_ns=now(); states[4]=inspect(control,fds[0],GRACE); const auto grace_call_end_ns=now();
  retained(states[4],warm_pages); require(states[4].ring_changed==0,"grace-ring-stable");
  const auto rewrite_begin_ns=now();
  require(write(fds[1],rewrite.data(),rewrite.size())==ssize_t(rewrite.size()),"rewrite");
  const auto rewrite_end_ns=now(); states[5]=inspect(control,fds[0]);
  require(states[5].slots==1 && states[5].id0==1 && states[5].len0==rewrite_size && states[5].refs0==1 && states[5].flags0==16,"first-cache-reused");
  require(states[5].cached==warm_pages-1 && states[5].cache0_refs==0,"cache-consumed");
  require(close(fds[1])==0,"writer-close");
  const auto drain_begin_ns=now(); const auto out=drain(fds[0]); const auto drain_end_ns=now();
  require(out==rewrite,"rewrite-history"); states[6]=inspect(control,fds[0],FINISH); retained(states[6],warm_pages);
  require(close(fds[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
  add("index",index); add("warm_pages",warm_pages); add("path",path); add("rewrite_bytes",rewrite_size); add("repeat",repeat);
  const char *stages[]={"seed","empty","resize1","resize2","grace","rewritten","done"};
  for (unsigned stage=0;stage<7;stage++) {
   const auto &s=states[stage]; const std::string name=std::string(stages[stage])+"_";
   for (const auto &p:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"nr_accounted",s.nr_accounted},
    {"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"ring_changed",s.ring_changed},{"ops_in_ring",s.ops_in_ring},
    {"offset0",s.offset0},{"len0",s.len0},{"flags0",s.flags0},{"refs0",s.refs0},{"id0",s.id0},
    {"offset1",s.offset1},{"len1",s.len1},{"flags1",s.flags1},{"refs1",s.refs1},{"id1",s.id1},
    {"cached",s.cached},{"cache0_id",s.cache0_id},{"cache0_refs",s.cache0_refs},{"cache1_id",s.cache1_id},{"cache1_refs",s.cache1_refs}}) add(name+p.first,p.second);
  }
  add("resize1_requested",request1); add("resize1_result",result1); add("resize2_requested",request2); add("resize2_result",result2); add("resize_calls",1+int(path==3));
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("resize1",resize1_begin_ns,resize1_end_ns); interval("resize2",resize2_begin_ns,resize2_end_ns);
  interval("grace",states[4].grace_begin_ns,states[4].grace_end_ns); interval("grace_call",grace_call_begin_ns,grace_call_end_ns);
  interval("rewrite",rewrite_begin_ns,rewrite_end_ns); interval("drain",drain_begin_ns,drain_end_ns);
  const bool extra_cache=warm_pages==2 && request1==4096;
  add("two_cached_one_slot",extra_cache); add("cache_reuse",1); add("received_bytes",warm.size()+out.size()); add("history_errors",0); add("eof",1);
  std::puts(row.c_str()); std::fflush(stdout);
  resize_calls+=1+int(path==3); two_cached_one_slot+=extra_cache; received_bytes+=warm.size()+out.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u resize_calls=%u two_cached_one_slot=%u cache_reuses=%u received_bytes=%u status=pass\n",index,resize_calls,two_cached_one_slot,index,received_bytes);
 std::fflush(stdout);
}
