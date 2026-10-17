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

constexpr unsigned CREATE=0x701, INFO=0x702, ARM=0x705, COPY_AT=0x706, UNMAP=0x707, RELEASE=0x708;
struct Pair { int reader,writer; };
struct stage_info {
 uint32_t gated, page, flags, pin_active, timer_readers, timer_vmas, timer_closes, timer_completed, timer_pins, timer_file_refs, timer_unmap_done, resume_readers, resume_vmas, resume_closes, resume_file_refs, resume_view, resume_magic, resume_valid, result;
 uint64_t begin_ns, unlock_ns, unmap_begin_ns, unmap_end_ns, delay_origin_ns, wake_ns, end_ns;
};
struct Info {
 uint32_t view, readers, vmas, opens, closes, faults, fault_view;
 uint32_t page_faults[3], stores, release_vmas, release_closes, last_close_pgoff, last_close_pages;
 uint32_t fault_completed, close_completed, copy_length, copy_left, copy_done, unmap_done, pins;
 uint64_t close_ns, reader_release_ns;
 uint32_t object_id, page_magic, last_fault_flags;
 uint64_t last_fault_ns;
 uint32_t data_byte, copy_offset, destination_mod8, outside_bad, erms, fsrm, nozero;
 struct stage_info stage[2];
 unsigned char copied[96];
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
  const char *extra[]={"completed","pins","copy_done","unmap_done","reader_release_ns"};
  const uint64_t values2[]={i.fault_completed,i.pins,i.copy_done,i.unmap_done,i.reader_release_ns};
  for (unsigned j=0;j<5;j++) add((std::string(prefix)+"_"+extra[j]).c_str(),values2[j]);
 }
};
struct CopyRequest { uint64_t address; uint32_t length,offset,nozero,reserved; };
struct UnmapRequest { uint64_t address,length; uint32_t stage,reserved; };
static uint32_t word(const void *base,unsigned offset) {
 return *reinterpret_cast<const volatile uint32_t *>(static_cast<const char *>(base)+offset);
}
static unsigned check(const void *base,unsigned layout,unsigned page,unsigned magic,unsigned data_byte) {
 const auto *bytes=static_cast<const volatile unsigned char *>(base);
 unsigned bad=word(base,layout==1 ? 0 : 40)!=magic;
 bad+=word(base,layout==1 ? 4 : 36)!=layout;
 bad+=word(base,layout==1 ? 8 : 32)!=page;
 for (unsigned j=0;j<32;j++) bad+=bytes[(layout==1 ? 12 : 0)+j]!=data_byte+page;
 return bad;
}
static unsigned count(const unsigned char *bytes,unsigned begin,unsigned end,unsigned char value) {
 unsigned n=0; for (unsigned j=begin;j<end;j++) n+=bytes[j]==value; return n;
}
static void buffer(Row &row,const char *prefix,const Info &i) {
 for (unsigned j=0;j<24;j++) { uint32_t v; std::memcpy(&v,i.copied+4*j,4); const auto key=std::string(prefix)+"_word_"+std::to_string(j); row.add(key.c_str(),v); }
}
struct PageState { unsigned failed,error,resident; };
static PageState page_state(void *address,long size) {
 unsigned char resident=0xff; errno=0; const int rc=mincore(address,size,&resident);
 return {unsigned(rc==-1),rc==-1 ? unsigned(errno) : 0U,rc==-1 ? 255U : unsigned(resident)};
}
static void page_fields(Row &row,const char *prefix,const PageState &s) {
 const auto base=std::string(prefix); row.add((base+"_failed").c_str(),s.failed);
 row.add((base+"_errno").c_str(),s.error); row.add((base+"_resident").c_str(),s.resident);
}
static void stage_fields(Row &r,unsigned stage,const stage_info &s) {
 const auto prefix="stage"+std::to_string(stage)+"_";
 r.add((prefix+"gated").c_str(),s.gated);
 r.add((prefix+"page").c_str(),s.page);
 r.add((prefix+"flags").c_str(),s.flags);
 r.add((prefix+"pin_active").c_str(),s.pin_active);
 r.add((prefix+"timer_readers").c_str(),s.timer_readers);
 r.add((prefix+"timer_vmas").c_str(),s.timer_vmas);
 r.add((prefix+"timer_closes").c_str(),s.timer_closes);
 r.add((prefix+"timer_completed").c_str(),s.timer_completed);
 r.add((prefix+"timer_pins").c_str(),s.timer_pins);
 r.add((prefix+"timer_file_refs").c_str(),s.timer_file_refs);
 r.add((prefix+"timer_unmap_done").c_str(),s.timer_unmap_done);
 r.add((prefix+"resume_readers").c_str(),s.resume_readers);
 r.add((prefix+"resume_vmas").c_str(),s.resume_vmas);
 r.add((prefix+"resume_closes").c_str(),s.resume_closes);
 r.add((prefix+"resume_file_refs").c_str(),s.resume_file_refs);
 r.add((prefix+"resume_view").c_str(),s.resume_view);
 r.add((prefix+"resume_magic").c_str(),s.resume_magic);
 r.add((prefix+"resume_valid").c_str(),s.resume_valid);
 r.add((prefix+"result").c_str(),s.result);
 r.add((prefix+"begin_ns").c_str(),s.begin_ns);
 r.add((prefix+"unlock_ns").c_str(),s.unlock_ns);
 r.add((prefix+"unmap_begin_ns").c_str(),s.unmap_begin_ns);
 r.add((prefix+"unmap_end_ns").c_str(),s.unmap_end_ns);
 r.add((prefix+"delay_origin_ns").c_str(),s.delay_origin_ns);
 r.add((prefix+"wake_ns").c_str(),s.wake_ns);
 r.add((prefix+"end_ns").c_str(),s.end_ns);
 r.add((prefix+"unmap_body_ns").c_str(),s.unmap_end_ns-s.unmap_begin_ns);
 r.add((prefix+"wake_delay_ns").c_str(),s.wake_ns-s.delay_origin_ns);
 r.add((prefix+"fault_wait_ns").c_str(),s.end_ns-s.begin_ns);
}
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1thirdfault",O_RDWR); require(control>=0,"open-control");
 const long ps=sysconf(_SC_PAGESIZE); require(ps==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned rebind=0;rebind<2;rebind++) for (unsigned offset=1;offset<8;offset++)
 for (unsigned nozero=0;nozero<2;nozero++) for (unsigned pk=0;pk<2;pk++,index++) {
  const unsigned prefix=pk ? 32 : 8,length=prefix+64,wait_ms=10;
  Pair a{},b{},c{}; view(1); require(ioctl(control,CREATE,&a)==0,"create-a"); view(2);
  const auto ac=info(a.writer);
  void *reservation=mmap(nullptr,ps*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); require(reservation!=MAP_FAILED,"reserve");
  void *source=static_cast<char *>(reservation)+3*ps,*page1=static_cast<char *>(source)+ps,*page2=static_cast<char *>(source)+2*ps;
  require(mmap(source,ps*3,PROT_READ,MAP_SHARED|MAP_FIXED,a.reader,0)==source,"map-a");
  require(close(a.reader)==0,"close-a-reader"); errno=0; require(fcntl(a.reader,F_GETFD)==-1 && errno==EBADF,"a-reader-ebadf");
  require(!check(source,1,0,ac.page_magic,ac.data_byte),"prefault-a"); const auto initial=info(a.writer);
  require(ioctl(a.writer,ARM,1)==0,"arm-a");
  CopyRequest copy{uint64_t(reinterpret_cast<uintptr_t>(source))+uint64_t(ps)-prefix,length,offset,nozero,0};
  int copy_rc=-2; unsigned copy_errno=0; uint64_t copy_ns=0;
  std::thread reader([&] { const auto t=now(); errno=0; copy_rc=ioctl(a.writer,COPY_AT,&copy); copy_errno=copy_rc==-1 ? unsigned(errno) : 0; copy_ns=now()-t; });
  UnmapRequest u0{uint64_t(reinterpret_cast<uintptr_t>(page1)),uint64_t(ps),0,0};
  auto t=now(); require(ioctl(a.writer,UNMAP,&u0)==0,"unmap-a-page-one"); const auto unmap0_ioctl_ns=now()-t;
  const auto held0=info(a.writer); alive(held0,1,2,3,1,2,0);
  require(held0.pins==1 && held0.fault_completed==1 && !held0.copy_done,"first-sleep");
  const auto advice_begin_ns=now(); require(madvise(source,ps,MADV_DONTNEED)==0,"discard-a-prefix"); const auto advice_end_ns=now();
  const auto discarded=page_state(source,ps); require(!discarded.failed && !discarded.resident,"discarded-translation");
  require(ioctl(a.writer,RELEASE,wait_ms)==0,"release-first");
  UnmapRequest u1{uint64_t(reinterpret_cast<uintptr_t>(source)),uint64_t(ps*3),1,0};
  t=now(); require(ioctl(a.writer,UNMAP,&u1)==0,"unmap-a-edges"); const auto unmap1_ioctl_ns=now()-t;
  const auto held1=info(a.writer); alive(held1,1,0,3,3,3,0);
  require(held1.pins==1 && held1.fault_completed==2 && !held1.copy_done,"second-sleep");
  require(ioctl(control,CREATE,&b)==0,"create-b"); const auto bc=info(b.writer);
  const auto map_b_begin_ns=now(); require(mmap(source,ps,PROT_READ,MAP_SHARED|MAP_FIXED,b.reader,0)==source,"map-b"); const auto map_b_end_ns=now();
  require(close(b.reader)==0,"close-b-reader"); errno=0; require(fcntl(b.reader,F_GETFD)==-1 && errno==EBADF,"b-reader-ebadf");
  const auto b_mapped=info(b.writer); const auto b_resident=page_state(source,ps);
  require(b_mapped.view==2 && b_mapped.vmas==1 && !b_mapped.faults && !b_resident.failed && !b_resident.resident,"b-nonresident");
  require(ioctl(b.writer,ARM,2)==0,"arm-b-page-zero"); require(ioctl(a.writer,RELEASE,(1U<<8)|wait_ms)==0,"release-second");
  UnmapRequest u2{uint64_t(reinterpret_cast<uintptr_t>(source)),uint64_t(ps),0,0};
  t=now(); require(ioctl(b.writer,UNMAP,&u2)==0,"unmap-b"); const auto unmap2_ioctl_ns=now()-t;
  const auto b_held=info(b.writer),a_third=info(a.writer);
  require(b_held.view==2 && b_held.readers==1 && !b_held.vmas && b_held.opens==1 && b_held.closes==1 && b_held.faults==1 && !b_held.fault_completed && b_held.pins==1 && !b_held.reader_release_ns,"third-sleep-pin");
  require(a_third.fault_completed==3 && !a_third.pins && !a_third.copy_done,"original-waiting-for-third");
  const auto third_hole=page_state(source,ps); require(third_hole.failed && third_hole.error==ENOMEM,"third-hole");
  Info cc{},c_mapped{}; uint64_t map_c_begin_ns=0,map_c_end_ns=0;
  if(rebind) {
   view(1); require(ioctl(control,CREATE,&c)==0,"create-c"); view(2); cc=info(c.writer);
   map_c_begin_ns=now(); require(mmap(source,ps,PROT_READ,MAP_SHARED|MAP_FIXED,c.reader,0)==source,"map-c"); map_c_end_ns=now();
   require(close(c.reader)==0,"close-c-reader"); errno=0; require(fcntl(c.reader,F_GETFD)==-1 && errno==EBADF,"c-reader-ebadf");
   c_mapped=info(c.writer); require(c_mapped.view==1 && c_mapped.vmas==1 && !c_mapped.faults && cc.page_magic!=ac.page_magic,"distinct-c-owner");
  }
  const auto final_pre=page_state(source,ps); const auto before_release=info(a.writer);
  require(!std::memcmp(held0.copied,held1.copied,96) && !std::memcmp(held1.copied,a_third.copied,96) && !std::memcmp(a_third.copied,before_release.copied,96),"no-stores-between-sleeps");
  require(ioctl(b.writer,RELEASE,wait_ms)==0,"release-third"); t=now(); reader.join(); const auto join_ns=now()-t;
  require(copy_rc==0 && !copy_errno,"copy-ioctl"); const auto done=info(a.writer),b_done=info(b.writer);
  require(done.copy_done==1 && !done.readers && !done.vmas && !done.pins && done.fault_completed==3,"a-completed");
  require(!b_done.readers && !b_done.vmas && !b_done.pins && b_done.fault_completed==1 && b_done.stage[0].resume_valid==1 && b_done.stage[0].resume_view==2 && b_done.stage[0].resume_magic==bc.page_magic,"b-completed-original-owner");
  const auto final_resident=page_state(source,ps),hole1=page_state(page1,ps),hole2=page_state(page2,ps);
  require(hole1.failed && hole1.error==ENOMEM && hole2.failed && hole2.error==ENOMEM,"later-pages-still-holes");
  Info c_done{},c_verified{},c_final{}; uint64_t verify_begin_ns=0,verify_end_ns=0; unsigned source_bad=0;
  if(rebind) {
   c_done=info(c.writer); require(c_done.faults==1 && c_done.fault_view==1 && !final_resident.failed && final_resident.resident==1,"c-native-fault");
   verify_begin_ns=now(); source_bad=check(source,1,0,cc.page_magic,cc.data_byte);
   const auto *bytes=static_cast<const volatile unsigned char *>(source); for(unsigned j=0;j<prefix;j++) source_bad+=bytes[ps-prefix+j]!=cc.data_byte;
   verify_end_ns=now(); require(!source_bad,"c-source-intact"); c_verified=info(c.writer); require(c_verified.faults==c_done.faults,"no-verify-fault");
  } else require(final_resident.failed && final_resident.error==ENOMEM,"final-hole");
  t=now(); require(munmap(reservation,ps*9)==0,"cleanup"); const auto cleanup_ns=now()-t;
  const auto a_final=info(a.writer),b_final=info(b.writer); if(rebind) c_final=info(c.writer);
  require(!a_final.readers && !a_final.vmas && a_final.opens==3 && a_final.closes==3 && !b_final.readers && !b_final.vmas && b_final.opens==1 && b_final.closes==1,"balanced-a-b");
  if(rebind) require(!c_final.readers && !c_final.vmas && c_final.opens==1 && c_final.closes==1,"balanced-c");
  require(close(a.writer)==0 && close(b.writer)==0,"close-a-b-writers"); if(rebind) require(close(c.writer)==0,"close-c-writer");
  Row row; row.add("index",index); row.add("rebind",rebind); row.add("offset",offset); row.add("nozero",nozero); row.add("prefix",prefix); row.add("length",length); row.add("wait_ms",wait_ms);
  row.add("task_view",2); row.add("a_view",ac.view); row.add("b_view",bc.view); row.add("c_view",cc.view);
  row.add("a_id",ac.object_id); row.add("b_id",bc.object_id); row.add("c_id",cc.object_id); row.add("a_byte",ac.data_byte); row.add("b_byte",bc.data_byte); row.add("c_byte",cc.data_byte);
  row.add("a_magic",ac.page_magic); row.add("b_magic",bc.page_magic); row.add("c_magic",cc.page_magic);
  row.add("erms",done.erms); row.add("fsrm",done.fsrm); row.add("destination_mod8",done.destination_mod8);
  row.add("copy_rc",unsigned(copy_rc)); row.add("copy_errno",copy_errno); row.add("copy_left",done.copy_left); row.add("reported_copied",length-done.copy_left); row.add("copy_ns",copy_ns);
  row.add("mid_left",held0.copy_left); row.add("third_left",a_third.copy_left); row.add("outside_bad",done.outside_bad);
  row.add("advice_begin_ns",advice_begin_ns); row.add("advice_end_ns",advice_end_ns); row.add("advice_ns",advice_end_ns-advice_begin_ns);
  row.add("map_b_begin_ns",map_b_begin_ns); row.add("map_b_end_ns",map_b_end_ns); row.add("map_b_ns",map_b_end_ns-map_b_begin_ns);
  row.add("map_c_begin_ns",map_c_begin_ns); row.add("map_c_end_ns",map_c_end_ns); row.add("map_c_ns",map_c_end_ns-map_c_begin_ns);
  row.add("verify_begin_ns",verify_begin_ns); row.add("verify_end_ns",verify_end_ns); row.add("source_bad",source_bad);
  row.add("unmap0_ioctl_ns",unmap0_ioctl_ns); row.add("unmap1_ioctl_ns",unmap1_ioctl_ns); row.add("unmap2_ioctl_ns",unmap2_ioctl_ns); row.add("join_ns",join_ns); row.add("cleanup_ns",cleanup_ns);
  row.add("initial_flags",initial.last_fault_flags); row.add("initial_fault_ns",initial.last_fault_ns);
  row.add("b_flags",b_done.last_fault_flags); row.add("b_fault_ns",b_done.last_fault_ns); row.add("c_flags",c_done.last_fault_flags); row.add("c_fault_ns",c_done.last_fault_ns);
  row.add("a_first_faults",done.page_faults[0]); row.add("a_second_faults",done.page_faults[1]); row.add("a_page_two_faults",done.page_faults[2]);
  row.add("b_first_faults",b_done.page_faults[0]); row.add("b_second_faults",b_done.page_faults[1]); row.add("b_third_faults",b_done.page_faults[2]);
  row.add("c_first_faults",c_done.page_faults[0]); row.add("c_second_faults",c_done.page_faults[1]); row.add("c_third_faults",c_done.page_faults[2]);
  row.add("final_a_prefix",count(done.copied,0,prefix,ac.data_byte)); row.add("final_b_prefix",count(done.copied,0,prefix,bc.data_byte)); row.add("final_c_prefix",rebind ? count(done.copied,0,prefix,cc.data_byte) : 0);
  row.add("zero_count",count(done.copied,0,length,0)); row.add("sentinel_count",count(done.copied,0,length,238));
  row.add("a_past_progress",count(done.copied,length-done.copy_left,length,ac.data_byte));
  unsigned a_zeroed=0,a_replaced=0,sentinel_replaced=0;
  for(unsigned j=0;j<prefix;j++) { a_zeroed+=a_third.copied[j]==ac.data_byte && done.copied[j]==0; a_replaced+=rebind && a_third.copied[j]==ac.data_byte && done.copied[j]==cc.data_byte; sentinel_replaced+=rebind && a_third.copied[j]==238 && done.copied[j]==cc.data_byte; }
  row.add("a_zeroed",a_zeroed); row.add("a_replaced",a_replaced); row.add("sentinel_replaced",sentinel_replaced);
  row.state("initial",initial); row.state("held0",held0); row.state("held1",held1); row.state("a_third",a_third); row.state("a_done",done); row.state("a_final",a_final);
  row.state("b_mapped",b_mapped); row.state("b_held",b_held); row.state("b_done",b_done); row.state("b_final",b_final);
  row.state("c_mapped",c_mapped); row.state("c_done",c_done); row.state("c_verified",c_verified); row.state("c_final",c_final);
  row.add("a_close_completed",a_final.close_completed); row.add("a_close_ns",a_final.close_ns); row.add("a_release_vmas",a_final.release_vmas); row.add("a_release_closes",a_final.release_closes);
  row.add("b_close_completed",b_final.close_completed); row.add("b_close_ns",b_final.close_ns); row.add("b_release_vmas",b_final.release_vmas); row.add("b_release_closes",b_final.release_closes);
  row.add("c_close_completed",c_final.close_completed); row.add("c_close_ns",c_final.close_ns); row.add("c_release_vmas",c_final.release_vmas); row.add("c_release_closes",c_final.release_closes);
  page_fields(row,"discarded",discarded); page_fields(row,"b_resident",b_resident); page_fields(row,"third_hole",third_hole); page_fields(row,"final_pre",final_pre); page_fields(row,"final_resident",final_resident); page_fields(row,"hole1",hole1); page_fields(row,"hole2",hole2);
  buffer(row,"first",held0); buffer(row,"second",held1); buffer(row,"third",a_third); buffer(row,"rebound",before_release); buffer(row,"final",done);
  stage_fields(row,0,done.stage[0]); stage_fields(row,1,done.stage[1]); stage_fields(row,2,b_done.stage[0]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
