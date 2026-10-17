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
constexpr unsigned SNAP=0x831, START=0x832, FINISH=0x833, GRACE=0x834;
struct Snapshot {
 int64_t rfd, slots, bytes, offset, len, flags, refs, original, ops;
 int64_t cached, cache0_original, cache0_refs, cache1_original, cache1_refs;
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
 char buffer[4096]; std::string result;
 while (result.size()<bytes) {
  const auto n=read(fd,buffer,bytes-result.size()); require(n>0,"seed-read");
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
int main() {
 const int control=open("/dev/px1pipecache",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, original_reuses=0, alias_reuses=0, empty_cache_cases=0, received_bytes=0;
 for (unsigned order=0;order<4;order++) for (unsigned size:{1U,7U,4096U})
 for (unsigned rewrite_size:{1U,7U,4096U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2][2];
  for (auto &p:fds) {
   require(pipe2(p,O_CLOEXEC)==0,"pipe");
   require(fcntl(p[1],F_SETPIPE_SZ,8192)==8192,"capacity");
   const int flags=fcntl(p[1],F_GETFL);
   require(flags>=0 && !(flags&O_DIRECT),"ordinary-writer");
  }
  const std::string seed(size,'#'), original_new(rewrite_size,'O'), alias_new(rewrite_size,'N');
  require(write(fds[0][1],seed.data(),seed.size())==ssize_t(seed.size()),"seed-write");
  Snapshot states[9][2]{};
  auto capture=[&](unsigned stage) {
   for (unsigned q=0;q<2;q++) {
    const unsigned cmd=stage==0 && q==0 ? START : stage==4 && q==0 ? GRACE : stage==8 && q==0 ? FINISH : SNAP;
    states[stage][q]=inspect(control,fds[q][0],cmd);
   }
  };
  capture(0);
  if (order) require(tee(fds[0][0],fds[1][1],size,0)==ssize_t(size),"seed-alias");
  capture(1);
  const unsigned first=order==2 ? 1 : 0;
  const auto prefix_begin_ns=now(); const auto prefix=read_exact(fds[first][0],1); const auto prefix_end_ns=now();
  require(prefix=="#","prefix-byte"); capture(2);
  const auto consume_begin_ns=now();
  require(prefix+read_exact(fds[first][0],size-1)==seed,"first-seed-history");
  if (order==2) require(read_exact(fds[0][0],size)==seed,"original-seed-history");
  if (order==3) require(read_exact(fds[1][0],size)==seed,"alias-first-history");
  const auto consume_end_ns=now(); capture(3);
  const bool original_reuse=order==0 || order==2, alias_reuse=order==1 || order==3;
  require(states[3][0].slots==0 && states[3][0].cached==original_reuse,"original-cache-decision");
  if (original_reuse) require(states[3][0].cache0_original==1 && states[3][0].cache0_refs==1,"original-cached-page");
  if (order==1) require(states[3][1].len==size && states[3][1].original==1 && states[3][1].refs==1,"live-alias");
  if (order==3) require(states[3][1].slots==0 && states[3][1].cache0_original==1 && states[3][1].cache0_refs==1,"alias-cached-page");
  const auto grace_call_begin_ns=now(); capture(4); const auto grace_call_end_ns=now();
  require(states[4][0].cached==states[3][0].cached && states[4][1].cached==states[3][1].cached,"grace-retains-cache");
  const auto original_write_begin_ns=now();
  require(write(fds[0][1],original_new.data(),original_new.size())==ssize_t(original_new.size()),"rewrite-original");
  const auto original_write_end_ns=now(); capture(5);
  require(states[5][0].original==original_reuse && states[5][0].len==rewrite_size && states[5][0].cached==0,"original-reuse");
  if (order==1) require(read_exact(fds[1][0],size)==seed,"held-alias-history");
  capture(6);
  require(states[6][1].slots==0 && states[6][1].cached==alias_reuse,"alias-cache-decision");
  if (alias_reuse) require(states[6][1].cache0_original==1 && states[6][1].cache0_refs==1,"alias-cached-original");
  const auto alias_write_begin_ns=now();
  require(write(fds[1][1],alias_new.data(),alias_new.size())==ssize_t(alias_new.size()),"rewrite-alias");
  const auto alias_write_end_ns=now(); capture(7);
  require(states[7][1].original==alias_reuse && states[7][1].len==rewrite_size && states[7][1].cached==0,"alias-reuse");
  require(states[7][0].refs==1 && states[7][1].refs==1 && states[7][0].flags==16 && states[7][1].flags==16,"private-new-buffers");
  require(close(fds[0][1])==0 && close(fds[1][1])==0,"writers-close");
  const auto drain_begin_ns=now(); const auto original_out=drain(fds[0][0]), alias_out=drain(fds[1][0]); const auto drain_end_ns=now();
  require(original_out==original_new && alias_out==alias_new,"new-histories"); capture(8);
  require(states[8][0].slots==0 && states[8][1].slots==0 && states[8][0].cached==1 && states[8][1].cached==1,"empty-caches");
  require(close(fds[0][0])==0 && close(fds[1][0])==0,"readers-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
  add("index",index); add("order",order); add("seed_bytes",size); add("rewrite_bytes",rewrite_size); add("repeat",repeat);
  const char *stages[]={"seed","shared","prefix","drained","grace","rewritten","alias_drained","both_written","done"};
  for (unsigned stage=0;stage<9;stage++) for (unsigned q=0;q<2;q++) {
   const auto &s=states[stage][q]; const std::string name=std::string(stages[stage])+"_q"+std::to_string(q)+"_";
   for (const auto &p:{std::pair<const char*,int64_t>{"slots",s.slots},{"bytes",s.bytes},{"offset",s.offset},{"len",s.len},
    {"flags",s.flags},{"refs",s.refs},{"original",s.original},{"ops",s.ops},{"cached",s.cached},
    {"cache0_original",s.cache0_original},{"cache0_refs",s.cache0_refs},{"cache1_original",s.cache1_original},{"cache1_refs",s.cache1_refs}}) add(name+p.first,p.second);
  }
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("prefix",prefix_begin_ns,prefix_end_ns); interval("consume",consume_begin_ns,consume_end_ns);
  interval("grace",states[4][0].grace_begin_ns,states[4][0].grace_end_ns); interval("grace_call",grace_call_begin_ns,grace_call_end_ns);
  interval("original_write",original_write_begin_ns,original_write_end_ns); interval("alias_write",alias_write_begin_ns,alias_write_end_ns);
  interval("drain",drain_begin_ns,drain_end_ns);
  const unsigned total=size*(order ? 2 : 1)+original_out.size()+alias_out.size();
  add("original_reuse",original_reuse); add("alias_reuse",alias_reuse); add("empty_cache_case",order!=1);
  add("received_bytes",total); add("history_errors",0); add("eof_pipes",2);
  std::puts(row.c_str()); std::fflush(stdout);
  original_reuses+=original_reuse; alias_reuses+=alias_reuse; empty_cache_cases+=order!=1; received_bytes+=total;
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u original_reuses=%u alias_reuses=%u empty_cache_cases=%u received_bytes=%u status=pass\n",index,original_reuses,alias_reuses,empty_cache_cases,received_bytes);
 std::fflush(stdout);
}
