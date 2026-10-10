#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <unistd.h>
#include <string>
#include <thread>
#include <atomic>

constexpr unsigned CREATE=0x701, INFO=0x702, DRAIN=0x705, CANCEL=0x706, SNAPSHOT=0x707, START=0x708, RELEASE_WORK=0x709;
struct Pair { int reader,writer; };
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t mremap_calls,mremap_view,mremap_pgoff,mremap_pages;
 uint32_t queued,runs,pending,canceled,run_readers,run_vmas,run_closes,run_view;
 uint32_t started,cancel_calls,cancel_done,cancel_result;
 uint64_t work_delay_ns;
};
static uint64_t now() {
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
}
[[noreturn]] static void fail(const char *stage) { std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1); }
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static void view(unsigned v) { require(prctl(PR_SET_NAME,v==1 ? "px1-a" : "px1-b")==0,"set-view"); }
static Info info(int fd) { Info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }
static void alive(const Info &i,unsigned layout,unsigned vmas,unsigned opens,unsigned closes,unsigned faults,unsigned stores) {
 require(i.view==layout && i.readers==1 && i.vmas==vmas && i.opens==opens && i.closes==closes &&
         i.faults==faults && i.fault_view==(faults ? layout : 0) && i.stores==stores,"original-mapping-alive");
}
static uint32_t word(const void *base,unsigned offset) {
 return *reinterpret_cast<const volatile uint32_t *>(static_cast<const char *>(base)+offset);
}
static unsigned check(const void *base,unsigned layout,unsigned page,const unsigned char *expected) {
 const auto *bytes=static_cast<const volatile unsigned char *>(base);
 unsigned bad=word(base,layout==1 ? 0 : 40)!=(layout==1 ? 0x1122aabbU : 0x3344aabbU);
 bad+=word(base,layout==1 ? 4 : 36)!=layout;
 bad+=word(base,layout==1 ? 8 : 32)!=page;
 for (unsigned j=0;j<32;j++) bad+=bytes[(layout==1 ? 12 : 0)+j]!=expected[j];
 return bad;
}
struct Row {
 std::string text="PX1_ROW";
 void add(const char *key,uint64_t value) { char field[96]; const int n=std::snprintf(field,sizeof(field)," %s=%llu",key,(unsigned long long)value); require(n>0 && size_t(n)<sizeof(field),"row-field-size"); text+=field; }
 void state(const char *prefix,const Info &i) {
  const char *names[]={"readers","vmas","opens","closes","faults","fault_view","stores","last_close_pgoff","last_close_pages"};
  const unsigned values[]={i.readers,i.vmas,i.opens,i.closes,i.faults,i.fault_view,i.stores,i.last_close_pgoff,i.last_close_pages};
  for (unsigned j=0;j<9;j++) { const auto key=std::string(prefix)+"_"+names[j]; add(key.c_str(),values[j]); }
 }
};
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1runningwork",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned after_release=0;after_release<2;after_release++) for (unsigned wait_kind=0;wait_kind<2;wait_kind++)
 for (unsigned running=0;running<2;running++,index++) {
  const unsigned wait_ms=wait_kind ? 40 : 10;
  Pair object{}; view(layout); require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  unsigned char initial[3][32],expected[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) { initial[p][j]=0x40+layout+p; expected[p][j]=(running ? 0x90 : 0x40)+layout+p; }
  void *arena=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(arena!=MAP_FAILED,"reserve-arena");
  void *source=static_cast<char *>(arena)+page_size*3,*target=static_cast<char *>(arena)+page_size*6;
  const auto map_start=now(); require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,object.reader,0)==source,"map-source"); const auto mmap_ns=now()-map_start;
  unsigned prefault_bad=0; uint64_t prefault_ns=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); require(close(object.reader)==0,"reader-close");
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  const auto move_start=now(); errno=0;
  void *moved=mremap(source,page_size*3,page_size*3,MREMAP_MAYMOVE|MREMAP_FIXED,target);
  const unsigned move_errno=errno; const auto move_ns=now()-move_start;
  require(moved==MAP_FAILED && move_errno==EIO,"failed-remap");
  const auto restored=info(object.writer); alive(restored,layout,1,2,1,prefault*3,0);
  require(restored.queued==1 && restored.pending==1 && !restored.started && !restored.runs && restored.mremap_calls==1 && restored.mremap_view==layout,"queued-after-error");
  unsigned char residency[3]{}; errno=0; const int mincore_rc=mincore(target,page_size*3,residency); const unsigned mincore_errno=errno;
  require(mincore_rc==-1 && mincore_errno==ENOMEM,"destination-hole");
  const auto touch_start=now(); unsigned source_bad=0;
  for (unsigned p=0;p<3;p++) source_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]);
  const auto source_touch_ns=now()-touch_start; require(!source_bad,"source-restored");
  uint64_t source_unmap_ns=0;
  if (after_release) { const auto t=now(); require(munmap(source,page_size*3)==0,"source-unmap-before-cancel"); source_unmap_ns=now()-t; }
  uint64_t start_ns=0;
  if (running) { const auto t=now(); require(ioctl(object.writer,START,0)==0,"start-effect-and-wait-entry"); start_ns=now()-t; }
  const auto before=info(object.writer);
  require(before.readers==1-after_release && before.vmas==1-after_release && before.opens==2 && before.closes==1+after_release && before.faults==3 && !before.stores &&
          before.pending==1-running && before.started==running && !before.runs && !before.cancel_calls,"before-cancel-state");
  std::atomic<bool> returned{false}; int cancel_rc=-1; uint64_t cancel_ns=0;
  std::thread canceler([&] { const auto t=now(); cancel_rc=ioctl(object.writer,CANCEL,0); cancel_ns=now()-t; returned.store(true,std::memory_order_release); });
  const auto entered_start=now(); Info entered{};
  do { entered=info(object.writer); if (entered.cancel_calls==1) break; require(now()-entered_start<5000000000ULL,"cancel-entry-timeout"); require(usleep(100)==0,"cancel-entry-poll"); } while (true);
  const auto entered_ns=now()-entered_start;
  if (!running) canceler.join();
  const auto hold_start=now(); require(usleep(wait_ms*1000)==0,"hold-cancel"); const auto hold_ns=now()-hold_start;
  const bool returned_held=returned.load(std::memory_order_acquire); const auto held=info(object.writer);
  require(returned_held==!running && held.cancel_calls==1 && held.cancel_done==1-running && held.started==running && !held.pending && !held.runs && !held.stores,"cancel-waits-only-for-running-body");
  uint64_t release_join_ns=0;
  if (running) { const auto t=now(); require(ioctl(object.writer,RELEASE_WORK,0)==0,"release-running-body"); canceler.join(); release_join_ns=now()-t; }
  require(cancel_rc==int(1-running) && cancel_ns>0 && (!running || cancel_ns>=hold_ns),"cancel-result-and-wait");
  const auto drain_start=now(); require(ioctl(object.writer,DRAIN,0)==0,"final-queue-drain"); const auto drain_ns=now()-drain_start;
  const auto drained=info(object.writer);
  require(drained.queued==1 && !drained.pending && drained.started==running && drained.runs==running && drained.canceled==1-running && drained.cancel_calls==1 && drained.cancel_done==1 && drained.cancel_result==1-running && drained.stores==running,"drained-work-disposition");
  require(drained.run_readers==(running ? 1-after_release : 0) && drained.run_vmas==(running ? 1-after_release : 0) && drained.run_closes==(running ? 1+after_release : 0) && drained.run_view==(running ? layout : 0),"original-running-effect-owners");
  unsigned char snapshot[3][32]{}; const auto snapshot_start=now(); require(ioctl(object.writer,SNAPSHOT,snapshot)==0,"snapshot-pages"); const auto snapshot_ns=now()-snapshot_start;
  unsigned snapshot_bad=0; for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) snapshot_bad+=snapshot[p][j]!=expected[p][j];
  require(!snapshot_bad,"cancel-did-not-rewind-running-write");
  unsigned mapped_bad=0; uint64_t mapped_touch_ns=0;
  if (!after_release) {
   const auto t=now(); for (unsigned p=0;p<3;p++) mapped_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,expected[p]); mapped_touch_ns=now()-t; require(!mapped_bad,"mapped-effect-payload");
   const auto u=now(); require(munmap(source,page_size*3)==0,"source-unmap-after-cancel"); source_unmap_ns=now()-u;
  }
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==2 && final.closes==2 && final.faults==3 && final.fault_view==layout && final.stores==running &&
          !final.release_vmas && final.release_closes==2 && !final.pending && final.runs==running && final.canceled==1-running,"final-release");
  for (unsigned p=0;p<3;p++) require(final.page_faults[p]==1,"final-faults");
  require(munmap(arena,page_size*9)==0,"arena-cleanup"); require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("prefault",prefault); row.add("after_release",after_release); row.add("wait_ms",wait_ms); row.add("running",running);
  row.add("mmap_ns",mmap_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("move_failed",unsigned(moved==MAP_FAILED)); row.add("move_errno",move_errno); row.add("move_ns",move_ns); row.state("restored",restored); row.add("restored_pending",restored.pending); row.add("restored_started",restored.started);
  row.add("mincore_failed",unsigned(mincore_rc==-1)); row.add("mincore_errno",mincore_errno); row.add("source_bad",source_bad); row.add("source_touch_ns",source_touch_ns); row.add("start_ns",start_ns); row.state("before",before);
  row.add("before_pending",before.pending); row.add("before_started",before.started); row.add("entered_ns",entered_ns); row.add("hold_ns",hold_ns); row.add("returned_held",returned_held); row.state("held",held);
  row.add("held_cancel_calls",held.cancel_calls); row.add("held_cancel_done",held.cancel_done); row.add("held_started",held.started); row.add("held_pending",held.pending); row.add("held_runs",held.runs);
  row.add("cancel_rc",cancel_rc); row.add("cancel_ns",cancel_ns); row.add("release_join_ns",release_join_ns); row.add("drain_ns",drain_ns); row.state("drained",drained);
  row.add("work_queued",drained.queued); row.add("work_pending",drained.pending); row.add("work_started",drained.started); row.add("work_runs",drained.runs); row.add("work_canceled",drained.canceled);
  row.add("cancel_calls",drained.cancel_calls); row.add("cancel_done",drained.cancel_done); row.add("cancel_result",drained.cancel_result); row.add("run_readers",drained.run_readers); row.add("run_vmas",drained.run_vmas); row.add("run_closes",drained.run_closes); row.add("run_view",drained.run_view);
  row.add("snapshot_bad",snapshot_bad); row.add("snapshot_ns",snapshot_ns); row.add("mapped_bad",mapped_bad); row.add("mapped_touch_ns",mapped_touch_ns); row.add("source_unmap_ns",source_unmap_ns); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes); row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
