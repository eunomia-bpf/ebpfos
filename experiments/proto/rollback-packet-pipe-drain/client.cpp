#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x79b, WRITE_COMPONENT=0x79c, ABORT=0x79d, FINISH=0x79e;
struct Record {
 int64_t index, method, packet, order, own_bytes, other_bytes, pattern, repeat, wfd, rfd;
 int64_t own_write, discarded_bytes, discarded_lo, discarded_hi, discard_calls, discard_result, failure;
 int64_t candidate_generation, candidate_counter, candidate_status, candidate_result;
 int64_t restored_generation, restored_counter, restored_status, restored_result;
 int64_t before_slots, before_bytes, before_flags, after_slots, after_bytes, removed_bytes, errors;
 int64_t write_begin_ns, write_end_ns, write_ns, rollback_begin_ns, rollback_end_ns, rollback_ns;
};
struct Report { int64_t written, error, begin_ns, end_ns; };
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static void send_packet(int fd,const void *p,size_t n) { require(send(fd,p,n,0)==ssize_t(n),"send"); }
static void receive_packet(int fd,void *p,size_t n) { require(recv(fd,p,n,0)==ssize_t(n),"receive"); }
static std::string hex(const std::string &s) {
 std::string out; constexpr char digits[]="0123456789abcdef";
 for (unsigned char c : s) { out+=digits[c>>4]; out+=digits[c&15]; }
 return out.empty() ? "none" : out;
}
int main() {
 const int control=open("/dev/px1packetdrain",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 unsigned index=0, total_bytes=0, mismatches=0, discarded=0, removed=0;
 for (unsigned method=0;method<3;method++) for (unsigned packet=0;packet<2;packet++)
 for (unsigned order=0;order<2;order++)
 for (unsigned own_bytes : {1U,7U}) for (unsigned other_bytes : {1U,5U})
 for (unsigned pattern=0;pattern<2;pattern++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  std::string own, other;
  for (unsigned i=0;i<own_bytes;i++) own+=char(pattern ? 'Z'-i : 'A'+i);
  for (unsigned i=0;i<other_bytes;i++) other+=char(pattern ? 'p'-i : 'k'+i);
  int pipefd[2], sync[2]; require(pipe2(pipefd,O_NONBLOCK|O_CLOEXEC|(packet ? O_DIRECT : 0))==0,"pipe");
  require(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sync)==0,"socketpair");
  const auto child=fork(); require(child>=0,"fork");
  if (!child) {
   require(close(control)==0 && close(pipefd[0])==0 && close(sync[0])==0,"child-unused-close");
   char command; receive_packet(sync[1],&command,1); require(command=='W',"write-command");
   Report report{}; report.begin_ns=now(); report.written=write(pipefd[1],other.data(),other.size());
   report.end_ns=now(); if (report.written<0) report.error=errno;
   send_packet(sync[1],&report,sizeof(report));
   require(close(pipefd[1])==0 && close(sync[1])==0,"child-close"); _exit(0);
  }
  require(close(sync[1])==0,"parent-sync-close");
  Record r{}; r.index=index; r.method=method; r.packet=packet; r.order=order; r.own_bytes=own_bytes;
  r.other_bytes=other_bytes; r.pattern=pattern; r.repeat=repeat; r.wfd=pipefd[1]; r.rfd=pipefd[0];
  require(ioctl(control,BEGIN,&r)==0,"begin");
  if (!order) require(ioctl(control,WRITE_COMPONENT,&r)==0,"own-first");
  char command='W'; send_packet(sync[0],&command,1);
  Report report{}; receive_packet(sync[0],&report,sizeof(report));
  require(report.written==other_bytes && report.error==0,"other-write");
  int status; require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-join");
  require(close(sync[0])==0,"parent-sync-close-final");
  if (order) require(ioctl(control,WRITE_COMPONENT,&r)==0,"own-second");
  const auto joined_ns=now();
  errno=0; require(ioctl(control,ABORT,&r)==-1 && errno==EIO,"injected-abort");
  const int abort_errno=errno;
  require(ioctl(control,FINISH,&r)==0,"finish");
  require(close(pipefd[1])==0,"parent-writer-close");
  std::string received; char buffer[32];
  for (;;) {
   const auto n=read(pipefd[0],buffer,sizeof(buffer)); require(n>=0,"read");
   if (!n) break;
   received.append(buffer,size_t(n));
  }
  require(close(pipefd[0])==0,"reader-close");
  const std::string queued=method==2 ? other : order ? other+own : own+other;
  const auto expected=method==0 ? std::string() : method==1 ? (packet ? (order ? own : other) : queued.substr(own_bytes)) : other;
  require(received==expected && !r.errors,"complete-history");
  require(r.restored_generation==1 && r.restored_counter==100 && r.restored_status==-115 && r.restored_result==-1,"restored-state");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(method); FIELD(packet); FIELD(order); FIELD(own_bytes); FIELD(other_bytes); FIELD(pattern); FIELD(repeat);
  FIELD(own_write); FIELD(discarded_bytes); FIELD(discarded_lo); FIELD(discarded_hi); FIELD(discard_calls); FIELD(discard_result); FIELD(failure);
  FIELD(candidate_generation); FIELD(candidate_counter); FIELD(candidate_status); FIELD(candidate_result);
  FIELD(restored_generation); FIELD(restored_counter); FIELD(restored_status); FIELD(restored_result);
  FIELD(before_slots); FIELD(before_bytes); FIELD(before_flags); FIELD(after_slots); FIELD(after_bytes); FIELD(removed_bytes); FIELD(errors);
  FIELD(write_begin_ns); FIELD(write_end_ns); FIELD(write_ns); FIELD(rollback_begin_ns); FIELD(rollback_end_ns); FIELD(rollback_ns);
#undef FIELD
  add("other_write",report.written); add("other_errno",report.error); add("other_begin_ns",report.begin_ns); add("other_end_ns",report.end_ns);
  add("other_ns",report.end_ns-report.begin_ns); add("joined_ns",joined_ns); add("abort_errno",abort_errno);
  add("received_bytes",received.size()); add("eof",1); add("child_exit",WEXITSTATUS(status));
  row+=" received_hex="+hex(received); std::puts(row.c_str()); std::fflush(stdout);
  total_bytes+=unsigned(received.size()); discarded+=unsigned(r.discarded_bytes); removed+=unsigned(r.removed_bytes); mismatches+=received!=other;
 }
 require(close(control)==0,"close-control");
 std::printf("PX1_CLIENT cases=%u received_bytes=%u discarded_bytes=%u removed_bytes=%u mismatches=%u status=pass\n",index,total_bytes,discarded,removed,mismatches);
 std::fflush(stdout);
}
