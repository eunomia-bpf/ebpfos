#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <cerrno>
#include <ctime>
#include <fcntl.h>
#include <poll.h>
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

struct Received {
 int fd[2]={-1,-1}, fd_flags[2]={-1,-1}; unsigned views[2]{}, flags=0, truncated=0, count=0;
 int64_t bytes=0; uint64_t elapsed=0;
};
static Received receive(int socket,char tag,unsigned first,unsigned count,bool peek) {
 char byte=0; alignas(cmsghdr) char ancillary[CMSG_SPACE(2*sizeof(int))]{};
 iovec bytes{&byte,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
 message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary);
 Received result; const auto start=now();
 result.bytes=recvmsg(socket,&message,MSG_CMSG_CLOEXEC|(peek ? MSG_PEEK : 0)); result.elapsed=now()-start;
 result.flags=message.msg_flags; result.truncated=bool(result.flags&MSG_CTRUNC);
 require(result.bytes==1 && byte==tag && result.truncated==unsigned(count<2),"received-tag-flags");
 auto *cmsg=CMSG_FIRSTHDR(&message);
 if (count) {
  require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
          cmsg->cmsg_len==CMSG_LEN(count*sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-prefix");
  result.count=(cmsg->cmsg_len-CMSG_LEN(0))/sizeof(int);
  std::memcpy(result.fd,CMSG_DATA(cmsg),result.count*sizeof(int));
 } else require(!cmsg,"no-installed-fds");
 require(result.count==count,"installed-count");
 for (unsigned i=0;i<count;i++) {
  result.fd_flags[i]=fcntl(result.fd[i],F_GETFD); result.views[i]=info(result.fd[i]).view;
  require(result.fd_flags[i]==FD_CLOEXEC && result.views[i]==(i ? 3-first : first),"original-layout");
 }
 return result;
}
static void idle_alive(const Info &i) {
 require(i.readers==1 && !i.entries && !i.active && !i.queued && !i.waiters && !i.registered && !i.interrupts,"idle-reader-alive");
}

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmpartialpeek",O_RDWR); require(control>=0,"open-control");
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
  for (const auto &object: objects) idle_alive(info(object.writer));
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
  const auto peek=receive(sockets[1],tag,first,slots,true);
  require(setrlimit(RLIMIT_NOFILE,&saved)==0,"restore-limit");
  for (unsigned i=slots;i<filled;i++) require(close(fillers[i])==0,"filler-close");
  pollfd poller{sockets[1],POLLIN,0};
  const unsigned peek_readable=poll(&poller,1,0)==1 && (poller.revents&POLLIN);
  require(peek_readable,"peek-preserves-datagram");
  const Info after_peek[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: after_peek) idle_alive(i);
  uint64_t peek_close_ns=0;
  if (slots) {
   const auto start=now();
   for (unsigned i=0;i<slots;i++) require(close(peek.fd[i])==0,"peek-copy-close");
   peek_close_ns=now()-start;
  }
  const Info after_peek_close[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: after_peek_close) idle_alive(i);
  const auto hold_start=now(); require(usleep(30000)==0,"hold-queue"); const auto hold_ns=now()-hold_start;
  const Info held[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: held) idle_alive(i);
  const auto consumed=receive(sockets[1],tag,first,2,false);
  char empty; errno=0; require(recv(sockets[1],&empty,1,MSG_DONTWAIT)==-1,"message-still-queued");
  const int empty_errno=errno; require(empty_errno==EAGAIN,"queue-empty");
  const Info after_consume[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: after_consume) idle_alive(i);
  int64_t data_bytes[2]{}; unsigned data_bad[2]{}; uint64_t read_ns[2]{};
  for (unsigned i=0;i<2;i++) {
   char expected[32],data[32];
   for (unsigned j=0;j<32;j++) expected[j]=char((index*17+i*53+j)%201);
   require(write(objects[i].writer,expected,32)==32,"write-consumed-object");
   const auto start=now(); data_bytes[i]=read(consumed.fd[i],data,32); read_ns[i]=now()-start;
   data_bad[i]=data_bytes[i]!=32 || std::memcmp(data,expected,data_bytes[i]==32 ? 32 : 0);
   require(data_bytes[i]==32 && !data_bad[i],"consumed-payload");
  }
  auto close_start=now(); require(close(consumed.fd[0])==0,"first-consumed-close");
  const auto close_first_ns=now()-close_start;
  const Info after_first[2]={info(objects[0].writer),info(objects[1].writer)};
  require(!after_first[0].readers && after_first[1].readers==1,"independent-file-release");
  close_start=now(); require(close(consumed.fd[1])==0,"second-consumed-close");
  const auto close_second_ns=now()-close_start;
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && !final[i].waiters && !final[i].registered &&
           !final[i].active && !final[i].interrupts && final[i].entries==1 &&
           !final[i].release_waiters && !final[i].release_registered && !final[i].release_active,"final-release-clean");
   require(close(objects[i].writer)==0,"writer-close");
  }
  require(close(sockets[1])==0,"receiver-close");
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u task_view=%u free_slots=%u soft_limit=32 fill_errno=%d filler_count=%u ancillary_capacity=%zu peek_bytes=%lld peek_msg_flags=%u peek_truncated=%u peek_count=%u peek_first_fd=%d peek_second_fd=%d peek_first_flags=%d peek_second_flags=%d peek_first_view=%u peek_second_view=%u peek_ns=%llu peek_readable=%u after_peek_first_readers=%u after_peek_second_readers=%u peek_close_ns=%llu after_peek_close_first_readers=%u after_peek_close_second_readers=%u hold_ns=%llu held_first_readers=%u held_second_readers=%u consume_bytes=%lld consume_msg_flags=%u consume_truncated=%u consume_count=%u consume_first_fd=%d consume_second_fd=%d consume_first_flags=%d consume_second_flags=%d consume_first_view=%u consume_second_view=%u consume_ns=%llu empty_errno=%d after_consume_first_readers=%u after_consume_second_readers=%u data_first_bytes=%lld data_second_bytes=%lld data_first_bad=%u data_second_bad=%u read_first_ns=%llu read_second_ns=%llu close_first_ns=%llu after_first_close_first_readers=%u after_first_close_second_readers=%u close_second_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,3-first,slots,fill_errno,filled,sizeof(ancillary),(long long)peek.bytes,peek.flags,peek.truncated,
   peek.count,peek.fd[0],peek.fd[1],peek.fd_flags[0],peek.fd_flags[1],peek.views[0],peek.views[1],
   (unsigned long long)peek.elapsed,peek_readable,after_peek[0].readers,after_peek[1].readers,
   (unsigned long long)peek_close_ns,after_peek_close[0].readers,after_peek_close[1].readers,
   (unsigned long long)hold_ns,held[0].readers,held[1].readers,(long long)consumed.bytes,consumed.flags,
   consumed.truncated,consumed.count,consumed.fd[0],consumed.fd[1],consumed.fd_flags[0],consumed.fd_flags[1],
   consumed.views[0],consumed.views[1],(unsigned long long)consumed.elapsed,empty_errno,
   after_consume[0].readers,after_consume[1].readers,(long long)data_bytes[0],(long long)data_bytes[1],data_bad[0],data_bad[1],
   (unsigned long long)read_ns[0],(unsigned long long)read_ns[1],(unsigned long long)close_first_ns,
   after_first[0].readers,after_first[1].readers,(unsigned long long)close_second_ns,
   final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
