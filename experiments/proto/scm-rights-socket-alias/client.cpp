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

int main() {
 setbuf(stdout,nullptr);
 const int control=open("/dev/px1scmsocketalias",O_RDWR); require(control>=0,"open-control");
 unsigned index=0;
 for (unsigned first=1;first<=2;first++) for (unsigned close_duplicate=0;close_duplicate<=1;close_duplicate++)
 for (unsigned action=0;action<3;action++) for (unsigned repeat=0;repeat<3;repeat++,index++) {
  Pair objects[2]{};
  for (unsigned i=0;i<2;i++) { view(i ? 3-first : first); require(ioctl(control,CREATE,&objects[i])==0,"create"); }
  int sockets[2]; require(socketpair(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC,0,sockets)==0,"socketpair");
  const int duplicate=fcntl(sockets[1],F_DUPFD_CLOEXEC,0); require(duplicate>=0 && duplicate!=sockets[1],"duplicate-receiver");
  const unsigned original_flags=fcntl(sockets[1],F_GETFD),duplicate_flags=fcntl(duplicate,F_GETFD);
  require(original_flags==FD_CLOEXEC && duplicate_flags==FD_CLOEXEC,"receiver-cloexec");
  const int closed=close_duplicate ? duplicate : sockets[1];
  const int remaining=close_duplicate ? sockets[1] : duplicate;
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
  const unsigned before_poll=poll_events(sockets[1]),duplicate_poll=poll_events(duplicate);
  require((before_poll&POLLIN) && (duplicate_poll&POLLIN),"both-aliases-readable");
  const auto socket_close_start=now(); require(close(closed)==0,"first-socket-close");
  const auto first_socket_close_ns=now()-socket_close_start;
  errno=0; require(fcntl(closed,F_GETFD)==-1,"closed-socket-descriptor");
  const int closed_errno=errno; require(closed_errno==EBADF,"closed-socket-ebadf");
  const int remaining_flags=fcntl(remaining,F_GETFD); require(remaining_flags==FD_CLOEXEC,"remaining-descriptor-alive");
  const Info after_socket_close[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: after_socket_close) idle_alive(i);
  const unsigned remaining_poll=poll_events(remaining); require(remaining_poll&POLLIN,"remaining-queue-readable");
  const auto hold_start=now(); require(usleep(30000)==0,"hold-queue"); const auto hold_ns=now()-hold_start;
  const Info held[2]={info(objects[0].writer),info(objects[1].writer)};
  for (const auto &i: held) idle_alive(i);
  int64_t received=-1, empty_bytes=-2; unsigned flags=0,truncated=0,count=0,after_action_poll=0;
  int installed[2]={-1,-1},fd_flags[2]={-1,-1},empty_errno=0; unsigned installed_views[2]{};
  char byte=0; bytes.iov_base=&byte; message={}; message.msg_iov=&bytes; message.msg_iovlen=1;
  if (!action) { std::memset(ancillary,0,sizeof(ancillary)); message.msg_control=ancillary; message.msg_controllen=sizeof(ancillary); }
  const auto action_start=now();
  if (action<2) received=recvmsg(remaining,&message,MSG_CMSG_CLOEXEC|MSG_DONTWAIT);
  else require(close(remaining)==0,"close-queued-receiver");
  const auto action_ns=now()-action_start;
  if (action<2) {
   flags=message.msg_flags; truncated=bool(flags&MSG_CTRUNC);
   require(received==1 && byte==tag && truncated==unsigned(action==1),"receive-through-alias");
   cmsg=CMSG_FIRSTHDR(&message);
   if (!action) {
    require(cmsg && cmsg->cmsg_level==SOL_SOCKET && cmsg->cmsg_type==SCM_RIGHTS &&
            cmsg->cmsg_len==CMSG_LEN(2*sizeof(int)) && !CMSG_NXTHDR(&message,cmsg),"received-both-rights");
    count=(cmsg->cmsg_len-CMSG_LEN(0))/sizeof(int); std::memcpy(installed,CMSG_DATA(cmsg),count*sizeof(int));
    for (unsigned i=0;i<count;i++) {
     fd_flags[i]=fcntl(installed[i],F_GETFD); installed_views[i]=info(installed[i]).view;
     require(fd_flags[i]==FD_CLOEXEC && installed_views[i]==(i ? 3-first : first),"original-layout");
    }
   } else require(!cmsg,"no-ancillary-installed");
   after_action_poll=poll_events(remaining);
   char empty; errno=0; empty_bytes=recv(remaining,&empty,1,MSG_DONTWAIT); empty_errno=errno;
   require(empty_bytes==-1 && empty_errno==EAGAIN,"empty-datagram-eagain");
  }
  const Info after_action[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) require(after_action[i].readers==unsigned(!action) && !after_action[i].entries && !after_action[i].active,"action-file-owners");
  int64_t data_bytes[2]{}; unsigned data_bad[2]{}; uint64_t read_ns[2]{},close_ns[2]{};
  for (unsigned i=0;i<count;i++) {
   char expected[32],data[32];
   for (unsigned j=0;j<32;j++) expected[j]=char((index*17+i*53+j)%201);
   require(write(objects[i].writer,expected,32)==32,"write-received-object");
   const auto start=now(); data_bytes[i]=read(installed[i],data,32); read_ns[i]=now()-start;
   data_bad[i]=data_bytes[i]!=32 || std::memcmp(data,expected,data_bytes[i]==32 ? 32 : 0);
   require(data_bytes[i]==32 && !data_bad[i],"received-payload");
   const auto start_close=now(); require(close(installed[i])==0,"installed-close"); close_ns[i]=now()-start_close;
  }
  const Info final[2]={info(objects[0].writer),info(objects[1].writer)};
  for (unsigned i=0;i<2;i++) {
   require(!final[i].readers && !final[i].queued && !final[i].waiters && !final[i].registered &&
           !final[i].active && !final[i].interrupts && final[i].entries==unsigned(!action) &&
           !final[i].release_waiters && !final[i].release_registered && !final[i].release_active,"final-release-clean");
   require(close(objects[i].writer)==0,"writer-close");
  }
  if (action<2) require(close(remaining)==0,"empty-receiver-close");
  std::printf("PX1_ROW index=%u first_view=%u second_view=%u task_view=%u close_duplicate=%u action=%u original_receiver_fd=%d duplicate_receiver_fd=%d original_flags=%u duplicate_flags=%u before_poll=%u duplicate_poll=%u closed_fd=%d closed_errno=%d remaining_fd=%d remaining_flags=%d first_socket_close_ns=%llu after_socket_close_first_readers=%u after_socket_close_second_readers=%u remaining_poll=%u hold_ns=%llu held_first_readers=%u held_second_readers=%u held_first_entries=%u held_second_entries=%u action_ns=%llu received_bytes=%lld msg_flags=%u truncated=%u installed_count=%u first_fd=%d second_fd=%d first_flags=%d second_flags=%d installed_first_view=%u installed_second_view=%u after_action_poll=%u empty_bytes=%lld empty_errno=%d after_action_first_readers=%u after_action_second_readers=%u data_first_bytes=%lld data_second_bytes=%lld data_first_bad=%u data_second_bad=%u read_first_ns=%llu read_second_ns=%llu close_first_ns=%llu close_second_ns=%llu final_first_readers=%u final_second_readers=%u final_first_entries=%u final_second_entries=%u\n",
   index,first,3-first,3-first,close_duplicate,action,sockets[1],duplicate,original_flags,duplicate_flags,
   before_poll,duplicate_poll,closed,closed_errno,remaining,remaining_flags,(unsigned long long)first_socket_close_ns,
   after_socket_close[0].readers,after_socket_close[1].readers,remaining_poll,(unsigned long long)hold_ns,
   held[0].readers,held[1].readers,held[0].entries,held[1].entries,(unsigned long long)action_ns,
   (long long)received,flags,truncated,count,installed[0],installed[1],fd_flags[0],fd_flags[1],installed_views[0],installed_views[1],
   after_action_poll,(long long)empty_bytes,empty_errno,after_action[0].readers,after_action[1].readers,
   (long long)data_bytes[0],(long long)data_bytes[1],data_bad[0],data_bad[1],(unsigned long long)read_ns[0],
   (unsigned long long)read_ns[1],(unsigned long long)close_ns[0],(unsigned long long)close_ns[1],
   final[0].readers,final[1].readers,final[0].entries,final[1].entries);
 }
 require(close(control)==0,"control-close"); std::printf("PX1_CLIENT cases=%u status=pass\n",index); return 0;
}
