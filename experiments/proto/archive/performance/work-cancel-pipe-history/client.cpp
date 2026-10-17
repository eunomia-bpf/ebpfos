#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
constexpr unsigned RUN=0x792;
struct Record {
 int64_t index, phase, policy, bytes, byte, hold_ms, repeat, fd;
 int64_t cancel_return, retried, entered_snapshot, wrote_snapshot, status_snapshot;
 int64_t result_snapshot, finished_snapshot, cancel_done_snapshot, cancel_state, cancel_on_cpu;
 int64_t entered_final, wrote_final, finished_final, producer_write, retry_write;
 int64_t final_status, final_result, work_pending_final, work_busy_final, errors;
 int64_t cancel_begin_ns, cancel_end_ns, cancel_ns, snapshot_ns, release_ns;
 int64_t write_begin_ns, write_end_ns, write_ns, retry_begin_ns, retry_end_ns, retry_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
int main() {
 const int control=open("/dev/px1cancelpipe",O_RDWR|O_CLOEXEC);
 require(control>=0,"open-control");
 unsigned index=0, retries=0, total_bytes=0;
 for (unsigned phase=0;phase<4;phase++) for (unsigned policy=0;policy<2;policy++)
 for (unsigned bytes : {1U,7U}) for (unsigned byte : {65U,90U})
 for (unsigned hold : {3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2]; require(pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0,"pipe");
  Record r{}; r.index=index; r.phase=phase; r.policy=policy; r.bytes=bytes;
  r.byte=byte; r.hold_ms=hold; r.repeat=repeat; r.fd=pipefd[1];
  require(ioctl(control,RUN,&r)==0,"run");
  require(close(pipefd[1])==0,"close-writer");
  std::string received;
  char buffer[32];
  for (;;) {
   const auto n=read(pipefd[0],buffer,sizeof(buffer)); require(n>=0,"read-pipe");
   if (!n) break;
   received.append(buffer,size_t(n));
  }
  require(close(pipefd[0])==0,"close-reader");
  const unsigned expected=bytes*(1+(phase==3 && policy==0));
  require(received==std::string(expected,char(byte)),"complete-pipe-sequence");
  require(r.final_status==0 && r.final_result==bytes && !r.errors,"final-result");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(phase); FIELD(policy); FIELD(bytes); FIELD(byte); FIELD(hold_ms); FIELD(repeat);
  FIELD(cancel_return); FIELD(retried); FIELD(entered_snapshot); FIELD(wrote_snapshot); FIELD(status_snapshot);
  FIELD(result_snapshot); FIELD(finished_snapshot); FIELD(cancel_done_snapshot); FIELD(cancel_state); FIELD(cancel_on_cpu);
  FIELD(entered_final); FIELD(wrote_final); FIELD(finished_final); FIELD(producer_write); FIELD(retry_write);
  FIELD(final_status); FIELD(final_result); FIELD(work_pending_final); FIELD(work_busy_final); FIELD(errors);
  FIELD(cancel_begin_ns); FIELD(cancel_end_ns); FIELD(cancel_ns); FIELD(snapshot_ns); FIELD(release_ns);
  FIELD(write_begin_ns); FIELD(write_end_ns); FIELD(write_ns); FIELD(retry_begin_ns); FIELD(retry_end_ns); FIELD(retry_ns);
#undef FIELD
  add("received_bytes",received.size()); add("copies",received.size()/bytes); add("eof",1);
  std::string hex;
  constexpr char digits[]="0123456789abcdef";
  for (unsigned char c : received) { hex+=digits[c>>4]; hex+=digits[c&15]; }
  row+=" received_hex="+hex;
  std::puts(row.c_str()); std::fflush(stdout);
  retries+=unsigned(r.retried); total_bytes+=unsigned(received.size());
 }
 require(close(control)==0,"close-control");
 std::printf("PX1_CLIENT cases=%u retries=%u received_bytes=%u status=pass\n",index,retries,total_bytes);
 std::fflush(stdout);
}
