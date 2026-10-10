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
constexpr unsigned SNAP=0x851, START=0x852, BIND=0x853, FINISH=0x854, GRACE=0x855;
struct Snapshot {
 int64_t rfd, ring_size, max_usage, nr_accounted, user_accounted, head, tail, slots, bytes, ring_changed, ops_in_ring;
 int64_t offset0, len0, flags0, refs0, id0, ops0_retained, offset1, len1, flags1, refs1, id1, ops1_retained;
 int64_t cached, cache0_id, cache0_refs, cache1_id, cache1_refs;
 int64_t grace_begin_ns, grace_end_ns;
};
[[noreturn]] static void fail(const char *stage) {
 std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::fflush(stdout); std::exit(1);
}
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static int64_t now() {
 timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock");
 return int64_t(t.tv_sec)*1000000000+t.tv_nsec;
}
static Snapshot inspect(int control,int fd,unsigned cmd=SNAP) {
 Snapshot s{}; s.rfd=fd; require(ioctl(control,cmd,&s)==0,"snapshot"); return s;
}
static std::string read_exact(int fd,size_t bytes) {
 char buffer[8192]; std::string result;
 while (result.size()<bytes) {
  const auto n=read(fd,buffer,bytes-result.size()); require(n>0,"read-exact");
  result.append(buffer,size_t(n));
 }
 return result;
}
static std::string drain(int fd) {
 char buffer[8192]; std::string result;
 for (;;) {
  const auto n=read(fd,buffer,sizeof(buffer)); require(n>=0,"drain");
  if (!n) return result;
  result.append(buffer,size_t(n));
 }
}
static void cache_retained(const Snapshot &s,unsigned warm_pages,bool consumed=false) {
 require(s.cached==warm_pages-unsigned(consumed),"cache-count");
 require(s.cache0_id==int(!consumed) && s.cache0_refs==int(!consumed),"first-cache-retained");
 require(s.cache1_id==(warm_pages==2 ? 2 : 0) && s.cache1_refs==(warm_pages==2 ? 1 : 0),"second-cache-retained");
}
static void queued_retained(const Snapshot &s,const Snapshot &before,unsigned warm_pages) {
 cache_retained(s,warm_pages);
 require(s.slots==2 && s.ops_in_ring==2 && s.bytes==before.bytes,"queued-shape");
 require(s.offset0==before.offset0 && s.len0==before.len0 && s.flags0==before.flags0 && s.refs0==before.refs0 && s.id0==3 && s.ops0_retained==1,"first-queued-retained");
 require(s.offset1==before.offset1 && s.len1==before.len1 && s.flags1==before.flags1 && s.refs1==before.refs1 && s.id1==4 && s.ops1_retained==1,"second-queued-retained");
}
int main() {
 const int control=open("/dev/px1shrink",O_RDWR|O_CLOEXEC); require(control>=0,"open-control");
 require(sysconf(_SC_PAGESIZE)==4096,"page-size");
 unsigned index=0, rejected=0, successful=0, received_bytes=0, tiny_rejected=0;
 for (unsigned warm_pages:{1U,2U}) for (unsigned wrapped=0;wrapped<2;wrapped++)
 for (unsigned seed_bytes:{1U,7U,4096U}) for (unsigned path=0;path<2;path++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  int fds[2]; require(pipe2(fds,O_CLOEXEC)==0,"pipe");
  require(fcntl(fds[1],F_SETPIPE_SZ,16384)==16384,"initial-capacity");
  const std::string warm(warm_pages*4096,'w'), rewrite(7,'N');
  require(write(fds[1],warm.data(),warm.size())==ssize_t(warm.size()),"warm-write");
  Snapshot states[8]{}; states[0]=inspect(control,fds[0],START);
  require(read_exact(fds[0],warm.size())==warm,"warm-history");
  const unsigned target=wrapped ? 3 : 4, cycles=target-warm_pages;
  for (unsigned cycle=0;cycle<cycles;cycle++) {
   require(write(fds[1],"w",1)==1 && read_exact(fds[0],1)=="w","position-history");
  }
  states[1]=inspect(control,fds[0]); cache_retained(states[1],warm_pages);
  require(states[1].head==target && states[1].tail==target && states[1].slots==0,"ready-position");
  const int source=memfd_create("two-source-pages",MFD_CLOEXEC); require(source>=0,"source-file");
  const std::string source_data=std::string(4096,'#')+std::string(4096,'@');
  require(write(source,source_data.data(),source_data.size())==ssize_t(source_data.size()),"source-write");
  for (unsigned page=0;page<2;page++) {
   off_t offset=page*4096;
   require(splice(source,&offset,fds[1],nullptr,seed_bytes,0)==ssize_t(seed_bytes),"file-splice");
  }
  require(close(source)==0,"source-close");
  states[2]=inspect(control,fds[0],BIND); queued_retained(states[2],states[2],warm_pages);
  require(states[2].head==target+2 && states[2].tail==target && states[2].flags0==0 && states[2].flags1==0,"queued-position");
  const unsigned request=path ? 8192 : 4096;
  errno=0; const auto resize_begin_ns=now(); const int result=fcntl(fds[1],F_SETPIPE_SZ,request);
  const int resize_errno=result<0 ? errno : 0; const auto resize_end_ns=now();
  require(path ? result==8192 && resize_errno==0 : result==-1 && resize_errno==EBUSY,"resize-verdict");
  states[3]=inspect(control,fds[0]); queued_retained(states[3],states[2],warm_pages);
  require(states[3].ring_changed==path && states[3].ring_size==(path ? 2 : 4),"resize-ring");
  require(states[3].max_usage==states[3].ring_size && states[3].nr_accounted==states[3].ring_size,"resize-accounting");
  require(states[3].user_accounted-states[2].user_accounted==(path ? -2 : 0),"user-accounting");
  require(states[3].head==(path ? 2 : target+2) && states[3].tail==(path ? 0 : target),"resize-position");
  const auto grace_call_begin_ns=now(); states[4]=inspect(control,fds[0],GRACE); const auto grace_call_end_ns=now();
  queued_retained(states[4],states[2],warm_pages);
  require(states[4].ring_changed==0 && states[4].user_accounted==states[3].user_accounted,"grace-stable");
  const auto read_begin_ns=now(); const auto old_out=read_exact(fds[0],seed_bytes*2); const auto read_end_ns=now();
  require(old_out==std::string(seed_bytes,'#')+std::string(seed_bytes,'@'),"queued-history");
  states[5]=inspect(control,fds[0]); cache_retained(states[5],warm_pages);
  require(states[5].slots==0 && states[5].ops_in_ring==0,"queued-drained");
  const auto rewrite_begin_ns=now(); require(write(fds[1],rewrite.data(),rewrite.size())==ssize_t(rewrite.size()),"rewrite"); const auto rewrite_end_ns=now();
  states[6]=inspect(control,fds[0]); cache_retained(states[6],warm_pages,true);
  require(states[6].slots==1 && states[6].id0==1 && states[6].len0==7 && states[6].refs0==1 && states[6].flags0==16,"first-cache-reused");
  require(close(fds[1])==0,"writer-close");
  const auto drain_begin_ns=now(); const auto new_out=drain(fds[0]); const auto drain_end_ns=now();
  require(new_out==rewrite,"rewrite-history");
  states[7]=inspect(control,fds[0],FINISH); cache_retained(states[7],warm_pages);
  require(states[7].slots==0 && states[7].ops_in_ring==0,"final-drained");
  require(close(fds[0])==0,"reader-close");
  std::string row="PX1_ROW";
  auto add=[&](const std::string &name,int64_t value) { row+=" "+name+"="+std::to_string(value); };
  add("index",index); add("warm_pages",warm_pages); add("wrapped",wrapped); add("queued_chunk_bytes",seed_bytes); add("path",path); add("repeat",repeat); add("position_cycles",cycles);
  const char *stages[]={"seed","ready","queued","resized","grace","drained","reused","done"};
  for (unsigned stage=0;stage<8;stage++) {
   const auto &s=states[stage]; const std::string name=std::string(stages[stage])+"_";
   for (const auto &v:{std::pair<const char*,int64_t>{"ring_size",s.ring_size},{"max_usage",s.max_usage},{"nr_accounted",s.nr_accounted},{"user_accounted",s.user_accounted},
    {"head",s.head},{"tail",s.tail},{"slots",s.slots},{"bytes",s.bytes},{"ring_changed",s.ring_changed},{"ops_in_ring",s.ops_in_ring},
    {"offset0",s.offset0},{"len0",s.len0},{"flags0",s.flags0},{"refs0",s.refs0},{"id0",s.id0},{"ops0_retained",s.ops0_retained},
    {"offset1",s.offset1},{"len1",s.len1},{"flags1",s.flags1},{"refs1",s.refs1},{"id1",s.id1},{"ops1_retained",s.ops1_retained},
    {"cached",s.cached},{"cache0_id",s.cache0_id},{"cache0_refs",s.cache0_refs},{"cache1_id",s.cache1_id},{"cache1_refs",s.cache1_refs}}) add(name+v.first,v.second);
  }
  add("resize_requested",request); add("resize_result",result); add("resize_errno",resize_errno);
  auto interval=[&](const std::string &name,int64_t begin,int64_t end) { add(name+"_begin_ns",begin); add(name+"_end_ns",end); add(name+"_ns",end-begin); };
  interval("resize",resize_begin_ns,resize_end_ns); interval("grace",states[4].grace_begin_ns,states[4].grace_end_ns); interval("grace_call",grace_call_begin_ns,grace_call_end_ns);
  interval("read",read_begin_ns,read_end_ns); interval("rewrite",rewrite_begin_ns,rewrite_end_ns); interval("drain",drain_begin_ns,drain_end_ns);
  add("received_bytes",warm.size()+cycles+old_out.size()+new_out.size()); add("history_errors",0); add("eof",1); add("cache_reuse",1);
  std::puts(row.c_str()); std::fflush(stdout);
  rejected+=!path; successful+=path; tiny_rejected+=!path && seed_bytes==1;
  received_bytes+=warm.size()+cycles+old_out.size()+new_out.size();
 }
 require(close(control)==0,"control-close");
 std::printf("PX1_CLIENT cases=%u rejected=%u successful=%u tiny_rejected=%u cache_reuses=%u received_bytes=%u status=pass\n",index,rejected,successful,tiny_rejected,index,received_bytes);
 std::fflush(stdout);
}
