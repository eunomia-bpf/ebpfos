// SPDX-License-Identifier: GPL-2.0-only
/* Userspace callers for functional coverage across native entry switches. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <asm/prctl.h>
#include <dirent.h>
#include <errno.h>
#include <elf.h>
#include <fcntl.h>
#include <linux/bpf.h>
#include <linux/futex.h>
#include <linux/kd.h>
#include <linux/magic.h>
#include <linux/perf_event.h>
#include <linux/vt.h>
#include <net/if.h>
#include <poll.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/eventfd.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/mount.h>
#include <sys/ptrace.h>
#include <sys/resource.h>
#include <sys/signalfd.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysinfo.h>
#include <sys/syscall.h>
#include <sys/timerfd.h>
#include <sys/uio.h>
#include <sys/wait.h>
#include <sys/utsname.h>
#include <sys/user.h>
#include <sys/vfs.h>
#include <termios.h>
#include <ucontext.h>
#include <unistd.h>

static unsigned checks;
static int background;
static void require(int condition,const char *operation)
{
 if(!condition){fprintf(stderr,"%s: errno=%d (%s)\n",operation,errno,strerror(errno));exit(2);}
 ++checks;
}
static void close_fd(int fd){require(close(fd)==0,"close");}
static void result(const char *name,int unsupported)
{
 if(!background)printf("native-subsystems,%s,%u,%d\n",name,checks,unsupported);
 checks=0;
}
static void file_calls(void)
{
 char directory[]="/tmp/rt-subsystems-XXXXXX",path[256],other[256],symbolic[256],renamed[256];
 require(mkdtemp(directory)!=NULL,"mkdtemp");
 snprintf(path,sizeof(path),"%s/data",directory);snprintf(other,sizeof(other),"%s/link",directory);
 snprintf(symbolic,sizeof(symbolic),"%s/symbolic",directory);snprintf(renamed,sizeof(renamed),"%s/renamed",directory);
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);require(fd>=0,"open file");
 char bytes[8192],copy[8192];for(unsigned i=0;i<sizeof(bytes);++i)bytes[i]=(char)(i*31+7);
 struct iovec vectors[]={{bytes,4096},{bytes+4096,4096}};
 require(writev(fd,vectors,2)==sizeof(bytes),"writev");require(lseek(fd,0,SEEK_SET)==0,"lseek");
 vectors[0].iov_base=copy;vectors[1].iov_base=copy+4096;
 require(readv(fd,vectors,2)==sizeof(copy)&&!memcmp(bytes,copy,sizeof(bytes)),"readv bytes");
 require(fsync(fd)==0,"fsync");require(fchmod(fd,0640)==0,"fchmod");
 require(link(path,other)==0,"link");require(symlink("data",symbolic)==0,"symlink");
 char target[32];require(readlink(symbolic,target,sizeof(target))==4&&!memcmp(target,"data",4),"readlink");
 struct stat status;require(stat(other,&status)==0&&status.st_size==sizeof(bytes)&&status.st_nlink==2&&(status.st_mode&0777)==0640,"stat hardlink");
 require(rename(other,renamed)==0,"rename");
 DIR *stream=opendir(directory);require(stream!=NULL,"opendir");unsigned names=0;
 for(struct dirent *entry;(entry=readdir(stream));)if(!strcmp(entry->d_name,"data")||!strcmp(entry->d_name,"symbolic")||!strcmp(entry->d_name,"renamed"))++names;
 require(names==3,"directory entries");require(closedir(stream)==0,"closedir");
 void *mapping=mmap(NULL,sizeof(bytes),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);require(mapping!=MAP_FAILED,"file mmap");
 require(!memcmp(mapping,bytes,sizeof(bytes)),"file mapping bytes");((char *)mapping)[17]=42;bytes[17]=42;
 require(msync(mapping,sizeof(bytes),MS_SYNC)==0,"msync");require(munmap(mapping,sizeof(bytes))==0,"file munmap");
 require(pread(fd,copy,sizeof(copy),0)==sizeof(copy)&&!memcmp(copy,bytes,sizeof(copy)),"shared mapping write");
 require(ftruncate(fd,4096)==0,"truncate");require(fstat(fd,&status)==0&&status.st_size==4096,"truncated extent");
 close_fd(fd);require(unlink(symbolic)==0&&unlink(renamed)==0&&unlink(path)==0,"unlink files");require(rmdir(directory)==0,"rmdir");
 result("files",0);
}
static void memory_calls(void)
{
 size_t page=(size_t)sysconf(_SC_PAGESIZE),length=page*4;
 unsigned char *mapping=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 require(mapping!=MAP_FAILED,"anonymous mmap");memset(mapping,0x53,length);
 require(mprotect(mapping,length,PROT_READ)==0,"mprotect read");unsigned total=0;
 for(size_t i=0;i<length;++i)total+=mapping[i];
 require(total==length*0x53,"protected bytes");
 unsigned char resident[4];require(mincore(mapping,length,resident)==0,"mincore");
 for(unsigned i=0;i<4;++i)require(resident[i]&1,"resident page");
 require(mprotect(mapping,length,PROT_READ|PROT_WRITE)==0,"mprotect write");
 int discarded=madvise(mapping,length,MADV_DONTNEED);
 if(discarded<0&&errno==ENOSYS){
  if(!background)printf("native-subsystems,madvise-unavailable,0,%d\n",ENOSYS);
 }else{
  require(discarded==0,"madvise");require(mapping[0]==0&&mapping[length-1]==0,"discarded anonymous bytes");
 }
 mapping=mremap(mapping,length,length*2,MREMAP_MAYMOVE);require(mapping!=MAP_FAILED,"mremap");
 mapping[length*2-1]=19;require(mapping[length*2-1]==19,"expanded mapping");require(munmap(mapping,length*2)==0,"anonymous munmap");
 result("memory",0);
}
static void pipe_calls(void)
{
 int channel[2],duplicate[2];require(pipe2(channel,O_CLOEXEC)==0&&pipe2(duplicate,O_CLOEXEC)==0,"pipe2");
 const char message[]="source bytes through pipe tee and splice";char copy[sizeof(message)];
 require(write(channel[1],message,sizeof(message))==sizeof(message),"pipe write");
 require(tee(channel[0],duplicate[1],sizeof(message),0)==sizeof(message),"tee");
 require(read(duplicate[0],copy,sizeof(copy))==sizeof(copy)&&!memcmp(copy,message,sizeof(copy)),"tee bytes");
 int fd=memfd_create("native-subsystems",MFD_CLOEXEC|MFD_ALLOW_SEALING);require(fd>=0,"memfd");
 require(splice(channel[0],NULL,fd,NULL,sizeof(message),0)==sizeof(message),"splice");
 require(pread(fd,copy,sizeof(copy),0)==sizeof(copy)&&!memcmp(copy,message,sizeof(copy)),"splice bytes");
 require(fcntl(fd,F_ADD_SEALS,F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK)==0,"seal memfd");
 require(pwrite(fd,message,1,0)==-1&&errno==EPERM,"sealed write refused");
 close_fd(fd);for(unsigned i=0;i<2;++i){close_fd(channel[i]);close_fd(duplicate[i]);}result("pipes-memfd",0);
}
static void unix_calls_mode(int type,const char *label)
{
 int pair[2],opened=socketpair(AF_UNIX,type|SOCK_CLOEXEC,0,pair);
 if(opened<0&&errno==ENOSYS){result(label,ENOSYS);return;}
 require(opened==0,"Unix socketpair");
 int original[2];require(pipe2(original,O_CLOEXEC)==0,"passed descriptor");
 char payload[]="descriptor payload",copy[sizeof(payload)];struct iovec vector={payload,sizeof(payload)};
 union {struct cmsghdr align;char bytes[CMSG_SPACE(sizeof(int))];} control={0};
 struct msghdr message={.msg_iov=&vector,.msg_iovlen=1,.msg_control=control.bytes,.msg_controllen=sizeof(control)};
 struct cmsghdr *header=CMSG_FIRSTHDR(&message);header->cmsg_level=SOL_SOCKET;header->cmsg_type=SCM_RIGHTS;header->cmsg_len=CMSG_LEN(sizeof(int));memcpy(CMSG_DATA(header),&original[1],sizeof(int));
 if(type==SOCK_STREAM)vector.iov_len=3;
 require(sendmsg(pair[0],&message,MSG_NOSIGNAL)==(ssize_t)vector.iov_len,"send descriptor");
 if(type==SOCK_STREAM){
  size_t sent=vector.iov_len;
  while(sent<sizeof(payload)){
   ssize_t more;
   do{more=write(pair[0],payload+sent,sizeof(payload)-sent);}while(more<0&&errno==EINTR);
   require(more>0,"stream payload remainder");sent+=(size_t)more;
  }
 }
 memset(&control,0,sizeof(control));vector.iov_base=copy;vector.iov_len=sizeof(copy);
 ssize_t received_bytes;
 do{received_bytes=recvmsg(pair[1],&message,MSG_CMSG_CLOEXEC);}while(received_bytes<0&&errno==EINTR);
 ssize_t first_bytes=received_bytes;unsigned completion_reads=0;
 /* A stream may deliver the ancillary data before all payload bytes. */
 if(type==SOCK_STREAM&&received_bytes>0){
  while((size_t)received_bytes<sizeof(copy)){
   ssize_t more;
   do{more=read(pair[1],copy+received_bytes,sizeof(copy)-(size_t)received_bytes);}while(more<0&&errno==EINTR);
   require(more>0,"stream payload completion");received_bytes+=more;++completion_reads;
  }
 }
 require(received_bytes==sizeof(copy)&&!memcmp(copy,payload,sizeof(copy)),"receive bytes");
 header=CMSG_FIRSTHDR(&message);require(header&&header->cmsg_level==SOL_SOCKET&&header->cmsg_type==SCM_RIGHTS&&header->cmsg_len==CMSG_LEN(sizeof(int)),"receive descriptor");
 int received;memcpy(&received,CMSG_DATA(header),sizeof(received));uint64_t number=7,value;
 require(write(received,&number,sizeof(number))==sizeof(number),"passed event write");
 require(read(original[0],&value,sizeof(value))==sizeof(value)&&value==number,"passed pipe identity");
 require(fcntl(received,F_GETFD)&FD_CLOEXEC,"received close-on-exec");
 close_fd(received);close_fd(original[0]);close_fd(original[1]);close_fd(pair[0]);close_fd(pair[1]);
 if(type==SOCK_STREAM&&!background)printf("native-unix-stream,%zd,%u,%zu\n",first_bytes,completion_reads,sizeof(copy));
 result(label,0);
}
static void unix_calls(void){unix_calls_mode(SOCK_SEQPACKET,"unix-descriptors");}
static void internet_calls(void)
{
 int receiver=socket(AF_INET,SOCK_DGRAM|SOCK_CLOEXEC,0);
 if(receiver<0){require(errno==ENOSYS||errno==EAFNOSUPPORT||errno==EPROTONOSUPPORT,"IPv4 unavailable reason");result("ipv4",errno);return;}
 struct ifreq interface={0};strcpy(interface.ifr_name,"lo");
 require(ioctl(receiver,SIOCGIFFLAGS,&interface)==0,"loopback flags");
 int up=0;if(!(interface.ifr_flags&IFF_UP)){interface.ifr_flags|=IFF_UP;up=ioctl(receiver,SIOCSIFFLAGS,&interface);}
 require(up==0,"loopback up");
 struct sockaddr_in address={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 require(bind(receiver,(void *)&address,sizeof(address))==0,"UDP bind");socklen_t size=sizeof(address);
 require(getsockname(receiver,(void *)&address,&size)==0,"UDP address");
 int sender=socket(AF_INET,SOCK_DGRAM|SOCK_CLOEXEC,0);require(sender>=0,"UDP sender");
 const char message[]="loopback UDP bytes";char copy[sizeof(message)];
 require(sendto(sender,message,sizeof(message),0,(void *)&address,sizeof(address))==sizeof(message),"UDP send");
 struct pollfd poller={receiver,POLLIN,0};require(poll(&poller,1,2000)==1&&(poller.revents&POLLIN),"UDP readiness");
 require(recv(receiver,copy,sizeof(copy),0)==sizeof(copy)&&!memcmp(copy,message,sizeof(copy)),"UDP bytes");
 close_fd(sender);close_fd(receiver);result("ipv4",0);
}
static void event_calls(void)
{
 int event=eventfd(0,EFD_CLOEXEC);
 if(event<0&&errno==ENOSYS){result("events-signals",ENOSYS);return;}
 int timer=timerfd_create(CLOCK_MONOTONIC,TFD_CLOEXEC),epoll=epoll_create1(EPOLL_CLOEXEC);
 require(event>=0&&timer>=0&&epoll>=0,"event descriptors");
 struct epoll_event interest={.events=EPOLLIN,.data.u64=19},ready;
 require(epoll_ctl(epoll,EPOLL_CTL_ADD,event,&interest)==0,"epoll add");uint64_t number=11,value;
 require(write(event,&number,sizeof(number))==sizeof(number),"eventfd write");
 require(epoll_wait(epoll,&ready,1,2000)==1&&ready.data.u64==19&&(ready.events&EPOLLIN),"epoll readiness");
 require(read(event,&value,sizeof(value))==sizeof(value)&&value==number,"eventfd read");
 struct itimerspec timeout={.it_value={.tv_nsec=1000000}};require(timerfd_settime(timer,0,&timeout,NULL)==0,"timer arm");
 require(read(timer,&value,sizeof(value))==sizeof(value)&&value>=1,"timer expiry");
 sigset_t signals,previous;sigemptyset(&signals);sigaddset(&signals,SIGUSR1);
 require(pthread_sigmask(SIG_BLOCK,&signals,&previous)==0,"block signal");int signal=signalfd(-1,&signals,SFD_CLOEXEC);require(signal>=0,"signalfd");
 require(kill(getpid(),SIGUSR1)==0,"send signal");struct signalfd_siginfo info;
 require(read(signal,&info,sizeof(info))==sizeof(info)&&info.ssi_signo==SIGUSR1&&info.ssi_pid==(unsigned)getpid(),"signal identity");
 close_fd(signal);require(pthread_sigmask(SIG_SETMASK,&previous,NULL)==0,"restore signal mask");
 close_fd(event);close_fd(timer);close_fd(epoll);result("events-signals",0);
}
struct threaded {pthread_mutex_t lock;pthread_cond_t condition;unsigned ready,total;};
static volatile sig_atomic_t delivered;
static void signal_handler(int number){delivered=number;}
static void *thread(void *argument)
{
 struct threaded *state=argument;pthread_mutex_lock(&state->lock);state->ready=1;pthread_cond_signal(&state->condition);
 for(unsigned i=0;i<1000;++i)++state->total;
 pthread_mutex_unlock(&state->lock);return NULL;
}
static void process_calls(void)
{
 struct threaded state={.lock=PTHREAD_MUTEX_INITIALIZER,.condition=PTHREAD_COND_INITIALIZER};pthread_t worker;
 require(pthread_create(&worker,NULL,thread,&state)==0,"thread create");require(pthread_mutex_lock(&state.lock)==0,"mutex lock");
 while(!state.ready){int error=pthread_cond_wait(&state.condition,&state.lock);if(error){errno=error;require(0,"condition wait");}}
 require(state.ready==1,"condition ready");
 require(pthread_mutex_unlock(&state.lock)==0,"mutex unlock");require(pthread_join(worker,NULL)==0&&state.total==1000,"thread state");
 require(pthread_cond_destroy(&state.condition)==0&&pthread_mutex_destroy(&state.lock)==0,"thread cleanup");
 pid_t child=fork();require(child>=0,"fork");if(!child)_exit(37);
 int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
 require(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==37,"wait status");result("process-threads",0);
}
static void terminal_calls(void)
{
 int master=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);require(master>=0,"open pty master");
 require(grantpt(master)==0&&unlockpt(master)==0,"unlock pty");char name[128];
 require(ptsname_r(master,name,sizeof(name))==0,"pty name");int slave=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);require(slave>=0,"open pty slave");
 struct termios attributes;require(tcgetattr(slave,&attributes)==0,"terminal attributes");cfmakeraw(&attributes);
 require(tcsetattr(slave,TCSANOW,&attributes)==0,"raw terminal");
 const char message[]="terminal bytes";char copy[sizeof(message)];
 require(write(master,message,sizeof(message))==sizeof(message),"pty master write");
 struct pollfd poller={slave,POLLIN,0};require(poll(&poller,1,2000)==1&&(poller.revents&POLLIN),"pty slave readiness");
 require(read(slave,copy,sizeof(copy))==sizeof(copy)&&!memcmp(copy,message,sizeof(copy)),"pty slave bytes");
 require(write(slave,message,sizeof(message))==sizeof(message),"pty slave write");poller.fd=master;poller.revents=0;
 require(poll(&poller,1,2000)==1&&(poller.revents&POLLIN),"pty master readiness");
 require(read(master,copy,sizeof(copy))==sizeof(copy)&&!memcmp(copy,message,sizeof(copy)),"pty master bytes");
 struct winsize wanted={.ws_row=37,.ws_col=83},actual;
 require(ioctl(slave,TIOCSWINSZ,&wanted)==0&&ioctl(master,TIOCGWINSZ,&actual)==0&&actual.ws_row==37&&actual.ws_col==83,"terminal window");
 close_fd(slave);close_fd(master);result("terminals",0);
 struct sigaction action={.sa_handler=signal_handler},previous;sigemptyset(&action.sa_mask);
 require(sigaction(SIGUSR2,&action,&previous)==0,"signal action");delivered=0;
 require(raise(SIGUSR2)==0&&delivered==SIGUSR2,"signal delivery");require(sigaction(SIGUSR2,&previous,NULL)==0,"restore signal action");result("signals",0);
}
static void terminal_read(int fd,const void *expected,size_t length,const char *operation)
{
 struct pollfd ready={.fd=fd,.events=POLLIN};
 require(poll(&ready,1,2000)==1&&(ready.revents&POLLIN),"line discipline readiness");
 unsigned char bytes[64];
 ssize_t count=read(fd,bytes,sizeof(bytes));
 if(count!=(ssize_t)length||memcmp(bytes,expected,length)){
  fprintf(stderr,"native-tty-mismatch,%s,expected=%zu,actual=%zd,bytes=",operation,length,count);
  for(ssize_t i=0;i<count;++i)fprintf(stderr,"%02x",bytes[i]);
  fprintf(stderr,"\n");
 }
 require(count==(ssize_t)length&&!memcmp(bytes,expected,length),operation);
}
static void terminal_packet_read(int fd,const unsigned char *expected,size_t length)
{
 /* Packet mode adds a DATA byte to every read, including short reads. */
 size_t copied=0,frames=0;int readable=1,valid=1;
 while(copied<length){
  struct pollfd ready={.fd=fd,.events=POLLIN};
  if(poll(&ready,1,2000)!=1||!(ready.revents&POLLIN)){readable=0;break;}
  unsigned char bytes[5];size_t wanted=length-copied+1;if(wanted>sizeof(bytes))wanted=sizeof(bytes);
  ssize_t count=read(fd,bytes,wanted);
  if(count<2||bytes[0]!=TIOCPKT_DATA||memcmp(bytes+1,expected+copied,count-1)){valid=0;break;}
  copied+=count-1;++frames;
 }
 require(readable,"PTY packet fragment readiness");
 require(valid&&copied==length&&frames>=3,"PTY complete packet payload");
 if(!background)fprintf(stderr,"native-tty-packets,%zu,%zu\n",frames,copied);
}
static void terminal_discipline_calls(void)
{
 int master=posix_openpt(O_RDWR|O_NOCTTY|O_CLOEXEC);require(master>=0,"discipline master open");
 require(grantpt(master)==0&&unlockpt(master)==0,"discipline master unlock");
 char name[128];require(ptsname_r(master,name,sizeof(name))==0,"discipline slave name");
 int slave=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);require(slave>=0,"discipline slave open");
 struct termios attributes;require(tcgetattr(slave,&attributes)==0,"discipline attributes");
 attributes.c_iflag=ICRNL|IXON;attributes.c_oflag=OPOST|ONLCR;attributes.c_lflag=ICANON|IEXTEN;
 attributes.c_cc[VERASE]=127;attributes.c_cc[VKILL]=21;attributes.c_cc[VWERASE]=23;attributes.c_cc[VEOF]=4;
 attributes.c_cc[VSTART]=17;attributes.c_cc[VSTOP]=19;
 require(tcsetattr(slave,TCSANOW,&attributes)==0,"canonical discipline without echo");
 require(write(master,"ab\177c\n",5)==5,"canonical erase input");terminal_read(slave,"ac\n",3,"erase");
 require(write(master,"old\025new\n",8)==8,"canonical kill input");terminal_read(slave,"new\n",4,"kill");
 require(write(master,"first second\027last\n",18)==18,"canonical word erase input");terminal_read(slave,"first last\n",11,"word-erase");
 require(write(master,"end\004",4)==4,"canonical EOF after bytes");terminal_read(slave,"end",3,"EOF-data");
 require(write(master,"\004",1)==1,"canonical empty EOF input");terminal_read(slave,"",0,"EOF-empty");
 require(write(master,"pending",7)==7,"canonical incomplete input");
 struct pollfd pending={.fd=slave,.events=POLLIN};require(poll(&pending,1,0)==0,"canonical input waits for delimiter");
 require(tcflush(slave,TCIFLUSH)==0,"canonical pending input flush");
 int enabled=1;require(ioctl(master,TIOCPKT,&enabled)==0,"PTY packet mode enable");
 enabled=0;require(ioctl(master,TIOCGPKT,&enabled)==0&&enabled==1,"PTY packet mode readback");
 require(tcflow(slave,TCOOFF)==0,"PTY output stop");unsigned char packet=TIOCPKT_STOP;terminal_read(master,&packet,1,"packet-control");
 require(tcflow(slave,TCOON)==0,"PTY output restart");packet=TIOCPKT_START;terminal_read(master,&packet,1,"packet-control");
 require(tcflush(slave,TCIOFLUSH)==0,"PTY packet flush");packet=TIOCPKT_FLUSHREAD|TIOCPKT_FLUSHWRITE;terminal_read(master,&packet,1,"packet-control");
 require(write(slave,"tty-output\n",11)==11,"PTY converted output");
 const unsigned char output[]="tty-output\r\n";terminal_packet_read(master,output,sizeof(output)-1);
 enabled=0;require(ioctl(master,TIOCPKT,&enabled)==0,"PTY packet mode disable");
 require(ioctl(master,TIOCGPKT,&enabled)==0&&enabled==0,"PTY packet mode disabled readback");
 int locked=1;require(ioctl(master,TIOCSPTLCK,&locked)==0,"PTY slave lock");
 locked=0;require(ioctl(master,TIOCGPTLCK,&locked)==0&&locked==1,"PTY slave lock readback");
 int refused=open(name,O_RDWR|O_NOCTTY|O_CLOEXEC);require(refused==-1&&errno==EIO,"locked PTY reopen refused");
 locked=0;require(ioctl(master,TIOCSPTLCK,&locked)==0,"PTY slave unlock");
 int peer=ioctl(master,TIOCGPTPEER,O_RDWR|O_NOCTTY|O_CLOEXEC);require(peer>=0,"PTY peer open without path");
 struct stat a,b;require(fstat(slave,&a)==0&&fstat(peer,&b)==0&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino,"PTY peer identity");
 close_fd(peer);close_fd(slave);close_fd(master);
 if(!background)printf("native-tty-discipline,5,15,12,1\n");
 result("terminal-discipline",0);
}
static void sparse_file_calls(void)
{
 size_t page=(size_t)sysconf(_SC_PAGESIZE),length=page*3;
 int fd=memfd_create("native-sparse",MFD_CLOEXEC);require(fd>=0,"sparse memfd");
 require(fallocate(fd,0,0,length)==0,"allocate file extent");
 unsigned char *mapping=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 require(mapping!=MAP_FAILED,"sparse shared mapping");memset(mapping,0x63,length);
 require(fallocate(fd,FALLOC_FL_PUNCH_HOLE|FALLOC_FL_KEEP_SIZE,page,page)==0,"punch file hole");
 require(mapping[0]==0x63&&mapping[page-1]==0x63&&mapping[page]==0&&mapping[page*2-1]==0&&mapping[page*2]==0x63,"hole and neighboring bytes");
 struct stat status;require(fstat(fd,&status)==0&&status.st_size==(off_t)length,"hole preserves extent");
 unsigned char *private=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_PRIVATE,fd,0);
 require(private!=MAP_FAILED,"file private mapping");private[0]=0x19;
 unsigned char byte;require(pread(fd,&byte,1,0)==1&&byte==0x63&&mapping[0]==0x63&&private[0]==0x19,"private file COW");
 require(munmap(private,length)==0&&munmap(mapping,length)==0,"sparse unmap");
 int duplicate=fcntl(fd,F_DUPFD_CLOEXEC,64);require(duplicate>=64&&(fcntl(duplicate,F_GETFD)&FD_CLOEXEC),"duplicate descriptor flags");
 require(lseek(fd,17,SEEK_SET)==17&&lseek(duplicate,0,SEEK_CUR)==17,"duplicated file position");
 close_fd(duplicate);close_fd(fd);result("sparse-cow-descriptors",0);
}
static void *robust_owner(void *argument)
{
 int error=pthread_mutex_lock(argument);return (void *)(intptr_t)error;
}
static void task_context_calls(void)
{
 pthread_mutexattr_t attributes;pthread_mutex_t lock;pthread_t owner;void *returned;
 require(pthread_mutexattr_init(&attributes)==0&&pthread_mutexattr_setrobust(&attributes,PTHREAD_MUTEX_ROBUST)==0,"robust attributes");
 require(pthread_mutex_init(&lock,&attributes)==0&&pthread_mutexattr_destroy(&attributes)==0,"robust mutex");
 require(pthread_create(&owner,NULL,robust_owner,&lock)==0,"robust owner thread");
 require(pthread_join(owner,&returned)==0&&returned==NULL,"robust owner exit");
 require(pthread_mutex_lock(&lock)==EOWNERDEAD,"robust owner death");
 require(pthread_mutex_consistent(&lock)==0&&pthread_mutex_unlock(&lock)==0&&pthread_mutex_destroy(&lock)==0,"robust recovery");
 pid_t child=fork();require(child>=0,"waitid child");if(!child)_exit(29);
 siginfo_t info={0};int waited;do{waited=waitid(P_PID,child,&info,WEXITED|WNOWAIT);}while(waited<0&&errno==EINTR);
 require(waited==0&&info.si_pid==child&&info.si_code==CLD_EXITED&&info.si_status==29,"waitid preserves child");
 struct rusage usage;int status;pid_t reaped;do{reaped=wait4(child,&status,0,&usage);}while(reaped<0&&errno==EINTR);
 require(reaped==child&&WIFEXITED(status)&&WEXITSTATUS(status)==29,"wait4 after WNOWAIT");
 require(getrusage(RUSAGE_SELF,&usage)==0&&usage.ru_utime.tv_sec>=0&&getrusage(RUSAGE_CHILDREN,&usage)==0,"resource accounting");
 struct rlimit limit;require(getrlimit(RLIMIT_NOFILE,&limit)==0&&limit.rlim_cur<=limit.rlim_max,"descriptor limit");
 require(setrlimit(RLIMIT_NOFILE,&limit)==0,"retain resource limit");
 cpu_set_t affinity;require(sched_getaffinity(0,sizeof(affinity),&affinity)==0&&CPU_COUNT(&affinity)>0,"task affinity");
 require(sched_setaffinity(0,sizeof(affinity),&affinity)==0&&sched_getscheduler(0)>=0&&sched_yield()==0,"scheduler operations");
 child=fork();require(child>=0,"exec child");
 if(!child){execl("/bin/busybox","busybox","true",(char *)NULL);_exit(127);}
 do{reaped=waitpid(child,&status,0);}while(reaped<0&&errno==EINTR);
 require(reaped==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"ELF exec status");result("task-contexts",0);
}
struct native_sched_attr {
 uint32_t size,policy;uint64_t flags;int32_t nice;uint32_t priority;
 uint64_t runtime,deadline,period;uint32_t util_min,util_max;
};
static void scheduler_calls(void)
{
 int original_policy=sched_getscheduler(0);require(original_policy>=0,"original scheduling policy");
 struct sched_param original;require(sched_getparam(0,&original)==0,"original scheduling priority");
 errno=0;int original_nice=getpriority(PRIO_PROCESS,0);require(errno==0,"original nice value");
 cpu_set_t original_affinity;require(sched_getaffinity(0,sizeof(original_affinity),&original_affinity)==0,"original scheduler affinity");
 const int policies[]={SCHED_BATCH,SCHED_IDLE,SCHED_FIFO,SCHED_RR};
 for(unsigned i=0;i<sizeof(policies)/sizeof(policies[0]);++i){
  int policy=policies[i],realtime=policy==SCHED_FIFO||policy==SCHED_RR;
  require(sched_get_priority_min(policy)==(realtime?1:0)&&sched_get_priority_max(policy)==(realtime?99:0),"policy priority range");
  struct sched_param selected={.sched_priority=realtime?1:0},observed;
  require(sched_setscheduler(0,policy,&selected)==0,"select scheduling policy");
  require(sched_getscheduler(0)==policy,"selected policy readback");
  require(sched_getparam(0,&observed)==0&&observed.sched_priority==selected.sched_priority,"selected priority readback");
  require(sched_yield()==0,"selected policy yield");
  struct timespec pause={.tv_nsec=1000000};require(nanosleep(&pause,NULL)==0,"selected policy sleep");
  if(policy==SCHED_RR){struct timespec interval;require(sched_rr_get_interval(0,&interval)==0&&(interval.tv_sec>0||interval.tv_nsec>0),"round robin interval");}
  require(sched_setscheduler(0,original_policy,&original)==0,"restore scheduling policy");
 }
 require(setpriority(PRIO_PROCESS,0,5)==0,"set nice value");
 errno=0;require(getpriority(PRIO_PROCESS,0)==5&&errno==0,"nice value readback");
 require(setpriority(PRIO_PROCESS,0,original_nice)==0,"restore nice value");
 errno=0;require(getpriority(PRIO_PROCESS,0)==original_nice&&errno==0,"restored nice readback");
 cpu_set_t selected_affinity,restored_affinity;CPU_ZERO(&selected_affinity);CPU_SET(1,&selected_affinity);
 require(sched_setaffinity(0,sizeof(selected_affinity),&selected_affinity)==0,"select scheduler CPU");
 require(sched_getcpu()==1,"scheduler CPU execution");
 require(sched_setaffinity(0,sizeof(original_affinity),&original_affinity)==0,"restore scheduler affinity");
 require(sched_getaffinity(0,sizeof(restored_affinity),&restored_affinity)==0&&CPU_EQUAL(&original_affinity,&restored_affinity),"restored scheduler affinity readback");
 int report[2];require(pipe2(report,O_CLOEXEC)==0,"reset-on-fork report pipe");
 struct sched_param realtime={.sched_priority=1};
 require(sched_setscheduler(0,SCHED_FIFO|SCHED_RESET_ON_FORK,&realtime)==0,"select reset-on-fork policy");
 require(sched_getscheduler(0)==(SCHED_FIFO|SCHED_RESET_ON_FORK),"reset-on-fork flag readback");
 pid_t child=fork();require(child>=0,"scheduler inheritance child");
 if(!child){
  close(report[0]);struct sched_param parameter;errno=0;
  int observed[]={sched_getscheduler(0),-1,-1,0};
  observed[1]=sched_getparam(0,&parameter);if(!observed[1])observed[1]=parameter.sched_priority;
  observed[2]=getpriority(PRIO_PROCESS,0);observed[3]=errno;
  ssize_t sent=write(report[1],observed,sizeof(observed));_exit(sent==sizeof(observed)?0:3);
 }
 require(sched_setscheduler(0,original_policy,&original)==0,"restore parent after scheduler fork");
 close_fd(report[1]);
 int observed[4];require(read(report[0],observed,sizeof(observed))==sizeof(observed),"scheduler inheritance readback");
 int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
 require(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"scheduler inheritance child status");
 require(observed[0]==SCHED_OTHER&&observed[1]==0&&observed[2]==original_nice&&observed[3]==0,"reset child scheduling state");
 close_fd(report[0]);
 struct sched_param invalid={.sched_priority=0};
 require(sched_setscheduler(0,SCHED_RR,&invalid)==-1&&errno==EINVAL,"invalid realtime priority refused");
 require(sched_getscheduler(0)==original_policy,"refused policy keeps original");
 struct native_sched_attr initial={.size=sizeof(initial)},changed={.size=sizeof(changed),.policy=SCHED_BATCH,.nice=5},attributes={.size=sizeof(attributes)};
 require(syscall(SYS_sched_getattr,0,&initial,sizeof(initial),0)==0,"get scheduling attributes");
 require(initial.policy==(uint32_t)original_policy&&initial.priority==(uint32_t)original.sched_priority&&initial.nice==original_nice,"original scheduling attributes");
 require(syscall(SYS_sched_setattr,0,&changed,0)==0,"set batch scheduling attributes");
 require(syscall(SYS_sched_getattr,0,&attributes,sizeof(attributes),0)==0,"batch attribute readback");
 require(attributes.policy==SCHED_BATCH&&attributes.nice==5&&attributes.priority==0,"batch scheduling attribute values");
 require(syscall(SYS_sched_setattr,0,&initial,0)==0,"restore scheduling attributes");
 require(syscall(SYS_sched_getattr,0,&attributes,sizeof(attributes),0)==0,"restored attribute readback");
 require(attributes.policy==initial.policy&&attributes.nice==initial.nice&&attributes.priority==initial.priority,"restored scheduling attribute values");
 if(!background)printf("native-scheduler,4,1,2,3,5,1,0\n");
 result("scheduler-policies",0);
}
static unsigned long x86_gs_word(void)
{
 unsigned long value;asm volatile("movq %%gs:0,%0":"=r"(value)::"memory");return value;
}
struct x86_thread_state {
 unsigned long inherited,private_value,restored,fs;
 int get_initial,set_private,get_private,yield,set_original,get_original,get_fs;
};
static void *x86_thread(void *argument)
{
 struct x86_thread_state *state=argument;unsigned long initial=0,selected=0,word=0x23456789UL;
 state->get_initial=syscall(SYS_arch_prctl,ARCH_GET_GS,&initial);state->inherited=initial;
 state->set_private=syscall(SYS_arch_prctl,ARCH_SET_GS,&word);
 state->get_private=syscall(SYS_arch_prctl,ARCH_GET_GS,&selected);
 state->yield=sched_yield();
 if(!state->set_private&&selected==(unsigned long)&word)state->private_value=x86_gs_word();
 state->get_fs=syscall(SYS_arch_prctl,ARCH_GET_FS,&state->fs);
 state->set_original=syscall(SYS_arch_prctl,ARCH_SET_GS,initial);
 state->get_original=syscall(SYS_arch_prctl,ARCH_GET_GS,&state->restored);return NULL;
}
static void x86_segment_calls(void)
{
 unsigned long initial_gs,initial_fs,observed,word=0x12345678UL;
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&initial_gs)==0,"original GS base");
 require(syscall(SYS_arch_prctl,ARCH_GET_FS,&initial_fs)==0,"original FS base");
 require(initial_fs==(unsigned long)__builtin_thread_pointer(),"libc TLS base");
 require(syscall(SYS_arch_prctl,ARCH_SET_FS,initial_fs)==0,"retain FS base");
 require(syscall(SYS_arch_prctl,ARCH_GET_FS,&observed)==0&&observed==initial_fs,"retained FS readback");
 require(syscall(SYS_arch_prctl,ARCH_SET_GS,&word)==0,"select GS base");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed)==0&&observed==(unsigned long)&word,"selected GS readback");
 require(x86_gs_word()==word,"GS memory access");
 require(sched_yield()==0&&x86_gs_word()==word,"GS after scheduling");
 struct x86_thread_state state={0};pthread_t thread;
 require(pthread_create(&thread,NULL,x86_thread,&state)==0,"GS thread creation");
 require(pthread_join(thread,NULL)==0,"GS thread join");
 require(state.get_initial==0&&state.inherited==(unsigned long)&word,"thread inherits GS");
 require(state.set_private==0&&state.get_private==0&&state.yield==0&&state.private_value==0x23456789UL,"thread private GS");
 require(state.get_fs==0&&state.fs&&state.fs!=initial_fs,"thread private FS");
 require(state.set_original==0&&state.get_original==0&&state.restored==state.inherited,"thread restores GS");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed)==0&&observed==(unsigned long)&word&&x86_gs_word()==word,"parent GS unchanged by thread");
 pid_t child=fork();require(child>=0,"GS fork");
 if(!child){
  int inherited=syscall(SYS_arch_prctl,ARCH_GET_GS,&observed)==0&&observed==(unsigned long)&word&&x86_gs_word()==word;
  word=0x3456789aUL;_exit(inherited&&x86_gs_word()==word?0:3);
 }
 int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
 require(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"fork GS and private memory");
 require(word==0x12345678UL&&x86_gs_word()==word,"parent GS word after fork");
 require(syscall(SYS_arch_prctl,ARCH_SET_GS,~0UL)==-1&&errno==EPERM,"non-user GS base refused");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed)==0&&observed==(unsigned long)&word,"refused GS keeps base");
 require(syscall(SYS_arch_prctl,ARCH_GET_FS,~0UL)==-1&&errno==EFAULT,"invalid FS destination refused");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,~0UL)==-1&&errno==EFAULT,"invalid GS destination refused");
 require(syscall(SYS_arch_prctl,0,0)==-1&&errno==EINVAL,"unknown arch operation refused");
 require(syscall(SYS_arch_prctl,ARCH_SET_GS,initial_gs)==0,"restore GS base");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed)==0&&observed==initial_gs,"restored GS readback");
 require(syscall(SYS_arch_prctl,ARCH_GET_FS,&observed)==0&&observed==initial_fs,"FS unchanged after segment cases");
 if(!background)printf("native-x86-segments,1,1,1,%d,%d,%d\n",EPERM,EFAULT,EINVAL);
 result("x86-segments",0);
}
static void x86_read_fp(unsigned short *control,uint32_t *mxcsr)
{asm volatile("fnstcw %0; stmxcsr %1":"=m"(*control),"=m"(*mxcsr)::"memory");}
static void x86_write_fp(unsigned short control,uint32_t mxcsr)
{asm volatile("fldcw %0; ldmxcsr %1"::"m"(control),"m"(mxcsr):"memory");}
static volatile sig_atomic_t x86_signal_seen,x86_signal_frame,x86_signal_number;
static volatile uintptr_t x86_signal_address;
static volatile sig_atomic_t x86_expected_control,x86_expected_mxcsr;
static void x86_fp_signal(int number,siginfo_t *info,void *context)
{
 char local;ucontext_t *frame=context;x86_signal_address=(uintptr_t)&local;
 x86_signal_number=number==SIGUSR2&&info->si_code==SI_TKILL;
 x86_signal_frame=frame->uc_mcontext.fpregs&&frame->uc_mcontext.fpregs->cwd==x86_expected_control&&frame->uc_mcontext.fpregs->mxcsr==(uint32_t)x86_expected_mxcsr;
 unsigned short control;uint32_t mxcsr;x86_read_fp(&control,&mxcsr);
 x86_write_fp((control&~0xc00U)|0x800U,(mxcsr&~0x6000U)|0x4000U);
 ++x86_signal_seen;
}
static void x86_signal_calls(void)
{
 unsigned short initial_control,selected_control,observed_control;uint32_t initial_mxcsr,selected_mxcsr,observed_mxcsr;
 x86_read_fp(&initial_control,&initial_mxcsr);selected_control=(initial_control&~0xc00U)|0x400U;selected_mxcsr=(initial_mxcsr&~0x6000U)|0x2000U;
 size_t size=65536;void *memory=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);require(memory!=MAP_FAILED,"alternate signal stack mapping");
 stack_t selected={.ss_sp=memory,.ss_size=size},original,observed;
 require(sigaltstack(&selected,&original)==0,"install alternate signal stack");
 require(sigaltstack(NULL,&observed)==0&&observed.ss_sp==memory&&observed.ss_size==size&&!(observed.ss_flags&SS_DISABLE),"alternate stack readback");
 struct sigaction action={.sa_sigaction=x86_fp_signal,.sa_flags=SA_SIGINFO|SA_ONSTACK},old_action;
 require(sigemptyset(&action.sa_mask)==0&&sigaction(SIGUSR2,&action,&old_action)==0,"install FPU signal handler");
 sigset_t one,old_mask;require(sigemptyset(&one)==0&&sigaddset(&one,SIGUSR2)==0&&pthread_sigmask(SIG_UNBLOCK,&one,&old_mask)==0,"unblock FPU signal");
 x86_signal_seen=x86_signal_frame=x86_signal_number=0;x86_signal_address=0;x86_expected_control=selected_control;x86_expected_mxcsr=selected_mxcsr;
 x86_write_fp(selected_control,selected_mxcsr);
 require(sched_yield()==0,"selected FPU scheduling");
 x86_read_fp(&observed_control,&observed_mxcsr);
 require(observed_control==selected_control&&observed_mxcsr==selected_mxcsr,"FPU controls after scheduling");
 require(syscall(SYS_tgkill,getpid(),syscall(SYS_gettid),SIGUSR2)==0,"deliver FPU signal");
 x86_read_fp(&observed_control,&observed_mxcsr);x86_write_fp(initial_control,initial_mxcsr);
 require(x86_signal_seen==1&&x86_signal_number,"signal delivered once to selected task");
 require(x86_signal_address>=(uintptr_t)memory&&x86_signal_address<(uintptr_t)memory+size,"handler runs on alternate stack");
 require(x86_signal_frame,"signal frame retains interrupted FPU controls");
 require(observed_control==selected_control&&observed_mxcsr==selected_mxcsr,"sigreturn restores FPU controls after handler changes");
 x86_read_fp(&observed_control,&observed_mxcsr);require(observed_control==initial_control&&observed_mxcsr==initial_mxcsr,"original FPU controls restored");
 require(sigaction(SIGUSR2,&old_action,NULL)==0&&pthread_sigmask(SIG_SETMASK,&old_mask,NULL)==0,"restore signal action and mask");
 require(sigaltstack(&original,NULL)==0,"restore alternate signal stack");
 require(sigaltstack(NULL,&observed)==0&&(observed.ss_flags&SS_DISABLE)==(original.ss_flags&SS_DISABLE)&&((original.ss_flags&SS_DISABLE)||(observed.ss_sp==original.ss_sp&&observed.ss_size==original.ss_size)),"restored alternate stack readback");
 require(munmap(memory,size)==0,"unmap alternate signal stack");
 if(!background)printf("native-x86-signal,1,1,1,1,%04x,%08x,%04x,%08x\n",initial_control,initial_mxcsr,selected_control,selected_mxcsr);
 result("x86-signal-fpu",0);
}
static void x86_migration_calls(void)
{
 cpu_set_t original,selected,observed_affinity;unsigned long original_gs,observed_gs,word=0x456789abUL;
 unsigned short original_control,selected_control,observed_control;uint32_t original_mxcsr,selected_mxcsr,observed_mxcsr;
 require(sched_getaffinity(0,sizeof(original),&original)==0,"migration original affinity");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&original_gs)==0,"migration original GS");
 x86_read_fp(&original_control,&original_mxcsr);selected_control=(original_control&~0xc00U)|0x800U;selected_mxcsr=(original_mxcsr&~0x6000U)|0x4000U;
 require(syscall(SYS_arch_prctl,ARCH_SET_GS,&word)==0,"migration selected GS");
 x86_write_fp(selected_control,selected_mxcsr);
 const int cpus[]={0,1,0,1};
 for(unsigned i=0;i<sizeof(cpus)/sizeof(cpus[0]);++i){
  word=0x456789abUL+i;CPU_ZERO(&selected);CPU_SET(cpus[i],&selected);
  require(sched_setaffinity(0,sizeof(selected),&selected)==0,"migrate running task");
  require(sched_getcpu()==cpus[i],"actual migration CPU");
  require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed_gs)==0&&observed_gs==(unsigned long)&word&&x86_gs_word()==word,"GS base and memory after migration");
  x86_read_fp(&observed_control,&observed_mxcsr);
  require(observed_control==selected_control&&observed_mxcsr==selected_mxcsr,"FPU controls after migration");
 }
 x86_write_fp(original_control,original_mxcsr);
 require(syscall(SYS_arch_prctl,ARCH_SET_GS,original_gs)==0,"migration restore GS");
 require(syscall(SYS_arch_prctl,ARCH_GET_GS,&observed_gs)==0&&observed_gs==original_gs,"migration restored GS readback");
 x86_read_fp(&observed_control,&observed_mxcsr);
 require(observed_control==original_control&&observed_mxcsr==original_mxcsr,"migration restored FPU controls");
 require(sched_setaffinity(0,sizeof(original),&original)==0,"migration restore affinity");
 require(sched_getaffinity(0,sizeof(observed_affinity),&observed_affinity)==0&&CPU_EQUAL(&original,&observed_affinity),"migration restored affinity readback");
 if(!background)printf("native-x86-migration,0,1,0,1,%04x,%08x,%04x,%08x\n",original_control,original_mxcsr,selected_control,selected_mxcsr);
 result("x86-cpu-migration",0);
}
static volatile unsigned long x86_trace_word=0x12345678UL;
static void x86_ptrace_calls(void)
{
 pid_t child=fork();require(child>=0,"ptrace fork");
 if(!child){
  if(ptrace(PTRACE_TRACEME,0,NULL,NULL)<0){fprintf(stderr,"ptrace child TRACEME: errno=%d\n",errno);_exit(3);}
  long pid=getpid(),returned;unsigned long r15;
  /* The stop returns directly to a NOP; no libc call precedes getpid. */
  asm volatile("syscall\n\tnop\n\tmovq %[getpid],%%rax\n\tsyscall\n\tmovq %%r15,%[r15]"
   :"=a"(returned),[r15]"=m"(r15)
   :"0"((long)SYS_kill),"D"(pid),"S"((long)SIGSTOP),[getpid]"i"(SYS_getpid)
   :"rcx","r11","r15","memory");
  unsigned short control;uint32_t mxcsr;x86_read_fp(&control,&mxcsr);
  _exit(returned==pid&&r15==0x23456789UL&&x86_trace_word==0x3456789aUL&&
   (control&0xc00U)==0x400U&&(mxcsr&0x6000U)==0x2000U?0:4);
 }
 int status=0;pid_t waited=waitpid(child,&status,0);
 if(waited!=child||!WIFSTOPPED(status)||WSTOPSIG(status)!=SIGSTOP)fprintf(stderr,"ptrace child status: waited=%ld status=%#x\n",(long)waited,status);
 require(waited==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGSTOP,"ptrace initial stop");
 require(ptrace(PTRACE_SETOPTIONS,child,NULL,(void *)(PTRACE_O_TRACESYSGOOD|PTRACE_O_EXITKILL))==0,"ptrace options");
 struct user_regs_struct regs={0},copy={0};
 require(ptrace(PTRACE_GETREGS,child,NULL,&regs)==0,"ptrace general registers");
 struct iovec vector={&copy,sizeof(copy)};
 require(ptrace(PTRACE_GETREGSET,child,(void *)NT_PRSTATUS,&vector)==0&&vector.iov_len==sizeof(copy)&&!memcmp(&regs,&copy,sizeof(regs)),"ptrace general register set matches");
 errno=0;long text=ptrace(PTRACE_PEEKTEXT,child,(void *)regs.rip,NULL);
 require(errno==0&&(text&255)==0x90,"ptrace stopped at NOP");
 errno=0;long word=ptrace(PTRACE_PEEKDATA,child,(void *)&x86_trace_word,NULL);
 require(errno==0&&(unsigned long)word==0x12345678UL,"ptrace child memory");
 require(ptrace(PTRACE_POKEDATA,child,(void *)&x86_trace_word,(void *)0x3456789aUL)==0,"ptrace write child memory");
 errno=0;word=ptrace(PTRACE_PEEKDATA,child,(void *)&x86_trace_word,NULL);
 require(errno==0&&(unsigned long)word==0x3456789aUL&&x86_trace_word==0x12345678UL,"ptrace child write is private");
 regs.r15=0x23456789UL;vector.iov_base=&regs;vector.iov_len=sizeof(regs);
 require(ptrace(PTRACE_SETREGSET,child,(void *)NT_PRSTATUS,&vector)==0,"ptrace set general registers");
 require(ptrace(PTRACE_GETREGS,child,NULL,&copy)==0&&copy.r15==regs.r15&&copy.rip==regs.rip,"ptrace general register write readback");
 struct user_fpregs_struct fp={0},fp_copy={0};
 require(ptrace(PTRACE_GETFPREGS,child,NULL,&fp)==0,"ptrace FPU registers");
 vector.iov_base=&fp_copy;vector.iov_len=sizeof(fp_copy);
 require(ptrace(PTRACE_GETREGSET,child,(void *)NT_PRFPREG,&vector)==0&&vector.iov_len==sizeof(fp_copy)&&fp_copy.cwd==fp.cwd&&fp_copy.mxcsr==fp.mxcsr,"ptrace FPU register set matches");
 fp.cwd=(fp.cwd&~0xc00U)|0x400U;fp.mxcsr=(fp.mxcsr&~0x6000U)|0x2000U;
 require(ptrace(PTRACE_SETFPREGS,child,NULL,&fp)==0,"ptrace set FPU controls");
 require(ptrace(PTRACE_GETFPREGS,child,NULL,&fp_copy)==0&&fp_copy.cwd==fp.cwd&&fp_copy.mxcsr==fp.mxcsr,"ptrace FPU write readback");
 require(ptrace(PTRACE_SINGLESTEP,child,NULL,NULL)==0,"ptrace single step");
 require(waitpid(child,&status,0)==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGTRAP,"ptrace single step trap");
 require(ptrace(PTRACE_GETREGS,child,NULL,&copy)==0&&copy.rip==regs.rip+1&&copy.r15==regs.r15,"ptrace stepped exactly one NOP");
 require(ptrace(PTRACE_SYSCALL,child,NULL,NULL)==0,"ptrace resume to syscall entry");
 require(waitpid(child,&status,0)==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==(SIGTRAP|0x80),"ptrace syscall entry stop");
 require(ptrace(PTRACE_GETREGS,child,NULL,&copy)==0&&copy.orig_rax==SYS_getpid,"ptrace getpid syscall entry");
 require(ptrace(PTRACE_SYSCALL,child,NULL,NULL)==0,"ptrace resume to syscall exit");
 require(waitpid(child,&status,0)==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==(SIGTRAP|0x80),"ptrace syscall exit stop");
 require(ptrace(PTRACE_GETREGS,child,NULL,&copy)==0&&copy.orig_rax==SYS_getpid&&copy.rax==(unsigned long)child,"ptrace getpid syscall result");
 require(ptrace(PTRACE_DETACH,child,NULL,NULL)==0,"ptrace detach");
 require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"ptrace resumed child observes registers and memory");
 require(x86_trace_word==0x12345678UL,"ptrace parent memory unchanged");
 if(!background)printf("native-x86-ptrace,1,1,1,1,1,1\n");
 result("x86-ptrace",0);
}
static volatile uint32_t x86_watch_word=0x11223344U;
static void x86_watchpoint_calls(void)
{
 pid_t child=fork();require(child>=0,"watchpoint fork");
 if(!child){
  if(ptrace(PTRACE_TRACEME,0,NULL,NULL)<0){fprintf(stderr,"watchpoint child TRACEME: errno=%d\n",errno);_exit(3);}
  long returned;
  asm volatile("syscall":"=a"(returned):"0"((long)SYS_kill),"D"((long)getpid()),"S"((long)SIGSTOP):"rcx","r11","memory");
  x86_watch_word=0x55667788U;
  _exit(returned==0&&x86_watch_word==0x55667788U?0:4);
 }
 int status=0;require(waitpid(child,&status,0)==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGSTOP,"watchpoint initial stop");
 require(ptrace(PTRACE_SETOPTIONS,child,NULL,(void *)PTRACE_O_EXITKILL)==0,"watchpoint exit protection");
 void *dr0=(void *)offsetof(struct user,u_debugreg[0]),*dr4=(void *)offsetof(struct user,u_debugreg[4]);
 void *dr6=(void *)offsetof(struct user,u_debugreg[6]),*dr7=(void *)offsetof(struct user,u_debugreg[7]);
 errno=0;long control=ptrace(PTRACE_PEEKUSER,child,dr7,NULL);require(errno==0&&control==0,"watchpoint initially disabled");
 require(ptrace(PTRACE_POKEUSER,child,dr0,(void *)&x86_watch_word)==0,"watchpoint select child address");
 errno=0;long address=ptrace(PTRACE_PEEKUSER,child,dr0,NULL);require(errno==0&&(unsigned long)address==(unsigned long)&x86_watch_word,"watchpoint address readback");
 errno=0;require(ptrace(PTRACE_POKEUSER,child,dr4,NULL)==-1&&errno==EIO,"reserved debug register refused");
 require(ptrace(PTRACE_POKEUSER,child,dr6,NULL)==0,"watchpoint clear prior status");
 /* Local slot 0, write access, four bytes; no execute breakpoint. */
 require(ptrace(PTRACE_POKEUSER,child,dr7,(void *)0xd0001UL)==0,"watchpoint enable four-byte write");
 errno=0;control=ptrace(PTRACE_PEEKUSER,child,dr7,NULL);require(errno==0&&control==0xd0001UL,"watchpoint control readback");
 require(ptrace(PTRACE_CONT,child,NULL,NULL)==0,"watchpoint resume child");
 require(waitpid(child,&status,0)==child&&WIFSTOPPED(status)&&WSTOPSIG(status)==SIGTRAP,"watchpoint debug trap");
 siginfo_t info={0};require(ptrace(PTRACE_GETSIGINFO,child,NULL,&info)==0&&info.si_signo==SIGTRAP&&info.si_code==TRAP_HWBKPT,"watchpoint hardware signal information");
 struct user_regs_struct regs={0};require(ptrace(PTRACE_GETREGS,child,NULL,&regs)==0&&(unsigned long)info.si_addr==regs.rip,"watchpoint reports post-write instruction");
 errno=0;long triggered=ptrace(PTRACE_PEEKUSER,child,dr6,NULL);require(errno==0&&(triggered&1)==1,"watchpoint slot zero triggered");
 errno=0;long word=ptrace(PTRACE_PEEKDATA,child,(void *)&x86_watch_word,NULL);require(errno==0&&(uint32_t)word==0x55667788U,"watchpoint sees completed child write");
 require(x86_watch_word==0x11223344U,"watchpoint parent memory unchanged");
 require(ptrace(PTRACE_POKEUSER,child,dr7,NULL)==0,"watchpoint disable");
 errno=0;control=ptrace(PTRACE_PEEKUSER,child,dr7,NULL);require(errno==0&&control==0,"watchpoint disabled readback");
 require(ptrace(PTRACE_POKEUSER,child,dr0,NULL)==0,"watchpoint clear child address");
 errno=0;address=ptrace(PTRACE_PEEKUSER,child,dr0,NULL);require(errno==0&&address==0,"watchpoint cleared address readback");
 require(ptrace(PTRACE_POKEUSER,child,dr6,NULL)==0,"watchpoint clear triggered status");
 require(ptrace(PTRACE_DETACH,child,NULL,NULL)==0,"watchpoint detach");
 require(waitpid(child,&status,0)==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"watchpoint child resumes and exits");
 if(!background)printf("native-x86-watchpoint,%d,1,55667788,11223344\n",TRAP_HWBKPT);
 result("x86-hardware-watchpoint",0);
}
struct pi_waiter {
 uint32_t *word;int private_flag;pid_t tid;
 int try_result,try_error,foreign_unlock,foreign_error,lock_result,unlock_result;
 uint32_t owner;int payload;
};
static void *pi_contender(void *argument)
{
 struct pi_waiter *state=argument;pid_t tid=syscall(SYS_gettid);__atomic_store_n(&state->tid,tid,__ATOMIC_RELEASE);
 state->try_result=syscall(SYS_futex,state->word,FUTEX_TRYLOCK_PI|state->private_flag,0,NULL,NULL,0);state->try_error=errno;
 state->foreign_unlock=syscall(SYS_futex,state->word,FUTEX_UNLOCK_PI|state->private_flag,0,NULL,NULL,0);state->foreign_error=errno;
 state->lock_result=syscall(SYS_futex,state->word,FUTEX_LOCK_PI|state->private_flag,0,NULL,NULL,0);
 if(state->lock_result==0){
  state->owner=__atomic_load_n(state->word,__ATOMIC_ACQUIRE)&FUTEX_TID_MASK;
  __atomic_add_fetch(&state->payload,12,__ATOMIC_RELEASE);
  state->unlock_result=syscall(SYS_futex,state->word,FUTEX_UNLOCK_PI|state->private_flag,0,NULL,NULL,0);
 }
 return NULL;
}
static int pi_waiter_blocked(struct pi_waiter *state)
{
 pid_t tid=__atomic_load_n(&state->tid,__ATOMIC_ACQUIRE);if(!tid)return 0;
 char path[96],bytes[1024];snprintf(path,sizeof(path),"/proc/self/task/%d/syscall",tid);
 int fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
 ssize_t count=read(fd,bytes,sizeof(bytes)-1);int closed=close(fd);if(count<=0||closed<0)return 0;bytes[count]=0;
 long number;unsigned long long address,operation;
 if(sscanf(bytes,"%ld %llx %llx",&number,&address,&operation)!=3||number!=SYS_futex||address!=(uintptr_t)state->word||operation!=(unsigned)(FUTEX_LOCK_PI|state->private_flag))return 0;
 snprintf(path,sizeof(path),"/proc/self/task/%d/stat",tid);fd=open(path,O_RDONLY|O_CLOEXEC);if(fd<0)return 0;
 count=read(fd,bytes,sizeof(bytes)-1);closed=close(fd);if(count<=0||closed<0)return 0;bytes[count]=0;
 char *end=strrchr(bytes,')');return end&&end[1]==' '&&end[2]=='S';
}
static void pi_futex_calls(void)
{
 size_t page=sysconf(_SC_PAGESIZE);int fd=memfd_create("native-pi",MFD_CLOEXEC);require(fd>=0,"PI shared file");
 require(ftruncate(fd,page)==0,"PI shared file extent");
 uint32_t *shared=mmap(NULL,page,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 uint32_t *alias=mmap(NULL,page,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 require(shared!=MAP_FAILED&&alias!=MAP_FAILED&&shared!=alias,"PI distinct shared aliases");close_fd(fd);
 uint32_t local=0;pid_t owner=syscall(SYS_gettid);
 for(unsigned mode=0;mode<2;++mode){
  uint32_t *word=mode?shared:&local;struct pi_waiter state={.word=mode?alias:word,.private_flag=mode?0:FUTEX_PRIVATE_FLAG,.payload=11};
  require(__atomic_load_n(word,__ATOMIC_ACQUIRE)==0,"PI initially unlocked word");
  require(syscall(SYS_futex,word,FUTEX_LOCK_PI|state.private_flag,0,NULL,NULL,0)==0,"PI owner acquire");
  require(__atomic_load_n(word,__ATOMIC_ACQUIRE)==(uint32_t)owner,"PI owner TID");
  pthread_t waiter;require(pthread_create(&waiter,NULL,pi_contender,&state)==0,"PI contender thread");
  unsigned polls=0;int blocked=0;
  while(!(blocked=pi_waiter_blocked(&state))&&polls<2000){struct timespec pause={.tv_nsec=1000000};nanosleep(&pause,NULL);++polls;}
  require(blocked,"PI waiter sleeping in matching futex syscall");
  uint32_t waiting=__atomic_load_n(word,__ATOMIC_ACQUIRE);
  require(waiting==(FUTEX_WAITERS|(uint32_t)owner),"PI queued waiter retains owner");
  int recursive=syscall(SYS_futex,word,FUTEX_LOCK_PI|state.private_flag,0,NULL,NULL,0),recursive_error=errno;
  require(recursive==-1&&recursive_error==EDEADLK,"PI recursive lock refused");
  require(syscall(SYS_futex,word,FUTEX_UNLOCK_PI|state.private_flag,0,NULL,NULL,0)==0,"PI owner handoff");
  require(pthread_join(waiter,NULL)==0,"PI waiter join");
  require(state.try_result==-1&&state.try_error==EAGAIN,"PI nonowner trylock busy");
  require(state.foreign_unlock==-1&&state.foreign_error==EPERM,"PI nonowner unlock refused");
  require(state.lock_result==0&&state.owner==(uint32_t)state.tid,"PI waiter owns lock after handoff");
  require(state.unlock_result==0,"PI waiter releases lock");
  int payload=__atomic_load_n(&state.payload,__ATOMIC_ACQUIRE);uint32_t final=__atomic_load_n(word,__ATOMIC_ACQUIRE);
  require(payload==23&&final==0,"PI protected data and final owner");
  if(!background){printf("native-pi-futex,%u,%d,%d,%d,%d,%u\n",mode,state.try_error,state.foreign_error,recursive_error,payload,final);fprintf(stderr,"native-pi-wait,%u,%u,%u\n",mode,polls,waiting&~FUTEX_TID_MASK);}
 }
 require(munmap(alias,page)==0&&munmap(shared,page)==0,"PI shared aliases close");result("pi-futex",0);
}
struct robust_pi_state {pthread_mutex_t lock;int payload;};
struct robust_pi_owner {struct robust_pi_state *state;int value;};
static void *robust_pi_exit(void *argument)
{
 struct robust_pi_owner *owner=argument;int error=pthread_mutex_lock(&owner->state->lock);
 if(!error)__atomic_store_n(&owner->state->payload,owner->value,__ATOMIC_RELEASE);
 return (void *)(intptr_t)error; /* Exit while owning the robust mutex. */
}
static void robust_pi_owner_exit(struct robust_pi_state *state,int value,int shared)
{
 struct robust_pi_owner argument={state,value};
 if(shared){
  pid_t child=fork();require(child>=0,"shared robust PI owner fork");
  if(!child)_exit((int)(intptr_t)robust_pi_exit(&argument));
  int status;pid_t waited;do{waited=waitpid(child,&status,0);}while(waited<0&&errno==EINTR);
  if(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status))fprintf(stderr,"native-robust-pi-child,%d\n",WEXITSTATUS(status));
  require(waited==child&&WIFEXITED(status)&&WEXITSTATUS(status)==0,"shared robust PI owner exit");
 }else{
  pthread_t owner;void *returned;
  require(pthread_create(&owner,NULL,robust_pi_exit,&argument)==0,"private robust PI owner thread");
  require(pthread_join(owner,&returned)==0&&returned==NULL,"private robust PI owner exit");
 }
}
static int robust_pi_lock(struct robust_pi_state *state,int expected)
{
 int error=pthread_mutex_lock(&state->lock);
 if(error!=expected)fprintf(stderr,"native-robust-pi-lock,expected=%d,actual=%d\n",expected,error);
 require(error==expected,"robust PI lock result");return error;
}
static void robust_pi_calls(void)
{
 pthread_mutexattr_t attributes;
 require(pthread_mutexattr_init(&attributes)==0&&pthread_mutexattr_setrobust(&attributes,PTHREAD_MUTEX_ROBUST)==0&&pthread_mutexattr_setprotocol(&attributes,PTHREAD_PRIO_INHERIT)==0,"robust PI attributes");
 int fd=memfd_create("native-robust-pi",MFD_CLOEXEC);require(fd>=0,"robust PI shared file");
 require(ftruncate(fd,sizeof(struct robust_pi_state))==0,"robust PI shared extent");
 struct robust_pi_state *shared=mmap(NULL,sizeof(*shared),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
 require(shared!=MAP_FAILED,"robust PI shared mapping");close_fd(fd);
 struct robust_pi_state local={0};
 for(unsigned mode=0;mode<2;++mode){
  struct robust_pi_state *state=mode?shared:&local;
  require(pthread_mutexattr_setpshared(&attributes,mode?PTHREAD_PROCESS_SHARED:PTHREAD_PROCESS_PRIVATE)==0,"robust PI sharing mode");
  require(pthread_mutex_init(&state->lock,&attributes)==0,"robust PI mutex init");
  robust_pi_owner_exit(state,11,mode);int first=robust_pi_lock(state,EOWNERDEAD);
  require(__atomic_load_n(&state->payload,__ATOMIC_ACQUIRE)==11,"robust PI dead owner data");
  require(pthread_mutex_consistent(&state->lock)==0,"robust PI consistent recovery");
  __atomic_store_n(&state->payload,23,__ATOMIC_RELEASE);require(pthread_mutex_unlock(&state->lock)==0,"robust PI recovered unlock");
  robust_pi_lock(state,0);require(__atomic_load_n(&state->payload,__ATOMIC_ACQUIRE)==23,"robust PI recovered data");
  require(pthread_mutex_unlock(&state->lock)==0,"robust PI healthy unlock");
  robust_pi_owner_exit(state,37,mode);int second=robust_pi_lock(state,EOWNERDEAD);
  require(__atomic_load_n(&state->payload,__ATOMIC_ACQUIRE)==37,"robust PI second dead owner data");
  require(pthread_mutex_unlock(&state->lock)==0,"robust PI unlock without recovery");
  int refused=robust_pi_lock(state,ENOTRECOVERABLE);
  require(pthread_mutex_destroy(&state->lock)==0,"robust PI mutex destroy");
  if(!background)printf("native-robust-pi,%u,%d,%d,%d,%d\n",mode,first,second,refused,__atomic_load_n(&state->payload,__ATOMIC_ACQUIRE));
 }
 require(pthread_mutexattr_destroy(&attributes)==0,"robust PI attribute cleanup");
 require(munmap(shared,sizeof(*shared))==0,"robust PI mapping cleanup");result("robust-pi",0);
}
static void proc_system_calls(void)
{
 const char *paths[]={"/proc/self/maps","/proc/self/status","/proc/self/stat","/proc/self/statm","/proc/self/limits","/proc/self/mountinfo","/proc/meminfo","/proc/vmstat","/proc/stat","/proc/uptime","/proc/loadavg","/proc/filesystems"};
 for(unsigned i=0;i<sizeof(paths)/sizeof(paths[0]);++i){
  int fd=open(paths[i],O_RDONLY|O_CLOEXEC);require(fd>=0,"proc open");char bytes[4096];ssize_t size;size_t total=0;
  while((size=read(fd,bytes,sizeof(bytes)))>0)total+=(size_t)size;
  require(size==0&&total>0,"proc complete read");close_fd(fd);
 }
 struct sysinfo memory;struct utsname identity;
 require(sysinfo(&memory)==0&&memory.totalram>0&&memory.mem_unit>0,"system memory");
 require(uname(&identity)==0&&!strcmp(identity.sysname,"Linux"),"system identity");
 struct timespec before,after,delay={.tv_nsec=1000000};
 require(clock_gettime(CLOCK_MONOTONIC,&before)==0,"monotonic clock");
 int slept;do{slept=nanosleep(&delay,&delay);}while(slept<0&&errno==EINTR);
 require(slept==0&&clock_gettime(CLOCK_MONOTONIC,&after)==0&&(after.tv_sec>before.tv_sec||(after.tv_sec==before.tv_sec&&after.tv_nsec>=before.tv_nsec)),"sleep and clock ordering");
 result("proc-system",0);
}
static void cpu_state(const char *path,char wanted)
{
 int fd=open(path,O_RDONLY|O_CLOEXEC);require(fd>=0,"CPU online state open");char state[8];
 require(read(fd,state,sizeof(state))==2&&state[0]==wanted&&state[1]=='\n',"CPU online state");close_fd(fd);
}
static void set_cpu_state(const char *path,char state)
{
 int fd=open(path,O_WRONLY|O_CLOEXEC);require(fd>=0,"CPU online control open");char bytes[]={state,'\n'};
 require(write(fd,bytes,sizeof(bytes))==sizeof(bytes),"CPU online control write");close_fd(fd);
}
static void cpu_hotplug_calls(void)
{
 /* Distinct owners avoid concurrent writes to the same CPU's control. */
 unsigned cpu=background?2:3;char path[96];
 snprintf(path,sizeof(path),"/sys/devices/system/cpu/cpu%u/online",cpu);
 cpu_state(path,'1');set_cpu_state(path,'0');cpu_state(path,'0');
 set_cpu_state(path,'1');cpu_state(path,'1');
 cpu_set_t original,target;require(sched_getaffinity(0,sizeof(original),&original)==0,"CPU caller affinity");
 CPU_ZERO(&target);CPU_SET(cpu,&target);
 require(sched_setaffinity(0,sizeof(target),&target)==0,"restarted CPU affinity");
 require(sched_getcpu()==(int)cpu,"execution on restarted CPU");
 require(sched_setaffinity(0,sizeof(original),&original)==0,"restore caller affinity");
 if(!background)printf("native-cpu-hotplug,%u,1,0,1,%u\n",cpu,cpu);
 result("cpu-hotplug",0);
}
static unsigned sysfs_attributes(const char *root,const char *const *names,unsigned count)
{
 DIR *directory=opendir(root);
 if(!directory&&errno==ENOENT){
  if(!background)printf("native-sysfs,%s,0,0,0,%d\n",root,ENOENT);
  return 0;
 }
 require(directory!=NULL,"sysfs devices open");
 unsigned devices=0,attributes=0,statuses=0;
 for(struct dirent *entry;(entry=readdir(directory));){
  if(entry->d_name[0]=='.'||(entry->d_type!=DT_DIR&&entry->d_type!=DT_LNK))continue;
  ++devices;
  for(unsigned i=0;i<count;++i){
   char path[512];snprintf(path,sizeof(path),"%s/%s",entry->d_name,names[i]);
   int fd=openat(dirfd(directory),path,O_RDONLY|O_CLOEXEC);
   if(fd<0&&errno==ENOENT)continue; /* Optional attributes remain explicit. */
   require(fd>=0,"sysfs attribute open");char value[4096],end;
   ssize_t length=read(fd,value,sizeof(value));require(length>=0,"sysfs attribute read");
   require(read(fd,&end,1)==0,"sysfs attribute end");
   if(!strcmp(names[i],"status")){
    require(length>0&&value[0]>='0'&&value[0]<='9',"ACPI evaluated status");++statuses;
   }
   close_fd(fd);++attributes;
  }
 }
 require(closedir(directory)==0,"sysfs devices close");
 if(!background)printf("native-sysfs,%s,%u,%u,%u,0\n",root,devices,attributes,statuses);
 return attributes;
}
static void device_sysfs_calls(void)
{
 const char *acpi[]={"path","hid","cid","modalias","description","adr","uid","sun","hrv","status","power_state","real_power_state"};
 const char *platform[]={"uevent","modalias","driver_override"};
 const char *input[]={"name","phys","uniq","properties","modalias","id/bustype","id/vendor","id/product","id/version","capabilities/ev","capabilities/key","capabilities/rel","capabilities/abs","capabilities/msc","capabilities/led","capabilities/snd","capabilities/ff","capabilities/sw"};
 const char *serio[]={"id/type","id/proto","id/id","id/extra","description","firmware_id","bind_mode","modalias","uevent"};
 const char *cache[]={"id","level","type","coherency_line_size","ways_of_associativity","number_of_sets","size","allocation_policy","write_policy","shared_cpu_map","shared_cpu_list","physical_line_partition"};
 unsigned attributes=sysfs_attributes("/sys/bus/acpi/devices",acpi,sizeof(acpi)/sizeof(acpi[0]));
 attributes+=sysfs_attributes("/sys/bus/platform/devices",platform,sizeof(platform)/sizeof(platform[0]));
 attributes+=sysfs_attributes("/sys/class/input",input,sizeof(input)/sizeof(input[0]));
 attributes+=sysfs_attributes("/sys/bus/serio/devices",serio,sizeof(serio)/sizeof(serio[0]));
 attributes+=sysfs_attributes("/sys/devices/system/cpu/cpu0/cache",cache,sizeof(cache)/sizeof(cache[0]));
 require(attributes>0,"live sysfs attributes");result("device-sysfs",0);
}
static void perf_ring_copy(const unsigned char *data,size_t size,uint64_t offset,void *output,size_t length)
{
 size_t start=offset%size,first=size-start;if(first>length)first=length;
 memcpy(output,data+start,first);memcpy((unsigned char *)output+first,data,length-first);
}
static void perf_event_calls(void)
{
 struct perf_event_attr attr={.type=PERF_TYPE_SOFTWARE,.size=sizeof(attr),.config=PERF_COUNT_SW_PAGE_FAULTS,.sample_period=1,.sample_type=PERF_SAMPLE_TID|PERF_SAMPLE_ADDR|PERF_SAMPLE_PERIOD,.read_format=PERF_FORMAT_GROUP|PERF_FORMAT_TOTAL_TIME_ENABLED|PERF_FORMAT_TOTAL_TIME_RUNNING|PERF_FORMAT_ID,.disabled=1,.wakeup_events=1};
 int leader=syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);require(leader>=0,"perf fault event open");
 attr.config=PERF_COUNT_SW_CONTEXT_SWITCHES;attr.sample_period=0;attr.sample_type=0;attr.wakeup_events=0;
 int member=syscall(SYS_perf_event_open,&attr,0,-1,leader,PERF_FLAG_FD_CLOEXEC);require(member>=0,"perf context event group");
 uint64_t ids[2];require(ioctl(leader,PERF_EVENT_IOC_ID,&ids[0])==0&&ioctl(member,PERF_EVENT_IOC_ID,&ids[1])==0&&ids[0]!=ids[1],"perf event identities");
 size_t page=sysconf(_SC_PAGESIZE),ring_length=page*9,area_length=page*16;
 struct perf_event_mmap_page *metadata=mmap(NULL,ring_length,PROT_READ|PROT_WRITE,MAP_SHARED,leader,0);
 require(metadata!=MAP_FAILED,"perf ring mmap");
 require(metadata->data_offset==page&&metadata->data_size==page*8,"perf ring dimensions");
 unsigned char *data=(unsigned char *)metadata+metadata->data_offset;
 uint64_t tail=__atomic_load_n(&metadata->data_head,__ATOMIC_ACQUIRE);
 __atomic_store_n(&metadata->data_tail,tail,__ATOMIC_RELEASE);
 require(ioctl(leader,PERF_EVENT_IOC_RESET,PERF_IOC_FLAG_GROUP)==0,"perf group reset");
 require(ioctl(leader,PERF_EVENT_IOC_ENABLE,PERF_IOC_FLAG_GROUP)==0,"perf group enable");
 volatile unsigned char *area=mmap(NULL,area_length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);require(area!=MAP_FAILED,"perf fault pages mmap");
 for(unsigned i=0;i<16;++i)area[i*page]=(unsigned char)i;
 struct timespec delay={.tv_nsec=2000000};int slept;do{slept=nanosleep(&delay,&delay);}while(slept<0&&errno==EINTR);
 require(slept==0,"perf context switch sleep");
 require(ioctl(leader,PERF_EVENT_IOC_DISABLE,PERF_IOC_FLAG_GROUP)==0,"perf group disable");
 struct {uint64_t nr,enabled,running;struct {uint64_t value,id;} events[2];} counts;
 require(read(leader,&counts,sizeof(counts))==sizeof(counts)&&counts.nr==2,"perf group read");
 require(counts.events[0].id==ids[0]&&counts.events[1].id==ids[1],"perf group counter identities");
 require(counts.events[0].value>=16&&counts.events[1].value>0,"perf fault and context counts");
 require(counts.enabled>0&&counts.running>0&&counts.running<=counts.enabled,"perf enabled and running time");
 struct pollfd ready={.fd=leader,.events=POLLIN};require(poll(&ready,1,0)==1&&(ready.revents&POLLIN),"perf samples readable");
 uint64_t head=__atomic_load_n(&metadata->data_head,__ATOMIC_ACQUIRE),begin=tail,mask=0,samples=0;
 require(head>tail&&head-tail<=metadata->data_size,"perf retained ring extent");
 int valid=1;uint32_t pid=getpid(),tid=syscall(SYS_gettid);
 while(tail<head){
  struct perf_event_header header;perf_ring_copy(data,metadata->data_size,tail,&header,sizeof(header));
  if(header.size<sizeof(header)||header.size>head-tail||header.size>metadata->data_size){valid=0;break;}
  if(header.type==PERF_RECORD_SAMPLE){
   struct {struct perf_event_header header;uint32_t pid,tid;uint64_t address,period;} sample;
   if(header.size!=sizeof(sample)){valid=0;break;}
   perf_ring_copy(data,metadata->data_size,tail,&sample,sizeof(sample));
   if(sample.pid!=pid||sample.tid!=tid||sample.period!=1){valid=0;break;}
   if(sample.address>=(uintptr_t)area&&sample.address-(uintptr_t)area<area_length)mask|=UINT64_C(1)<<((sample.address-(uintptr_t)area)/page);
   ++samples;
  }else {valid=0;break;}
  tail+=header.size;
 }
 require(valid&&tail==head&&mask==65535&&samples>=16,"perf sample identities and fault addresses");
 __atomic_store_n(&metadata->data_tail,tail,__ATOMIC_RELEASE);
 if(!background)fprintf(stderr,"native-perf-counts,%llu,%llu,%llu,%llu,%llu,%llu\n",(unsigned long long)counts.events[0].value,(unsigned long long)counts.events[1].value,(unsigned long long)counts.enabled,(unsigned long long)counts.running,(unsigned long long)samples,(unsigned long long)(head-begin));
 require(ioctl(leader,PERF_EVENT_IOC_RESET,PERF_IOC_FLAG_GROUP)==0&&read(leader,&counts,sizeof(counts))==sizeof(counts)&&counts.events[0].value==0&&counts.events[1].value==0,"perf disabled counters reset");
 require(munmap((void *)area,area_length)==0&&munmap(metadata,ring_length)==0,"perf mappings close");close_fd(member);close_fd(leader);
 if(!background)printf("native-perf-events,2,16,%llu\n",(unsigned long long)mask);
 result("perf-events",0);
}
static int bpf_call(enum bpf_cmd command,union bpf_attr *attributes)
{return syscall(SYS_bpf,command,attributes,sizeof(*attributes));}
static uint64_t user_pointer(const void *pointer){return (uintptr_t)pointer;}
static int map_create(enum bpf_map_type type,unsigned capacity)
{
 union bpf_attr attributes={.map_type=type,.key_size=sizeof(uint32_t),.value_size=sizeof(uint64_t),.max_entries=capacity};
 int fd=bpf_call(BPF_MAP_CREATE,&attributes);require(fd>=0,"BPF map create");return fd;
}
static void bpf_map_calls(void)
{
 for(unsigned index=0;index<2;++index){
  unsigned type=index?BPF_MAP_TYPE_HASH:BPF_MAP_TYPE_ARRAY;int fd=map_create(type,4);
  uint32_t key=1,next=0;uint64_t value=UINT64_C(0x123456789abcdef0),copy=0;
  union bpf_attr attributes={.map_fd=fd,.key=user_pointer(&key),.value=user_pointer(&value),.flags=BPF_ANY};
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==0,"BPF map update");
  attributes.value=user_pointer(&copy);require(bpf_call(BPF_MAP_LOOKUP_ELEM,&attributes)==0&&copy==value,"BPF map bytes");
  attributes.value=user_pointer(&value);attributes.flags=BPF_NOEXIST;
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==-1&&errno==EEXIST,"BPF existing key refused");
  struct bpf_map_info info={0};union bpf_attr query={.info={.bpf_fd=fd,.info_len=sizeof(info),.info=user_pointer(&info)}};
  require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&info.type==type&&info.key_size==sizeof(key)&&info.value_size==sizeof(value)&&info.max_entries==4&&info.id>0,"BPF map info");
  query=(union bpf_attr){.map_id=info.id};int duplicate=bpf_call(BPF_MAP_GET_FD_BY_ID,&query);require(duplicate>=0,"BPF map reopen");
  attributes=(union bpf_attr){.map_fd=duplicate,.key=user_pointer(&key),.value=user_pointer(&copy)};
  require(bpf_call(BPF_MAP_LOOKUP_ELEM,&attributes)==0&&copy==value,"BPF reopened map bytes");close_fd(duplicate);
  if(index){
   attributes=(union bpf_attr){.map_fd=fd,.next_key=user_pointer(&next)};
   require(bpf_call(BPF_MAP_GET_NEXT_KEY,&attributes)==0&&next==key,"BPF hash next key");
   attributes=(union bpf_attr){.map_fd=fd,.key=user_pointer(&key),.value=user_pointer(&copy)};
   require(bpf_call(BPF_MAP_LOOKUP_AND_DELETE_ELEM,&attributes)==0&&copy==value,"BPF hash take");
   require(bpf_call(BPF_MAP_LOOKUP_ELEM,&attributes)==-1&&errno==ENOENT,"BPF hash removed key");
  }else{
   attributes=(union bpf_attr){.map_fd=fd};require(bpf_call(BPF_MAP_FREEZE,&attributes)==0,"BPF array freeze");
   attributes=(union bpf_attr){.map_fd=fd,.key=user_pointer(&key),.value=user_pointer(&value)};
   require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==-1&&errno==EPERM,"BPF frozen update refused");
  }
  close_fd(fd);
 }
 for(unsigned index=0;index<2;++index){
  union bpf_attr attributes={.map_type=index?BPF_MAP_TYPE_STACK:BPF_MAP_TYPE_QUEUE,.value_size=sizeof(uint64_t),.max_entries=2};
  int fd=bpf_call(BPF_MAP_CREATE,&attributes);require(fd>=0,"BPF queue/stack create");uint64_t value=17,copy=0;
  attributes=(union bpf_attr){.map_fd=fd,.value=user_pointer(&value)};
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==0,"BPF first push");value=23;
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==0,"BPF second push");value=31;
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&attributes)==-1&&errno==E2BIG,"BPF full queue/stack refused");
  attributes.value=user_pointer(&copy);
  require(bpf_call(BPF_MAP_LOOKUP_ELEM,&attributes)==0&&copy==(index?23:17),"BPF peek order");
  require(bpf_call(BPF_MAP_LOOKUP_AND_DELETE_ELEM,&attributes)==0&&copy==(index?23:17),"BPF first pop order");
  require(bpf_call(BPF_MAP_LOOKUP_AND_DELETE_ELEM,&attributes)==0&&copy==(index?17:23),"BPF second pop order");
  require(bpf_call(BPF_MAP_LOOKUP_ELEM,&attributes)==-1&&errno==ENOENT,"BPF empty queue/stack refused");close_fd(fd);
 }
 result("bpf-maps",0);
}
static void bpf_map_variants(void)
{
 long cpus=sysconf(_SC_NPROCESSORS_CONF);require(cpus>0&&cpus<=CPU_SETSIZE,"configured CPU slots");
 uint64_t *values=calloc(cpus,sizeof(*values)),*copy=calloc(cpus,sizeof(*copy));
 require(values&&copy,"per-CPU value buffers");
 for(unsigned variant=0;variant<2;++variant){
  unsigned type=variant?BPF_MAP_TYPE_PERCPU_HASH:BPF_MAP_TYPE_PERCPU_ARRAY;int fd=map_create(type,4);
  uint32_t key=1;for(long i=0;i<cpus;++i)values[i]=100+i;
  union bpf_attr element={.map_fd=fd,.key=user_pointer(&key),.value=user_pointer(values),.flags=BPF_ANY};
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&element)==0,"per-CPU map update");
  element.value=user_pointer(copy);require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&!memcmp(copy,values,cpus*sizeof(*copy)),"all per-CPU values");
  for(long i=0;i<cpus;++i)values[i]=200+i;
  element.value=user_pointer(values);element.flags=BPF_EXIST;
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&element)==0,"per-CPU map replace existing");
  memset(copy,0,cpus*sizeof(*copy));element.value=user_pointer(copy);element.flags=0;
  require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&!memcmp(copy,values,cpus*sizeof(*copy)),"all replaced per-CPU values");
  struct bpf_map_info info={0};union bpf_attr query={.info={.bpf_fd=fd,.info_len=sizeof(info),.info=user_pointer(&info)}};
  require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&info.type==type&&info.value_size==8&&info.max_entries==4,"per-CPU map dimensions");
  element=(union bpf_attr){.map_fd=fd,.key=user_pointer(&key),.value=user_pointer(copy)};
  if(variant){
   require(bpf_call(BPF_MAP_LOOKUP_AND_DELETE_ELEM,&element)==0&&!memcmp(copy,values,cpus*sizeof(*copy)),"per-CPU hash take all slots");
   require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==-1&&errno==ENOENT,"per-CPU hash removed key");
  }else{
   union bpf_attr remove={.map_fd=fd,.key=user_pointer(&key)};
   require(bpf_call(BPF_MAP_DELETE_ELEM,&remove)==-1&&errno==EINVAL,"per-CPU array delete refused");
   key=4;require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==-1&&errno==ENOENT,"per-CPU array bounds");
  }
  close_fd(fd);
 }
 free(copy);free(values);
 int lru=map_create(BPF_MAP_TYPE_LRU_HASH,4);uint32_t key;uint64_t value,observed;
 for(key=0;key<8;++key){
  value=300+key;union bpf_attr element={.map_fd=lru,.key=user_pointer(&key),.value=user_pointer(&value),.flags=BPF_ANY};
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&element)==0,"LRU bounded insert");
 }
 key=7;union bpf_attr element={.map_fd=lru,.key=user_pointer(&key),.value=user_pointer(&observed)};
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&observed==307,"LRU newest value");
 uint32_t previous=0,next=0;unsigned retained=0;int ended=0,valid=1;
 for(unsigned i=0;i<5;++i){
  union bpf_attr walk={.map_fd=lru,.key=retained?user_pointer(&previous):0,.next_key=user_pointer(&next)};
  if(bpf_call(BPF_MAP_GET_NEXT_KEY,&walk)<0){ended=errno==ENOENT;break;}
  if(next>=8||retained==4){valid=0;break;}
  element=(union bpf_attr){.map_fd=lru,.key=user_pointer(&next),.value=user_pointer(&observed)};
  if(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)<0||observed!=300+next){valid=0;break;}
  previous=next;++retained;
 }
 require(valid&&ended&&retained>0&&retained<=4,"LRU retained keys and values within capacity");
 close_fd(lru);
 union bpf_attr create={.map_type=BPF_MAP_TYPE_LPM_TRIE,.key_size=8,.value_size=8,.max_entries=4,.map_flags=BPF_F_NO_PREALLOC};
 int trie=bpf_call(BPF_MAP_CREATE,&create);require(trie>=0,"prefix trie create");
 struct {uint32_t prefix;unsigned char address[4];} prefixes[]={{0,{0,0,0,0}},{8,{10,0,0,0}},{16,{10,20,0,0}}};
 for(unsigned i=0;i<3;++i){
  value=400+i;union bpf_attr entry={.map_fd=trie,.key=user_pointer(&prefixes[i]),.value=user_pointer(&value),.flags=BPF_ANY};
  require(bpf_call(BPF_MAP_UPDATE_ELEM,&entry)==0,"prefix trie insert");
 }
 struct {uint32_t prefix;unsigned char address[4];} addresses[]={{32,{10,20,30,40}},{32,{10,21,30,40}},{32,{11,20,30,40}}};
 for(unsigned i=0;i<3;++i){
  union bpf_attr entry={.map_fd=trie,.key=user_pointer(&addresses[i]),.value=user_pointer(&observed)};
  require(bpf_call(BPF_MAP_LOOKUP_ELEM,&entry)==0&&observed==402-i,"longest prefix value");
 }
 element=(union bpf_attr){.map_fd=trie,.key=user_pointer(&prefixes[2])};require(bpf_call(BPF_MAP_DELETE_ELEM,&element)==0,"prefix remove specific");
 element=(union bpf_attr){.map_fd=trie,.key=user_pointer(&addresses[0]),.value=user_pointer(&observed)};
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&observed==401,"prefix fallback after deletion");
 element=(union bpf_attr){.map_fd=trie,.key=user_pointer(&prefixes[1])};require(bpf_call(BPF_MAP_DELETE_ELEM,&element)==0,"prefix remove subnet");
 element=(union bpf_attr){.map_fd=trie,.key=user_pointer(&addresses[0]),.value=user_pointer(&observed)};
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&observed==400,"prefix default fallback");
 close_fd(trie);
 if(!background){printf("native-map-variants,%ld,2,8,4,402,401,400\n",cpus);fprintf(stderr,"native-map-lru,%u\n",retained);}
 result("bpf-map-variants",0);
}
static void bpf_log(const char *label,int loaded,int error,const char *log)
{
 if(background)return;
 char path[96];snprintf(path,sizeof(path),"/output/native-bpf-%d.log",getpid());FILE *file=fopen(path,"a");
 require(file!=NULL,"BPF diagnostic log");fprintf(file,"%s,result=%d,errno=%d\n%s\n",label,loaded,error,log);
 require(fclose(file)==0,"BPF diagnostic log close");
}
static void bpf_program_calls(void)
{
 struct bpf_insn instructions[]={{.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=42},{.code=BPF_JMP|BPF_EXIT}};
 const char license[]="GPL";char log[65536]={0};
 union bpf_attr attributes={.prog_type=BPF_PROG_TYPE_SYSCALL,.insn_cnt=2,.insns=user_pointer(instructions),.license=user_pointer(license),.log_level=1,.log_size=sizeof(log),.log_buf=user_pointer(log),.prog_flags=BPF_F_SLEEPABLE};
 int fd=bpf_call(BPF_PROG_LOAD,&attributes),error=fd<0?errno:0;bpf_log("positive",fd,error,log);errno=error;require(fd>=0,"BPF scalar program load");
 union bpf_attr run={.test={.prog_fd=fd}};
 require(bpf_call(BPF_PROG_TEST_RUN,&run)==0&&run.test.retval==42,"BPF scalar program run");
 struct bpf_prog_info info={0};union bpf_attr query={.info={.bpf_fd=fd,.info_len=sizeof(info),.info=user_pointer(&info)}};
 require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&info.type==BPF_PROG_TYPE_SYSCALL&&info.id>0&&info.jited_prog_len>0,"BPF JIT program info");
 close_fd(fd);memset(log,0,sizeof(log));attributes.insn_cnt=1;attributes.insns=user_pointer(&instructions[1]);
 int invalid=bpf_call(BPF_PROG_LOAD,&attributes);error=invalid<0?errno:0;bpf_log("uninitialized-return",invalid,error,log);errno=error;
 require(invalid==-1&&error==EACCES,"BPF uninitialized return refused");
 instructions[0]=(struct bpf_insn){.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=BPF_REG_0,.src_reg=BPF_REG_2};
 memset(log,0,sizeof(log));attributes.insn_cnt=2;attributes.insns=user_pointer(instructions);
 invalid=bpf_call(BPF_PROG_LOAD,&attributes);error=invalid<0?errno:0;
 bpf_log("uninitialized-input",invalid,error,log);errno=error;
 require(invalid==-1&&error==EACCES&&strstr(log,"R2 !read_ok"),"BPF uninitialized input refused");result("bpf-programs",0);
}
static void bpf_map_program_calls(void)
{
 int map=map_create(BPF_MAP_TYPE_HASH,4);uint32_t key=0;uint64_t value=42;
 union bpf_attr element={.map_fd=map,.key=user_pointer(&key),.value=user_pointer(&value),.flags=BPF_ANY};
 require(bpf_call(BPF_MAP_UPDATE_ELEM,&element)==0,"BPF program initial map value");
 struct bpf_map_info map_info={0};union bpf_attr query={.info={.bpf_fd=map,.info_len=sizeof(map_info),.info=user_pointer(&map_info)}};
 require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&map_info.id>0,"BPF program map identity");
 struct bpf_insn instructions[]={
  {.code=BPF_ST|BPF_MEM|BPF_W,.dst_reg=BPF_REG_10,.off=-4,.imm=0},
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_PSEUDO_MAP_FD,.imm=map},{0},
  {.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=BPF_REG_2,.src_reg=BPF_REG_10},
  {.code=BPF_ALU64|BPF_ADD|BPF_K,.dst_reg=BPF_REG_2,.imm=-4},
  {.code=BPF_JMP|BPF_CALL,.imm=BPF_FUNC_map_lookup_elem},
  {.code=BPF_JMP|BPF_JEQ|BPF_K,.dst_reg=BPF_REG_0,.off=2,.imm=0},
  {.code=BPF_LDX|BPF_MEM|BPF_W,.dst_reg=BPF_REG_0,.src_reg=BPF_REG_0},
  {.code=BPF_JMP|BPF_EXIT},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=0},
  {.code=BPF_JMP|BPF_EXIT}
 };
 const char license[]="GPL";char log[65536]={0};
 union bpf_attr attributes={.prog_type=BPF_PROG_TYPE_SYSCALL,.insn_cnt=sizeof(instructions)/sizeof(instructions[0]),.insns=user_pointer(instructions),.license=user_pointer(license),.log_level=1,.log_size=sizeof(log),.log_buf=user_pointer(log),.prog_flags=BPF_F_SLEEPABLE};
 int fd=bpf_call(BPF_PROG_LOAD,&attributes),error=fd<0?errno:0;
 bpf_log("map-value-positive",fd,error,log);errno=error;require(fd>=0,"BPF map-value program load");
 uint32_t map_id=0;struct bpf_prog_info info={.nr_map_ids=1,.map_ids=user_pointer(&map_id)};
 query=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=user_pointer(&info)}};
 require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&info.type==BPF_PROG_TYPE_SYSCALL&&info.jited_prog_len>0&&info.nr_map_ids==1&&map_id==map_info.id,"BPF program retained map and JIT info");
 uint32_t observed[4];const uint32_t expected[]={42,73,0,91};
 for(unsigned i=0;i<4;++i){
  if(i==1||i==3){value=expected[i];require(bpf_call(BPF_MAP_UPDATE_ELEM,&element)==0,"BPF program changed map value");}
  if(i==2){
   union bpf_attr remove={.map_fd=map,.key=user_pointer(&key)};
   require(bpf_call(BPF_MAP_DELETE_ELEM,&remove)==0,"BPF program missing map key");
  }
  if(i==3)close_fd(map); /* The loaded program keeps the map alive. */
  union bpf_attr run={.test={.prog_fd=fd}};
  require(bpf_call(BPF_PROG_TEST_RUN,&run)==0&&run.test.retval==expected[i],"BPF program map result");observed[i]=run.test.retval;
  if(i==0){
   struct bpf_insn invalid[sizeof(instructions)/sizeof(instructions[0])];
   const char *labels[]={"map-value-nullable","map-value-bounds"};
   for(unsigned variant=0;variant<2;++variant){
    memcpy(invalid,instructions,sizeof(invalid));
    if(variant)invalid[7].off=sizeof(value);
    else invalid[6]=(struct bpf_insn){.code=BPF_JMP|BPF_JA};
    memset(log,0,sizeof(log));attributes.insns=user_pointer(invalid);
    attributes.insn_cnt=variant?sizeof(instructions)/sizeof(instructions[0]):9;
    int refused=bpf_call(BPF_PROG_LOAD,&attributes);error=refused<0?errno:0;
    bpf_log(labels[variant],refused,error,log);errno=error;require(refused==-1&&error==EACCES,"BPF unsafe map-value access refused");
   }
  }
 }
 close_fd(fd);
 if(!background)printf("native-map-program,%u,%u,%u,%u\n",observed[0],observed[1],observed[2],observed[3]);
 result("bpf-map-programs",0);
}
static void bpf_perf_calls(void)
{
 int map=map_create(BPF_MAP_TYPE_ARRAY,1);uint32_t key=0;uint64_t count=0;
 union bpf_attr element={.map_fd=map,.key=user_pointer(&key),.value=user_pointer(&count)};
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&count==0,"perf BPF initial counter");
 struct bpf_insn instructions[]={
  {.code=BPF_ST|BPF_MEM|BPF_W,.dst_reg=BPF_REG_10,.off=-4,.imm=0},
  {.code=BPF_LD|BPF_IMM|BPF_DW,.dst_reg=BPF_REG_1,.src_reg=BPF_PSEUDO_MAP_FD,.imm=map},{0},
  {.code=BPF_ALU64|BPF_MOV|BPF_X,.dst_reg=BPF_REG_2,.src_reg=BPF_REG_10},
  {.code=BPF_ALU64|BPF_ADD|BPF_K,.dst_reg=BPF_REG_2,.imm=-4},
  {.code=BPF_JMP|BPF_CALL,.imm=BPF_FUNC_map_lookup_elem},
  {.code=BPF_JMP|BPF_JEQ|BPF_K,.dst_reg=BPF_REG_0,.off=2,.imm=0},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_1,.imm=1},
  {.code=BPF_STX|BPF_ATOMIC|BPF_DW,.dst_reg=BPF_REG_0,.src_reg=BPF_REG_1,.imm=BPF_ADD},
  {.code=BPF_ALU64|BPF_MOV|BPF_K,.dst_reg=BPF_REG_0,.imm=0},
  {.code=BPF_JMP|BPF_EXIT}
 };
 const char license[]="GPL";char log[65536]={0};
 union bpf_attr attributes={.prog_type=BPF_PROG_TYPE_PERF_EVENT,.insn_cnt=sizeof(instructions)/sizeof(instructions[0]),.insns=user_pointer(instructions),.license=user_pointer(license),.log_level=1,.log_size=sizeof(log),.log_buf=user_pointer(log)};
 int program=bpf_call(BPF_PROG_LOAD,&attributes),error=program<0?errno:0;
 bpf_log("perf-map-counter",program,error,log);errno=error;require(program>=0,"perf BPF program load");
 struct bpf_prog_info info={0};union bpf_attr query={.info={.bpf_fd=program,.info_len=sizeof(info),.info=user_pointer(&info)}};
 require(bpf_call(BPF_OBJ_GET_INFO_BY_FD,&query)==0&&info.type==BPF_PROG_TYPE_PERF_EVENT&&info.jited_prog_len>0,"perf BPF stock JIT info");
 struct perf_event_attr attr={.type=PERF_TYPE_SOFTWARE,.size=sizeof(attr),.config=PERF_COUNT_SW_PAGE_FAULTS,.sample_period=1,.disabled=1,.exclude_kernel=1,.exclude_hv=1};
 int event=syscall(SYS_perf_event_open,&attr,0,-1,-1,PERF_FLAG_FD_CLOEXEC);require(event>=0,"perf BPF fault event open");
 require(ioctl(event,PERF_EVENT_IOC_SET_BPF,program)==0,"perf BPF attach");close_fd(program);
 size_t page=sysconf(_SC_PAGESIZE),length=page*128;
 volatile unsigned char *memory=mmap(NULL,length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);require(memory!=MAP_FAILED,"perf BPF fault mapping");
 require(ioctl(event,PERF_EVENT_IOC_ENABLE,0)==0,"perf BPF enable after program FD close");
 for(unsigned i=0;i<32;++i)memory[i*page]=(unsigned char)i;
 require(ioctl(event,PERF_EVENT_IOC_DISABLE,0)==0,"perf BPF disable");
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&count>0,"perf BPF callback execution");uint64_t first=count;
 for(unsigned i=32;i<64;++i)memory[i*page]=(unsigned char)i;
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&count==first,"perf BPF disabled counter stable");
 require(ioctl(event,PERF_EVENT_IOC_ENABLE,0)==0,"perf BPF reenable");
 for(unsigned i=64;i<96;++i)memory[i*page]=(unsigned char)i;
 require(ioctl(event,PERF_EVENT_IOC_DISABLE,0)==0,"perf BPF disable after reenable");
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&count>first,"perf BPF reenabled callback execution");uint64_t last=count;
 close_fd(event);
 for(unsigned i=96;i<128;++i)memory[i*page]=(unsigned char)i;
 require(bpf_call(BPF_MAP_LOOKUP_ELEM,&element)==0&&count==last,"perf BPF closed event counter stable");
 require(munmap((void *)memory,length)==0,"perf BPF unmap");close_fd(map);
 if(!background){printf("native-perf-bpf,11,1,1,1,1\n");fprintf(stderr,"native-perf-bpf-counts,%llu,%llu\n",(unsigned long long)first,(unsigned long long)last);}
 result("bpf-perf-attachment",0);
}
static void console_write(int fd,const char *text)
{size_t length=strlen(text);require(write(fd,text,length)==(ssize_t)length,"virtual console write");}
static void console_calls(void)
{
 /* One foreground owner allocates a separate VT; pressure callers use PTYs. */
 if(background)return;
 int control=open("/dev/tty0",O_RDWR|O_NOCTTY|O_CLOEXEC);require(control>=0,"virtual console control");
 struct vt_stat before,after;require(ioctl(control,VT_GETSTATE,&before)==0,"active console state");
 int number=0;require(ioctl(control,VT_OPENQRY,&number)==0&&number>0&&number!=before.v_active,"unused console");
 char path[64];snprintf(path,sizeof(path),"/dev/tty%d",number);int terminal=open(path,O_RDWR|O_NOCTTY|O_CLOEXEC);require(terminal>=0,"unused console open");
 int mode=-1;require(ioctl(terminal,KDGETMODE,&mode)==0&&mode==KD_TEXT,"console text mode");
 snprintf(path,sizeof(path),"/dev/vcsa%d",number);int attributes=open(path,O_RDONLY|O_CLOEXEC);require(attributes>=0,"console attributes open");
 unsigned char header[4];require(pread(attributes,header,sizeof(header),0)==sizeof(header)&&header[0]>=4&&header[1]>=16,"console geometry");
 unsigned rows=header[0],columns=header[1];struct winsize window;
 require(ioctl(terminal,TIOCGWINSZ,&window)==0&&window.ws_row==rows&&window.ws_col==columns,"console window geometry");
 snprintf(path,sizeof(path),"/dev/vcs%d",number);int screen=open(path,O_RDONLY|O_CLOEXEC);require(screen>=0,"console screen open");
 snprintf(path,sizeof(path),"/dev/vcsu%d",number);int unicode=open(path,O_RDONLY|O_CLOEXEC);require(unicode>=0,"Unicode console open");
 console_write(terminal,"\033%G");uint32_t codepoint;
 require(pread(unicode,&codepoint,sizeof(codepoint),0)==sizeof(codepoint),"Unicode screen initialization");
 console_write(terminal,"\033[2J\033[HF1-console\033[2;5HXY\033[31mR\033[0m");
 char bytes[16]={0};require(pread(screen,bytes,10,0)==10&&!memcmp(bytes,"F1-console",10),"console first line");
 require(pread(screen,bytes,3,columns+4)==3&&!memcmp(bytes,"XYR",3),"console cursor positioning");
 unsigned char color;require(pread(attributes,&color,1,4+2*(columns+6)+1)==1&&(color&7)==4,"console color attribute");
 require(pread(attributes,header,sizeof(header),0)==sizeof(header)&&header[2]==7&&header[3]==1,"console cursor readback");
 console_write(terminal,"\033[2;5H\033[3X");
 require(pread(screen,bytes,3,columns+4)==3&&!memcmp(bytes,"   ",3),"console erase characters");
 console_write(terminal,"\033[3;1H\342\230\203");
 require(pread(unicode,&codepoint,sizeof(codepoint),2*columns*sizeof(codepoint))==sizeof(codepoint)&&codepoint==0x2603,"console UTF-8 codepoint");
 char scroll[64];snprintf(scroll,sizeof(scroll),"\033[%u;1Hline1\r\nline2",rows);console_write(terminal,scroll);
 require(pread(screen,bytes,5,(rows-2)*columns)==5&&!memcmp(bytes,"line1",5),"console scrolled line");
 require(pread(screen,bytes,5,(rows-1)*columns)==5&&!memcmp(bytes,"line2",5),"console bottom line");
 close_fd(unicode);close_fd(screen);close_fd(attributes);close_fd(terminal);
 /* TTY cleanup runs on a work queue after the last descriptor closes. */
 int released;unsigned retries=0;
 while((released=ioctl(control,VT_DISALLOCATE,number))<0&&errno==EBUSY&&retries<100){
  struct timespec pause={.tv_nsec=10000000};nanosleep(&pause,NULL);++retries;
 }
 fprintf(stderr,"native-console-release,%u,%d\n",retries,released<0?errno:0);
 require(released==0,"console release");
 require(ioctl(control,VT_GETSTATE,&after)==0&&after.v_active==before.v_active&&after.v_state==before.v_state,"active console unchanged");
 snprintf(path,sizeof(path),"/dev/vcs%d",number);require(access(path,F_OK)==-1&&errno==ENOENT,"released screen removed");
 close_fd(control);result("virtual-console",0);
}
static void keyboard_read(int fd,const unsigned char *expected,size_t length)
{
 unsigned char bytes[32];size_t copied=0;int valid=1;
 while(copied<length){
  struct pollfd ready={.fd=fd,.events=POLLIN};
  if(poll(&ready,1,5000)!=1||!(ready.revents&POLLIN)){valid=0;break;}
  ssize_t count=read(fd,bytes+copied,length-copied);
  if(count<=0){valid=0;break;}copied+=count;
 }
 if(!valid||copied!=length||memcmp(bytes,expected,length)){
  fprintf(stderr,"native-keyboard-bytes,%zu,",copied);
  for(size_t i=0;i<copied;++i)fprintf(stderr,"%02x",bytes[i]);
  fprintf(stderr,"\n");
 }
 require(valid&&copied==length&&!memcmp(bytes,expected,length),"keyboard input bytes");
}
static void keyboard_calls(void)
{
 if(background&&!getenv("RT_NATIVE_KEYBOARD_BACKGROUND"))return;
 int control=open("/dev/tty0",O_RDWR|O_NOCTTY|O_CLOEXEC);require(control>=0,"keyboard console control");
 struct vt_stat before,after;require(ioctl(control,VT_GETSTATE,&before)==0,"keyboard original console");
 int number=0;require(ioctl(control,VT_OPENQRY,&number)==0&&number>0&&number!=before.v_active,"keyboard unused console");
 char path[64];snprintf(path,sizeof(path),"/dev/tty%d",number);
 int terminal=open(path,O_RDWR|O_NOCTTY|O_CLOEXEC);require(terminal>=0,"keyboard terminal open");
 int original_mode;struct termios original,attributes;
 require(ioctl(terminal,KDGKBMODE,&original_mode)==0&&tcgetattr(terminal,&original)==0,"keyboard original modes");
 attributes=original;cfmakeraw(&attributes);require(tcsetattr(terminal,TCSANOW,&attributes)==0,"keyboard raw terminal");
 require(ioctl(terminal,KDSKBMODE,K_MEDIUMRAW)==0,"keyboard medium raw mode");
 require(ioctl(control,VT_ACTIVATE,number)==0&&ioctl(control,VT_WAITACTIVE,number)==0,"keyboard activate reader console");
 int serial=open("/dev/ttyS0",O_WRONLY|O_NOCTTY|O_CLOEXEC);require(serial>=0,"keyboard ready serial channel");
 const char raw_ready[]="native-keyboard-ready,0\n";
 require(write(serial,raw_ready,sizeof(raw_ready)-1)==sizeof(raw_ready)-1,"keyboard raw ready");
 const unsigned char raw[]={30,158,42,48,176,170,28,156};keyboard_read(terminal,raw,sizeof(raw));
 require(ioctl(terminal,KDSKBMODE,K_UNICODE)==0,"keyboard Unicode mode");
 attributes=original;attributes.c_iflag=ICRNL;attributes.c_oflag=0;attributes.c_lflag=ICANON;
 require(tcsetattr(terminal,TCSANOW,&attributes)==0,"keyboard canonical terminal without echo");
 const char text_ready[]="native-keyboard-ready,1\n";
 require(write(serial,text_ready,sizeof(text_ready)-1)==sizeof(text_ready)-1,"keyboard text ready");
 const unsigned char text[]="Ab\n";keyboard_read(terminal,text,sizeof(text)-1);
 require(ioctl(terminal,KDSKBMODE,original_mode)==0&&tcsetattr(terminal,TCSANOW,&original)==0,"keyboard modes restored");
 require(ioctl(control,VT_ACTIVATE,before.v_active)==0&&ioctl(control,VT_WAITACTIVE,before.v_active)==0,"keyboard original console restored");
 require(ioctl(control,VT_GETSTATE,&after)==0&&after.v_active==before.v_active,"keyboard active console readback");
 close_fd(serial);close_fd(terminal);
 int released;unsigned retries=0;
 while((released=ioctl(control,VT_DISALLOCATE,number))<0&&errno==EBUSY&&retries<100){struct timespec pause={.tv_nsec=10000000};nanosleep(&pause,NULL);++retries;}
 if(!background)fprintf(stderr,"native-keyboard-release,%u,%d\n",retries,released<0?errno:0);
 require(released==0,"keyboard console release");close_fd(control);
 if(!background)printf("native-keyboard,1e9e2a30b0aa1c9c,41620a\n");
 result("keyboard-input",0);
}
static void mount_calls(void)
{
 char directory[]="/tmp/rt-mount-XXXXXX",mounted[256],bound[256],moved[256],path[512],alias[512];
 require(mkdtemp(directory)!=NULL,"mount directory");
 snprintf(mounted,sizeof(mounted),"%s/source",directory);snprintf(bound,sizeof(bound),"%s/bind",directory);snprintf(moved,sizeof(moved),"%s/moved",directory);
 require(mkdir(mounted,0700)==0&&mkdir(bound,0700)==0&&mkdir(moved,0700)==0,"mount points");
 struct statx original,source,target;
 require(statx(AT_FDCWD,mounted,0,STATX_MNT_ID,&original)==0&&(original.stx_mask&STATX_MNT_ID),"original mount ID");
 require(mount("none",mounted,"tmpfs",MS_NODEV|MS_NOSUID,"size=1048576,mode=0700")==0,"tmpfs mount");
 require(mount(NULL,mounted,NULL,MS_PRIVATE,NULL)==0,"private mount propagation");
 struct statfs filesystem;require(statfs(mounted,&filesystem)==0&&filesystem.f_type==TMPFS_MAGIC,"tmpfs type");
 require(statx(AT_FDCWD,mounted,0,STATX_MNT_ID,&source)==0&&(source.stx_mask&STATX_MNT_ID)&&source.stx_mnt_id!=original.stx_mnt_id,"new mount ID");
 snprintf(path,sizeof(path),"%s/data",mounted);int fd=open(path,O_CREAT|O_EXCL|O_RDWR|O_CLOEXEC,0600);require(fd>=0,"mounted file open");
 const char text[]="mount-state";char expected[sizeof(text)],copy[sizeof(text)];memcpy(expected,text,sizeof(text));
 require(write(fd,text,sizeof(text))==sizeof(text),"mounted file bytes");
 require(mount(mounted,bound,NULL,MS_BIND,NULL)==0,"bind mount");
 require(mount(bound,moved,NULL,MS_MOVE,NULL)==0,"move mount");
 require(statx(AT_FDCWD,moved,0,STATX_MNT_ID,&target)==0&&(target.stx_mask&STATX_MNT_ID)&&target.stx_mnt_id!=source.stx_mnt_id&&target.stx_mnt_id!=original.stx_mnt_id,"bind mount ID");
 struct stat a,b;snprintf(alias,sizeof(alias),"%s/data",moved);
 require(fstat(fd,&a)==0&&stat(alias,&b)==0&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino,"bind file identity");
 int reader=open(alias,O_RDONLY|O_CLOEXEC);require(reader>=0,"bind file open");
 require(read(reader,copy,sizeof(copy))==sizeof(copy)&&!memcmp(copy,expected,sizeof(copy)),"bind file bytes");close_fd(reader);
 snprintf(alias,sizeof(alias),"%s/data",bound);require(access(alias,F_OK)==-1&&errno==ENOENT,"old bind point empty");
 require(mount(NULL,moved,NULL,MS_REMOUNT|MS_BIND|MS_RDONLY|MS_NODEV|MS_NOSUID,NULL)==0,"read-only bind remount");
 snprintf(alias,sizeof(alias),"%s/data",moved);int refused=open(alias,O_WRONLY|O_CLOEXEC);
 require(refused==-1&&errno==EROFS,"read-only bind write refused");
 expected[0]='M';require(pwrite(fd,expected,1,0)==1,"original mount remains writable");
 reader=open(alias,O_RDONLY|O_CLOEXEC);require(reader>=0,"read-only bind read open");
 require(read(reader,copy,sizeof(copy))==sizeof(copy)&&!memcmp(copy,expected,sizeof(copy)),"shared bytes after remount");close_fd(reader);
 require(syncfs(fd)==0,"mounted syncfs");close_fd(fd);
 require(umount2(moved,0)==0,"bind unmount");
 require(statx(AT_FDCWD,moved,0,STATX_MNT_ID,&target)==0&&target.stx_mnt_id==original.stx_mnt_id,"bind mount ID restored");
 require(unlink(path)==0&&umount2(mounted,0)==0,"source cleanup and unmount");
 require(access(path,F_OK)==-1&&errno==ENOENT,"source mount detached");
 require(statx(AT_FDCWD,mounted,0,STATX_MNT_ID,&target)==0&&target.stx_mnt_id==original.stx_mnt_id,"source mount ID restored");
 require(rmdir(moved)==0&&rmdir(bound)==0&&rmdir(mounted)==0&&rmdir(directory)==0,"mount directory cleanup");result("mount-lifecycle",0);
}
int main(int argc,char **argv)
{
 /* Select existing workloads for matched component controls.  With no
  * arguments the complete native regression workload remains unchanged. */
 if(argc>1){
  for(int i=1;i<argc;++i){
   if(!strcmp(argv[i],"files"))file_calls();
   else if(!strcmp(argv[i],"scheduler"))scheduler_calls();
   else if(!strcmp(argv[i],"unix"))unix_calls();
   else if(!strcmp(argv[i],"unix-stream"))unix_calls_mode(SOCK_STREAM,"unix-stream-descriptors");
   else if(!strcmp(argv[i],"internet"))internet_calls();
   else if(!strcmp(argv[i],"bpf")){bpf_map_calls();bpf_program_calls();bpf_map_program_calls();}
   else{fprintf(stderr,"unknown workload: %s\n",argv[i]);return 2;}
  }
  return 0;
 }
 const char *ready=getenv("RT_WORKLOAD_READY_FD");background=ready!=NULL;long descriptor=-1;
 if(ready){char *end;descriptor=strtol(ready,&end,10);require(!*end&&descriptor>=0&&descriptor<=INT32_MAX,"ready descriptor");checks=0;}
 unsigned long rounds=0;
 do{
  file_calls();memory_calls();pipe_calls();unix_calls();internet_calls();event_calls();process_calls();terminal_calls();
  terminal_discipline_calls();sparse_file_calls();task_context_calls();scheduler_calls();x86_segment_calls();x86_signal_calls();x86_migration_calls();x86_ptrace_calls();x86_watchpoint_calls();pi_futex_calls();robust_pi_calls();proc_system_calls();bpf_map_calls();bpf_map_variants();bpf_program_calls();bpf_map_program_calls();bpf_perf_calls();console_calls();keyboard_calls();mount_calls();device_sysfs_calls();perf_event_calls();cpu_hotplug_calls();++rounds;
  if(background&&rounds==1){int64_t pid=getpid();require(write(descriptor,&pid,sizeof(pid))==sizeof(pid),"ready acknowledgement");close_fd(descriptor);checks=0;}
 }while(background&&access("/tmp/rt-native-stop",F_OK)!=0);
 if(background)printf("native-pressure,%lu,0\n",rounds);
 return 0;
}
