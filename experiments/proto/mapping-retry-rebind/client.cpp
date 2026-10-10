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

constexpr unsigned CREATE=0x701, INFO=0x702, ARM=0x705, READ_AT=0x706, UNMAP=0x707, RELEASE=0x708;
struct Pair { int reader,writer; };
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t gated,fault_completed,close_completed,fault_flags,gate_page;
 uint32_t timer_readers,timer_vmas,timer_closes,timer_completed,read_errno,read_value,read_done,unmap_done;
 uint32_t drop,pins,timer_pins,timer_file_refs,timer_unmap_done;
 uint32_t resume_readers,resume_vmas,resume_closes,resume_file_refs,resume_view,resume_magic,resume_valid,fault_result;
 uint64_t fault_begin_ns,unmap_begin_ns,wake_ns,fault_end_ns,close_ns,unmap_end_ns;
 uint64_t unlock_ns,delay_origin_ns,reader_release_ns;
 uint32_t object_id,page_magic,last_fault_flags;
 uint64_t last_fault_ns;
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
struct Row {
 std::string text="PX1_ROW";
 void add(const char *key,uint64_t value) { char field[96]; const int n=std::snprintf(field,sizeof(field)," %s=%llu",key,(unsigned long long)value); require(n>0 && size_t(n)<sizeof(field),"row-field-size"); text+=field; }
 void state(const char *prefix,const Info &i) {
  const char *names[]={"readers","vmas","opens","closes","faults","fault_view","stores","last_close_pgoff","last_close_pages"};
  const unsigned values[]={i.readers,i.vmas,i.opens,i.closes,i.faults,i.fault_view,i.stores,i.last_close_pgoff,i.last_close_pages};
  for (unsigned j=0;j<9;j++) { const auto key=std::string(prefix)+"_"+names[j]; add(key.c_str(),values[j]); }
 }
};
struct UnmapRequest { uint64_t address,length; uint32_t reserved[2]; };
static uint32_t word(const void *base,unsigned offset) {
 return *reinterpret_cast<const volatile uint32_t *>(static_cast<const char *>(base)+offset);
}
static unsigned check(const void *base,unsigned layout,unsigned page,unsigned magic) {
 const auto *bytes=static_cast<const volatile unsigned char *>(base);
 unsigned bad=word(base,layout==1 ? 0 : 40)!=magic;
 bad+=word(base,layout==1 ? 4 : 36)!=layout;
 bad+=word(base,layout==1 ? 8 : 32)!=page;
 for (unsigned j=0;j<32;j++) bad+=bytes[(layout==1 ? 12 : 0)+j]!=0x40+layout+page;
 return bad;
}
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1retryrebind",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned old_view=1;old_view<=2;old_view++) for (unsigned different=0;different<2;different++)
 for (unsigned prefault=0;prefault<2;prefault++) for (unsigned page_kind=0;page_kind<2;page_kind++)
 for (unsigned wait_kind=0;wait_kind<2;wait_kind++,index++) {
  const unsigned page=page_kind ? 2 : 0,wait_ms=wait_kind ? 40 : 10;
  const unsigned new_view=different ? 3-old_view : old_view;
  Pair old{},replacement{}; view(old_view); require(ioctl(control,CREATE,&old)==0,"create-old");
  view(new_view); require(ioctl(control,CREATE,&replacement)==0,"create-new"); view(3-old_view);
  const auto old_created=info(old.writer),new_created=info(replacement.writer);
  require(old_created.object_id==2*index+1 && new_created.object_id==2*index+2,"distinct-object-markers");
  require(old_created.page_magic==(0x51000000U | (old_view<<16) | (2*index+1)) &&
          new_created.page_magic==(0x51000000U | (new_view<<16) | (2*index+2)),"page-markers");
  const uint32_t expected=different ? 0x01010101U*(0x40+new_view+page) : new_created.page_magic;
  require(expected!=old_created.page_magic,"read-distinguishes-original");
  void *reservation=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); require(reservation!=MAP_FAILED,"reserve");
  void *source=static_cast<char *>(reservation)+3*page_size;
  require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,old.reader,0)==source,"map-old");
  require(close(old.reader)==0,"old-reader-close"); errno=0;
  require(fcntl(old.reader,F_GETFD)==-1 && errno==EBADF,"old-reader-ebadf");
  const auto initial=info(old.writer); alive(initial,old_view,1,1,0,0,0);
  require(ioctl(old.writer,ARM,1)==0,"arm-old-retry");
  int read_rc=-2; unsigned read_errno=0; uint64_t read_ns=0;
  void *read_address=static_cast<char *>(source)+page_size*page+(old_view==1 ? 0 : 40);
  std::thread reader([&] { const auto t=now(); errno=0; read_rc=ioctl(old.writer,READ_AT,read_address); read_errno=read_rc==-1 ? unsigned(errno) : 0; read_ns=now()-t; });
  UnmapRequest request{uint64_t(reinterpret_cast<uintptr_t>(source)),uint64_t(page_size*3),{0,0}};
  auto t=now(); require(ioctl(old.writer,UNMAP,&request)==0,"old-unmap"); const auto unmap_ioctl_ns=now()-t;
  const auto unmapped=info(old.writer);
  require(unmapped.readers==1 && !unmapped.vmas && unmapped.closes==1 && unmapped.pins==1 &&
          !unmapped.fault_completed && !unmapped.read_done && unmapped.unmap_done==1,"old-pin-after-unmap");
  unsigned char residency[3]{}; errno=0; const int hole_rc=mincore(source,page_size*3,residency); const unsigned hole_errno=errno;
  require(hole_rc==-1 && hole_errno==ENOMEM,"old-hole");
  t=now(); require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,replacement.reader,0)==source,"map-new-at-old-address"); const auto remap_ns=now()-t;
  unsigned prefault_bad=0; uint64_t prefault_ns=0;
  if (prefault) { t=now(); for (unsigned p=0;p<3;p++) prefault_bad+=check(static_cast<char *>(source)+page_size*p,new_view,p,new_created.page_magic); prefault_ns=now()-t; }
  require(!prefault_bad,"new-prefault-fields");
  require(close(replacement.reader)==0,"new-reader-close"); errno=0;
  require(fcntl(replacement.reader,F_GETFD)==-1 && errno==EBADF,"new-reader-ebadf");
  const auto ready=info(replacement.writer); alive(ready,new_view,1,1,0,prefault*3,0);
  const auto old_held=info(old.writer);
  require(old_held.readers==1 && !old_held.vmas && old_held.closes==1 && old_held.pins==1 &&
          !old_held.fault_completed && !old_held.read_done,"old-still-held-after-remap");
  t=now(); require(ioctl(old.writer,RELEASE,wait_ms)==0,"release-old-after-remap"); const auto release_ioctl_ns=now()-t;
  t=now(); reader.join(); const auto join_ns=now()-t;
  require(read_rc==0 && !read_errno,"native-load-uses-replacement");
  const auto old_done=info(old.writer),new_done=info(replacement.writer);
  require(!old_done.readers && !old_done.vmas && old_done.opens==1 && old_done.closes==1 && old_done.faults==1 &&
          old_done.fault_completed==1 && !old_done.close_completed && !old_done.pins && old_done.read_done==1 &&
          old_done.unmap_done==1 && old_done.read_value==expected && !old_done.read_errno &&
          old_done.resume_valid==1 && old_done.resume_view==old_view && old_done.resume_magic==old_created.page_magic &&
          old_done.resume_readers==1 && !old_done.resume_vmas && old_done.resume_closes==1 && old_done.resume_file_refs==1 &&
          old_done.fault_result==1024 && !old_done.release_vmas && old_done.release_closes==1,"old-callback-uses-original-pin");
  require(old_done.timer_readers==1 && !old_done.timer_vmas && old_done.timer_closes==1 && !old_done.timer_completed &&
          old_done.timer_pins==1 && old_done.timer_file_refs==1 && old_done.timer_unmap_done==1,"old-held-at-timer");
  require(old_done.fault_begin_ns<=old_done.unlock_ns && old_done.unlock_ns<=old_done.unmap_begin_ns &&
          old_done.unmap_begin_ns<=old_done.close_ns && old_done.close_ns<=old_done.unmap_end_ns &&
          old_done.unmap_end_ns<=old_done.delay_origin_ns && old_done.delay_origin_ns<old_done.wake_ns &&
          old_done.wake_ns<=old_done.fault_end_ns && old_done.fault_end_ns<=old_done.reader_release_ns,"old-native-order");
  const unsigned new_faults=prefault ? 3 : 1; alive(new_done,new_view,1,1,0,new_faults,0);
  require(new_done.fault_completed==new_faults && !new_done.gated && !new_done.read_done,"replacement-callback-counts");
  if (prefault) require(new_done.last_fault_ns==ready.last_fault_ns && new_done.last_fault_ns<=old_done.delay_origin_ns,"warm-needs-no-new-callback");
  else require(new_done.last_fault_ns>=old_done.fault_end_ns && (new_done.last_fault_flags & (1U<<5)) &&
               !(new_done.last_fault_flags & ((1U<<6)|(1U<<12))),"cold-retry-calls-new-method");
  for (unsigned p=0;p<3;p++) {
   require(old_done.page_faults[p]==(p==page ? 1U : 0U),"old-fault-offset");
   require(new_done.page_faults[p]==(prefault || p==page ? 1U : 0U),"new-fault-offsets");
  }
  t=now(); require(munmap(source,page_size*3)==0,"new-final-unmap"); const auto new_unmap_ns=now()-t;
  const auto new_final=info(replacement.writer);
  require(!new_final.readers && !new_final.vmas && new_final.opens==1 && new_final.closes==1 &&
          new_final.faults==new_faults && new_final.close_completed==new_faults &&
          !new_final.release_vmas && new_final.release_closes==1,"replacement-final-release");
  require(munmap(reservation,page_size*9)==0,"reservation-release");
  require(close(old.writer)==0 && close(replacement.writer)==0,"writers-close");
  Row row; row.add("index",index); row.add("old_view",old_view); row.add("new_view",new_view); row.add("task_view",3-old_view);
  row.add("different",different); row.add("prefault",prefault); row.add("page",page); row.add("wait_ms",wait_ms);
  row.add("old_id",old_created.object_id); row.add("new_id",new_created.object_id); row.add("old_magic",old_created.page_magic); row.add("new_magic",new_created.page_magic); row.add("expected_word",expected);
  row.state("initial",initial); row.state("unmapped",unmapped); row.state("old_held",old_held); row.state("ready",ready);
  row.add("hole_failed",unsigned(hole_rc==-1)); row.add("hole_errno",hole_errno); row.add("unmap_ioctl_ns",unmap_ioctl_ns); row.add("remap_ns",remap_ns);
  row.add("prefault_bad",prefault_bad); row.add("prefault_ns",prefault_ns); row.add("release_ioctl_ns",release_ioctl_ns); row.add("join_ns",join_ns);
  row.add("read_failed",unsigned(read_rc==-1)); row.add("read_errno",read_errno); row.add("read_value",old_done.read_value); row.add("read_ns",read_ns);
  row.state("old_done",old_done); row.state("new_done",new_done); row.state("new_final",new_final);
  row.add("old_gated",old_done.gated); row.add("old_gate_page",old_done.gate_page); row.add("old_fault_flags",old_done.fault_flags);
  row.add("old_fault_completed",old_done.fault_completed); row.add("old_close_completed",old_done.close_completed); row.add("old_pins",old_done.pins); row.add("old_fault_result",old_done.fault_result);
  row.add("timer_readers",old_done.timer_readers); row.add("timer_vmas",old_done.timer_vmas); row.add("timer_closes",old_done.timer_closes); row.add("timer_completed",old_done.timer_completed);
  row.add("timer_pins",old_done.timer_pins); row.add("timer_file_refs",old_done.timer_file_refs); row.add("timer_unmap_done",old_done.timer_unmap_done);
  row.add("resume_view",old_done.resume_view); row.add("resume_magic",old_done.resume_magic); row.add("resume_valid",old_done.resume_valid);
  row.add("resume_readers",old_done.resume_readers); row.add("resume_vmas",old_done.resume_vmas); row.add("resume_closes",old_done.resume_closes); row.add("resume_file_refs",old_done.resume_file_refs);
  row.add("new_fault_completed",new_done.fault_completed); row.add("new_gated",new_done.gated); row.add("new_last_fault_flags",new_done.last_fault_flags); row.add("new_last_fault_ns",new_done.last_fault_ns); row.add("ready_last_fault_ns",ready.last_fault_ns);
  row.add("fault_begin_ns",old_done.fault_begin_ns); row.add("unlock_ns",old_done.unlock_ns); row.add("unmap_begin_ns",old_done.unmap_begin_ns); row.add("close_ns",old_done.close_ns); row.add("unmap_end_ns",old_done.unmap_end_ns);
  row.add("delay_origin_ns",old_done.delay_origin_ns); row.add("wake_ns",old_done.wake_ns); row.add("fault_end_ns",old_done.fault_end_ns); row.add("old_reader_release_ns",old_done.reader_release_ns);
  row.add("unmap_body_ns",old_done.unmap_end_ns-old_done.unmap_begin_ns); row.add("wake_delay_ns",old_done.wake_ns-old_done.delay_origin_ns); row.add("fault_wait_ns",old_done.fault_end_ns-old_done.fault_begin_ns);
  row.add("new_unmap_ns",new_unmap_ns); row.add("new_close_ns",new_final.close_ns); row.add("new_reader_release_ns",new_final.reader_release_ns); row.add("new_close_completed",new_final.close_completed);
  row.add("old_release_vmas",old_done.release_vmas); row.add("old_release_closes",old_done.release_closes); row.add("new_release_vmas",new_final.release_vmas); row.add("new_release_closes",new_final.release_closes);
  row.add("old_read_done",old_done.read_done); row.add("old_unmap_done",old_done.unmap_done); row.add("new_read_done",new_done.read_done);
  row.add("old_first_faults",old_done.page_faults[0]); row.add("old_second_faults",old_done.page_faults[1]); row.add("old_third_faults",old_done.page_faults[2]);
  row.add("new_first_faults",new_done.page_faults[0]); row.add("new_second_faults",new_done.page_faults[1]); row.add("new_third_faults",new_done.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
