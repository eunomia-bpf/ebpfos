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
 setbuf(stdout,nullptr); const int control=open("/dev/px1mapmove",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned range=0;range<4;range++)
 for (unsigned prefault=0;prefault<2;prefault++) for (unsigned direction=0;direction<2;direction++,index++) {
  const unsigned offset=range ? range-1 : 0,length=range ? 1 : 3;
  const unsigned expected_vmas=range==0 ? 1 : range==2 ? 3 : 2;
  const unsigned expected_opens=expected_vmas+1;
  view(layout); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  unsigned char initial[3][32],updated[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) { initial[p][j]=0x40+layout+p; updated[p][j]=(index*17+p*31+j)%201; }
  // Every fixed mapping is inside this application-owned reservation.
  void *arena=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(arena!=MAP_FAILED,"reserve-arena");
  void *source=static_cast<char *>(arena)+page_size*3;
  void *target=static_cast<char *>(arena)+page_size*(direction ? 6 : 0);
  const auto start=now(); void *mapping=mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,object.reader,0); const auto mmap_ns=now()-start;
  require(mapping==source,"map-reader");
  void *parts[3]; for (unsigned p=0;p<3;p++) parts[p]=static_cast<char *>(source)+page_size*p;
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(parts[p],layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  const auto close_start=now(); require(close(object.reader)==0,"source-reader-close"); const auto reader_close_ns=now()-close_start;
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  void *old_part=parts[offset]; const auto move_start=now();
  void *moved=mremap(old_part,page_size*length,page_size*length,MREMAP_MAYMOVE|MREMAP_FIXED,target);
  const auto move_ns=now()-move_start; require(moved==target,"move-original-mapping");
  const auto relocated=info(object.writer); alive(relocated,layout,expected_vmas,expected_opens,1,prefault*3,0);
  require(relocated.last_close_pgoff==offset && relocated.last_close_pages==length,"source-close-offset");
  unsigned char residency[3]{}; errno=0;
  const int old_mincore_rc=mincore(old_part,page_size*length,residency); const unsigned old_mincore_errno=errno;
  require(old_mincore_rc==-1 && old_mincore_errno==ENOMEM,"source-range-vacated");
  const auto stale_start=now(); const int stale_unmap_rc=munmap(old_part,page_size*length); const auto stale_unmap_ns=now()-stale_start;
  require(stale_unmap_rc==0,"stale-source-unmap");
  const auto stale=info(object.writer); alive(stale,layout,expected_vmas,expected_opens,1,prefault*3,0);
  const auto hold_start=now(); require(usleep(30000)==0,"hold-moved-owner"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); alive(held,layout,expected_vmas,expected_opens,1,prefault*3,0);
  for (unsigned p=offset;p<offset+length;p++) parts[p]=static_cast<char *>(target)+page_size*(p-offset);
  const auto touch_start=now(); unsigned initial_bad=0;
  for (unsigned p=0;p<3;p++) initial_bad+=check(parts[p],layout,p,initial[p]);
  const auto touch_ns=now()-touch_start; require(!initial_bad,"original-pages-after-move");
  const auto touched=info(object.writer); alive(touched,layout,expected_vmas,expected_opens,1,3,0);
  for (unsigned p=0;p<3;p++) require(touched.page_faults[p]==1,"moved-fault-offsets");
  const auto store_start=now(); require(ioctl(object.writer,STORE,updated)==0,"update-pages"); const auto store_ns=now()-store_start;
  const auto update_start=now(); unsigned updated_bad=0;
  for (unsigned p=0;p<3;p++) updated_bad+=check(parts[p],layout,p,updated[p]);
  const auto update_ns=now()-update_start; require(!updated_bad,"original-page-updates");
  // Remove all old-address remnants; only the relocated VMA must survive.
  const auto source_start=now(); require(munmap(source,page_size*3)==0,"unmap-source-remnants"); const auto source_unmap_ns=now()-source_start;
  const auto only_moved=info(object.writer); alive(only_moved,layout,1,expected_opens,expected_opens-1,3,1);
  const auto moved_hold_start=now(); require(usleep(30000)==0,"hold-only-moved"); const auto moved_hold_ns=now()-moved_hold_start;
  const auto moved_held=info(object.writer); alive(moved_held,layout,1,expected_opens,expected_opens-1,3,1);
  const auto moved_touch_start=now(); unsigned moved_bad=0;
  for (unsigned p=offset;p<offset+length;p++) moved_bad+=check(parts[p],layout,p,updated[p]);
  const auto moved_touch_ns=now()-moved_touch_start; require(!moved_bad,"moved-pages-retained");
  const auto final_start=now(); require(munmap(target,page_size*length)==0,"unmap-relocated"); const auto final_unmap_ns=now()-final_start;
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==expected_opens && final.closes==expected_opens &&
          final.faults==3 && final.fault_view==layout && final.stores==1 && !final.release_vmas &&
          final.release_closes==expected_opens && final.last_close_pgoff==offset && final.last_close_pages==length,"final-release");
  for (unsigned p=0;p<3;p++) require(final.page_faults[p]==1,"final-faults-stable");
  require(munmap(arena,page_size*9)==0,"arena-cleanup"); require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("range",range);
  row.add("prefault",prefault); row.add("direction",direction); row.add("offset_pages",offset); row.add("length_pages",length);
  row.add("mmap_ns",mmap_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("reader_close_ns",reader_close_ns); row.add("move_ns",move_ns); row.state("relocated",relocated);
  row.add("old_mincore_failed",unsigned(old_mincore_rc==-1)); row.add("old_mincore_errno",old_mincore_errno);
  row.add("stale_unmap_rc",stale_unmap_rc); row.add("stale_unmap_ns",stale_unmap_ns); row.state("stale",stale);
  row.add("hold_ns",hold_ns); row.state("held",held); row.add("initial_bad",initial_bad); row.add("touch_ns",touch_ns); row.state("touched",touched);
  row.add("store_ns",store_ns); row.add("updated_bad",updated_bad); row.add("update_ns",update_ns);
  row.add("source_unmap_ns",source_unmap_ns); row.state("only_moved",only_moved); row.add("moved_hold_ns",moved_hold_ns); row.state("moved_held",moved_held);
  row.add("moved_bad",moved_bad); row.add("moved_touch_ns",moved_touch_ns); row.add("final_unmap_ns",final_unmap_ns); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes);
  row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
