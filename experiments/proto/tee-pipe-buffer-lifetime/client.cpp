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
constexpr unsigned CAPTURE=0x7d1, SNAP=0x7d2, GRACE=0x7d3, FINISH=0x7d4;
struct Snapshot {
 int64_t rfd, slots, bytes, offset, len, flags, refs, mapping, confirm, release;
 int64_t saved_page_match, saved_ops_match, observed_ns, grace_begin_ns, grace_end_ns, grace_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
static Snapshot inspect(int control,int reader,unsigned cmd=SNAP) {
 Snapshot s{}; s.rfd=reader; require(ioctl(control,cmd,&s)==0,"pipe-snapshot"); return s;
}
int main() {
 const int control=open("/dev/px1pipetee",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, duplicate_pages=0, mutation_reads=0, confirm_after_grace=0, received_bytes=0;
 for (unsigned kind=0;kind<2;kind++) for (unsigned method=0;method<2;method++)
 for (unsigned bytes:{1U,7U,4096U}) for (unsigned order=0;order<2;order++)
 for (unsigned hold_ms:{3U,20U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const int source=memfd_create("px1-tee-source",MFD_CLOEXEC); require(source>=0,"memfd");
  const std::string source_data(4096,'#'), seed(bytes,'#');
  require(pwrite(source,source_data.data(),source_data.size(),0)==4096,"source-fill");
  int origin[2], survivor[2]; require(pipe2(origin,O_CLOEXEC)==0 && pipe2(survivor,O_CLOEXEC)==0,"pipes");
  require(fcntl(origin[1],F_SETPIPE_SZ,8192)==8192 && fcntl(survivor[1],F_SETPIPE_SZ,8192)==8192,"capacities");
  const unsigned offset=kind && bytes==7 ? 123 : kind && bytes==1 ? 17 : 0;
  off_t position=offset;
  const auto seeded=kind ? splice(source,&position,origin[1],nullptr,bytes,0) : write(origin[1],seed.data(),seed.size());
  require(seeded==ssize_t(bytes) && (!kind || position==off_t(offset+bytes)),"origin-seed");
  const auto before=inspect(control,origin[0],CAPTURE);
  require(before.slots==1 && before.len==bytes && before.flags==(kind ? 0 : 16) && before.mapping==kind && before.confirm==kind,"origin-buffer");
  const auto duplicate_begin_ns=now();
  const auto duplicated=method ? write(survivor[1],seed.data(),seed.size()) : tee(origin[0],survivor[1],bytes,0);
  const auto duplicate_end_ns=now(); require(duplicated==ssize_t(bytes),"duplicate");
  const auto origin_after=inspect(control,origin[0]), copied=inspect(control,survivor[0]);
  require(origin_after.refs==before.refs+(method ? 0 : 1) && origin_after.bytes==bytes,"original-ref-increment");
  require(copied.slots==1 && copied.bytes==bytes && copied.refs==(method ? 1 : origin_after.refs),"survivor-ref");
  require(copied.saved_page_match==!method && copied.saved_ops_match==(!method || !kind),"shared-page-and-ops");
  require(copied.flags==(method ? 16 : 0) && copied.offset==(method ? 0 : offset) && copied.confirm==(!method && kind),"duplicate-metadata");
  require(pwrite(source,"@",1,offset)==1,"source-mutation");
  char source_buffer[4096]; require(pread(source,source_buffer,sizeof(source_buffer),0)==4096,"source-verify-read");
  std::string expected_source=source_data; expected_source[offset]='@';
  require(std::string(source_buffer,sizeof(source_buffer))==expected_source,"source-history");
  int64_t origin_begin_ns=0,origin_end_ns=0,file_begin_ns=0,file_end_ns=0;
  auto close_origin=[&]() { origin_begin_ns=now(); require(close(origin[1])==0 && close(origin[0])==0,"origin-close"); origin_end_ns=now(); };
  auto close_file=[&]() { file_begin_ns=now(); require(close(source)==0,"source-close"); file_end_ns=now(); };
  if (!order) close_origin(); else close_file();
  const auto first_close=inspect(control,survivor[0]);
  if (!order) close_file(); else close_origin();
  const auto retired=inspect(control,survivor[0]);
  require(retired.refs==1 && !retired.mapping && retired.bytes==bytes,"last-surviving-page-owner");
  const auto grace=inspect(control,survivor[0],GRACE);
  require(grace.refs==retired.refs && grace.bytes==retired.bytes && grace.saved_ops_match==retired.saved_ops_match,"grace-keeps-queued-reference");
  timespec hold{0,long(hold_ms)*1000000}; require(nanosleep(&hold,nullptr)==0,"hold");
  const auto held=inspect(control,survivor[0]);
  require(held.refs==1 && held.len==bytes && held.saved_page_match==!method && held.confirm==(!method && kind) && held.release==1,"queued-after-hold");
  require(close(survivor[1])==0,"survivor-writer-close");
  char buffer[8192]; const auto read_begin_ns=now(); const auto first_n=read(survivor[0],buffer,1); const auto read_end_ns=now();
  require(first_n==1,"first-read"); const char first=buffer[0];
  require(first==(kind && !method ? '@' : '#'),"shared-byte-read");
  const auto remaining=inspect(control,survivor[0]);
  std::string drained; unsigned drain_reads=0;
  for (;;) { const auto n=read(survivor[0],buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) break; drained.append(buffer,size_t(n)); drain_reads++; }
  const auto empty=inspect(control,survivor[0],FINISH);
  require(drained==std::string(bytes-1,'#') && drain_reads==unsigned(bytes>1) && empty.slots==0,"complete-history");
  require(close(survivor[0])==0,"survivor-reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=" "; row+=name; row+="="; row+=std::to_string(value); };
  add("index",index); add("kind",kind); add("method",method); add("bytes",bytes); add("source_offset",offset);
  add("order",order); add("hold_ms",hold_ms); add("repeat",repeat); add("seeded",seeded); add("duplicated",duplicated);
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   for (const auto &p:{std::pair<const char*,int64_t>{"slots",s.slots},{"bytes",s.bytes},{"offset",s.offset},{"len",s.len},{"flags",s.flags},{"refs",s.refs},{"mapping",s.mapping},{"confirm",s.confirm},{"release",s.release},{"page_match",s.saved_page_match},{"ops_match",s.saved_ops_match},{"observed_ns",s.observed_ns}}) {
    const std::string name=std::string(prefix)+"_"+p.first; add(name.c_str(),p.second);
   }
  };
  snapshot("before",before); snapshot("origin_after",origin_after); snapshot("copied",copied);
  snapshot("first_close",first_close); snapshot("retired",retired); snapshot("grace",grace); snapshot("held",held); snapshot("remaining",remaining);
  add("first_read",first_n); add("first_byte",static_cast<unsigned char>(first)); add("drained_bytes",drained.size());
  add("drain_reads",drain_reads); add("history_errors",0); add("source_errors",0); add("eof",1); add("empty_slots",empty.slots);
  add("duplicate_begin_ns",duplicate_begin_ns); add("duplicate_end_ns",duplicate_end_ns); add("duplicate_ns",duplicate_end_ns-duplicate_begin_ns);
  add("origin_begin_ns",origin_begin_ns); add("origin_end_ns",origin_end_ns); add("origin_ns",origin_end_ns-origin_begin_ns);
  add("file_begin_ns",file_begin_ns); add("file_end_ns",file_end_ns); add("file_ns",file_end_ns-file_begin_ns);
  add("grace_begin_ns",grace.grace_begin_ns); add("grace_end_ns",grace.grace_end_ns); add("grace_ns",grace.grace_ns);
  add("read_begin_ns",read_begin_ns); add("read_end_ns",read_end_ns); add("read_ns",read_end_ns-read_begin_ns);
  std::puts(row.c_str()); std::fflush(stdout);
  duplicate_pages+=held.saved_page_match==1; mutation_reads+=first=='@'; confirm_after_grace+=grace.confirm; received_bytes+=1+drained.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u duplicate_pages=%u mutation_reads=%u confirm_after_grace=%u received_bytes=%u status=pass\n",index,duplicate_pages,mutation_reads,confirm_after_grace,received_bytes);
 std::fflush(stdout);
}
