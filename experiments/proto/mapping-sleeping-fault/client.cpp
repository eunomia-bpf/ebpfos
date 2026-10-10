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

constexpr unsigned CREATE=0x701, INFO=0x702, ARM=0x705, READ_AT=0x706, UNMAP=0x707;
struct Pair { int reader,writer; };
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t gated,fault_completed,close_completed,fault_flags,gate_page;
 uint32_t timer_readers,timer_vmas,timer_closes,timer_completed,read_errno,read_value,read_done,unmap_done;
 uint64_t fault_begin_ns,unmap_begin_ns,wake_ns,fault_end_ns,close_ns,unmap_end_ns;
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
struct UnmapRequest { uint64_t address,length; uint32_t delay_ms,cold; };
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1sleepfault",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned layout=1;layout<=2;layout++) for (unsigned prefault=0;prefault<2;prefault++)
 for (unsigned page_kind=0;page_kind<2;page_kind++) for (unsigned wait_kind=0;wait_kind<2;wait_kind++)
 for (unsigned repeat=0;repeat<2;repeat++,index++) {
  const unsigned page=page_kind ? 2 : 0,wait_ms=wait_kind ? 40 : 10;
  Pair object{}; view(layout); require(ioctl(control,CREATE,&object)==0,"create"); view(3-layout);
  void *source=mmap(nullptr,page_size*3,PROT_READ,MAP_SHARED,object.reader,0); require(source!=MAP_FAILED,"map-source");
  unsigned char initial[3][32]; for (unsigned p=0;p<3;p++) for (unsigned j=0;j<32;j++) initial[p][j]=0x40+layout+p;
  uint64_t prefault_ns=0; unsigned prefault_bad=0;
  if (prefault) { const auto t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(static_cast<char *>(source)+page_size*p,layout,p,initial[p]); prefault_ns=now()-t; }
  require(!prefault_bad,"prefault-fields"); require(close(object.reader)==0,"reader-close");
  errno=0; require(fcntl(object.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  const auto initial_state=info(object.writer); alive(initial_state,layout,1,1,0,prefault*3,0);
  require(ioctl(object.writer,ARM,0)==0,"arm-fault-gate");
  int read_rc=-2,unmap_rc=-2; unsigned read_errno=0; uint64_t read_ns=0,unmap_ioctl_ns=0;
  void *read_address=static_cast<char *>(source)+page_size*page+(layout==1 ? 0 : 40);
  UnmapRequest request{uint64_t(reinterpret_cast<uintptr_t>(source)),uint64_t(page_size*3),wait_ms,1-prefault};
  std::thread reader([&] { const auto t=now(); errno=0; read_rc=ioctl(object.writer,READ_AT,read_address); read_errno=read_rc==-1 ? unsigned(errno) : 0; read_ns=now()-t; });
  if (prefault) reader.join();
  // Native unmap waits for the cold fault's entry and arms its release timer.
  // It never relies on this task taking another page fault to release the gate.
  std::thread unmapper([&] { const auto t=now(); unmap_rc=ioctl(object.writer,UNMAP,&request); unmap_ioctl_ns=now()-t; });
  unmapper.join(); if (!prefault) reader.join();
  require(unmap_rc==0,"unmap-helper-success");
  require(read_rc==0 || (read_rc==-1 && read_errno==EFAULT && !prefault),"native-load-result");
  const auto final=info(object.writer); const unsigned faults=prefault ? 3 : 1;
  require(final.view==layout && !final.readers && !final.vmas && final.opens==1 && final.closes==1 && final.faults==faults &&
          final.fault_view==layout && !final.stores && !final.release_vmas && final.release_closes==1 &&
          final.fault_completed==faults && final.close_completed==faults && final.read_done==1 && final.unmap_done==1 &&
          final.read_errno==read_errno && final.last_close_pgoff==0 && final.last_close_pages==3,"fault-and-close-order");
  require(final.read_errno || final.read_value==(layout==1 ? 0x1122aabbU : 0x3344aabbU),"original-load-value");
  for (unsigned p=0;p<3;p++) require(final.page_faults[p]==(prefault || p==page ? 1U : 0U),"original-fault-offsets");
  uint64_t wake_delay_ns=0,fault_wait_ns=0;
  if (!prefault) {
   require(final.gated==1 && final.gate_page==page && final.timer_readers==1 && final.timer_vmas==1 && !final.timer_closes && !final.timer_completed,"timer-sees-retained-fault-owner");
   require(final.fault_begin_ns<=final.unmap_begin_ns && final.unmap_begin_ns<final.wake_ns && final.wake_ns<=final.fault_end_ns &&
           final.fault_end_ns<=final.close_ns && final.close_ns<=final.unmap_end_ns,"native-event-order");
   wake_delay_ns=final.wake_ns-final.unmap_begin_ns; fault_wait_ns=final.fault_end_ns-final.fault_begin_ns;
  } else require(!final.gated && !final.wake_ns && !final.fault_begin_ns && !final.fault_end_ns,"warm-has-no-held-fault");
  const auto unmap_body_ns=final.unmap_end_ns-final.unmap_begin_ns;
  require(unmap_body_ns>0 && final.close_ns>=final.unmap_begin_ns && final.close_ns<=final.unmap_end_ns,"unmap-body-span");
  unsigned char residency[3]{}; errno=0; const int mincore_rc=mincore(source,page_size*3,residency); const unsigned mincore_errno=errno;
  require(mincore_rc==-1 && mincore_errno==ENOMEM,"final-unmapped-hole");
  require(close(object.writer)==0,"writer-close");
  Row row; row.add("index",index); row.add("layout",layout); row.add("task_view",3-layout); row.add("prefault",prefault); row.add("page",page); row.add("wait_ms",wait_ms); row.add("repeat",repeat);
  row.add("prefault_ns",prefault_ns); row.add("prefault_bad",prefault_bad); row.state("initial",initial_state);
  row.add("read_failed",unsigned(read_rc==-1)); row.add("read_errno",read_errno); row.add("read_value",final.read_value); row.add("read_ns",read_ns);
  row.add("unmap_rc",unmap_rc); row.add("unmap_ioctl_ns",unmap_ioctl_ns); row.add("unmap_body_ns",unmap_body_ns); row.add("wake_delay_ns",wake_delay_ns); row.add("fault_wait_ns",fault_wait_ns);
  row.add("fault_flags",final.fault_flags); row.add("gated",final.gated); row.add("gate_page",final.gate_page); row.add("fault_completed",final.fault_completed); row.add("close_completed",final.close_completed);
  row.add("timer_readers",final.timer_readers); row.add("timer_vmas",final.timer_vmas); row.add("timer_closes",final.timer_closes); row.add("timer_completed",final.timer_completed);
  row.add("fault_begin_ns",final.fault_begin_ns); row.add("unmap_begin_ns",final.unmap_begin_ns); row.add("wake_ns",final.wake_ns); row.add("fault_end_ns",final.fault_end_ns); row.add("close_ns",final.close_ns); row.add("unmap_end_ns",final.unmap_end_ns);
  row.add("mincore_failed",unsigned(mincore_rc==-1)); row.add("mincore_errno",mincore_errno); row.state("final",final);
  row.add("release_vmas",final.release_vmas); row.add("release_closes",final.release_closes); row.add("read_done",final.read_done); row.add("unmap_done",final.unmap_done);
  row.add("first_page_faults",final.page_faults[0]); row.add("second_page_faults",final.page_faults[1]); row.add("third_page_faults",final.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
