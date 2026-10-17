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
 setbuf(stdout,nullptr); const int control=open("/dev/px1mappartial",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 const unsigned orders[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned direction=0;direction<2;direction++) for (unsigned order=0;order<6;order++,index++) {
  view(layout); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  unsigned char initial[3][32],updated[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) { initial[p][j]=0x40+layout+p; updated[p][j]=(index*17+p*31+j)%201; }
  // Both fixed ranges are inside this application's reservation.
  void *arena=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  require(arena!=MAP_FAILED,"reserve-arena");
  void *source=static_cast<char *>(arena)+page_size*3;
  void *middle=static_cast<char *>(source)+page_size;
  void *target=static_cast<char *>(arena)+page_size*(direction ? 6 : 0);
  const auto map_start=now(); void *mapping=mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,object.reader,0); const auto mmap_ns=now()-map_start;
  require(mapping==source,"map-reader");
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  const auto close_start=now(); require(close(object.reader)==0,"reader-close"); const auto reader_close_ns=now()-close_start;
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  const auto move_start=now();
  void *moved=mremap(middle,page_size,page_size,MREMAP_MAYMOVE|MREMAP_FIXED|MREMAP_DONTUNMAP,target);
  const auto move_ns=now()-move_start; require(moved==target,"dontunmap-middle-page");
  const auto relocated=info(object.writer); alive(relocated,layout,2,2,0,prefault*3,0);
  const auto target_start=now(); const unsigned target_bad=check(target,layout,1,initial[1]);
  const auto target_touch_ns=now()-target_start; require(!target_bad,"target-original-middle-page");
  const auto target_state=info(object.writer); alive(target_state,layout,2,2,0,prefault ? 3 : 1,0);
  require(target_state.page_faults[0]==prefault && target_state.page_faults[1]==1 && target_state.page_faults[2]==prefault,"target-fault-offset");
  const auto source_start=now(); unsigned source_bad=0;
  for (unsigned p=0;p<3;p++) source_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]);
  const auto source_touch_ns=now()-source_start; require(!source_bad,"source-original-pages");
  const auto both=info(object.writer); alive(both,layout,2,2,0,4,0);
  require(both.page_faults[0]==1 && both.page_faults[1]==2 && both.page_faults[2]==1,"both-fault-offsets");
  const auto store_start=now(); require(ioctl(object.writer,STORE,updated)==0,"update-pages"); const auto store_ns=now()-store_start;
  const auto update_start=now(); unsigned source_updated_bad=0;
  for (unsigned p=0;p<3;p++) source_updated_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,updated[p]);
  const unsigned target_updated_bad=check(target,layout,1,updated[1]);
  const auto update_ns=now()-update_start; require(!source_updated_bad && !target_updated_bad,"both-page-updates");
  const auto middle_start=now(); require(munmap(middle,page_size)==0,"source-middle-unmap"); const auto middle_unmap_ns=now()-middle_start;
  const auto split=info(object.writer); alive(split,layout,3,4,1,4,1);
  require(split.last_close_pgoff==1 && split.last_close_pages==1,"source-middle-close-range");
  // Owner number is also its original page offset; owner 1 is destination.
  void *parts[3]={source,target,static_cast<char *>(source)+page_size*2};
  const unsigned first_owner=orders[order][0],second_owner=orders[order][1],last_owner=orders[order][2];
  const auto first_start=now(); require(munmap(parts[first_owner],page_size)==0,"first-fragment-unmap"); const auto first_unmap_ns=now()-first_start;
  const auto remaining=info(object.writer); alive(remaining,layout,2,4,2,4,1);
  require(remaining.last_close_pgoff==first_owner && remaining.last_close_pages==1,"first-close-range");
  const auto remaining_start=now(); unsigned remaining_bad=0;
  for (unsigned step=1;step<3;step++) { const unsigned owner=orders[order][step]; remaining_bad+=check(parts[owner],layout,owner,updated[owner]); }
  const auto remaining_touch_ns=now()-remaining_start; require(!remaining_bad,"two-retained-pages");
  const auto second_start=now(); require(munmap(parts[second_owner],page_size)==0,"second-fragment-unmap"); const auto second_unmap_ns=now()-second_start;
  const auto last=info(object.writer); alive(last,layout,1,4,3,4,1);
  require(last.last_close_pgoff==second_owner && last.last_close_pages==1,"second-close-range");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-last-owner"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); alive(held,layout,1,4,3,4,1);
  const auto retained_start=now(); const unsigned retained_bad=check(parts[last_owner],layout,last_owner,updated[last_owner]);
  const auto retained_touch_ns=now()-retained_start; require(!retained_bad,"last-original-page");
  const auto final_start=now(); require(munmap(parts[last_owner],page_size)==0,"last-fragment-unmap"); const auto final_unmap_ns=now()-final_start;
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==4 && final.closes==4 &&
          final.faults==4 && final.fault_view==layout && final.stores==1 && !final.release_vmas &&
          final.release_closes==4 && final.last_close_pgoff==last_owner && final.last_close_pages==1,"final-release");
  require(final.page_faults[0]==1 && final.page_faults[1]==2 && final.page_faults[2]==1,"final-faults-stable");
  require(munmap(arena,page_size*9)==0,"arena-cleanup"); require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("prefault",prefault);
  row.add("direction",direction); row.add("order",order); row.add("first_owner",first_owner); row.add("second_owner",second_owner); row.add("last_owner",last_owner);
  row.add("mmap_ns",mmap_ns); row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("reader_close_ns",reader_close_ns); row.add("move_ns",move_ns); row.state("relocated",relocated);
  row.add("target_bad",target_bad); row.add("target_touch_ns",target_touch_ns); row.state("target",target_state);
  row.add("source_bad",source_bad); row.add("source_touch_ns",source_touch_ns); row.state("both",both);
  row.add("store_ns",store_ns); row.add("source_updated_bad",source_updated_bad); row.add("target_updated_bad",target_updated_bad); row.add("update_ns",update_ns);
  row.add("middle_unmap_ns",middle_unmap_ns); row.state("split",split);
  row.add("first_unmap_ns",first_unmap_ns); row.state("remaining",remaining); row.add("remaining_bad",remaining_bad); row.add("remaining_touch_ns",remaining_touch_ns);
  row.add("second_unmap_ns",second_unmap_ns); row.state("last",last); row.add("hold_ns",hold_ns); row.state("held",held);
  row.add("retained_bad",retained_bad); row.add("retained_touch_ns",retained_touch_ns); row.add("final_unmap_ns",final_unmap_ns); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes);
  row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
