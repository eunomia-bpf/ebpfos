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

static unsigned poll_events(int fd) {
 pollfd p{fd,POLLIN,0}; require(poll(&p,1,0)>=0,"poll"); return p.revents;
}
static void idle_alive(const Info &i) {
 require(i.readers==1 && !i.entries && !i.active && !i.queued && !i.waiters && !i.registered && !i.interrupts,"idle-reader-alive");
}

static void send_files(int socket,char tag,const int *fds,unsigned count) {
 alignas(cmsghdr) char ancillary[CMSG_SPACE(2*sizeof(int))]{};
 iovec bytes{&tag,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
 message.msg_control=ancillary; message.msg_controllen=CMSG_SPACE(count*sizeof(int));
 auto *cmsg=CMSG_FIRSTHDR(&message); require(cmsg,"send-cmsg");
 cmsg->cmsg_level=SOL_SOCKET; cmsg->cmsg_type=SCM_RIGHTS; cmsg->cmsg_len=CMSG_LEN(count*sizeof(int));
 std::memcpy(CMSG_DATA(cmsg),fds,count*sizeof(int)); require(sendmsg(socket,&message,0)==1,"sendmsg");
}
struct Received {
 int fd[2]={-1,-1}, fd_flags[2]={-1,-1}; unsigned flags=0,truncated=0,count=0;
 int64_t bytes=-1; uint64_t elapsed=0;
};
static Received receive(int socket,char tag,unsigned count,bool space) {
 char byte=0; alignas(cmsghdr) char ancillary[CMSG_SPACE(2*sizeof(int))]{};
 iovec bytes{&byte,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
 if (space) { message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary); }
 Received result; const auto start=now();
 result.bytes=recvmsg(socket,&message,MSG_CMSG_CLOEXEC|MSG_DONTWAIT); result.elapsed=now()-start;
 result.flags=message.msg_flags; result.truncated=bool(result.flags&MSG_CTRUNC);
 require(result.bytes==1 && byte==tag && result.truncated==unsigned(!space),"received-tag-flags");
 auto *cmsg=CMSG_FIRSTHDR(&message);
 if (space) {
  require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
          cmsg->cmsg_len==CMSG_LEN(count*sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-rights");
  result.count=(cmsg->cmsg_len-CMSG_LEN(0))/sizeof(int);
  std::memcpy(result.fd,CMSG_DATA(cmsg),result.count*sizeof(int));
  for (unsigned i=0;i<result.count;i++) {
   result.fd_flags[i]=fcntl(result.fd[i],F_GETFD);
   require(result.fd_flags[i]==FD_CLOEXEC,"received-cloexec");
  }
 } else require(!cmsg,"no-installed-fds");
 return result;
}

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmnested",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned action=0;action<4;action++)
 for (unsigned repeat=0;repeat<4;repeat++,index++) {
  Pair objects[2]{};
  for (unsigned i=0;i<2;i++) { view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create"); }
  int inner[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,inner)==0,"inner-socketpair");
  const char inner_tag=char(index),outer_tag=char(index+64);
  const int readers[]={objects[0].reader,objects[1].reader}; send_files(inner[0],inner_tag,readers,2);
  for (auto fd: readers) {
   require(close(fd)==0,"source-reader-close"); errno=0;
   require(fcntl(fd,F_GETFD)==-1 && errno==EBADF,"closed-reader-ebadf");
  }
  require(close(inner[0])==0,"inner-sender-close");
  int outer[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,outer)==0,"outer-socketpair");
  send_files(outer[0],outer_tag,&inner[1],1);
  require(close(inner[1])==0,"source-receiver-close"); errno=0;
  require(fcntl(inner[1],F_GETFD)==-1,"source-receiver-still-installed");
  const int source_errno=errno; require(source_errno==EBADF,"source-receiver-ebadf");
  require(close(outer[0])==0,"outer-sender-close"); view(3-first);
  const Info initial[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: initial) idle_alive(i);
  const unsigned outer_readable=poll_events(outer[1]); require(outer_readable&POLLIN,"outer-message-queued");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-nested-queue"); const auto hold_ns=now()-hold_start;
  const Info held[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: held) idle_alive(i);
  Received recovered,received_readers; uint64_t outer_ns=0,socket_close_ns=0;
  int outer_empty_errno=0,type=0; unsigned inner_readable=0,reader_views[2]{};
  if (action==2) {
   const auto start=now(); require(close(outer[1])==0,"discard-outer-queue"); outer_ns=now()-start;
  } else {
   recovered=receive(outer[1],outer_tag,1,action!=1); outer_ns=recovered.elapsed;
   char byte; errno=0; require(recv(outer[1],&byte,1,MSG_DONTWAIT)==-1,"outer-message-still-queued");
   outer_empty_errno=errno; require(outer_empty_errno==EAGAIN,"outer-queue-empty");
   require(close(outer[1])==0,"empty-outer-close");
  }
  const Info after_outer[2]={info(objects[0].writer),info(objects[1].writer)};
  if (action==0 || action==3) {
   for (const auto &i: after_outer) idle_alive(i);
   socklen_t size=sizeof(type);
   require(getsockopt(recovered.fd[0],SOL_SOCKET,SO_TYPE,&type,&size)==0 && type==SOCK_DGRAM,"recovered-socket-type");
   inner_readable=poll_events(recovered.fd[0]); require(inner_readable&POLLIN,"inner-message-preserved");
   if (!action) {
    received_readers=receive(recovered.fd[0],inner_tag,2,true);
    for (unsigned i=0;i<2;i++) {
     reader_views[i]=info(received_readers.fd[i]).view;
     require(reader_views[i]==(i ? 3-first : first),"original-reader-layout");
    }
   }
   const auto start=now(); require(close(recovered.fd[0])==0,"recovered-inner-close"); socket_close_ns=now()-start;
  }
  int64_t data_bytes[2]{}; unsigned data_bad[2]{}; uint64_t read_ns[2]{},close_ns[2]{};
  if (!action) {
   for (unsigned i=0;i<2;i++) {
    idle_alive(info(objects[i].writer));
    char expected[32],data[32];
    for (unsigned j=0;j<32;j++) expected[j]=char((index*17+i*53+j)%201);
    require(write(objects[i].writer,expected,32)==32,"write-recovered-object");
    const auto start=now(); data_bytes[i]=read(received_readers.fd[i],data,32); read_ns[i]=now()-start;
    data_bad[i]=data_bytes[i]!=32 || std::memcmp(data,expected,data_bytes[i]==32 ? 32 : 0);
    require(data_bytes[i]==32 && !data_bad[i],"recovered-payload");
    const auto start_close=now(); require(close(received_readers.fd[i])==0,"recovered-reader-close"); close_ns[i]=now()-start_close;
   }
  }
  // Record whether final releases are already visible after disposal, and
  // bound observation of deferred release without treating close as a proof.
  const Info release_initial[2]={info(objects[0].writer),info(objects[1].writer)};
  const auto release_start=now(); unsigned release_polls=0;
  Info final[2]={release_initial[0],release_initial[1]};
  while (final[0].readers || final[1].readers) {
   require(now()-release_start<1000000000ULL,"reader-release-timeout");
   require(usleep(100)==0,"wait-release"); release_polls++;
   for (unsigned i=0;i<2;i++) final[i]=info(objects[i].writer);
  }
  const auto release_observed_ns=now()-release_start;
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && !final[i].waiters && !final[i].registered &&
           !final[i].active && !final[i].interrupts && final[i].entries==unsigned(!action) &&
           !final[i].release_waiters && !final[i].release_registered && !final[i].release_active,"final-release-clean");
   require(close(objects[i].writer)==0,"writer-close");
  }
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u task_view=%u action=%u source_receiver_fd=%d source_errno=%d initial_first_readers=%u initial_second_readers=%u outer_readable=%u hold_ns=%llu held_first_readers=%u held_second_readers=%u outer_bytes=%lld outer_msg_flags=%u outer_truncated=%u outer_count=%u outer_fd=%d outer_fd_flags=%d outer_ns=%llu outer_empty_errno=%d socket_type=%d inner_readable=%u after_outer_first_readers=%u after_outer_second_readers=%u inner_bytes=%lld inner_msg_flags=%u inner_truncated=%u inner_count=%u inner_first_fd=%d inner_second_fd=%d inner_first_flags=%d inner_second_flags=%d inner_first_view=%u inner_second_view=%u inner_ns=%llu socket_close_ns=%llu initial_release_first_readers=%u initial_release_second_readers=%u release_poll_count=%u release_observed_ns=%llu data_first_bytes=%lld data_second_bytes=%lld data_first_bad=%u data_second_bad=%u read_first_ns=%llu read_second_ns=%llu close_first_ns=%llu close_second_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,3-first,action,inner[1],source_errno,initial[0].readers,initial[1].readers,
   outer_readable,(unsigned long long)hold_ns,held[0].readers,held[1].readers,(long long)recovered.bytes,
   recovered.flags,recovered.truncated,recovered.count,recovered.fd[0],recovered.fd_flags[0],(unsigned long long)outer_ns,
   outer_empty_errno,type,inner_readable,after_outer[0].readers,after_outer[1].readers,(long long)received_readers.bytes,
   received_readers.flags,received_readers.truncated,received_readers.count,received_readers.fd[0],received_readers.fd[1],
   received_readers.fd_flags[0],received_readers.fd_flags[1],reader_views[0],reader_views[1],(unsigned long long)received_readers.elapsed,
   (unsigned long long)socket_close_ns,release_initial[0].readers,release_initial[1].readers,release_polls,
   (unsigned long long)release_observed_ns,(long long)data_bytes[0],(long long)data_bytes[1],data_bad[0],data_bad[1],
   (unsigned long long)read_ns[0],(unsigned long long)read_ns[1],(unsigned long long)close_ns[0],(unsigned long long)close_ns[1],
   final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
