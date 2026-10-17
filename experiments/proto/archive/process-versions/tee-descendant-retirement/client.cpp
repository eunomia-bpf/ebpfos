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
constexpr unsigned START=0x7f1,SNAP=0x7f2,BIND=0x7f3,GRACE=0x7f4,END=0x7f5;
struct Queue { int64_t present,slots,len,offset,flags,refs,mapping,version; };
struct Snapshot {
 int64_t fd[3],target;
 Queue queue[3];
 int64_t gets[2],confirms[2],releases[2],steals[2],confirm_ns[2],release_ns[2];
 int64_t observed_ns,bind_begin_ns,bind_end_ns,grace_begin_ns,grace_end_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
int main() {
 const int control=open("/dev/px1teedesc",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,old_future_cases=0,received_bytes=0,old_releases=0,new_releases=0;
 for (unsigned kind=0;kind<2;kind++) for (unsigned method=0;method<3;method++)
 for (unsigned bytes:{1U,7U,4096U}) for (unsigned order=0;order<2;order++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const int file=memfd_create("px1-tee-descendant",MFD_CLOEXEC); require(file>=0,"memfd");
  const std::string data(4096,'#'),seed(bytes,'#'); require(pwrite(file,data.data(),data.size(),0)==4096,"source-fill");
  int pipefd[3][2];
  for (auto &p:pipefd) { require(pipe2(p,O_CLOEXEC)==0,"pipe"); require(fcntl(p[1],F_SETPIPE_SZ,8192)==8192,"capacity"); }
  const unsigned offset=kind && bytes==1 ? 17 : kind && bytes==7 ? 123 : 0;
  off_t pos=offset;
  const auto seeded=kind ? splice(file,&pos,pipefd[0][1],nullptr,bytes,0) : write(pipefd[0][1],seed.data(),seed.size());
  require(seeded==ssize_t(bytes),"seed");
  auto inspect=[&](unsigned cmd=SNAP,unsigned target=0) { Snapshot s{}; for (unsigned q=0;q<3;q++) s.fd[q]=pipefd[q][0]; s.target=target; require(ioctl(control,cmd,&s)==0,"control"); return s; };
  const auto start=inspect(START);
  int64_t bind_call_ns=0,bind_store_ns=0; unsigned bind_count=0;
  auto bind=[&](unsigned target) {
   const auto begin=now(); const auto s=inspect(BIND,target); bind_call_ns+=now()-begin;
   bind_store_ns+=s.bind_end_ns-s.bind_begin_ns; bind_count++;
  };
  auto duplicate=[&](unsigned from,unsigned to) { const auto begin=now(); require(tee(pipefd[from][0],pipefd[to][1],bytes,0)==ssize_t(bytes),"tee"); return now()-begin; };
  const auto first_tee_ns=duplicate(0,1); const auto first_tee=inspect();
  if (method==2) { bind(0); bind(1); }
  const auto second_tee_ns=duplicate(1,2); const auto second_tee=inspect();
  if (method!=2) { bind(0); bind(1); if (method==1) bind(2); }
  const auto bound=inspect();
  require(bound.queue[0].version==2 && bound.queue[1].version==2 && bound.queue[2].version==(method==0 ? 1 : 2),"descendant-binding");
  require(pwrite(file,"@",1,offset)==1,"source-mutate");
  char source_data[4096]; require(pread(file,source_data,sizeof(source_data),0)==4096,"source-verify");
  std::string expected_source=data; expected_source[offset]='@'; require(std::string(source_data,sizeof(source_data))==expected_source,"source-history");
  require(close(file)==0,"source-file-close"); const auto file_closed=inspect();
  for (unsigned q=0;q<3;q++) require(file_closed.queue[q].refs==3,"three-page-owners");
  auto drain=[&](int reader) {
   char buffer[8192]; std::string received;
   require(read(reader,buffer,1)==1,"first-read"); received.append(buffer,1);
   for (;;) { const auto n=read(reader,buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) break; received.append(buffer,size_t(n)); }
   std::string expected=seed; if (kind) expected[0]='@'; require(received==expected,"reader-history"); received_bytes+=received.size();
  };
  require(close(pipefd[0][1])==0 && close(pipefd[1][1])==0,"known-writers-close");
  const auto parent_drain_begin=now(); drain(pipefd[order][0]); drain(pipefd[1-order][0]); const auto parent_drain_ns=now()-parent_drain_begin;
  const auto known_drained=inspect();
  require(known_drained.releases[0]==0 && known_drained.releases[1]==2 && known_drained.queue[2].refs==1,"known-queues-drained");
  const auto parent_close_begin=now();
  require(close(pipefd[order][0])==0 && close(pipefd[1-order][0])==0,"known-readers-close");
  pipefd[0][0]=pipefd[1][0]=-1; const auto parent_close_ns=now()-parent_close_begin;
  const auto known_closed=inspect(); const auto grace=inspect(GRACE);
  timespec hold{0,3000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto held=inspect();
  require(held.queue[2].refs==1 && held.queue[2].len==bytes,"descendant-alone");
  require(close(pipefd[2][1])==0,"descendant-writer-close");
  const auto leaf_drain_begin=now(); drain(pipefd[2][0]); const auto leaf_drain_end=now(); const auto done=inspect(END);
  const unsigned reads=1+unsigned(bytes>1);
  require(done.gets[0]==(method==2 ? 1 : 2) && done.gets[1]==unsigned(method==2),"get-counts");
  require(done.confirms[0]==(method==0 ? reads : 0) && done.confirms[1]==(method==0 ? 2*reads : 3*reads),"confirm-counts");
  require(done.releases[0]==unsigned(method==0) && done.releases[1]==(method==0 ? 2 : 3) && done.steals[0]==0 && done.steals[1]==0,"release-counts");
  const bool old_future=done.release_ns[0]>grace.grace_end_ns; require(old_future==(method==0),"old-method-after-grace");
  old_future_cases+=old_future; old_releases+=done.releases[0]; new_releases+=done.releases[1];
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=' '; row+=name; row+='='; row+=std::to_string(value); };
  add("index",index); add("kind",kind); add("method",method); add("bytes",bytes); add("offset",offset); add("order",order); add("repeat",repeat);
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   auto field=[&](const std::string &name,int64_t value) { add((std::string(prefix)+"_"+name).c_str(),value); };
   for (unsigned q=0;q<3;q++) {
    const auto &b=s.queue[q];
    for (const auto &p:{std::pair<const char*,int64_t>{"present",b.present},{"slots",b.slots},{"len",b.len},{"offset",b.offset},{"flags",b.flags},{"refs",b.refs},{"mapping",b.mapping},{"version",b.version}}) field("q"+std::to_string(q)+"_"+p.first,p.second);
   }
   for (unsigned v=0;v<2;v++) {
    for (const auto &p:{std::pair<const char*,int64_t>{"gets",s.gets[v]},{"confirms",s.confirms[v]},{"releases",s.releases[v]},{"steals",s.steals[v]},{"confirm_ns",s.confirm_ns[v]},{"release_ns",s.release_ns[v]}}) field(std::string(v ? "new_" : "old_")+p.first,p.second);
   }
   field("observed_ns",s.observed_ns);
  };
  snapshot("start",start); snapshot("first_tee",first_tee); snapshot("second_tee",second_tee); snapshot("bound",bound); snapshot("file_closed",file_closed);
  snapshot("known_drained",known_drained); snapshot("known_closed",known_closed); snapshot("grace",grace); snapshot("held",held); snapshot("done",done);
  add("bind_count",bind_count); add("bind_call_ns",bind_call_ns); add("bind_store_ns",bind_store_ns);
  add("first_tee_ns",first_tee_ns); add("second_tee_ns",second_tee_ns);
  add("parent_drain_begin_ns",parent_drain_begin); add("parent_drain_ns",parent_drain_ns); add("parent_close_ns",parent_close_ns);
  add("grace_begin_ns",grace.grace_begin_ns); add("grace_end_ns",grace.grace_end_ns); add("grace_ns",grace.grace_end_ns-grace.grace_begin_ns);
  add("leaf_drain_begin_ns",leaf_drain_begin); add("leaf_drain_end_ns",leaf_drain_end); add("leaf_drain_ns",leaf_drain_end-leaf_drain_begin);
  add("old_future",old_future); add("received_bytes",3*bytes); add("history_errors",0); add("source_errors",0); add("eof_pipes",3);
  std::puts(row.c_str()); std::fflush(stdout); require(close(pipefd[2][0])==0,"descendant-reader-close");
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u old_future_cases=%u old_releases=%u new_releases=%u received_bytes=%u status=pass\n",index,old_future_cases,old_releases,new_releases,received_bytes); std::fflush(stdout);
}
