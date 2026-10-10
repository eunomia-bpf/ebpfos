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

constexpr unsigned CREATE=0x701, INFO=0x702, DRAIN=0x705, CANCEL=0x706, SNAPSHOT=0x707;
struct Pair { int reader,writer; };
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t mremap_calls,mremap_view,mremap_pgoff,mremap_pages;
 uint32_t queued,runs,pending,canceled,run_readers,run_vmas,run_closes,run_view;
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
static void pending(const Info &i) {
 require(i.queued==1 && !i.runs && i.pending==1 && !i.canceled && !i.run_view && !i.work_delay_ns,"work-still-pending");
}
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1failedwork",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned dontunmap=0;dontunmap<2;dontunmap++) for (unsigned after_release=0;after_release<2;after_release++)
 for (unsigned cancel=0;cancel<2;cancel++,index++) {
  Pair object{}; view(layout); require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  unsigned char initial[3][32],expected[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) { initial[p][j]=0x40+layout+p; expected[p][j]=(cancel ? 0x40 : 0x90)+layout+p; }
  void *arena=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(arena!=MAP_FAILED,"reserve-arena");
  void *source=static_cast<char *>(arena)+page_size*3,*target=static_cast<char *>(arena)+page_size*6;
  const auto map_start=now(); require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,object.reader,0)==source,"map-source"); const auto mmap_ns=now()-map_start;
  unsigned prefault_bad=0; uint64_t prefault_ns=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); require(close(object.reader)==0,"reader-close");
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  require(!initial_state.queued && !initial_state.pending && !initial_state.runs,"no-early-work");
  const auto move_start=now(); errno=0;
  void *moved=mremap(source,page_size*3,page_size*3,MREMAP_MAYMOVE|MREMAP_FIXED|(dontunmap ? MREMAP_DONTUNMAP : 0),target);
  const unsigned move_errno=errno; const auto move_ns=now()-move_start;
  require(moved==MAP_FAILED && move_errno==EIO,"failed-remap");
  const auto restored=info(object.writer); alive(restored,layout,1,2,1,prefault*3,0); pending(restored);
  require(restored.mremap_calls==1 && restored.mremap_view==layout && !restored.mremap_pgoff && restored.mremap_pages==3,"original-remap");
  unsigned char residency[3]{}; errno=0; const int mincore_rc=mincore(target,page_size*3,residency); const unsigned mincore_errno=errno;
  require(mincore_rc==-1 && mincore_errno==ENOMEM,"destination-hole");
  const auto touch_start=now(); unsigned source_bad=0;
  for (unsigned p=0;p<3;p++) source_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]);
  const auto source_touch_ns=now()-touch_start; require(!source_bad,"source-restored");
  const auto touched=info(object.writer); alive(touched,layout,1,2,1,3,0); pending(touched);
  uint64_t source_unmap_ns=0;
  if (after_release) { const auto t=now(); require(munmap(source,page_size*3)==0,"source-unmap-before-work"); source_unmap_ns=now()-t; }
  const auto before=info(object.writer); pending(before);
  require(before.readers==1-after_release && before.vmas==1-after_release && before.opens==2 && before.closes==1+after_release && before.stores==0,"before-work-owners");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-pending-work"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); pending(held);
  require(held.readers==before.readers && held.vmas==before.vmas && held.closes==before.closes && !held.stores,"pending-work-survived-cleanup");
  uint64_t cancel_ns=0; unsigned canceled_rc=0;
  if (cancel) { const auto t=now(); const int rc=ioctl(object.writer,CANCEL,0); cancel_ns=now()-t; require(rc==1,"cancel-pending-work"); canceled_rc=rc; }
  const auto drain_start=now(); require(ioctl(object.writer,DRAIN,0)==0,"release-and-drain-work"); const auto drain_ns=now()-drain_start;
  const auto drained=info(object.writer);
  require(drained.queued==1 && !drained.pending && drained.runs==1-cancel && drained.canceled==cancel && drained.stores==1-cancel,"work-disposition");
  require(drained.readers==before.readers && drained.vmas==before.vmas && drained.closes==before.closes,"work-owner-counts");
  require(drained.run_readers==(cancel ? 0 : 1-after_release) && drained.run_vmas==(cancel ? 0 : 1-after_release) &&
          drained.run_closes==(cancel ? 0 : 1+after_release) && drained.run_view==(cancel ? 0 : layout) &&
          (cancel ? !drained.work_delay_ns : drained.work_delay_ns>0),"original-work-after-cleanup");
  unsigned char snapshot[3][32]{}; const auto snapshot_start=now(); require(ioctl(object.writer,SNAPSHOT,snapshot)==0,"snapshot-pages"); const auto snapshot_ns=now()-snapshot_start;
  unsigned snapshot_bad=0; for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) snapshot_bad+=snapshot[p][j]!=expected[p][j];
  require(!snapshot_bad,"queued-effect-or-cancel-payload");
  unsigned mapped_bad=0; uint64_t mapped_touch_ns=0;
  if (!after_release) {
   const auto t=now(); for (unsigned p=0;p<3;p++) mapped_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,expected[p]); mapped_touch_ns=now()-t;
   require(!mapped_bad,"mapped-effect-payload"); const auto u=now(); require(munmap(source,page_size*3)==0,"source-unmap-after-work"); source_unmap_ns=now()-u;
  }
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==2 && final.closes==2 && final.faults==3 && final.fault_view==layout &&
          final.stores==1-cancel && !final.release_vmas && final.release_closes==2 && final.mremap_calls==1 && !final.pending && final.runs==1-cancel && final.canceled==cancel,"final-release");
  for (unsigned p=0;p<3;p++) require(final.page_faults[p]==1,"final-faults");
  require(munmap(arena,page_size*9)==0,"arena-cleanup"); require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("prefault",prefault); row.add("dontunmap",dontunmap); row.add("after_release",after_release); row.add("cancel",cancel);
  row.add("mmap_ns",mmap_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("move_failed",unsigned(moved==MAP_FAILED)); row.add("move_errno",move_errno); row.add("move_ns",move_ns); row.state("restored",restored);
  row.add("restored_queued",restored.queued); row.add("restored_pending",restored.pending); row.add("restored_runs",restored.runs);
  row.add("mincore_failed",unsigned(mincore_rc==-1)); row.add("mincore_errno",mincore_errno); row.add("source_bad",source_bad); row.add("source_touch_ns",source_touch_ns); row.state("touched",touched);
  row.state("before",before); row.add("before_pending",before.pending); row.add("hold_ns",hold_ns); row.state("held",held); row.add("held_pending",held.pending); row.add("held_runs",held.runs);
  row.add("cancel_rc",canceled_rc); row.add("cancel_ns",cancel_ns); row.add("drain_ns",drain_ns); row.state("drained",drained);
  row.add("work_queued",drained.queued); row.add("work_pending",drained.pending); row.add("work_runs",drained.runs); row.add("work_canceled",drained.canceled);
  row.add("run_readers",drained.run_readers); row.add("run_vmas",drained.run_vmas); row.add("run_closes",drained.run_closes); row.add("run_view",drained.run_view); row.add("work_delay_ns",drained.work_delay_ns);
  row.add("snapshot_bad",snapshot_bad); row.add("snapshot_ns",snapshot_ns); row.add("mapped_bad",mapped_bad); row.add("mapped_touch_ns",mapped_touch_ns); row.add("source_unmap_ns",source_unmap_ns); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes); row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
