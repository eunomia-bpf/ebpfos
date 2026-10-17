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
constexpr unsigned START=0x801,SNAP=0x802,BIND=0x803,GRACE=0x804,END=0x805;
struct Queue { int64_t present,slots,len,offset,flags,refs,mapping,version,page_match; };
struct Snapshot {
 int64_t fd[2],target;
 Queue queue[2];
 int64_t gets[2],confirms[2],releases[2],steals[2],confirm_ns[2],release_ns[2];
 int64_t observed_ns,bind_begin_ns,bind_end_ns,grace_begin_ns,grace_end_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() { timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock"); return int64_t(t.tv_sec)*1000000000+t.tv_nsec; }
int main() {
 const int control=open("/dev/px1splicemove",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0,old_future_cases=0,get_entries=0,received_bytes=0,old_releases=0,new_releases=0;
 for (unsigned kind=0;kind<2;kind++) for (unsigned transfer=0;transfer<3;transfer++)
 for (unsigned method=0;method<2;method++) for (unsigned bytes:{7U,17U,4096U}) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const unsigned moved=transfer==0 ? bytes : transfer==1 ? 1 : bytes/2;
  const int file=memfd_create("px1-splice-move",MFD_CLOEXEC); require(file>=0,"memfd");
  const std::string data(4096,'#'),seed(bytes,'#'); require(pwrite(file,data.data(),data.size(),0)==4096,"source-fill");
  int pipefd[2][2];
  for (auto &p:pipefd) { require(pipe2(p,O_CLOEXEC)==0,"pipe"); require(fcntl(p[1],F_SETPIPE_SZ,8192)==8192,"capacity"); }
  const unsigned offset=kind && bytes==7 ? 123 : kind && bytes==17 ? 17 : 0;
  off_t pos=offset;
  const auto seeded=kind ? splice(file,&pos,pipefd[0][1],nullptr,bytes,0) : write(pipefd[0][1],seed.data(),seed.size());
  require(seeded==ssize_t(bytes),"seed");
  auto inspect=[&](unsigned cmd=SNAP,unsigned target=0) { Snapshot s{}; for (unsigned q=0;q<2;q++) s.fd[q]=pipefd[q][0]; s.target=target; require(ioctl(control,cmd,&s)==0,"control"); return s; };
  const auto start=inspect(START); const auto transfer_begin=now();
  require(splice(pipefd[0][0],nullptr,pipefd[1][1],nullptr,moved,0)==ssize_t(moved),"pipe-to-pipe-splice");
  const auto transfer_end=now(); const auto transferred=inspect();
  require(transferred.queue[0].len==bytes-moved && transferred.queue[1].len==moved,"transfer-lengths");
  require(transferred.gets[0]==unsigned(transfer!=0) && transferred.gets[1]==0 && transferred.releases[0]==0 && transferred.confirms[0]==0,"transfer-method-counts");
  int64_t bind_call_ns=0,bind_store_ns=0; unsigned bind_count=0;
  auto bind=[&](unsigned target) {
   const auto begin=now(); const auto s=inspect(BIND,target); bind_call_ns+=now()-begin;
   bind_store_ns+=s.bind_end_ns-s.bind_begin_ns; bind_count++;
  };
  if (transfer!=0) bind(0);
  if (method==1) bind(1);
  const auto bound=inspect();
  require(bound.queue[0].version==(transfer==0 ? 0 : 2) && bound.queue[1].version==(method ? 2 : 1),"transferred-binding");
  require(pwrite(file,"@",1,offset)==1,"source-mutate");
  char source_data[4096]; require(pread(file,source_data,sizeof(source_data),0)==4096,"source-verify");
  std::string expected_source=data; expected_source[offset]='@'; require(std::string(source_data,sizeof(source_data))==expected_source,"source-history");
  require(close(file)==0,"source-file-close"); const auto file_closed=inspect();
  require(file_closed.queue[1].refs==(transfer==0 ? 1 : 2),"live-page-owners");
  auto drain=[&](int reader,const std::string &expected) {
   char buffer[8192]; std::string received;
   if (!expected.empty()) { require(read(reader,buffer,1)==1,"first-read"); received.append(buffer,1); }
   for (;;) { const auto n=read(reader,buffer,sizeof(buffer)); require(n>=0,"drain"); if (!n) break; received.append(buffer,size_t(n)); }
   require(received==expected,"reader-history"); received_bytes+=received.size();
  };
  require(close(pipefd[0][1])==0,"source-writer-close");
  const auto source_drain_begin=now(); drain(pipefd[0][0],std::string(bytes-moved,'#')); const auto source_drain_ns=now()-source_drain_begin;
  const auto source_drained=inspect();
  require(source_drained.releases[0]==0 && source_drained.releases[1]==unsigned(transfer!=0) && source_drained.queue[1].refs==1,"source-released");
  const auto source_close_begin=now(); require(close(pipefd[0][0])==0,"source-reader-close"); pipefd[0][0]=-1;
  const auto source_close_ns=now()-source_close_begin; const auto source_closed=inspect(); const auto grace=inspect(GRACE);
  timespec hold{0,3000000}; require(nanosleep(&hold,nullptr)==0,"hold"); const auto held=inspect();
  require(held.queue[1].refs==1 && held.queue[1].page_match && held.queue[1].len==moved,"destination-alone");
  require(close(pipefd[1][1])==0,"destination-writer-close");
  std::string expected_destination(moved,'#'); if (kind) expected_destination[0]='@';
  const auto destination_drain_begin=now(); drain(pipefd[1][0],expected_destination); const auto destination_drain_end=now(); const auto done=inspect(END);
  const unsigned destination_reads=1+unsigned(moved>1),source_reads=transfer==0 ? 0 : 2;
  require(done.gets[0]==unsigned(transfer!=0) && done.gets[1]==0,"get-counts");
  require(done.confirms[0]==(method ? 0 : destination_reads) && done.confirms[1]==source_reads+(method ? destination_reads : 0),"confirm-counts");
  require(done.releases[0]==unsigned(!method) && done.releases[1]==unsigned(transfer!=0)+method && done.steals[0]==0 && done.steals[1]==0,"release-counts");
  const bool old_future=done.release_ns[0]>grace.grace_end_ns; require(old_future==!method,"old-method-after-grace");
  old_future_cases+=old_future; get_entries+=done.gets[0]; old_releases+=done.releases[0]; new_releases+=done.releases[1];
  std::string row="PX1_ROW";
  auto add=[&](const char *name,int64_t value) { row+=' '; row+=name; row+='='; row+=std::to_string(value); };
  add("index",index); add("kind",kind); add("transfer",transfer); add("method",method); add("bytes",bytes); add("offset",offset); add("moved",moved); add("repeat",repeat);
  auto snapshot=[&](const char *prefix,const Snapshot &s) {
   auto field=[&](const std::string &name,int64_t value) { add((std::string(prefix)+"_"+name).c_str(),value); };
   for (unsigned q=0;q<2;q++) {
    const auto &b=s.queue[q];
    for (const auto &p:{std::pair<const char*,int64_t>{"present",b.present},{"slots",b.slots},{"len",b.len},{"offset",b.offset},{"flags",b.flags},{"refs",b.refs},{"mapping",b.mapping},{"version",b.version},{"page_match",b.page_match}}) field("q"+std::to_string(q)+"_"+p.first,p.second);
   }
   for (unsigned v=0;v<2;v++) {
    for (const auto &p:{std::pair<const char*,int64_t>{"gets",s.gets[v]},{"confirms",s.confirms[v]},{"releases",s.releases[v]},{"steals",s.steals[v]},{"confirm_ns",s.confirm_ns[v]},{"release_ns",s.release_ns[v]}}) field(std::string(v ? "new_" : "old_")+p.first,p.second);
   }
   field("observed_ns",s.observed_ns);
  };
  snapshot("start",start); snapshot("transferred",transferred); snapshot("bound",bound); snapshot("file_closed",file_closed);
  snapshot("source_drained",source_drained); snapshot("source_closed",source_closed); snapshot("grace",grace); snapshot("held",held); snapshot("done",done);
  add("bind_count",bind_count); add("bind_call_ns",bind_call_ns); add("bind_store_ns",bind_store_ns);
  add("transfer_begin_ns",transfer_begin); add("transfer_end_ns",transfer_end); add("transfer_ns",transfer_end-transfer_begin);
  add("source_drain_begin_ns",source_drain_begin); add("source_drain_ns",source_drain_ns); add("source_close_ns",source_close_ns);
  add("grace_begin_ns",grace.grace_begin_ns); add("grace_end_ns",grace.grace_end_ns); add("grace_ns",grace.grace_end_ns-grace.grace_begin_ns);
  add("destination_drain_begin_ns",destination_drain_begin); add("destination_drain_end_ns",destination_drain_end); add("destination_drain_ns",destination_drain_end-destination_drain_begin);
  add("old_future",old_future); add("received_bytes",bytes); add("history_errors",0); add("source_errors",0); add("eof_pipes",2);
  std::puts(row.c_str()); std::fflush(stdout); require(close(pipefd[1][0])==0,"destination-reader-close");
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u old_future_cases=%u get_entries=%u old_releases=%u new_releases=%u received_bytes=%u status=pass\n",index,old_future_cases,get_entries,old_releases,new_releases,received_bytes); std::fflush(stdout);
}
