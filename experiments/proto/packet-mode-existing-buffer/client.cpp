#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned SNAP=0x7b1, FINISH=0x7b2;
struct Snapshot { int64_t rfd, slots, bytes, len0, flags0, len1, flags1; };
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok, const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static Snapshot inspect(int control, int reader, unsigned cmd=SNAP) {
 Snapshot s{}; s.rfd=reader; require(ioctl(control,cmd,&s)==0,"pipe-snapshot"); return s;
}
static std::string hex(const std::string &s) {
 std::string out; constexpr char digits[]="0123456789abcdef";
 for (unsigned char c:s) { out+=digits[c>>4]; out+=digits[c&15]; }
 return out.empty() ? "none" : out;
}
static unsigned seed_count(const std::string &s) { unsigned n=0; for (char c:s) n+=c=='#'; return n; }
static std::string tail_only(const std::string &s) { std::string out; for (char c:s) if (c!='#') out+=c; return out; }
int main() {
 const int control=open("/dev/px1pipemerge",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, merged=0, changed_merged=0, missing=0, received_bytes=0;
 for (unsigned initial=0;initial<2;initial++) for (unsigned final=0;final<2;final++)
 for (unsigned seed_bytes:{1U,7U,4096U}) for (unsigned tail_bytes:{1U,7U})
 for (unsigned large_read=0;large_read<2;large_read++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int pipefd[2]; require(pipe2(pipefd,O_CLOEXEC|(initial ? O_DIRECT : 0))==0,"pipe");
  require(fcntl(pipefd[1],F_SETPIPE_SZ,8192)==8192,"two-page-capacity");
  const std::string seed(seed_bytes,'#'), tail=std::string("ABCDEFG").substr(0,tail_bytes);
  const auto seed_begin_ns=now(); require(write(pipefd[1],seed.data(),seed.size())==ssize_t(seed.size()),"seed-write");
  const auto seed_end_ns=now(); const auto before=inspect(control,pipefd[0]);
  const int old_flags=fcntl(pipefd[1],F_GETFL); require(old_flags>=0,"old-flags");
  const auto change_begin_ns=now();
  require(fcntl(pipefd[1],F_SETFL,(old_flags&~O_DIRECT)|(final ? O_DIRECT : 0))==0,"change-mode");
  const auto change_end_ns=now();
  const int new_flags=fcntl(pipefd[1],F_GETFL); require(new_flags>=0 && !!(new_flags&O_DIRECT)==final,"new-mode");
  const auto write_begin_ns=now(); require(write(pipefd[1],tail.data(),tail.size())==ssize_t(tail.size()),"tail-write");
  const auto write_end_ns=now(); const auto after=inspect(control,pipefd[0]);
  const bool merges=!initial && seed_bytes+tail_bytes<=4096;
  require(before.slots==1 && before.bytes==seed_bytes && before.len0==seed_bytes && before.flags0==(initial ? 8 : 16),"seed-buffer");
  require(after.slots==(merges ? 1 : 2) && after.bytes==seed_bytes+tail_bytes,"after-slots");
  require(after.len0==(merges ? seed_bytes+tail_bytes : seed_bytes) && after.flags0==before.flags0,"old-buffer-retained");
  require(after.len1==(merges ? 0 : tail_bytes) && after.flags1==(merges ? 0 : final ? 8 : 16),"tail-buffer");
  require(close(pipefd[1])==0,"writer-close");
  char buffer[8192]; const unsigned request=large_read ? sizeof(buffer) : 1;
  const auto read_begin_ns=now(); const auto first_n=read(pipefd[0],buffer,request); const auto read_end_ns=now();
  require(first_n>0,"first-read"); const std::string first(buffer,size_t(first_n));
  const std::string expected_first=large_read ? (initial ? seed : seed+tail) : std::string("#");
  require(first==expected_first,"first-byte-history");
  const auto remaining=inspect(control,pipefd[0]);
  std::string drained; unsigned drain_reads=0;
  for (;;) {
   const auto n=read(pipefd[0],buffer,sizeof(buffer)); require(n>=0,"drain-read");
   if (!n) break;
   drained.append(buffer,size_t(n)); drain_reads++;
  }
  const auto empty=inspect(control,pipefd[0],FINISH);
  const unsigned discarded=initial && !large_read ? seed_bytes-1 : 0;
  const std::string expected_drained=large_read ? (initial ? tail : std::string()) : std::string(initial ? 0 : seed_bytes-1,'#')+tail;
  require(drained==expected_drained && empty.bytes==0 && empty.slots==0,"remaining-byte-history");
  require(remaining.bytes==ssize_t(drained.size()),"remaining-byte-count");
  require(close(pipefd[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
  add("index",index); add("initial",initial); add("final",final); add("seed_bytes",seed_bytes); add("tail_bytes",tail_bytes);
  add("large_read",large_read); add("repeat",repeat); add("request",request); add("writer_mode",!!(new_flags&O_DIRECT));
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   for (const auto &p:{std::pair<const char*,int64_t>{"slots",s.slots},{"bytes",s.bytes},{"len0",s.len0},{"flags0",s.flags0},{"len1",s.len1},{"flags1",s.flags1}}) {
    const std::string name=std::string(prefix)+"_"+p.first; add(name.c_str(),p.second);
   }
  };
  snapshot("before",before); snapshot("after",after); snapshot("remaining",remaining);
  add("first_read",first_n); add("first_seed",seed_count(first)); add("drained_bytes",drained.size());
  add("drained_seed",seed_count(drained)); add("drain_reads",drain_reads); add("discarded_seed",discarded);
  add("history_errors",0); add("eof",1); add("empty_slots",empty.slots);
  add("seed_begin_ns",seed_begin_ns); add("seed_end_ns",seed_end_ns); add("seed_ns",seed_end_ns-seed_begin_ns);
  add("change_begin_ns",change_begin_ns); add("change_end_ns",change_end_ns); add("change_ns",change_end_ns-change_begin_ns);
  add("write_begin_ns",write_begin_ns); add("write_end_ns",write_end_ns); add("write_ns",write_end_ns-write_begin_ns);
  add("read_begin_ns",read_begin_ns); add("read_end_ns",read_end_ns); add("read_ns",read_end_ns-read_begin_ns);
  row+=" first_tail_hex="+hex(tail_only(first))+" drained_tail_hex="+hex(tail_only(drained));
  std::puts(row.c_str()); std::fflush(stdout);
  merged+=merges; changed_merged+=merges && initial!=final; missing+=discarded; received_bytes+=first.size()+drained.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u merged=%u changed_merged=%u discarded_seed=%u received_bytes=%u status=pass\n",index,merged,changed_merged,missing,received_bytes);
 std::fflush(stdout);
}
