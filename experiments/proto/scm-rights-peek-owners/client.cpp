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
struct Received {
 int fd=-1, fd_flags=-1; uint32_t view=0, flags=0, truncated=0, readers=0, readable=0;
 int64_t bytes=0; uint64_t elapsed=0;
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
static bool readable(int fd) {
 pollfd p{fd,POLLIN,0}; return poll(&p,1,0)==1 && (p.revents&POLLIN);
}
static Received receive(int socket,int writer,unsigned creator,char tag,bool space,bool peek) {
 char byte=0; alignas(cmsghdr) char ancillary[CMSG_SPACE(sizeof(int))]{};
 iovec bytes{&byte,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
 if (space) { message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary); }
 Received result; const auto start=now();
 result.bytes=recvmsg(socket,&message,MSG_CMSG_CLOEXEC|(peek ? MSG_PEEK : 0)); result.elapsed=now()-start;
 result.flags=message.msg_flags; result.truncated=bool(result.flags & MSG_CTRUNC);
 require(result.bytes==1 && byte==tag && result.truncated==unsigned(!space),"received-tag-flags");
 auto *cmsg=CMSG_FIRSTHDR(&message);
 if (space) {
  require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
          cmsg->cmsg_len==CMSG_LEN(sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-rights");
  std::memcpy(&result.fd,CMSG_DATA(cmsg),sizeof(int)); require(result.fd>=0,"received-fd");
  result.fd_flags=fcntl(result.fd,F_GETFD); result.view=info(result.fd).view;
  require(result.fd_flags==FD_CLOEXEC && result.view==creator,"received-old-method");
 } else require(!cmsg,"no-ancillary-fd");
 result.readers=info(writer).readers; result.readable=readable(socket); return result;
}

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmpeekpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned action=0;action<3;action++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  const bool install=action<2;
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create");
  int sockets[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets)==0,"socketpair");
  char tag=char(index); alignas(cmsghdr) char ancillary[CMSG_SPACE(sizeof(int))]{};
  iovec bytes{&tag,1}; msghdr message{}; message.msg_iov=&bytes; message.msg_iovlen=1;
  message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary);
  auto *cmsg=CMSG_FIRSTHDR(&message); require(cmsg,"send-cmsg");
  cmsg->cmsg_level=SOL_SOCKET; cmsg->cmsg_type=SCM_RIGHTS; cmsg->cmsg_len=CMSG_LEN(sizeof(int));
  std::memcpy(CMSG_DATA(cmsg),&object.reader,sizeof(int)); require(sendmsg(sockets[0],&message,0)==1,"sendmsg");
  const auto close_start=now(); require(close(object.reader)==0,"source-close");
  errno=0; require(fcntl(object.reader,F_GETFD)==-1,"source-fd-still-installed"); const int source_errno=errno;
  require(source_errno==EBADF && close(sockets[0])==0,"source-and-sender-close");
  view(3-creator); const auto initial=info(object.writer);
  require(initial.readers==1 && readable(sockets[1]) && !initial.entries,"queued-file-alive");
  const auto first=receive(sockets[1],object.writer,creator,tag,install,true);
  const auto second=receive(sockets[1],object.writer,creator,tag,install,true);
  require(first.readers==1 && second.readers==1 && first.readable && second.readable &&
          (!install || first.fd!=second.fd),"two-peeks-retain-message");
  Received consumed; int empty_errno=0; const auto discard_start=now();
  if (action==1) {
   consumed=receive(sockets[1],object.writer,creator,tag,false,false);
   require(!consumed.readable && consumed.readers==1,"consume-leaves-peek-owners");
   char byte; errno=0; require(recv(sockets[1],&byte,1,MSG_DONTWAIT)==-1,"message-still-queued");
   empty_errno=errno; require(empty_errno==EAGAIN,"queue-empty-eagain");
  } else require(close(sockets[1])==0,"discard-receiving-queue");
  const auto discard_ns=now()-discard_start; const auto after_queue=info(object.writer);
  require(after_queue.readers==unsigned(install) && !after_queue.entries && !after_queue.active &&
          !after_queue.waiters && !after_queue.registered && !after_queue.interrupts,"queue-owner-removed");
  int64_t data_bytes[2]{}; unsigned data_bad[2]{}; uint64_t read_ns[2]{};
  uint64_t first_close_ns=0,last_close_ns=0,hold_ns=0; unsigned after_first_readers=0,held_readers=0;
  if (install) {
   char expected[2][32],data[32];
   for (unsigned i=0;i<2;i++) for (unsigned j=0;j<32;j++) expected[i][j]=char((index*17+i*53+j)%201);
   for (unsigned i=0;i<2;i++) require(write(object.writer,expected[i],32)==32,"prefill-object");
   const int fds[]={first.fd,second.fd};
   for (unsigned i=0;i<2;i++) {
    const auto start=now(); data_bytes[i]=read(fds[i],data,32); read_ns[i]=now()-start;
    data_bad[i]=data_bytes[i]!=32 || std::memcmp(data,expected[i],data_bytes[i]==32 ? 32 : 0);
    require(data_bytes[i]==32 && !data_bad[i],"peek-fd-shared-object-payload");
   }
   const auto first_close=now(); require(close(first.fd)==0,"first-peek-fd-close"); first_close_ns=now()-first_close;
   const auto after_first=info(object.writer); after_first_readers=after_first.readers;
   require(after_first_readers==1 && after_first.entries==2 && !after_first.active &&
           !after_first.waiters && !after_first.registered,"last-peek-fd-retains-file");
   const auto hold_start=now(); require(usleep(30000)==0,"hold-last-peek-fd"); hold_ns=now()-hold_start;
   held_readers=info(object.writer).readers; require(held_readers==1,"held-last-reader");
   const auto last_close=now(); require(close(second.fd)==0,"last-peek-fd-close"); last_close_ns=now()-last_close;
  }
  const auto released=info(object.writer); const auto lifetime_ns=now()-close_start;
  require(!released.readers && !released.active && !released.waiters && !released.registered &&
          !released.interrupts && !released.queued && released.entries==2*unsigned(install) &&
          !released.release_waiters && !released.release_registered && !released.release_active,"final-release-clean");
  if (action==1) require(close(sockets[1])==0,"empty-receiver-close");
  require(close(object.writer)==0,"writer-close");
  std::printf("PX1_ROW index=%u object_view=%u action=%u task_view=%u source_errno=%d initial_readers=%u first_fd=%d first_fd_flags=%d first_view=%u first_bytes=%lld first_msg_flags=%u first_truncated=%u first_readers=%u first_readable=%u first_peek_ns=%llu second_fd=%d second_fd_flags=%d second_view=%u second_bytes=%lld second_msg_flags=%u second_truncated=%u second_readers=%u second_readable=%u second_peek_ns=%llu consumed_bytes=%lld consumed_truncated=%u consumed_readable=%u empty_errno=%d discard_ns=%llu after_queue_readers=%u after_queue_entries=%u after_queue_active=%u data_first_bytes=%lld data_second_bytes=%lld data_first_bad=%u data_second_bad=%u read_first_ns=%llu read_second_ns=%llu first_close_ns=%llu after_first_readers=%u hold_ns=%llu held_readers=%u last_close_ns=%llu close_to_release_observed_ns=%llu final_readers=%u final_entries=%u final_interrupts=%u release_waiters=%u release_registered=%u release_active=%u\n",
   index,creator,action,3-creator,source_errno,initial.readers,first.fd,first.fd_flags,first.view,(long long)first.bytes,
   first.flags,first.truncated,first.readers,first.readable,(unsigned long long)first.elapsed,
   second.fd,second.fd_flags,second.view,(long long)second.bytes,second.flags,second.truncated,second.readers,second.readable,
   (unsigned long long)second.elapsed,(long long)consumed.bytes,consumed.truncated,consumed.readable,empty_errno,
   (unsigned long long)discard_ns,after_queue.readers,after_queue.entries,after_queue.active,(long long)data_bytes[0],
   (long long)data_bytes[1],data_bad[0],data_bad[1],(unsigned long long)read_ns[0],(unsigned long long)read_ns[1],
   (unsigned long long)first_close_ns,after_first_readers,(unsigned long long)hold_ns,held_readers,(unsigned long long)last_close_ns,
   (unsigned long long)lifetime_ns,released.readers,released.entries,released.interrupts,
   released.release_waiters,released.release_registered,released.release_active);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
