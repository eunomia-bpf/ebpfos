#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned BEGIN=0x7a1, PARK=0x7a2, CHANGED=0x7a3, JOIN=0x7a4, FINISH=0x7a5;
struct Record {
 int64_t index, initial, final, progress, tail_bytes, hold_ms, repeat, wfd, rfd;
 int64_t total_write, write_result, initial_mode, changed_mode, parked_state, parked_on_cpu, parked_waiters;
 int64_t before_slots, before_bytes, before_flags, changed_slots, changed_bytes, changed_flags;
 int64_t after_slots, after_bytes, after_flags, empty_waiters, errors;
 int64_t write_begin_ns, parked_ns, changed_ns, write_end_ns, write_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok, const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static std::string hex(const std::string &s) {
 std::string out; constexpr char digits[]="0123456789abcdef";
 for (unsigned char c:s) { out+=digits[c>>4]; out+=digits[c&15]; }
 return out.empty() ? "none" : out;
}
int main() {
 const int control=open("/dev/px1pipemode",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 unsigned index=0, mixed=0, missing=0;
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 for (unsigned initial=0;initial<2;initial++) for (unsigned final=0;final<2;final++)
 for (unsigned progress=0;progress<2;progress++) for (unsigned tail_bytes:{1U,7U})
 for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2]; require(pipe2(pipefd,O_CLOEXEC|(initial ? O_DIRECT : 0))==0,"pipe");
  require(fcntl(pipefd[1],F_SETPIPE_SZ,4096)==4096,"one-page-capacity");
  const int reader_flags=fcntl(pipefd[0],F_GETFL); require(reader_flags>=0,"reader-flags");
  require(fcntl(pipefd[0],F_SETFL,reader_flags|O_NONBLOCK)==0,"nonblocking-reader");
  const std::string blocker(4096,'#');
  if (!progress) require(write(pipefd[1],blocker.data(),blocker.size())==4096,"prefill");
  Record r{}; r.index=index; r.initial=initial; r.final=final; r.progress=progress;
  r.tail_bytes=tail_bytes; r.hold_ms=hold_ms; r.repeat=repeat; r.wfd=pipefd[1]; r.rfd=pipefd[0];
  require(ioctl(control,BEGIN,&r)==0,"begin"); require(ioctl(control,PARK,&r)==0,"parked-native-write");
  timespec hold{0,long(hold_ms)*1000000}; require(nanosleep(&hold,nullptr)==0,"hold");
  const int flags=fcntl(pipefd[1],F_GETFL); require(flags>=0 && !(flags&O_NONBLOCK),"blocking-writer-flags");
  const auto switch_begin_ns=now();
  require(fcntl(pipefd[1],F_SETFL,(flags&~O_DIRECT)|(final ? O_DIRECT : 0))==0,"change-mode");
  const auto switch_end_ns=now();
  require(ioctl(control,CHANGED,&r)==0,"still-parked-after-change");
  char page[4096]; const auto read_begin_ns=now();
  require(read(pipefd[0],page,sizeof(page))==4096,"drain-first-page"); const auto read_end_ns=now();
  unsigned page_errors=0; for (char c:page) page_errors+=c!=(progress ? 'Q' : '#');
  require(!page_errors,"first-page-history");
  require(ioctl(control,JOIN,&r)==0,"join-native-write");
  char first; require(read(pipefd[0],&first,1)==1 && first=='A',"short-tail-read");
  char buffer[16]; errno=0; const auto remaining=read(pipefd[0],buffer,sizeof(buffer));
  const auto remaining_errno=remaining<0 ? errno : 0;
  const std::string expected=final || tail_bytes==1 ? std::string() : std::string("BCDEFG");
  const std::string received=remaining>0 ? std::string(buffer,size_t(remaining)) : std::string();
  require(received==expected && (expected.empty() ? remaining==-1 && remaining_errno==EAGAIN : remaining==6),"tail-read-history");
  require(ioctl(control,FINISH,&r)==0 && !r.errors,"finish");
  require(close(pipefd[1])==0,"writer-close"); require(read(pipefd[0],buffer,sizeof(buffer))==0,"eof");
  require(close(pipefd[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
#define FIELD(name) add(#name,r.name)
  FIELD(index); FIELD(initial); FIELD(final); FIELD(progress); FIELD(tail_bytes); FIELD(hold_ms); FIELD(repeat);
  FIELD(total_write); FIELD(write_result); FIELD(initial_mode); FIELD(changed_mode); FIELD(parked_state); FIELD(parked_on_cpu); FIELD(parked_waiters);
  FIELD(before_slots); FIELD(before_bytes); FIELD(before_flags); FIELD(changed_slots); FIELD(changed_bytes); FIELD(changed_flags);
  FIELD(after_slots); FIELD(after_bytes); FIELD(after_flags); FIELD(empty_waiters); FIELD(errors);
  FIELD(write_begin_ns); FIELD(parked_ns); FIELD(changed_ns); FIELD(write_end_ns); FIELD(write_ns);
#undef FIELD
  add("switch_begin_ns",switch_begin_ns); add("switch_end_ns",switch_end_ns); add("switch_ns",switch_end_ns-switch_begin_ns);
  add("read_begin_ns",read_begin_ns); add("read_end_ns",read_end_ns); add("page_bytes",4096); add("page_errors",page_errors);
  add("tail_first",first); add("remaining_read",remaining); add("remaining_errno",remaining_errno);
  add("tail_missing",tail_bytes-1-received.size()); add("eof",1);
  row+=" remaining_hex="+hex(received); std::puts(row.c_str()); std::fflush(stdout);
  mixed+=progress && initial!=final; missing+=tail_bytes-1-received.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u mixed_writes=%u tail_missing=%u status=pass\n",index,mixed,missing); std::fflush(stdout);
}
