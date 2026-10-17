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

constexpr unsigned CREATE=0x701, INFO=0x702, STORE=0x704;
struct Pair { int reader,writer; };
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t mremap_calls,mremap_view,mremap_pgoff,mremap_pages;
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
static void released(const Info &i,unsigned layout,unsigned opens,unsigned faults) {
 require(i.view==layout && !i.readers && !i.vmas && i.opens==opens && i.closes==opens &&
         i.faults==faults && i.fault_view==(faults ? layout : 0) && !i.stores &&
         !i.release_vmas && i.release_closes==opens && !i.mremap_calls,"retired-victim");
}
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1maprollback",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned occupied=0;occupied<2;occupied++) for (unsigned direction=0;direction<2;direction++)
 for (unsigned dontunmap=0;dontunmap<2;dontunmap++,index++) {
  Pair object{},victim{}; view(layout); require(ioctl(control,CREATE,&object)==0,"create-source");
  view(3-layout); require(ioctl(control,CREATE,&victim)==0,"create-victim");
  unsigned char initial[3][32],victim_initial[3][32],updated[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) {
   initial[p][j]=0x40+layout+p; victim_initial[p][j]=0x40+(3-layout)+p; updated[p][j]=(index*17+p*31+j)%201;
  }
  void *arena=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(arena!=MAP_FAILED,"reserve-arena");
  void *source=static_cast<char *>(arena)+page_size*3;
  void *target=static_cast<char *>(arena)+page_size*(direction ? 6 : 0);
  const auto map_start=now();
  require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,object.reader,0)==source,"map-source");
  const auto mmap_ns=now()-map_start;
  uint64_t victim_map_ns=0;
  if (occupied) { const auto t=now(); require(mmap(target,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,victim.reader,0)==target,"map-victim"); victim_map_ns=now()-t; }
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) {
   const auto t=now(); for (unsigned p=0;p<3;p++) {
    prefault_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]);
    if (occupied) prefault_bad+=check(static_cast<char *>(target)+page_size*p,3-layout,p,victim_initial[p]);
   } prefault_ns=now()-t;
  }
  require(!prefault_bad,"prefault-fields");
  const auto close_start=now(); require(close(object.reader)==0 && close(victim.reader)==0,"reader-closes"); const auto reader_close_ns=now()-close_start;
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"source-reader-ebadf");
  errno=0; require(fcntl(victim.reader,F_GETFD)==-1 && errno==EBADF,"victim-reader-ebadf");
  const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0); require(!initial_state.mremap_calls,"no-early-remap");
  const auto victim_before=info(victim.writer);
  if (occupied) alive(victim_before,3-layout,1,1,0,prefault*3,0); else released(victim_before,3-layout,0,0);
  const auto move_start=now(); errno=0;
  void *moved=mremap(source,page_size*3,page_size*3,MREMAP_MAYMOVE|MREMAP_FIXED|(dontunmap ? MREMAP_DONTUNMAP : 0),target);
  const unsigned move_errno=errno; const auto move_ns=now()-move_start;
  require(moved==MAP_FAILED && move_errno==EIO,"driver-remap-failed");
  const auto restored=info(object.writer); alive(restored,layout,1,2,1,prefault*3,0);
  require(restored.mremap_calls==1 && restored.mremap_view==layout && !restored.mremap_pgoff && restored.mremap_pages==3,"original-failed-remap-hook");
  require(!restored.last_close_pgoff && restored.last_close_pages==3,"failed-destination-close");
  const auto victim_after=info(victim.writer); released(victim_after,3-layout,occupied,occupied*prefault*3);
  unsigned char residency[3]{}; errno=0; const int mincore_rc=mincore(target,page_size*3,residency); const unsigned mincore_errno=errno;
  require(mincore_rc==-1 && mincore_errno==ENOMEM,"failed-destination-hole");
  const auto touch_start=now(); unsigned source_bad=0;
  for (unsigned p=0;p<3;p++) source_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]);
  const auto source_touch_ns=now()-touch_start; require(!source_bad,"restored-source-fields");
  const auto touched=info(object.writer); alive(touched,layout,1,2,1,3,0);
  for (unsigned p=0;p<3;p++) require(touched.page_faults[p]==1,"source-faults-restored");
  const auto store_start=now(); require(ioctl(object.writer,STORE,updated)==0,"source-update"); const auto store_ns=now()-store_start;
  const auto update_start=now(); unsigned updated_bad=0;
  for (unsigned p=0;p<3;p++) updated_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,updated[p]);
  const auto update_ns=now()-update_start; require(!updated_bad,"restored-source-update");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-restored-source"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); alive(held,layout,1,2,1,3,1);
  const auto victim_held=info(victim.writer); released(victim_held,3-layout,occupied,occupied*prefault*3);
  const auto final_start=now(); require(munmap(source,page_size*3)==0,"source-final-unmap"); const auto final_unmap_ns=now()-final_start;
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==2 && final.closes==2 && final.faults==3 &&
          final.fault_view==layout && final.stores==1 && !final.release_vmas && final.release_closes==2 &&
          final.mremap_calls==1 && final.mremap_view==layout && !final.mremap_pgoff && final.mremap_pages==3,"source-final-release");
  require(munmap(arena,page_size*9)==0,"arena-cleanup");
  require(close(victim.writer)==0 && close(object.writer)==0,"writer-closes");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("prefault",prefault);
  row.add("occupied",occupied); row.add("direction",direction); row.add("dontunmap",dontunmap);
  row.add("mmap_ns",mmap_ns); row.add("victim_map_ns",victim_map_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad);
  row.add("reader_close_ns",reader_close_ns); row.state("initial",initial_state); row.state("victim_before",victim_before);
  row.add("move_failed",unsigned(moved==MAP_FAILED)); row.add("move_errno",move_errno); row.add("move_ns",move_ns); row.state("restored",restored); row.state("victim_after",victim_after);
  row.add("remap_calls",restored.mremap_calls); row.add("remap_view",restored.mremap_view); row.add("remap_pgoff",restored.mremap_pgoff); row.add("remap_pages",restored.mremap_pages);
  row.add("mincore_failed",unsigned(mincore_rc==-1)); row.add("mincore_errno",mincore_errno);
  row.add("source_bad",source_bad); row.add("source_touch_ns",source_touch_ns); row.state("touched",touched);
  row.add("store_ns",store_ns); row.add("updated_bad",updated_bad); row.add("update_ns",update_ns); row.add("hold_ns",hold_ns); row.state("held",held); row.state("victim_held",victim_held);
  row.add("victim_release_vmas",victim_after.release_vmas); row.add("victim_release_closes",victim_after.release_closes);
  row.add("final_unmap_ns",final_unmap_ns); row.state("final",final); row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes);
  row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
