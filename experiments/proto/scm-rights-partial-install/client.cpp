#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <unistd.h>

constexpr unsigned CREATE=0x701, INFO=0x702;
struct Pair { int reader, writer; };
struct Info {
 uint32_t view, queued, writers, waiters, registered, entries, interrupts;
 int32_t last_interrupt;
 uint32_t readers, active, release_waiters, release_registered, release_active;
};
static uint64_t now() {
 timespec t{}; clock_gettime(CLOCK_MONOTONIC,&t);
 return uint64_t(t.tv_sec)*1000000000ULL+uint64_t(t.tv_nsec);
}
[[noreturn]] static void fail(const char *stage) {
 std::printf("PX1_FAIL stage=%s errno=%d\n",stage,errno); std::exit(1);
}
static void require(bool ok,const char *stage) { if (!ok) fail(stage); }
static void view(unsigned v) { require(prctl(PR_SET_NAME,v==1 ? "px1-a" : "px1-b")==0,"set-view"); }
static Info info(int fd) { Info i{}; require(ioctl(fd,INFO,&i)==0,"info"); return i; }

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmpartialpipe",O_RDWR); require(control>=0,"open-control");
 rlimit saved{}; require(getrlimit(RLIMIT_NOFILE,&saved)==0 && saved.rlim_max>=32,"get-limit");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned slots=0;slots<=2;slots++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  Pair objects[2]{};
  for (unsigned i=0;i<2;i++) { view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create"); }
  int sockets[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets)==0,"socketpair");
  char tag=char(index); alignas(cmsghdr) char ancillary[CMSG_SPACE(2*sizeof(int))]{};
  iovec bytes{&tag,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
  message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary);
  auto *cmsg=CMSG_FIRSTHDR(&message); require(cmsg,"send-cmsg");
  cmsg->cmsg_level=SOL_SOCKET; cmsg->cmsg_type=SCM_RIGHTS; cmsg->cmsg_len=CMSG_LEN(2*sizeof(int));
  const int originals[]={objects[0].reader,objects[1].reader};
  std::memcpy(CMSG_DATA(cmsg),originals,sizeof(originals)); require(sendmsg(sockets[0],&message,0)==1,"sendmsg");
  for (auto fd: originals) {
   require(close(fd)==0,"source-close"); errno=0;
   require(fcntl(fd,F_GETFD)==-1 && errno==EBADF,"closed-source-fd");
  }
  require(close(sockets[0])==0,"sender-close"); view(3-first);
  for (const auto &object: objects) require(info(object.writer).readers==1 && !info(object.writer).entries,"queued-file-alive");

  // Fill every slot below the temporary soft limit, then free exactly slots
  // entries from that filler list. Never close a reused filler number twice.
  rlimit limited=saved; limited.rlim_cur=32;
  require(setrlimit(RLIMIT_NOFILE,&limited)==0,"lower-limit");
  int fillers[32]; unsigned filled=0;
  for (;;) {
   const int fd=open("/dev/null",O_RDONLY|O_CLOEXEC);
   if (fd<0) { require(errno==EMFILE,"fill-limit"); break; }
   require(filled<32,"filler-capacity"); fillers[filled++]=fd;
  }
  const int fill_errno=errno; require(filled>=2,"enough-fillers");
  for (unsigned i=0;i<slots;i++) { require(close(fillers[i])==0,"free-slot"); fillers[i]=-1; }
  char byte=0; bytes.iov_base=&byte; std::memset(ancillary,0,sizeof(ancillary));
  message.msg_controllen=sizeof(ancillary); message.msg_flags=0;
  const auto receive_start=now(); const auto received=recvmsg(sockets[1],&message,MSG_CMSG_CLOEXEC);
  const auto receive_ns=now()-receive_start;
  require(setrlimit(RLIMIT_NOFILE,&saved)==0,"restore-limit");
  const unsigned truncated=bool(message.msg_flags&MSG_CTRUNC);
  require(received==1 && byte==tag && truncated==unsigned(slots<2),"received-tag-flags");
  int installed[2]={-1,-1}, flags[2]={-1,-1}; unsigned installed_views[2]{}, count=0;
  cmsg=CMSG_FIRSTHDR(&message);
  if (slots) {
   require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
           cmsg->cmsg_len==CMSG_LEN(slots*sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-prefix");
   count=(cmsg->cmsg_len-CMSG_LEN(0))/sizeof(int);
   std::memcpy(installed,CMSG_DATA(cmsg),count*sizeof(int));
  } else require(!cmsg,"no-installed-fds");
  require(count==slots,"installed-count");
  for (unsigned i=slots;i<filled;i++) require(close(fillers[i])==0,"filler-close");
  char empty; errno=0; require(recv(sockets[1],&empty,1,MSG_DONTWAIT)==-1,"message-still-queued");
  const int empty_errno=errno; require(empty_errno==EAGAIN,"queue-empty");
  const Info after[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) require(after[i].readers==unsigned(i<count) && !after[i].entries && !after[i].active,"prefix-owners");

  int64_t data_bytes[2]{}; unsigned data_bad[2]{}; uint64_t read_ns[2]{}, close_ns[2]{};
  for (unsigned i=0;i<count;i++) {
   flags[i]=fcntl(installed[i],F_GETFD); installed_views[i]=info(installed[i]).view;
   require(flags[i]==FD_CLOEXEC && installed_views[i]==(i ? 3-first : first),"original-layout");
   char expected[32],data[32];
   for (unsigned j=0;j<32;j++) expected[j]=char((index*17+i*53+j)%201);
   require(write(objects[i].writer,expected,32)==32,"write-installed-object");
   const auto start=now(); data_bytes[i]=read(installed[i],data,32); read_ns[i]=now()-start;
   data_bad[i]=data_bytes[i]!=32 || std::memcmp(data,expected,data_bytes[i]==32 ? 32 : 0);
   require(data_bytes[i]==32 && !data_bad[i],"prefix-payload");
  }
  uint64_t hold_ns=0; unsigned held[2]{};
  if (count) {
   const auto start=now(); require(usleep(30000)==0,"hold-installed-prefix"); hold_ns=now()-start;
   for (unsigned i=0;i<2;i++) held[i]=info(objects[i].writer).readers;
   require(held[0]==1 && held[1]==unsigned(count==2),"retained-prefix");
   for (unsigned i=0;i<count;i++) {
    const auto start_close=now(); require(close(installed[i])==0,"installed-close"); close_ns[i]=now()-start_close;
   }
  }
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && !final[i].waiters && !final[i].registered &&
           !final[i].active && !final[i].interrupts && final[i].entries==unsigned(i<count) &&
           !final[i].release_waiters && !final[i].release_registered && !final[i].release_active,"final-release-clean");
   require(close(objects[i].writer)==0,"writer-close");
  }
  require(close(sockets[1])==0,"receiver-close");
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u task_view=%u free_slots=%u soft_limit=32 fill_errno=%d filler_count=%u ancillary_capacity=%zu received_bytes=%lld msg_flags=%u truncated=%u installed_count=%u first_fd=%d second_fd=%d first_flags=%d second_flags=%d installed_first_view=%u installed_second_view=%u receive_ns=%llu empty_errno=%d after_first_readers=%u after_second_readers=%u after_first_entries=%u after_second_entries=%u data_first_bytes=%lld data_second_bytes=%lld data_first_bad=%u data_second_bad=%u read_first_ns=%llu read_second_ns=%llu hold_ns=%llu held_first_readers=%u held_second_readers=%u close_first_ns=%llu close_second_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,3-first,slots,fill_errno,filled,sizeof(ancillary),(long long)received,
   message.msg_flags,truncated,count,installed[0],installed[1],flags[0],flags[1],installed_views[0],installed_views[1],
   (unsigned long long)receive_ns,empty_errno,after[0].readers,after[1].readers,after[0].entries,after[1].entries,
   (long long)data_bytes[0],(long long)data_bytes[1],data_bad[0],data_bad[1],(unsigned long long)read_ns[0],
   (unsigned long long)read_ns[1],(unsigned long long)hold_ns,held[0],held[1],(unsigned long long)close_ns[0],
   (unsigned long long)close_ns[1],final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
