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
struct Info {
 uint32_t view,readers,vmas,opens,closes,faults,fault_view;
 uint32_t page_faults[3],stores,release_vmas,release_closes,last_close_pgoff,last_close_pages;
 uint32_t gated,fault_completed,close_completed,fault_flags,gate_page;
 uint32_t timer_readers,timer_vmas,timer_closes,timer_completed,copy_length,copy_left,copy_done,unmap_done;
 uint32_t drop,pins,timer_pins,timer_file_refs,timer_unmap_done;
 uint32_t resume_readers,resume_vmas,resume_closes,resume_file_refs,resume_view,resume_magic,resume_valid,fault_result;
 uint64_t fault_begin_ns,unmap_begin_ns,wake_ns,fault_end_ns,close_ns,unmap_end_ns;
 uint64_t unlock_ns,delay_origin_ns,reader_release_ns;
 uint32_t object_id,page_magic,last_fault_flags;
 uint64_t last_fault_ns;
 uint32_t data_byte,copy_offset,destination_mod8,outside_bad,erms,fsrm,nozero;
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
 }
};
struct CopyRequest { uint64_t address; uint32_t length,offset,nozero,reserved; };
struct UnmapRequest { uint64_t address,length; uint32_t reserved[2]; };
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
struct MappingState { uint64_t pages,pgoff; unsigned perms; };
static MappingState mapping_state(void *address,long size) {
 FILE *maps=std::fopen("/proc/self/maps","r"); require(maps!=nullptr,"open-maps");
 char line[512]; MappingState state{}; bool found=false;
 const auto target=reinterpret_cast<uintptr_t>(address);
 while (std::fgets(line,sizeof(line),maps)) {
  unsigned long long begin=0,end=0,offset=0; char perms[5]{};
  if (std::sscanf(line,"%llx-%llx %4s %llx",&begin,&end,perms,&offset)!=4) continue;
  if (begin<=target && target<end) {
   require(begin==target && (end-begin)%uint64_t(size)==0 && offset%uint64_t(size)==0,"edge-mapping-boundary");
   state={uint64_t(end-begin)/uint64_t(size),uint64_t(offset)/uint64_t(size),
          unsigned(perms[0]=='r') | (unsigned(perms[1]=='w')<<1) | (unsigned(perms[2]=='x')<<2) | (unsigned(perms[3]=='s')<<3)};
   found=true; break;
  }
 }
 require(std::fclose(maps)==0 && found,"edge-mapping-present"); return state;
}
static void mapping_fields(Row &row,const char *prefix,const MappingState &s) {
 const auto base=std::string(prefix); row.add((base+"_pages").c_str(),s.pages);
 row.add((base+"_pgoff").c_str(),s.pgoff); row.add((base+"_perms").c_str(),s.perms);
}
static void edge_maps(const MappingState &first,const MappingState &third) {
 require(first.pages==1 && first.pgoff==0 && first.perms==9 &&
         third.pages==1 && third.pgoff==2 && third.perms==9,"edge-permissions-and-offsets");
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
int main() {
 setbuf(stdout,nullptr); const int control=open("/dev/px1copyrefault",O_RDWR); require(control>=0,"open-control");
 const long page_size=sysconf(_SC_PAGESIZE); require(page_size==4096,"guest-page-size");
 unsigned index=0;
 for (unsigned discard=0;discard<2;discard++) for (unsigned offset=0;offset<8;offset++) for (unsigned nozero=0;nozero<2;nozero++)
 for (unsigned prefix_kind=0;prefix_kind<2;prefix_kind++,index++) {
  const unsigned old_view=1,wait_ms=10,partial=1;
  const unsigned prefix=prefix_kind ? 32 : 8,length=prefix+64;
  Pair old{}; view(old_view); require(ioctl(control,CREATE,&old)==0,"create-old"); view(3-old_view);
  const auto old_created=info(old.writer);
  require(old_created.object_id==index+1 && old_created.page_magic==(0x51000000U | (old_view<<16) | (index+1)),"page-marker");
  require(old_created.data_byte==0x20+old_created.object_id,"data-marker");
  void *reservation=mmap(nullptr,page_size*9,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0); require(reservation!=MAP_FAILED,"reserve");
  void *source=static_cast<char *>(reservation)+3*page_size;
  require(mmap(source,page_size*3,PROT_READ,MAP_SHARED|MAP_FIXED,old.reader,0)==source,"map-old");
  require(close(old.reader)==0,"old-reader-close"); errno=0;
  require(fcntl(old.reader,F_GETFD)==-1 && errno==EBADF,"old-reader-ebadf");
  require(!check(source,old_view,0,old_created.page_magic,old_created.data_byte),"prefault-old-first-page");
  const auto initial=info(old.writer); alive(initial,old_view,1,1,0,1,0);
  require(ioctl(old.writer,ARM,1)==0,"arm-old-retry");
  int copy_rc=-2; unsigned copy_errno=0; uint64_t copy_ns=0;
  CopyRequest copy_request{uint64_t(reinterpret_cast<uintptr_t>(source))+uint64_t(page_size)-prefix,length,offset,nozero,0};
  std::thread reader([&] { const auto t=now(); errno=0; copy_rc=ioctl(old.writer,COPY_AT,&copy_request); copy_errno=copy_rc==-1 ? unsigned(errno) : 0; copy_ns=now()-t; });
  void *hole=static_cast<char *>(source)+(partial ? page_size : 0);
  UnmapRequest request{uint64_t(reinterpret_cast<uintptr_t>(hole)),uint64_t(page_size*(partial ? 1 : 3)),{0,0}};
  auto t=now(); require(ioctl(old.writer,UNMAP,&request)==0,"old-unmap"); const auto unmap_ioctl_ns=now()-t;
  const auto unmapped=info(old.writer);
  require(unmapped.readers==1 && unmapped.vmas==(partial ? 2U : 0U) && unmapped.closes==1 && unmapped.pins==1 &&
          unmapped.fault_completed==1 && !unmapped.copy_done && unmapped.unmap_done==1,"old-pin-after-unmap");
  unsigned char residency[3]{}; errno=0; const int hole_rc=mincore(source,page_size*3,residency); const unsigned hole_errno=errno;
  require(hole_rc==-1 && hole_errno==ENOMEM,"old-hole");
  const auto first_mid=page_state(source,page_size),third_mid=page_state(static_cast<char *>(source)+2*page_size,page_size);
  require(partial ? (!first_mid.failed && first_mid.resident==1 && !third_mid.failed && !third_mid.resident) :
          (first_mid.failed && first_mid.error==ENOMEM && third_mid.failed && third_mid.error==ENOMEM),"edge-mapping-state");
  const auto old_held=info(old.writer);
  require(old_held.readers==1 && old_held.vmas==(partial ? 2U : 0U) && old_held.closes==1 && old_held.pins==1 &&
          old_held.fault_completed==1 && !old_held.copy_done,"old-still-held-over-hole");
  require(old_held.copy_offset==offset && old_held.destination_mod8==offset && !old_held.outside_bad,"controlled-destination-alignment");
  const auto first_map_mid=mapping_state(source,page_size),third_map_mid=mapping_state(static_cast<char *>(source)+2*page_size,page_size);
  edge_maps(first_map_mid,third_map_mid);
  const auto advice_begin_ns=now(); require(madvise(source,page_size,discard ? MADV_DONTNEED : MADV_NORMAL)==0,"advise-prefix"); const auto advice_end_ns=now();
  const auto first_map_post=mapping_state(source,page_size),third_map_post=mapping_state(static_cast<char *>(source)+2*page_size,page_size);
  edge_maps(first_map_post,third_map_post);
  const auto first_post=page_state(source,page_size),third_post=page_state(static_cast<char *>(source)+2*page_size,page_size);
  require(!first_post.failed && first_post.resident==(discard ? 0U : 1U) && !third_post.failed && !third_post.resident,"discard-controls-prefix-residency");
  const auto post=info(old.writer); alive(post,old_view,2,3,1,2,0);
  require(post.pins==1 && post.fault_completed==1 && !post.copy_done && !post.outside_bad &&
          !std::memcmp(old_held.copied,post.copied,sizeof(post.copied)),"destination-still-blocked-after-advice");
  t=now(); require(ioctl(old.writer,RELEASE,wait_ms)==0,"release-old-with-hole"); const auto release_ioctl_ns=now()-t;
  t=now(); reader.join(); const auto join_ns=now()-t;
  require(copy_rc==0 && !copy_errno,"native-copy-completed");
  const auto old_done=info(old.writer);
  require(old_done.readers==partial && old_done.vmas==(partial ? 2U : 0U) && old_done.opens==(partial ? 3U : 1U) && old_done.closes==1 && old_done.faults>=2 &&
          old_done.fault_completed==old_done.faults && old_done.close_completed==1 && !old_done.pins && old_done.copy_done==1 &&
          old_done.unmap_done==1 && old_done.copy_length==length && old_done.copy_left>0 && old_done.copy_left<=length && old_done.nozero==nozero &&
          old_done.resume_valid==1 && old_done.resume_view==old_view && old_done.resume_magic==old_created.page_magic &&
          old_done.resume_readers==1 && old_done.resume_vmas==(partial ? 2U : 0U) && old_done.resume_closes==1 && old_done.resume_file_refs==(partial ? 3U : 1U) &&
          old_done.fault_result==1024 && !old_done.release_vmas && old_done.release_closes==(partial ? 0U : 1U),"old-callback-uses-original-pin");
  require(old_done.timer_readers==1 && old_done.timer_vmas==(partial ? 2U : 0U) && old_done.timer_closes==1 && old_done.timer_completed==1 &&
          old_done.timer_pins==1 && old_done.timer_file_refs==(partial ? 3U : 1U) && old_done.timer_unmap_done==1,"old-held-at-timer");
  require(old_done.fault_begin_ns<=old_done.unlock_ns && old_done.unlock_ns<=old_done.unmap_begin_ns &&
          old_done.unmap_begin_ns<=old_done.close_ns && old_done.close_ns<=old_done.unmap_end_ns &&
          old_done.unmap_end_ns<=old_done.delay_origin_ns && old_done.delay_origin_ns<old_done.wake_ns &&
          old_done.wake_ns<=old_done.fault_end_ns && (partial ? old_done.reader_release_ns==0 : old_done.fault_end_ns<=old_done.reader_release_ns),"old-native-order");
  require(old_done.copy_offset==offset && old_done.destination_mod8==offset && !old_done.outside_bad,"final-destination-bounds");
  require(old_done.page_faults[0]>=1 && old_done.page_faults[1]==1 && !old_done.page_faults[2] && old_done.faults==old_done.page_faults[0]+1,"old-fault-offset");
  errno=0; const int final_hole_rc=mincore(source,page_size*3,residency); const unsigned final_hole_errno=errno;
  require(final_hole_rc==-1 && final_hole_errno==ENOMEM,"final-hole");
  const auto first_done=page_state(source,page_size),third_done=page_state(static_cast<char *>(source)+2*page_size,page_size);
  require(partial ? (!first_done.failed && first_done.resident<=1 && !third_done.failed && !third_done.resident) :
          (first_done.failed && first_done.error==ENOMEM && third_done.failed && third_done.error==ENOMEM),"final-edge-state");
  const auto first_map_done=mapping_state(source,page_size),third_map_done=mapping_state(static_cast<char *>(source)+2*page_size,page_size);
  edge_maps(first_map_done,third_map_done);
  const auto verify_begin_ns=now();
  require(!check(source,old_view,0,old_created.page_magic,old_created.data_byte),"verified-page-header");
  const auto *prefix_source=static_cast<const volatile unsigned char *>(source)+page_size-prefix;
  unsigned verified_source_bad=0; for (unsigned j=0;j<prefix;j++) verified_source_bad+=prefix_source[j]!=old_created.data_byte;
  const auto verify_end_ns=now(); require(!verified_source_bad,"verified-source-bytes");
  const auto first_map_verified=mapping_state(source,page_size),third_map_verified=mapping_state(static_cast<char *>(source)+2*page_size,page_size);
  edge_maps(first_map_verified,third_map_verified);
  const auto first_verified=page_state(source,page_size),third_verified=page_state(static_cast<char *>(source)+2*page_size,page_size);
  require(!first_verified.failed && first_verified.resident==1 && !third_verified.failed && !third_verified.resident,"verified-edge-residency");
  const auto verified=info(old.writer); alive(verified,old_view,2,3,1,verified.faults,0);
  require(!verified.pins && verified.fault_completed==verified.faults && verified.faults>=old_done.faults && verified.copy_done==1 &&
          verified.page_faults[0]>=old_done.page_faults[0] && verified.page_faults[1]==1 && !verified.page_faults[2] && verified.faults==verified.page_faults[0]+1 &&
          !std::memcmp(old_done.copied,verified.copied,sizeof(verified.copied)),"verification-keeps-copy-result");
  t=now(); require(munmap(source,page_size*3)==0,"remaining-source-unmap"); const auto cleanup_ns=now()-t;
  const auto old_final=info(old.writer);
  require(!old_final.readers && !old_final.vmas && old_final.opens==old_final.closes && old_final.closes==(partial ? 3U : 1U) &&
          old_final.fault_completed==verified.faults && old_final.close_completed==verified.faults && !old_final.release_vmas &&
          old_final.release_closes==old_final.closes,"all-original-owners-released");
  require(munmap(reservation,page_size*9)==0,"reservation-release");
  require(close(old.writer)==0,"writers-close");
  Row row; row.add("index",index); row.add("partial",partial); row.add("discard",discard); row.add("old_view",old_view); row.add("task_view",3-old_view);
  row.add("nozero",nozero); row.add("prefix",prefix); row.add("length",length); row.add("wait_ms",wait_ms);
  row.add("offset",offset); row.add("destination_mod8",old_done.destination_mod8);
  row.add("erms",old_done.erms); row.add("fsrm",old_done.fsrm); row.add("mid_outside_bad",old_held.outside_bad); row.add("final_outside_bad",old_done.outside_bad);
  row.add("old_id",old_created.object_id); row.add("old_magic",old_created.page_magic); row.add("old_byte",old_created.data_byte);
  row.add("advice_begin_ns",advice_begin_ns); row.add("advice_end_ns",advice_end_ns); row.add("advice_ns",advice_end_ns-advice_begin_ns);
  row.add("verify_begin_ns",verify_begin_ns); row.add("verify_end_ns",verify_end_ns); row.add("verify_ns",verify_end_ns-verify_begin_ns);
  row.add("native_extra_first_faults",old_done.page_faults[0]-initial.page_faults[0]); row.add("verify_extra_first_faults",verified.page_faults[0]-old_done.page_faults[0]);
  row.add("initial_last_fault_flags",initial.last_fault_flags); row.add("initial_last_fault_ns",initial.last_fault_ns);
  row.add("post_last_fault_flags",post.last_fault_flags); row.add("post_last_fault_ns",post.last_fault_ns);
  row.add("done_last_fault_flags",old_done.last_fault_flags); row.add("done_last_fault_ns",old_done.last_fault_ns);
  row.add("verified_last_fault_flags",verified.last_fault_flags); row.add("verified_last_fault_ns",verified.last_fault_ns);
  row.add("verified_first_faults",verified.page_faults[0]); row.add("verified_fault_completed",verified.fault_completed);
  row.add("verified_source_bad",verified_source_bad); row.add("post_copy_done",post.copy_done); row.add("post_left",post.copy_left); row.add("post_outside_bad",post.outside_bad);
  mapping_fields(row,"first_map_mid",first_map_mid); mapping_fields(row,"third_map_mid",third_map_mid);
  mapping_fields(row,"first_map_post",first_map_post); mapping_fields(row,"third_map_post",third_map_post);
  mapping_fields(row,"first_map_done",first_map_done); mapping_fields(row,"third_map_done",third_map_done);
  mapping_fields(row,"first_map_verified",first_map_verified); mapping_fields(row,"third_map_verified",third_map_verified);
  page_fields(row,"first_post",first_post); page_fields(row,"third_post",third_post); page_fields(row,"first_verified",first_verified); page_fields(row,"third_verified",third_verified);
  row.state("advised_held",post); row.state("verified",verified); buffer(row,"post",post);
  row.state("initial",initial); row.state("unmapped",unmapped); row.state("old_held",old_held);
  page_fields(row,"first_mid",first_mid); page_fields(row,"third_mid",third_mid); page_fields(row,"first_done",first_done); page_fields(row,"third_done",third_done);
  row.add("hole_failed",unsigned(hole_rc==-1)); row.add("hole_errno",hole_errno);
  row.add("final_hole_failed",unsigned(final_hole_rc==-1)); row.add("final_hole_errno",final_hole_errno);
  row.add("unmap_ioctl_ns",unmap_ioctl_ns); row.add("release_ioctl_ns",release_ioctl_ns); row.add("join_ns",join_ns);
  row.add("copy_ioctl_failed",unsigned(copy_rc==-1)); row.add("copy_ioctl_errno",copy_errno);
  row.add("copy_left",old_done.copy_left); row.add("reported_copied",length-old_done.copy_left); row.add("copy_ns",copy_ns);
  row.add("mid_length",old_held.copy_length); row.add("mid_left",old_held.copy_left);
  row.add("mid_original_prefix",count(old_held.copied,0,prefix,old_created.data_byte));
  row.add("mid_zero_count",count(old_held.copied,0,length,0)); row.add("mid_sentinel_count",count(old_held.copied,0,length,0xee));
  row.add("final_original_prefix",count(old_done.copied,0,prefix,old_created.data_byte));
  row.add("final_zero_count",count(old_done.copied,0,length,0)); row.add("final_sentinel_count",count(old_done.copied,0,length,0xee));
  row.add("original_past_progress",count(old_done.copied,length-old_done.copy_left,length,old_created.data_byte));
  unsigned original_zeroed=0,changed=0;
  for (unsigned j=0;j<length;j++) { original_zeroed+=old_held.copied[j]==old_created.data_byte && old_done.copied[j]==0; changed+=old_held.copied[j]!=old_done.copied[j]; }
  row.add("original_zeroed",original_zeroed); row.add("changed_bytes",changed);
  row.add("final_tail_sentinels",count(old_done.copied,length,96,0xee)); buffer(row,"mid",old_held); buffer(row,"final",old_done);
  row.state("old_done",old_done); row.state("old_final",old_final);
  row.add("cleanup_ns",cleanup_ns); row.add("final_close_ns",old_final.close_ns); row.add("final_reader_release_ns",old_final.reader_release_ns);
  row.add("final_close_completed",old_final.close_completed); row.add("final_release_vmas",old_final.release_vmas); row.add("final_release_closes",old_final.release_closes);
  row.add("old_gated",old_done.gated); row.add("old_gate_page",old_done.gate_page); row.add("old_fault_flags",old_done.fault_flags);
  row.add("old_fault_completed",old_done.fault_completed); row.add("old_close_completed",old_done.close_completed); row.add("old_pins",old_done.pins); row.add("old_fault_result",old_done.fault_result);
  row.add("timer_readers",old_done.timer_readers); row.add("timer_vmas",old_done.timer_vmas); row.add("timer_closes",old_done.timer_closes); row.add("timer_completed",old_done.timer_completed);
  row.add("timer_pins",old_done.timer_pins); row.add("timer_file_refs",old_done.timer_file_refs); row.add("timer_unmap_done",old_done.timer_unmap_done);
  row.add("resume_view",old_done.resume_view); row.add("resume_magic",old_done.resume_magic); row.add("resume_valid",old_done.resume_valid);
  row.add("resume_readers",old_done.resume_readers); row.add("resume_vmas",old_done.resume_vmas); row.add("resume_closes",old_done.resume_closes); row.add("resume_file_refs",old_done.resume_file_refs);
  row.add("fault_begin_ns",old_done.fault_begin_ns); row.add("unlock_ns",old_done.unlock_ns); row.add("unmap_begin_ns",old_done.unmap_begin_ns); row.add("close_ns",old_done.close_ns); row.add("unmap_end_ns",old_done.unmap_end_ns);
  row.add("delay_origin_ns",old_done.delay_origin_ns); row.add("wake_ns",old_done.wake_ns); row.add("fault_end_ns",old_done.fault_end_ns); row.add("old_reader_release_ns",old_done.reader_release_ns);
  row.add("unmap_body_ns",old_done.unmap_end_ns-old_done.unmap_begin_ns); row.add("wake_delay_ns",old_done.wake_ns-old_done.delay_origin_ns); row.add("fault_wait_ns",old_done.fault_end_ns-old_done.fault_begin_ns);
  row.add("old_release_vmas",old_done.release_vmas); row.add("old_release_closes",old_done.release_closes);
  row.add("old_copy_done",old_done.copy_done); row.add("old_unmap_done",old_done.unmap_done);
  row.add("old_first_faults",old_done.page_faults[0]); row.add("old_second_faults",old_done.page_faults[1]); row.add("old_third_faults",old_done.page_faults[2]);
  std::printf("%s\n",row.text.c_str());
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
