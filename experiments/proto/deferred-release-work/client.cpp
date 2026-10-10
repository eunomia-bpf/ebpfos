#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <cstdint>
#include <ctime>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
constexpr unsigned SETUP=0x751, DROP=0x752, WAIT=0x753, INFO=0x754, JOIN=0x755;
struct Request { uint32_t mode,api,hold_ms,reserved; };
struct Info {
 uint32_t refs,released,entries,completed,active,pending,busy;
 uint32_t work_ref,blocker_ref,blocker_active,blocker_completed,callback_stored;
 uint32_t drop_release_seen,drop_entries_seen,queued,join_rc,joined,wakes;
 uint64_t drop_begin_ns,drop_end_ns,release_begin_ns,release_end_ns;
 uint64_t entry_ns,work_end_ns,join_begin_ns,wake_ns,join_end_ns;
};
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static uint64_t now() { timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t); return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec); }
static Info info(int fd) { Info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }
struct Row {
 std::string text="PX1_ROW";
 void add(const std::string &name,uint64_t value) { text+=" "+name+"="+std::to_string(value); }
 void state(const char *prefix,const Info &i) {
  const char *names[]={"refs","released","entries","completed","active","pending","busy","work_ref","blocker_ref","blocker_active","blocker_completed","callback_stored","drop_release_seen","drop_entries_seen","queued","join_rc","joined","wakes"};
  const uint32_t values[]={i.refs,i.released,i.entries,i.completed,i.active,i.pending,i.busy,i.work_ref,i.blocker_ref,i.blocker_active,i.blocker_completed,i.callback_stored,i.drop_release_seen,i.drop_entries_seen,i.queued,i.join_rc,i.joined,i.wakes};
  for (unsigned n=0;n<18;n++) add(std::string(prefix)+"_"+names[n],values[n]);
  const char *times[]={"drop_begin_ns","drop_end_ns","release_begin_ns","release_end_ns","entry_ns","work_end_ns","join_begin_ns","wake_ns","join_end_ns"};
  const uint64_t ns[]={i.drop_begin_ns,i.drop_end_ns,i.release_begin_ns,i.release_end_ns,i.entry_ns,i.work_end_ns,i.join_begin_ns,i.wake_ns,i.join_end_ns};
  for (unsigned n=0;n<9;n++) add(std::string(prefix)+"_"+times[n],ns[n]);
 }
};
int main() {
 unsigned index=0;
 for (unsigned mode=0;mode<2;mode++) for (unsigned api=0;api<2;api++)
 for (unsigned hold : {3U,20U}) for (unsigned repeat=0;repeat<8;repeat++,index++) {
  const int fd=open("/dev/px1releasework",O_RDWR|O_CLOEXEC);
  require(fd>=0,"open"); Request request{mode,api,hold,0};
  require(ioctl(fd,SETUP,&request)==0,"setup"); const Info initial=info(fd);
  const auto drop_begin=now(); require(ioctl(fd,DROP)==0,"drop"); const auto drop_end=now();
  require(ioctl(fd,WAIT)==0,"wait"); const Info held=info(fd);
  require(held.released==1 && held.queued==1 && held.work_ref==1 && held.callback_stored==1 &&
          held.drop_release_seen==0 && held.drop_entries_seen==0 && held.completed==0 &&
          held.refs==(mode ? 2U:3U) && held.pending==!mode && held.active==mode,"release-left-work");
  const auto join_begin=now(); require(ioctl(fd,JOIN)==0,"join"); const auto join_end=now();
  const Info done=info(fd); const unsigned executed=mode || !api;
  require(done.refs==1 && !done.work_ref && !done.blocker_ref && !done.pending && !done.busy &&
          !done.active && !done.blocker_active && done.joined && done.entries==executed &&
          done.completed==executed && done.callback_stored==1 && done.wakes==executed &&
          done.join_rc==(api ? !mode : 1U),"work-drained");
  Row row; row.add("index",index); row.add("mode",mode); row.add("api",api); row.add("hold_ms",hold); row.add("repeat",repeat);
  row.add("drop_syscall_ns",drop_end-drop_begin); row.add("join_syscall_ns",join_end-join_begin);
  row.state("initial",initial); row.state("held",held); row.state("done",done);
  require(close(fd)==0,"close"); std::puts(row.text.c_str());
 }
 std::printf("PX1_CLIENT cases=%u status=pass\n",index);
}
