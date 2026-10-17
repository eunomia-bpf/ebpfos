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
constexpr unsigned SNAP=0x821, START=0x822, FINISH=0x823;
struct Snapshot {
 int64_t rfd, present, slots, bytes;
 int64_t offset0, len0, flags0, refs0, match0;
 int64_t offset1, len1, flags1, refs1, match1, same_page;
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
static std::string drain(int fd) {
 char buffer[8192]; std::string received;
 for (;;) {
  const auto n=read(fd,buffer,sizeof(buffer)); require(n>=0,"drain");
  if (!n) return received;
  received.append(buffer,size_t(n));
 }
}
int main() {
 const int control=open("/dev/px1movedappend",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, merged=0, shared_merges=0, destination_bytes=0, alias_bytes=0;
 for (unsigned method=0;method<2;method++) for (unsigned size:{1U,7U,4096U})
 for (unsigned tail_size:{1U,7U}) for (unsigned alias=0;alias<2;alias++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[3][2];
  for (auto &p:fds) {
   require(pipe2(p,O_CLOEXEC)==0,"pipe");
   require(fcntl(p[1],F_SETPIPE_SZ,8192)==8192,"capacity");
   const int flags=fcntl(p[1],F_GETFL);
   require(flags>=0 && !(flags&O_DIRECT),"ordinary-writer");
  }
  const std::string seed(size,'#'), tail=std::string("ABCDEFG").substr(0,tail_size);
  require(write(fds[0][1],seed.data(),seed.size())==ssize_t(seed.size()),"seed-write");
  Snapshot states[6][3]{};
  auto capture=[&](unsigned stage) {
   for (unsigned q=0;q<3;q++) {
    const unsigned cmd=stage==0 && q==0 ? START : stage==5 && q==1 ? FINISH : SNAP;
    states[stage][q]=inspect(control,fds[q][0],cmd);
   }
  };
  capture(0);
  if (alias) require(tee(fds[0][0],fds[2][1],size,0)==ssize_t(size),"alias-tee");
  capture(1);
  const auto transfer_begin_ns=now();
  const auto transferred=method ? tee(fds[0][0],fds[1][1],size,0) : splice(fds[0][0],nullptr,fds[1][1],nullptr,size,0);
  const auto transfer_end_ns=now(); require(transferred==ssize_t(size),"destination-transfer");
  capture(2);
  require(close(fds[0][1])==0 && close(fds[0][0])==0,"original-close");
  fds[0][0]=fds[0][1]=-1;
  capture(3);
  const auto append_begin_ns=now();
  require(write(fds[1][1],tail.data(),tail.size())==ssize_t(tail.size()),"destination-append");
  const auto append_end_ns=now(); capture(4);
  const bool merges=!method && size+tail_size<=4096;
  require(states[3][1].slots==1 && states[3][1].len0==size && states[3][1].match0==1,"moved-original-page");
  require(states[3][1].flags0==(method ? 0 : 16) && states[3][1].refs0==1+alias,"append-preconditions");
  require(states[4][1].slots==(merges ? 1 : 2) && states[4][1].len0==(merges ? size+tail_size : size),"append-layout");
  require(states[4][1].match0==1 && states[4][1].refs0==1+alias,"retained-page");
  if (!merges) require(states[4][1].match1==0 && states[4][1].len1==tail_size && states[4][1].same_page==0,"separate-tail-page");
  if (alias) require(states[4][2].len0==size && states[4][2].match0==1 && states[4][2].refs0==2 && states[4][2].flags0==0,"alias-range-retained");
  require(close(fds[1][1])==0 && close(fds[2][1])==0,"writers-close");
  const auto drain_begin_ns=now();
  const auto dest=drain(fds[1][0]), aliased=drain(fds[2][0]);
  const auto drain_end_ns=now();
  require(dest==seed+tail && aliased==(alias ? seed : std::string()),"exact-histories");
  capture(5);
  require(states[5][1].slots==0 && states[5][2].slots==0,"empty-queues");
  require(close(fds[1][0])==0 && close(fds[2][0])==0,"readers-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
  add("index",index); add("method",method); add("seed_bytes",size); add("tail_bytes",tail_size); add("alias",alias); add("repeat",repeat);
  const char *stages[]={"seed","shared","transferred","closed","appended","done"};
  for (unsigned stage=0;stage<6;stage++) for (unsigned q=0;q<3;q++) {
   const auto &s=states[stage][q]; const std::string prefix=std::string(stages[stage])+"_q"+std::to_string(q)+"_";
   for (const auto &p:{std::pair<const char*,int64_t>{"present",s.present},{"slots",s.slots},{"bytes",s.bytes},
    {"offset0",s.offset0},{"len0",s.len0},{"flags0",s.flags0},{"refs0",s.refs0},{"match0",s.match0},
    {"offset1",s.offset1},{"len1",s.len1},{"flags1",s.flags1},{"refs1",s.refs1},{"match1",s.match1},{"same_page",s.same_page}}) add(prefix+p.first,p.second);
  }
  add("transfer_begin_ns",transfer_begin_ns); add("transfer_end_ns",transfer_end_ns); add("transfer_ns",transfer_end_ns-transfer_begin_ns);
  add("append_begin_ns",append_begin_ns); add("append_end_ns",append_end_ns); add("append_ns",append_end_ns-append_begin_ns);
  add("drain_begin_ns",drain_begin_ns); add("drain_end_ns",drain_end_ns); add("drain_ns",drain_end_ns-drain_begin_ns);
  add("merged",merges); add("destination_bytes",dest.size()); add("alias_bytes",aliased.size()); add("history_errors",0); add("eof_pipes",2);
  std::puts(row.c_str()); std::fflush(stdout);
  merged+=merges; shared_merges+=merges && alias; destination_bytes+=dest.size(); alias_bytes+=aliased.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u merged=%u shared_merges=%u destination_bytes=%u alias_bytes=%u status=pass\n",index,merged,shared_merges,destination_bytes,alias_bytes);
 std::fflush(stdout);
}
