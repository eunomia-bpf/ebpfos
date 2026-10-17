#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <cstdint>
#include <ctime>
#include <string>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <unistd.h>
constexpr unsigned SETUP=0x751, DROP=0x752, WAIT=0x753, INFO=0x754, JOIN_PARENT=0x755, JOIN_CHILD=0x756;
struct request { uint32_t mode, parent_api, api, hold_ms; };
struct work_state {
 uint32_t entries, completed, active, pending, busy, owned, callback_stored, queued;
 uint64_t entry_ns, end_ns;
};
struct info {
 uint32_t refs, released, drop_release_seen, drop_entries_seen;
 uint32_t blocker_owned, blocker_active, blocker_completed, parent_joined, parent_join_rc;
 uint32_t child_joined, child_join_rc, wakes;
 struct work_state state[2];
 uint64_t drop_begin_ns, drop_end_ns, release_begin_ns, release_end_ns;
 uint64_t parent_join_begin_ns, parent_join_end_ns, child_join_begin_ns, wake_ns, child_join_end_ns;
};

[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static uint64_t now() { timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t); return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec); }
static info snapshot(int fd) { info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }
struct Row {
 std::string text="PX1_ROW";
 void add(const std::string &name,uint64_t value) { text+=" "+name+"="+std::to_string(value); }
 void state(const char *prefix,const info &i) {
  const char *names[]={"refs","released","drop_release_seen","drop_entries_seen","blocker_owned","blocker_active","blocker_completed","parent_joined","parent_join_rc","child_joined","child_join_rc","wakes"};
  const uint32_t values[]={i.refs,i.released,i.drop_release_seen,i.drop_entries_seen,i.blocker_owned,i.blocker_active,i.blocker_completed,i.parent_joined,i.parent_join_rc,i.child_joined,i.child_join_rc,i.wakes};
  for (unsigned n=0;n<12;n++) add(std::string(prefix)+"_"+names[n],values[n]);
  for (unsigned slot=0;slot<2;slot++) {
   const work_state &w=i.state[slot]; const auto base=std::string(prefix)+(slot ? "_child_":"_parent_");
   const char *wn[]={"entries","completed","active","pending","busy","owned","callback_stored","queued"};
   const uint32_t wv[]={w.entries,w.completed,w.active,w.pending,w.busy,w.owned,w.callback_stored,w.queued};
   for (unsigned n=0;n<8;n++) add(base+wn[n],wv[n]);
   add(base+"entry_ns",w.entry_ns); add(base+"end_ns",w.end_ns);
  }
  const char *times[]={"drop_begin_ns","drop_end_ns","release_begin_ns","release_end_ns","parent_join_begin_ns","parent_join_end_ns","child_join_begin_ns","wake_ns","child_join_end_ns"};
  const uint64_t ns[]={i.drop_begin_ns,i.drop_end_ns,i.release_begin_ns,i.release_end_ns,i.parent_join_begin_ns,i.parent_join_end_ns,i.child_join_begin_ns,i.wake_ns,i.child_join_end_ns};
  for (unsigned n=0;n<9;n++) add(std::string(prefix)+"_"+times[n],ns[n]);
 }
};
int main() {
 unsigned index=0;
 for (unsigned mode=0;mode<2;mode++) for (unsigned parent_api=0;parent_api<2;parent_api++)
 for (unsigned api=0;api<2;api++) for (unsigned hold : {3U,20U})
 for (unsigned repeat=0;repeat<4;repeat++,index++) {
  const int fd=open("/dev/px1descendant",O_RDWR|O_CLOEXEC); require(fd>=0,"open");
  request req{mode,parent_api,api,hold}; require(ioctl(fd,SETUP,&req)==0,"setup");
  const auto db=now(); require(ioctl(fd,DROP)==0,"drop"); const auto de=now();
  require(ioctl(fd,WAIT)==0,"wait-parent"); const info held=snapshot(fd);
  require(held.released && !held.drop_release_seen && !held.drop_entries_seen &&
          held.state[0].entries==1 && held.state[0].active==1 && held.state[0].owned==1 &&
          !held.state[0].completed && !held.state[1].queued && !held.state[1].owned,"parent-held");
  const auto pb=now(); require(ioctl(fd,JOIN_PARENT)==0,"join-parent"); const auto pe=now();
  const info middle=snapshot(fd);
  require(middle.parent_joined && middle.refs==(mode ? 2U:3U) &&
          middle.state[0].completed && !middle.state[0].owned && !middle.state[0].busy &&
          !middle.state[0].active && middle.state[1].queued && middle.state[1].owned &&
          middle.state[1].entries==mode && middle.state[1].active==mode &&
          middle.state[1].pending==!mode && !middle.state[1].completed && !middle.wakes,"child-survives-parent-join");
  const auto cb=now(); require(ioctl(fd,JOIN_CHILD)==0,"join-child"); const auto ce=now();
  const info done=snapshot(fd); const unsigned executed=mode || !api;
  require(done.refs==1 && done.child_joined && !done.blocker_owned && !done.blocker_active &&
          done.state[1].entries==executed && done.state[1].completed==executed &&
          !done.state[1].owned && !done.state[1].busy && !done.state[1].pending && !done.state[1].active &&
          done.child_join_rc==(api ? !mode:1U) && done.wakes==executed &&
          done.state[0].callback_stored && done.state[1].callback_stored,"child-drained");
  Row row; row.add("index",index); row.add("mode",mode); row.add("parent_api",parent_api);
  row.add("api",api); row.add("hold_ms",hold); row.add("repeat",repeat);
  row.add("drop_syscall_ns",de-db); row.add("parent_syscall_ns",pe-pb); row.add("child_syscall_ns",ce-cb);
  row.state("held",held); row.state("middle",middle); row.state("done",done);
  require(close(fd)==0,"close"); std::puts(row.text.c_str());
 }
 std::printf("PX1_CLIENT cases=%u status=pass\n",index);
}
