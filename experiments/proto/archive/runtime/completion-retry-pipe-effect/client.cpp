#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
constexpr unsigned RUN=0x791;
struct Record {
 int64_t index, method, bytes, byte, all, repeat, fd;
 int64_t captured_old, write_old, signal_old, same_owner, target_waiters, queued;
 int64_t parked_state, parked_on_cpu, remaining, first_status, first_result, old_status;
 int64_t retried, producer_write, retry_write, final_status, final_result;
 int64_t old_final_status, old_final_result, old_done, new_done, empty_old, empty_new, errors;
 int64_t transfer_begin_ns, transfer_end_ns, transfer_ns, release_ns;
 int64_t effect_begin_ns, effect_end_ns, effect_ns, signal_begin_ns, signal_end_ns;
 int64_t wait_begin_ns, wait_end_ns, wait_ns, retry_begin_ns, retry_end_ns, retry_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
int main() {
 const int control=open("/dev/px1retryeffect",O_RDWR|O_CLOEXEC);
 require(control>=0,"open-control");
 unsigned index=0, retries=0, total_bytes=0;
 for (unsigned method=0;method<3;method++) for (unsigned bytes : {1U,7U})
 for (unsigned byte : {65U,90U}) for (unsigned all=0;all<2;all++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2]; require(pipe2(pipefd,O_NONBLOCK|O_CLOEXEC)==0,"pipe");
  Record r{}; r.index=index; r.method=method; r.bytes=bytes; r.byte=byte;
  r.all=all; r.repeat=repeat; r.fd=pipefd[1];
  require(ioctl(control,RUN,&r)==0,"run");
  require(close(pipefd[1])==0,"close-writer");
  std::string received;
  char buffer[32];
  for (;;) {
   const auto n=read(pipefd[0],buffer,sizeof(buffer));
   require(n>=0,"read-pipe");
   if (!n) break;
   received.append(buffer,size_t(n));
  }
  require(close(pipefd[0])==0,"close-reader");
  const unsigned expected=bytes*(1+(method==1));
  require(received==std::string(expected,char(byte)),"complete-pipe-sequence");
  require(r.final_status==0 && r.final_result==bytes && !r.errors,"final-result");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(method); FIELD(bytes); FIELD(byte); FIELD(all); FIELD(repeat);
  FIELD(captured_old); FIELD(write_old); FIELD(signal_old); FIELD(same_owner); FIELD(target_waiters); FIELD(queued);
  FIELD(parked_state); FIELD(parked_on_cpu); FIELD(remaining); FIELD(first_status); FIELD(first_result); FIELD(old_status);
  FIELD(retried); FIELD(producer_write); FIELD(retry_write); FIELD(final_status); FIELD(final_result);
  FIELD(old_final_status); FIELD(old_final_result); FIELD(old_done); FIELD(new_done); FIELD(empty_old); FIELD(empty_new); FIELD(errors);
  FIELD(transfer_begin_ns); FIELD(transfer_end_ns); FIELD(transfer_ns); FIELD(release_ns);
  FIELD(effect_begin_ns); FIELD(effect_end_ns); FIELD(effect_ns); FIELD(signal_begin_ns); FIELD(signal_end_ns);
  FIELD(wait_begin_ns); FIELD(wait_end_ns); FIELD(wait_ns); FIELD(retry_begin_ns); FIELD(retry_end_ns); FIELD(retry_ns);
#undef FIELD
  add("received_bytes",received.size()); add("copies",received.size()/bytes); add("eof",1);
  std::string hex;
  constexpr char digits[]="0123456789abcdef";
  for (unsigned char c : received) { hex+=digits[c>>4]; hex+=digits[c&15]; }
  row+=" received_hex="+hex;
  std::puts(row.c_str());
  retries+=unsigned(r.retried); total_bytes+=unsigned(received.size());
 }
 require(close(control)==0,"close-control");
 std::printf("PX1_CLIENT cases=%u retries=%u received_bytes=%u status=pass\n",index,retries,total_bytes);
}
