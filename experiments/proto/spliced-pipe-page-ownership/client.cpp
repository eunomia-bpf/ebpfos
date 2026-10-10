#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <utility>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
constexpr unsigned SNAP=0x7c1, FINISH=0x7c2;
struct Snapshot {
 int64_t rfd, source_fd, slots, bytes;
 int64_t offset0, len0, flags0, source_match0, mapping0, confirm0, release0;
 int64_t offset1, len1, flags1, source_match1, mapping1, confirm1, release1;
 int64_t same_ops;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok, const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static Snapshot inspect(int control,int reader,int source,unsigned cmd=SNAP) {
 Snapshot s{}; s.rfd=reader; s.source_fd=source; require(ioctl(control,cmd,&s)==0,"pipe-snapshot"); return s;
}
static std::string hex(const std::string &s) {
 std::string out; constexpr char digits[]="0123456789abcdef";
 for (unsigned char c:s) { out+=digits[c>>4]; out+=digits[c&15]; }
 return out.empty() ? "none" : out;
}
static unsigned count(const std::string &s,char value) { unsigned n=0; for (char c:s) n+=c==value; return n; }
int main() {
 const int control=open("/dev/px1pipesplice",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, merged=0, source_aliases=0, changed_reads=0, closed_sources=0, received_bytes=0;
 for (unsigned method=0;method<2;method++) for (unsigned seed_bytes:{1U,7U,4096U})
 for (unsigned tail_bytes:{1U,7U}) for (unsigned mutate=0;mutate<2;mutate++)
 for (unsigned close_source=0;close_source<2;close_source++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int source=memfd_create("px1-source",MFD_CLOEXEC); require(source>=0,"memfd");
  const unsigned offset=seed_bytes==1 ? 17 : seed_bytes==7 ? 123 : 0;
  const std::string source_data(4096,'#'), seed(seed_bytes,'#'), tail=std::string("ABCDEFG").substr(0,tail_bytes);
  require(pwrite(source,source_data.data(),source_data.size(),0)==4096,"source-fill");
  int pipefd[2]; require(pipe2(pipefd,O_CLOEXEC)==0,"ordinary-pipe");
  require(fcntl(pipefd[1],F_SETPIPE_SZ,8192)==8192,"two-page-capacity");
  const int writer_flags=fcntl(pipefd[1],F_GETFL); require(writer_flags>=0 && !(writer_flags&O_DIRECT),"ordinary-writer");
  char buffer[8192]; off_t position=offset;
  if (!method) require(pread(source,buffer,seed_bytes,offset)==ssize_t(seed_bytes),"source-copy-read");
  const auto transfer_begin_ns=now();
  const auto transferred=method ? splice(source,&position,pipefd[1],nullptr,seed_bytes,0) : write(pipefd[1],buffer,seed_bytes);
  const auto transfer_end_ns=now(); require(transferred==ssize_t(seed_bytes),"seed-transfer");
  require(!method || position==off_t(offset+seed_bytes),"splice-position");
  const auto before=inspect(control,pipefd[0],source);
  const auto write_begin_ns=now(); require(write(pipefd[1],tail.data(),tail.size())==ssize_t(tail.size()),"tail-write");
  const auto write_end_ns=now(); const auto after=inspect(control,pipefd[0],source);
  const bool merges=!method && seed_bytes+tail_bytes<=4096;
  require(before.slots==1 && before.bytes==seed_bytes && before.len0==seed_bytes,"seed-buffer");
  require(before.flags0==(method ? 0 : 16) && before.source_match0==method && before.mapping0==method && before.confirm0==method && before.release0==1,"seed-page-ownership");
  require(before.offset0==(method ? offset : 0),"seed-offset");
  require(after.slots==(merges ? 1 : 2) && after.bytes==seed_bytes+tail_bytes,"after-slots");
  require(after.len0==(merges ? seed_bytes+tail_bytes : seed_bytes) && after.flags0==before.flags0 && after.source_match0==method,"first-buffer-retained");
  require(after.len1==(merges ? 0 : tail_bytes) && after.flags1==(merges ? 0 : 16),"tail-buffer");
  int64_t mutate_begin_ns=0,mutate_end_ns=0,close_begin_ns=0,close_end_ns=0;
  if (mutate) { mutate_begin_ns=now(); require(pwrite(source,"@",1,offset)==1,"source-mutation"); mutate_end_ns=now(); }
  require(pread(source,buffer,4096,0)==4096,"source-verify-read");
  std::string expected_source=source_data; if (mutate) expected_source[offset]='@';
  require(std::string(buffer,4096)==expected_source,"source-unchanged-by-tail");
  if (close_source) { close_begin_ns=now(); require(close(source)==0,"source-close"); close_end_ns=now(); source=-1; }
  const auto ready=inspect(control,pipefd[0],source);
  require(ready.slots==after.slots && ready.bytes==after.bytes && ready.offset0==after.offset0 && ready.flags0==after.flags0 && ready.confirm0==after.confirm0,"ready-buffer");
  require(close(pipefd[1])==0,"writer-close");
  const auto read_begin_ns=now(); const auto first_n=read(pipefd[0],buffer,1); const auto read_end_ns=now();
  require(first_n==1,"first-read"); const char first=buffer[0];
  require(first==(method && mutate ? '@' : '#'),"shared-source-byte");
  const auto remaining=inspect(control,pipefd[0],source);
  std::string drained; unsigned drain_reads=0;
  for (;;) { const auto n=read(pipefd[0],buffer,sizeof(buffer)); require(n>=0,"drain-read"); if (!n) break; drained.append(buffer,size_t(n)); drain_reads++; }
  const auto empty=inspect(control,pipefd[0],source,FINISH);
  require(drained==std::string(seed_bytes-1,'#')+tail && drain_reads==1,"remaining-history");
  require(remaining.bytes==ssize_t(drained.size()) && empty.slots==0 && empty.bytes==0,"remaining-count");
  require(close(pipefd[0])==0,"reader-close"); if (source>=0) require(close(source)==0,"source-close-final");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
  add("index",index); add("method",method); add("seed_bytes",seed_bytes); add("source_offset",offset); add("tail_bytes",tail_bytes);
  add("mutate",mutate); add("close_source",close_source); add("repeat",repeat); add("writer_packet",!!(writer_flags&O_DIRECT));
  add("transferred",transferred);
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   for (const auto &p:{std::pair<const char*,int64_t>{"slots",s.slots},{"bytes",s.bytes},{"offset0",s.offset0},{"len0",s.len0},{"flags0",s.flags0},{"source_match0",s.source_match0},{"mapping0",s.mapping0},{"confirm0",s.confirm0},{"release0",s.release0},{"offset1",s.offset1},{"len1",s.len1},{"flags1",s.flags1},{"source_match1",s.source_match1},{"mapping1",s.mapping1},{"confirm1",s.confirm1},{"release1",s.release1},{"same_ops",s.same_ops}}) {
    const std::string name=std::string(prefix)+"_"+p.first; add(name.c_str(),p.second);
   }
  };
  snapshot("before",before); snapshot("after",after); snapshot("ready",ready); snapshot("remaining",remaining);
  add("first_read",first_n); add("first_byte",static_cast<unsigned char>(first)); add("drained_bytes",drained.size());
  add("drained_seed",count(drained,'#')); add("drain_reads",drain_reads); add("history_errors",0); add("source_errors",0); add("eof",1); add("empty_slots",empty.slots);
  add("transfer_begin_ns",transfer_begin_ns); add("transfer_end_ns",transfer_end_ns); add("transfer_ns",transfer_end_ns-transfer_begin_ns);
  add("write_begin_ns",write_begin_ns); add("write_end_ns",write_end_ns); add("write_ns",write_end_ns-write_begin_ns);
  add("mutate_begin_ns",mutate_begin_ns); add("mutate_end_ns",mutate_end_ns); add("mutate_ns",mutate_end_ns-mutate_begin_ns);
  add("close_begin_ns",close_begin_ns); add("close_end_ns",close_end_ns); add("close_ns",close_end_ns-close_begin_ns);
  add("read_begin_ns",read_begin_ns); add("read_end_ns",read_end_ns); add("read_ns",read_end_ns-read_begin_ns);
  row+=" drained_tail_hex="+hex(tail); std::puts(row.c_str()); std::fflush(stdout);
  merged+=merges; source_aliases+=before.source_match0==1; changed_reads+=first=='@'; closed_sources+=close_source; received_bytes+=1+drained.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u merged=%u source_aliases=%u changed_reads=%u closed_sources=%u received_bytes=%u status=pass\n",index,merged,source_aliases,changed_reads,closed_sources,received_bytes);
 std::fflush(stdout);
}
