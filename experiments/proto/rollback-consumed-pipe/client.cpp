#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x793, ABORT=0x794, RETRY=0x795, FINISH=0x796;
struct Record {
 int64_t index, method, bytes, pattern, consume, repeat, wfd, rfd;
 int64_t initial_write, discarded_bytes, discarded_packed, discard_calls, discard_terminal, retry_write, failure;
 int64_t candidate_generation, candidate_counter, candidate_status, candidate_result;
 int64_t restored_generation, restored_counter, restored_status, restored_result;
 int64_t final_generation, final_counter, final_status, final_result, errors;
 int64_t initial_begin_ns, initial_end_ns, initial_ns, rollback_begin_ns, rollback_end_ns, rollback_ns;
 int64_t retry_begin_ns, retry_end_ns, retry_ns;
};
struct Report { int64_t bytes, error, begin_ns, end_ns; char data[32]; };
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
static void reader_process(int fd,int sync,unsigned planned) {
 char command; receive_packet(sync,&command,1); require(command=='R',"read-command");
 Report early{};
 if (planned) {
  early.begin_ns=now();
  const auto n=read(fd,early.data,planned); early.end_ns=now();
  if (n<0) { early.error=errno; require(errno==EAGAIN,"early-read"); }
  else { require(size_t(n)<=sizeof(early.data),"early-space"); early.bytes=n; }
 }
 send_packet(sync,&early,sizeof(early));
 receive_packet(sync,&command,1); require(command=='D',"drain-command");
 Report final=early;
 final.begin_ns=now(); final.error=0;
 char buffer[32];
 for (;;) {
  const auto n=read(fd,buffer,sizeof(buffer));
  require(n>=0,"final-read"); if (!n) break;
  require(final.bytes>=0 && size_t(final.bytes)<=sizeof(final.data)-size_t(n),"history-space");
  std::memcpy(final.data+final.bytes,buffer,size_t(n)); final.bytes+=n;
 }
 final.end_ns=now(); send_packet(sync,&final,sizeof(final));
 require(close(fd)==0 && close(sync)==0,"child-close"); _exit(0);
}
int main() {
 const int control=open("/dev/px1rollbackpipe",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 unsigned index=0, total_bytes=0, mismatches=0, discarded=0;
 for (unsigned method=0;method<3;method++) for (unsigned bytes : {1U,7U})
 for (unsigned consume=0;consume<3;consume++) for (unsigned pattern=0;pattern<2;pattern++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2], sync[2]; require(pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0,"pipe");
  require(socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sync)==0,"socketpair");
  const unsigned planned=consume==0 ? 0 : consume==1 ? 1 : bytes;
  const auto child=fork(); require(child>=0,"fork");
  if (!child) {
   require(close(control)==0 && close(pipefd[1])==0 && close(sync[0])==0,"child-unused-close");
   reader_process(pipefd[0],sync[1],planned);
  }
  require(close(sync[1])==0,"parent-sync-close");
  Record r{}; r.index=index; r.method=method; r.bytes=bytes; r.pattern=pattern;
  r.consume=consume; r.repeat=repeat; r.wfd=pipefd[1]; r.rfd=pipefd[0];
  require(ioctl(control,BEGIN,&r)==0,"begin");
  char command='R'; send_packet(sync[0],&command,1);
  Report early{}; receive_packet(sync[0],&early,sizeof(early)); const auto ack_ns=now();
  require(early.bytes==(method==2 ? 0 : planned),"early-count");
  require(early.error==(method==2 && planned ? EAGAIN : 0),"early-errno");
  errno=0; require(ioctl(control,ABORT,&r)==-1 && errno==EIO,"injected-abort");
  const int abort_errno=errno;
  require(r.restored_generation==1 && r.restored_counter==100 && r.restored_status==-115 && r.restored_result==-1,"restored-state");
  require(ioctl(control,RETRY,&r)==0,"retry");
  require(ioctl(control,FINISH,&r)==0,"finish");
  require(close(pipefd[1])==0 && close(pipefd[0])==0,"parent-pipe-close");
  command='D'; send_packet(sync[0],&command,1);
  Report final{}; receive_packet(sync[0],&final,sizeof(final)); require(close(sync[0])==0,"parent-sync-close-final");
  int status; require(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0,"child-join");
  std::string payload; for (unsigned i=0;i<bytes;i++) payload+=char(pattern ? 'Z'-i : 'A'+i);
  const std::string prefix(early.data,size_t(early.bytes)), received(final.data,size_t(final.bytes));
  require(prefix==payload.substr(0,size_t(early.bytes)),"early-content");
  const auto expected=method==0 ? payload+payload : method==1 ? prefix+payload : payload;
  require(received==expected && !r.errors,"complete-history");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(method); FIELD(bytes); FIELD(pattern); FIELD(consume); FIELD(repeat);
  FIELD(initial_write); FIELD(discarded_bytes); FIELD(discarded_packed); FIELD(discard_calls); FIELD(discard_terminal); FIELD(retry_write); FIELD(failure);
  FIELD(candidate_generation); FIELD(candidate_counter); FIELD(candidate_status); FIELD(candidate_result);
  FIELD(restored_generation); FIELD(restored_counter); FIELD(restored_status); FIELD(restored_result);
  FIELD(final_generation); FIELD(final_counter); FIELD(final_status); FIELD(final_result); FIELD(errors);
  FIELD(initial_begin_ns); FIELD(initial_end_ns); FIELD(initial_ns); FIELD(rollback_begin_ns); FIELD(rollback_end_ns); FIELD(rollback_ns);
  FIELD(retry_begin_ns); FIELD(retry_end_ns); FIELD(retry_ns);
#undef FIELD
  add("early_bytes",early.bytes); add("early_errno",early.error); add("early_begin_ns",early.begin_ns); add("early_end_ns",early.end_ns);
  add("early_ns",early.end_ns-early.begin_ns); add("ack_ns",ack_ns); add("abort_errno",abort_errno);
  add("received_bytes",final.bytes); add("eof",1); add("child_exit",WEXITSTATUS(status));
  row+=" early_hex="+hex(prefix)+" received_hex="+hex(received);
  std::puts(row.c_str()); std::fflush(stdout);
  total_bytes+=unsigned(final.bytes); discarded+=unsigned(r.discarded_bytes); mismatches+=received!=payload;
 }
 require(close(control)==0,"close-control");
 std::printf("PX1_CLIENT cases=%u received_bytes=%u discarded_bytes=%u mismatches=%u status=pass\n",index,total_bytes,discarded,mismatches);
 std::fflush(stdout);
}
