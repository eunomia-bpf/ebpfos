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
 setbuf(stdout,nullptr); const int control=open("/dev/px1mapsplit",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 const unsigned orders[6][3]={{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}};
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned order=0;order<6;order++)
 for (unsigned prefault=0;prefault<2;prefault++) for (unsigned repeat=0;repeat<2;repeat++,index++) {
  view(layout); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  unsigned char initial[3][32],updated[3][32];
  for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) { initial[p][j]=0x40+layout+p; updated[p][j]=(index*17+p*31+j)%201; }
  const auto start=now(); void *mapping=mmap(nullptr,page_size*3,PROT_READ,MAP_SHARED,object.reader,0); const auto mmap_ns=now()-start;
  require(mapping!=MAP_FAILED,"map-reader");
  void *parts[3]; for (unsigned p=0;p<3;p++) parts[p]=static_cast<char *>(mapping)+page_size*p;
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(parts[p],layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  const auto close_start=now(); require(close(object.reader)==0,"source-reader-close"); const auto reader_close_ns=now()-close_start;
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  const auto split_start=now(); require(mprotect(parts[1],page_size,PROT_NONE)==0,"protect-middle"); const auto split_ns=now()-split_start;
  const auto split=info(object.writer); alive(split,layout,3,3,0,prefault*3,0);
  const auto restore_start=now(); require(mprotect(parts[1],page_size,PROT_READ)==0,"restore-middle"); const auto restore_ns=now()-restore_start;
  const auto restored=info(object.writer); alive(restored,layout,3,3,0,prefault*3,0);
  const auto first=orders[order][0],second=orders[order][1],last=orders[order][2];
  const auto first_start=now(); require(munmap(parts[first],page_size)==0,"unmap-first"); const auto first_unmap_ns=now()-first_start;
  const auto partial=info(object.writer); alive(partial,layout,2,3,1,prefault*3,0);
  require(partial.last_close_pgoff==first && partial.last_close_pages==1,"first-close-offset");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-partial"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); alive(held,layout,2,3,1,prefault*3,0);
  const auto touch_start=now(); unsigned initial_bad=0;
  for (unsigned p=0;p<3;p++) if (p!=first) initial_bad+=check(parts[p],layout,p,initial[p]);
  const auto touch_ns=now()-touch_start; require(!initial_bad,"surviving-original-pages");
  const auto touched=info(object.writer); alive(touched,layout,2,3,1,prefault ? 3 : 2,0);
  for (unsigned p=0;p<3;p++) require(touched.page_faults[p]==unsigned(prefault || p!=first),"fault-page-offset");
  const auto store_start=now(); require(ioctl(object.writer,STORE,updated)==0,"update-pages"); const auto store_ns=now()-store_start;
  const auto update_start=now(); unsigned updated_bad=0;
  for (unsigned p=0;p<3;p++) if (p!=first) updated_bad+=check(parts[p],layout,p,updated[p]);
  const auto update_ns=now()-update_start; require(!updated_bad,"surviving-page-updates");
  const auto second_start=now(); require(munmap(parts[second],page_size)==0,"unmap-second"); const auto second_unmap_ns=now()-second_start;
  const auto single=info(object.writer); alive(single,layout,1,3,2,prefault ? 3 : 2,1);
  require(single.last_close_pgoff==second && single.last_close_pages==1,"second-close-offset");
  const auto single_start=now(); require(usleep(30000)==0,"hold-last-part"); const auto single_hold_ns=now()-single_start;
  const auto single_held=info(object.writer); alive(single_held,layout,1,3,2,prefault ? 3 : 2,1);
  const auto last_touch_start=now(); const unsigned last_bad=check(parts[last],layout,last,updated[last]); const auto last_touch_ns=now()-last_touch_start;
  require(!last_bad,"last-page-fields");
  const auto last_start=now(); require(munmap(parts[last],page_size)==0,"unmap-last"); const auto last_unmap_ns=now()-last_start;
  const auto final=info(object.writer);
  require(final.view==layout && !final.readers && !final.vmas && final.opens==3 && final.closes==3 &&
          final.faults==unsigned(prefault ? 3 : 2) && final.fault_view==layout && final.stores==1 &&
          !final.release_vmas && final.release_closes==3 && final.last_close_pgoff==last && final.last_close_pages==1,"final-release");
  for (unsigned p=0;p<3;p++) require(final.page_faults[p]==touched.page_faults[p],"final-faults-stable");
  require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("order",order); row.add("prefault",prefault);
  row.add("first_page",first); row.add("second_page",second); row.add("last_page",last); row.add("mmap_ns",mmap_ns);
  row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("reader_close_ns",reader_close_ns); row.add("split_ns",split_ns); row.state("split",split);
  row.add("restore_ns",restore_ns); row.state("restored",restored); row.add("first_unmap_ns",first_unmap_ns); row.state("partial",partial);
  row.add("hold_ns",hold_ns); row.state("held",held); row.add("initial_bad",initial_bad); row.add("touch_ns",touch_ns); row.state("touched",touched);
  row.add("store_ns",store_ns); row.add("updated_bad",updated_bad); row.add("update_ns",update_ns);
  row.add("second_unmap_ns",second_unmap_ns); row.state("single",single); row.add("single_hold_ns",single_hold_ns); row.state("single_held",single_held);
  row.add("last_bad",last_bad); row.add("last_touch_ns",last_touch_ns); row.add("last_unmap_ns",last_unmap_ns); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes);
  row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
