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
 setbuf(stdout,nullptr); const int control=open("/dev/px1secondrebind",O_RDWR); require(control>=0,"open-control");
 const long ps=sysconf(_SC_PAGESIZE); require(ps==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned warm=0;warm<2;warm++) for (unsigned offset=1;offset<8;offset++)
 for (unsigned nozero=0;nozero<2;nozero++) for (unsigned pk=0;pk<2;pk++,index++) {
  const unsigned prefix=pk ? 32 : 8,length=prefix+64,wait_ms=10,remove_all=1;
  Pair pair{}; view(1); require(ioctl(control,CREATE,&pair)==0,"create"); view(2);
  const auto created=info(pair.writer);
  void *reservation=mmap(nullptr,ps*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); require(reservation!=MAP_FAILED,"reserve");
  void *source=static_cast<char *>(reservation)+3*ps;
  void *second=static_cast<char *>(source)+ps,*third=static_cast<char *>(source)+2*ps;
  require(mmap(source,ps*3,PROT_READ,MAP_SHARED|MAP_FIXED,pair.reader,0)==source,"map");
  require(close(pair.reader)==0,"reader-close"); errno=0;
  require(fcntl(pair.reader,F_GETFD)==-1 && errno==EBADF,"reader-ebadf");
  require(!check(source,1,0,created.page_magic,created.data_byte),"prefault");
  const auto initial=info(pair.writer); alive(initial,1,1,1,0,1,0);
  require(ioctl(pair.writer,ARM,1)==0,"arm");
  CopyRequest copy{uint64_t(reinterpret_cast<uintptr_t>(source))+uint64_t(ps)-prefix,length,offset,nozero,0};
  int copy_rc=-2; unsigned copy_errno=0; uint64_t copy_ns=0;
  std::thread reader([&] { const auto t=now(); errno=0; copy_rc=ioctl(pair.writer,COPY_AT,&copy); copy_errno=copy_rc==-1 ? unsigned(errno) : 0; copy_ns=now()-t; });
  UnmapRequest first{uint64_t(reinterpret_cast<uintptr_t>(second)),uint64_t(ps),0,0};
  auto t=now(); require(ioctl(pair.writer,UNMAP,&first)==0,"first-unmap"); const auto unmap0_ioctl_ns=now()-t;
  const auto held0=info(pair.writer); alive(held0,1,2,3,1,2,0);
  require(held0.pins==1 && held0.fault_completed==1 && !held0.copy_done,"first-sleeping-pin");
  const auto resident=page_state(source,ps);
  const auto advice_begin_ns=now(); require(madvise(source,ps,MADV_DONTNEED)==0,"discard"); const auto advice_end_ns=now();
  const auto discarded=page_state(source,ps),hole1=page_state(second,ps),third0=page_state(third,ps);
  require(!resident.failed && resident.resident==1 && !discarded.failed && !discarded.resident && hole1.failed && hole1.error==ENOMEM && !third0.failed && !third0.resident,"first-residency");
  const auto post=info(pair.writer); require(!std::memcmp(held0.copied,post.copied,96),"advice-does-not-change-destination");
  require(ioctl(pair.writer,RELEASE,wait_ms)==0,"first-release");
  UnmapRequest last{uint64_t(reinterpret_cast<uintptr_t>(source)),uint64_t(ps*(remove_all ? 3 : 1)),1,0};
  t=now(); require(ioctl(pair.writer,UNMAP,&last)==0,"second-unmap"); const auto unmap1_ioctl_ns=now()-t;
  const auto held1=info(pair.writer); alive(held1,1,remove_all ? 0 : 1,3,remove_all ? 3 : 2,3,0);
  require(held1.pins==1 && held1.fault_completed==2 && !held1.copy_done && held1.stage[0].pin_active==0 && held1.stage[1].pin_active==1 && !held1.reader_release_ns,"second-sleeping-pin");
  const auto hole0=page_state(source,ps),third1=page_state(third,ps);
  require(hole0.failed && hole0.error==ENOMEM && (remove_all ? (third1.failed && third1.error==ENOMEM) : (!third1.failed && !third1.resident)),"second-residency");
  Pair replacement{}; require(ioctl(control,CREATE,&replacement)==0,"create-replacement");
  const auto new_created=info(replacement.writer);
  require(new_created.view==2 && new_created.object_id==created.object_id+1 && new_created.data_byte!=created.data_byte,"distinct-replacement-owner");
  const auto rebind_begin_ns=now();
  require(mmap(source,ps,PROT_READ,MAP_SHARED|MAP_FIXED,replacement.reader,0)==source,"rebind-page-zero");
  const auto rebind_end_ns=now();
  require(close(replacement.reader)==0,"replacement-reader-close"); errno=0;
  require(fcntl(replacement.reader,F_GETFD)==-1 && errno==EBADF,"replacement-reader-ebadf");
  const auto new_mapped=info(replacement.writer); const auto new_cold=page_state(source,ps);
  require(new_mapped.readers==1 && new_mapped.vmas==1 && new_mapped.opens==1 && !new_mapped.closes && !new_mapped.faults && !new_cold.failed && !new_cold.resident,"cold-replacement");
  const auto prefault_begin_ns=now();
  if(warm) require(!check(source,2,0,new_created.page_magic,new_created.data_byte),"prefault-replacement");
  const auto prefault_end_ns=now();
  const auto new_ready=info(replacement.writer); const auto new_pre=page_state(source,ps);
  require(new_ready.faults==warm && new_ready.fault_completed==warm && !new_pre.failed && new_pre.resident==warm,"replacement-residency-before-release");
  const auto rebound=info(pair.writer);
  require(rebound.pins==1 && rebound.readers==1 && !rebound.vmas && !rebound.copy_done && rebound.fault_completed==2 && !std::memcmp(rebound.copied,held1.copied,96),"original-still-pinned-after-rebind");
  require(ioctl(pair.writer,RELEASE,(1U<<8)|wait_ms)==0,"second-release");
  t=now(); reader.join(); const auto join_ns=now()-t;
  require(copy_rc==0 && !copy_errno,"copy-ioctl");
  const auto done=info(pair.writer);
  require(done.fault_completed==3 && done.page_faults[0]==2 && done.page_faults[1]==1 && done.page_faults[2]==0 && done.copy_done==1 && done.unmap_done==2 && !done.pins,"completed-counts");
  require(done.copy_offset==offset && done.destination_mod8==offset && !done.outside_bad,"destination-alignment-and-guards");
  require(done.stage[0].resume_valid==1 && done.stage[1].resume_valid==1 && done.stage[0].resume_magic==created.page_magic && done.stage[1].resume_magic==created.page_magic,"original-endpoint-and-pages");
  const auto new_done=info(replacement.writer);
  require(new_done.view==2 && new_done.faults==1 && new_done.fault_completed==1 && new_done.page_faults[0]==1 && !new_done.page_faults[1] && !new_done.page_faults[2] && !new_done.pins,"replacement-fault-counts");
  const auto final_hole0=page_state(source,ps),final_third=page_state(third,ps);
  const auto final_hole1=page_state(second,ps);
  require(!final_hole0.failed && final_hole0.resident==1 && final_hole1.failed && final_hole1.error==ENOMEM && final_third.failed && final_third.error==ENOMEM,"only-replacement-page-zero-accessible");
  const auto verify_begin_ns=now();
  unsigned verified_source_bad=check(source,2,0,new_created.page_magic,new_created.data_byte);
  const auto *source_bytes=static_cast<const volatile unsigned char *>(source);
  for(unsigned j=0;j<prefix;j++) verified_source_bad+=source_bytes[ps-prefix+j]!=new_created.data_byte;
  const auto verify_end_ns=now();
  require(!verified_source_bad,"replacement-layout-and-prefix-intact");
  const auto new_verified=info(replacement.writer); require(new_verified.faults==new_done.faults,"verification-no-extra-fault");
  t=now(); require(munmap(reservation,ps*9)==0,"cleanup"); const auto cleanup_ns=now()-t;
  const auto final=info(pair.writer); require(!final.readers && !final.vmas && final.opens==3 && final.closes==3 && final.release_vmas==0 && final.release_closes==3,"balanced-endpoint");
  const auto new_final=info(replacement.writer);
  require(!new_final.readers && !new_final.vmas && new_final.opens==1 && new_final.closes==1 && new_final.release_vmas==0 && new_final.release_closes==1,"replacement-balanced-endpoint");
  require(close(pair.writer)==0,"writer-close"); require(close(replacement.writer)==0,"replacement-writer-close");
  Row row;
  row.add("index",index); row.add("warm",warm); row.add("remove_all",remove_all); row.add("offset",offset); row.add("nozero",nozero); row.add("prefix",prefix); row.add("length",length); row.add("wait_ms",wait_ms);
  row.add("old_view",created.view); row.add("task_view",2); row.add("old_id",created.object_id); row.add("old_magic",created.page_magic); row.add("old_byte",created.data_byte);
  row.add("erms",done.erms); row.add("fsrm",done.fsrm); row.add("destination_mod8",done.destination_mod8); row.add("mid_outside_bad",held0.outside_bad); row.add("second_outside_bad",held1.outside_bad); row.add("final_outside_bad",done.outside_bad);
  row.add("copy_rc",unsigned(copy_rc)); row.add("copy_errno",copy_errno); row.add("copy_left",done.copy_left); row.add("reported_copied",length-done.copy_left); row.add("copy_ns",copy_ns);
  row.add("mid_left",held0.copy_left); row.add("second_left",held1.copy_left);
  row.add("advice_begin_ns",advice_begin_ns); row.add("advice_end_ns",advice_end_ns); row.add("advice_ns",advice_end_ns-advice_begin_ns);
  row.add("unmap0_ioctl_ns",unmap0_ioctl_ns); row.add("unmap1_ioctl_ns",unmap1_ioctl_ns); row.add("join_ns",join_ns); row.add("cleanup_ns",cleanup_ns);
  row.add("initial_flags",initial.last_fault_flags); row.add("initial_fault_ns",initial.last_fault_ns); row.add("last_flags",done.last_fault_flags); row.add("last_fault_ns",done.last_fault_ns);
  row.add("first_faults",done.page_faults[0]); row.add("second_faults",done.page_faults[1]); row.add("third_faults",done.page_faults[2]);
  row.add("done_release_vmas",done.release_vmas); row.add("done_release_closes",done.release_closes); row.add("final_close_completed",final.close_completed); row.add("final_close_ns",final.close_ns);
  row.add("final_release_vmas",final.release_vmas); row.add("final_release_closes",final.release_closes);
  row.add("mid_original_prefix",count(held0.copied,0,prefix,created.data_byte)); row.add("second_original_prefix",count(held1.copied,0,prefix,created.data_byte)); row.add("final_original_prefix",count(done.copied,0,prefix,created.data_byte));
  row.add("final_zero_count",count(done.copied,0,length,0)); row.add("final_sentinel_count",count(done.copied,0,length,238)); row.add("original_past_progress",count(done.copied,length-done.copy_left,length,created.data_byte));
  unsigned original_zeroed=0,changed=0;
  for(unsigned j=0;j<length;j++) { original_zeroed+=held1.copied[j]==created.data_byte && done.copied[j]==0; changed+=held1.copied[j]!=done.copied[j]; }
  row.add("original_zeroed",original_zeroed); row.add("changed_bytes",changed);
  row.state("initial",initial); row.state("held0",held0); row.state("held1",held1); row.state("done",done); row.state("final",final);
  page_fields(row,"resident",resident); page_fields(row,"discarded",discarded); page_fields(row,"hole1",hole1); page_fields(row,"third0",third0); page_fields(row,"hole0",hole0); page_fields(row,"third1",third1); page_fields(row,"final_hole0",final_hole0); page_fields(row,"final_third",final_third);
  buffer(row,"mid",held0); buffer(row,"second",held1); buffer(row,"final",done);
  row.add("new_view",new_created.view); row.add("new_id",new_created.object_id); row.add("new_magic",new_created.page_magic); row.add("new_byte",new_created.data_byte);
  row.add("rebind_begin_ns",rebind_begin_ns); row.add("rebind_end_ns",rebind_end_ns); row.add("rebind_ns",rebind_end_ns-rebind_begin_ns);
  row.add("prefault_begin_ns",prefault_begin_ns); row.add("prefault_end_ns",prefault_end_ns); row.add("prefault_ns",prefault_end_ns-prefault_begin_ns);
  row.add("verify_begin_ns",verify_begin_ns); row.add("verify_end_ns",verify_end_ns); row.add("verify_ns",verify_end_ns-verify_begin_ns); row.add("verified_source_bad",verified_source_bad);
  row.add("new_ready_flags",new_ready.last_fault_flags); row.add("new_ready_fault_ns",new_ready.last_fault_ns);
  row.add("new_done_flags",new_done.last_fault_flags); row.add("new_done_fault_ns",new_done.last_fault_ns);
  row.add("new_verified_flags",new_verified.last_fault_flags); row.add("new_verified_fault_ns",new_verified.last_fault_ns);
  row.add("new_native_faults",new_done.faults-new_ready.faults); row.add("new_verify_faults",new_verified.faults-new_done.faults);
  row.add("new_first_faults",new_done.page_faults[0]); row.add("new_second_faults",new_done.page_faults[1]); row.add("new_third_faults",new_done.page_faults[2]);
  row.add("new_close_completed",new_final.close_completed); row.add("new_close_ns",new_final.close_ns); row.add("new_release_vmas",new_final.release_vmas); row.add("new_release_closes",new_final.release_closes);
  row.add("final_new_prefix",count(done.copied,0,prefix,new_created.data_byte));
  unsigned original_replaced=0,sentinel_replaced=0;
  for(unsigned j=0;j<prefix;j++) { original_replaced+=held1.copied[j]==created.data_byte && done.copied[j]==new_created.data_byte; sentinel_replaced+=held1.copied[j]==238 && done.copied[j]==new_created.data_byte; }
  row.add("original_replaced",original_replaced); row.add("sentinel_replaced",sentinel_replaced);
  row.state("rebound",rebound); row.state("new_mapped",new_mapped); row.state("new_ready",new_ready); row.state("new_done",new_done); row.state("new_verified",new_verified); row.state("new_final",new_final);
  page_fields(row,"new_cold",new_cold); page_fields(row,"new_pre",new_pre); page_fields(row,"final_hole1",final_hole1); buffer(row,"rebound",rebound);
  stage_fields(row,0,done.stage[0]); stage_fields(row,1,done.stage[1]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
