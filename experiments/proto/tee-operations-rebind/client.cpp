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
constexpr unsigned START=0x7e1,SNAP=0x7e2,BIND=0x7e3,GRACE=0x7e4,END=0x7e5;
struct Queue { int64_t slots,len,offset,flags,refs,mapping,version; };
struct Snapshot {
 int64_t source_fd,copy_fd,target;
 Queue source,copy;
 int64_t gets[2],confirms[2],releases[2],steals[2],confirm_ns[2],release_ns[2];
 int64_t observed_ns,bind_begin_ns,bind_end_ns,grace_begin_ns,grace_end_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
int main() {
 const int control=open("/dev/px1teerebind",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,old_future_cases=0,received_bytes=0,old_releases=0,new_releases=0;
 for (unsigned kind=0;kind<2;kind++) for (unsigned method=0;method<3;method++)
 for (unsigned bytes:{1U,7U,4096U}) for (unsigned order=0;order<2;order++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const int file=memfd_create("px1-tee-rebind",MFD_CLOEXEC); require(file>=0,"memfd");
  const std::string data(4096,'#'),seed(bytes,'#'); require(pwrite(file,data.data(),data.size(),0)==4096,"source-fill");
  int source[2],copy[2]; require(pipe2(source,O_CLOEXEC)==0 && pipe2(copy,O_CLOEXEC)==0,"pipes");
  require(fcntl(source[1],F_SETPIPE_SZ,8192)==8192 && fcntl(copy[1],F_SETPIPE_SZ,8192)==8192,"capacity");
  const unsigned offset=kind && bytes==1 ? 17 : kind && bytes==7 ? 123 : 0;
  off_t pos=offset;
  const auto seeded=kind ? splice(file,&pos,source[1],nullptr,bytes,0) : write(source[1],seed.data(),seed.size());
  require(seeded==ssize_t(bytes),"seed");
  auto inspect=[&](unsigned cmd=SNAP,unsigned target=0) { Snapshot s{}; s.source_fd=source[0]; s.copy_fd=copy[0]; s.target=target; require(ioctl(control,cmd,&s)==0,"control"); return s; };
  const auto start=inspect(START);
  int64_t bind_call_ns=0,bind_store_ns=0; unsigned bind_count=0;
  auto bind=[&](unsigned target) {
   const auto begin=now(); const auto s=inspect(BIND,target); bind_call_ns+=now()-begin;
   bind_store_ns+=s.bind_end_ns-s.bind_begin_ns; bind_count++;
  };
  if (method==2) bind(0);
  const auto before=inspect(); const auto duplicate_begin=now();
  require(tee(source[0],copy[1],bytes,0)==ssize_t(bytes),"tee"); const auto duplicate_end=now();
  const auto duplicated=inspect();
  if (method!=2) { bind(0); if (method==1) bind(1); }
  const auto bound=inspect();
  require(bound.source.version==2 && bound.copy.version==(method==0 ? 1 : 2),"independent-bindings");
  require(pwrite(file,"@",1,offset)==1,"source-mutate");
  char source_data[4096]; require(pread(file,source_data,sizeof(source_data),0)==4096,"source-verify");
  std::string expected_source=data; expected_source[offset]='@'; require(std::string(source_data,sizeof(source_data))==expected_source,"source-history");
  require(close(file)==0,"source-file-close");
  const auto grace=inspect(GRACE); require(grace.source.refs==2 && grace.copy.refs==2,"two-live-page-owners");
  timespec hold{0,3000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto held=inspect();
  require(close(source[1])==0 && close(copy[1])==0,"writers-close");
  auto drain=[&](int reader) {
   char buffer[8192]; std::string received;
   require(read(reader,buffer,1)==1,"first-read"); received.append(buffer,1);
   for (;;) { const auto n=read(reader,buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) break; received.append(buffer,size_t(n)); }
   std::string expected=seed; if (kind) expected[0]='@'; require(received==expected,"reader-history");
   received_bytes+=received.size();
  };
  const auto drain_begin=now(); drain(order ? copy[0] : source[0]); const auto first=inspect();
  drain(order ? source[0] : copy[0]); const auto drain_end=now(); const auto done=inspect(END);
  const unsigned reads=1+unsigned(bytes>1);
  require(done.gets[0]==unsigned(method!=2) && done.gets[1]==unsigned(method==2),"get-counts");
  require(done.confirms[0]==(method==0 ? reads : 0) && done.confirms[1]==(method==0 ? reads : 2*reads),"confirm-counts");
  require(done.releases[0]==unsigned(method==0) && done.releases[1]==(method==0 ? 1 : 2) && done.steals[0]==0 && done.steals[1]==0,"release-counts");
  const bool old_future=done.release_ns[0]>grace.grace_end_ns;
  require(old_future==(method==0),"old-method-after-grace");
  old_future_cases+=old_future; old_releases+=done.releases[0]; new_releases+=done.releases[1];
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=' '; row+=name; row+='='; row+=std::to_string(value); };
  add("index",index); add("kind",kind); add("method",method); add("bytes",bytes); add("offset",offset); add("order",order); add("repeat",repeat);
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   auto field=[&](const std::string &name,int64_t value) { add((std::string(prefix)+"_"+name).c_str(),value); };
   auto queue=[&](const char *name,const Queue &q) {
    for (const auto &p:{std::pair<const char*,int64_t>{"slots",q.slots},{"len",q.len},{"offset",q.offset},{"flags",q.flags},{"refs",q.refs},{"mapping",q.mapping},{"version",q.version}}) field(std::string(name)+"_"+p.first,p.second);
   };
   queue("source",s.source); queue("copy",s.copy);
   for (unsigned v=0;v<2;v++) {
    for (const auto &p:{std::pair<const char*,int64_t>{"gets",s.gets[v]},{"confirms",s.confirms[v]},{"releases",s.releases[v]},{"steals",s.steals[v]},{"confirm_ns",s.confirm_ns[v]},{"release_ns",s.release_ns[v]}}) field(std::string(v ? "new_" : "old_")+p.first,p.second);
   }
   field("observed_ns",s.observed_ns);
  };
  snapshot("start",start); snapshot("before",before); snapshot("duplicated",duplicated); snapshot("bound",bound);
  snapshot("grace",grace); snapshot("held",held); snapshot("first",first); snapshot("done",done);
  add("bind_count",bind_count); add("bind_call_ns",bind_call_ns); add("bind_store_ns",bind_store_ns);
  add("duplicate_begin_ns",duplicate_begin); add("duplicate_end_ns",duplicate_end); add("duplicate_ns",duplicate_end-duplicate_begin);
  add("grace_begin_ns",grace.grace_begin_ns); add("grace_end_ns",grace.grace_end_ns); add("grace_ns",grace.grace_end_ns-grace.grace_begin_ns);
  add("drain_begin_ns",drain_begin); add("drain_end_ns",drain_end); add("drain_ns",drain_end-drain_begin);
  add("old_future",old_future); add("received_bytes",2*bytes); add("history_errors",0); add("source_errors",0); add("eof_pipes",2);
  std::puts(row.c_str()); std::fflush(stdout);
  require(close(source[0])==0 && close(copy[0])==0,"readers-close");
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u old_future_cases=%u old_releases=%u new_releases=%u received_bytes=%u status=pass\n",index,old_future_cases,old_releases,new_releases,received_bytes); std::fflush(stdout);
}
