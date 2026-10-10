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
static bool readable(int fd) {
 pollfd p{fd,POLLIN,0}; return poll(&p,1,0)==1 && (p.revents&POLLIN);
}
static int invalid_fd_errno(int fd) {
 errno=0; require(fcntl(fd,F_GETFD)==-1,"source-fd-still-installed"); return errno;
}

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmpipe",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned creator=1;creator<=2;creator++) for (unsigned action=0;action<3;action++)
 for (unsigned repeat=0;repeat<6;repeat++,index++) {
  view(creator); Pair object{}; require(ioctl(control,CREATE,&object)==0,"create");
  int sockets[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets)==0,"socketpair");
  char tag=char(index), received_tag=0;
  alignas(cmsghdr) char ancillary[CMSG_SPACE(sizeof(int))]{};
  iovec bytes{&tag,1}; msghdr message{};
  message.msg_iov=&bytes; message.msg_iovlen=1;
  message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary);
  auto *cmsg=CMSG_FIRSTHDR(&message); require(cmsg,"send-cmsg");
  cmsg->cmsg_level=SOL_SOCKET; cmsg->cmsg_type=SCM_RIGHTS; cmsg->cmsg_len=CMSG_LEN(sizeof(int));
  std::memcpy(CMSG_DATA(cmsg),&object.reader,sizeof(int));
  const auto send_start=now(); const auto sent=sendmsg(sockets[0],&message,0); const auto send_ns=now()-send_start;
  require(sent==1,"sendmsg");
  const auto source_close_start=now(); require(close(object.reader)==0,"source-close");
  const auto source_close_ns=now()-source_close_start;
  const auto source_errno=invalid_fd_errno(object.reader); require(source_errno==EBADF,"source-ebadf");
  const auto no_fd=info(object.writer);
  view(3-creator);
  const auto sender_close_start=now(); require(close(sockets[0])==0,"sender-close");
  const auto sender_close_ns=now()-sender_close_start;
  const auto no_sender=info(object.writer); const unsigned queued_message=readable(sockets[1]);
  const auto hold_start=now(); require(usleep(30000)==0,"hold-queued-file"); const auto hold_ns=now()-hold_start;
  const auto held=info(object.writer); const auto held_errno=invalid_fd_errno(object.reader);
  require(no_fd.readers==1 && no_sender.readers==1 && held.readers==1 && held_errno==EBADF &&
          queued_message && readable(sockets[1]) && !held.entries && !held.active && !held.waiters &&
          !held.registered && !held.interrupts,"queue-retains-reader");
  char expected[32],data[32]; for (unsigned j=0;j<32;j++) expected[j]=char((index*17+j)%201);
  if (!action) require(write(object.writer,expected,32)==32,"prefill-object");
  int received_fd=-1, received_flags=-1; unsigned received_view=0, truncated=0, returned_flags=0;
  int64_t received_bytes=-1, data_bytes=0; unsigned data_bad=0, after_action_readers=0;
  uint64_t read_ns=0, final_fd_close_ns=0;
  const auto action_start=now();
  if (action<2) {
   std::memset(ancillary,0,sizeof(ancillary)); bytes.iov_base=&received_tag; message={};
   message.msg_iov=&bytes; message.msg_iovlen=1;
   if (!action) { message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary); }
   received_bytes=recvmsg(sockets[1],&message,MSG_CMSG_CLOEXEC);
   returned_flags=message.msg_flags; truncated=bool(returned_flags & MSG_CTRUNC);
  } else require(close(sockets[1])==0,"receiver-drop-queue");
  const auto action_ns=now()-action_start;
  if (action<2) {
   require(received_bytes==1 && received_tag==tag && truncated==action,"recvmsg-verdict");
   cmsg=CMSG_FIRSTHDR(&message);
   if (!action) {
    require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
            cmsg->cmsg_len==CMSG_LEN(sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-rights");
    std::memcpy(&received_fd,CMSG_DATA(cmsg),sizeof(int)); require(received_fd>=0,"received-fd");
    received_flags=fcntl(received_fd,F_GETFD); require(received_flags==FD_CLOEXEC,"received-cloexec");
    received_view=info(received_fd).view; after_action_readers=info(object.writer).readers;
    const auto read_start=now(); data_bytes=read(received_fd,data,32); read_ns=now()-read_start;
    data_bad=data_bytes!=32 || std::memcmp(data,expected,data_bytes==32 ? 32 : 0);
    require(data_bytes==32 && !data_bad && received_view==creator && after_action_readers==1,"retained-read-method");
    const auto close_start=now(); require(close(received_fd)==0,"received-reader-close");
    final_fd_close_ns=now()-close_start;
   } else require(!cmsg,"truncated-no-fd");
   if (action) after_action_readers=info(object.writer).readers;
   require(close(sockets[1])==0,"receiver-close");
  } else after_action_readers=info(object.writer).readers;
  const auto released=info(object.writer); const auto lifetime_ns=now()-source_close_start;
  require(!released.readers && !released.active && !released.waiters && !released.registered &&
          !released.interrupts && released.entries==unsigned(!action) && !released.queued &&
          !released.release_waiters && !released.release_registered && !released.release_active &&
          after_action_readers==unsigned(!action),"final-reader-release");
  require(close(object.writer)==0,"writer-close");
  std::printf("PX1_ROW index=%u object_view=%u action=%u task_view=%u source_fd=%d source_errno=%d held_source_errno=%d sent_bytes=%lld send_ns=%llu source_close_ns=%llu no_fd_readers=%u sender_close_ns=%llu no_sender_readers=%u queued_message=%u hold_ns=%llu held_readers=%u held_entries=%u held_active=%u held_waiters=%u held_registered=%u action_ns=%llu recv_bytes=%lld recv_flags=%u control_truncated=%u received_fd=%d received_fd_flags=%d received_view=%u after_action_readers=%u data_bytes=%lld data_bad=%u read_ns=%llu final_fd_close_ns=%llu close_to_release_observed_ns=%llu final_readers=%u final_entries=%u final_interrupts=%u release_waiters=%u release_registered=%u release_active=%u\n",
   index,creator,action,3-creator,object.reader,source_errno,held_errno,(long long)sent,(unsigned long long)send_ns,
   (unsigned long long)source_close_ns,no_fd.readers,(unsigned long long)sender_close_ns,no_sender.readers,queued_message,
   (unsigned long long)hold_ns,held.readers,held.entries,held.active,held.waiters,held.registered,(unsigned long long)action_ns,
   (long long)received_bytes,returned_flags,truncated,received_fd,received_flags,received_view,after_action_readers,
   (long long)data_bytes,data_bad,(unsigned long long)read_ns,(unsigned long long)final_fd_close_ns,(unsigned long long)lifetime_ns,
   released.readers,released.entries,released.interrupts,released.release_waiters,released.release_registered,released.release_active);
 }
 close(control); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
