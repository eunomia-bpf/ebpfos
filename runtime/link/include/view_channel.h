/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_VIEW_CHANNEL_H
#define RT_VIEW_CHANNEL_H
#include <sys/syscall.h>
#include <signal.h>
#include <errno.h>
#include <unistd.h>
/* Private pipe pair plus a pidfd pinned before fork. The producer retains the
 * offered descriptor until acknowledgement. pidfd_getfd performs Linux's
 * ordinary ptrace permission check and installs a CLOEXEC file reference.
 * Receipt does not select code or assert shared-state compatibility. */
struct rt_view_offer { int descriptor; };
struct rt_view_ack { int error; unsigned index; };
/* Read a complete control record; EOF cannot stand for an acknowledgement. */
static inline int rt_view_read(int channel,void *data,size_t size)
{
 size_t offset=0;
 while(offset<size){
  ssize_t got=read(channel,(char *)data+offset,size-offset);
  if(got<0&&errno==EINTR)continue;
  if(got<=0)return got<0?-errno:-EPIPE;
  offset+=got;
 }
 return 0;
}
/* Suppress only SIGPIPE caused by this write, preserving an already pending
 * signal and the caller's mask. No process-wide signal disposition changes. */
static inline int rt_view_write(int channel,const void *data,size_t size)
{
 sigset_t blocked,previous,pending;sigemptyset(&blocked);sigaddset(&blocked,SIGPIPE);
 if(sigprocmask(SIG_BLOCK,&blocked,&previous))return -errno;
 int had_signal=sigpending(&pending)?1:sigismember(&pending,SIGPIPE);
 ssize_t sent;do{sent=write(channel,data,size);}while(sent<0&&errno==EINTR);
 int error=sent==(ssize_t)size?0:sent<0?-errno:-EPROTO;
 if(error==-EPIPE&&!had_signal){struct timespec zero={0};while(sigtimedwait(&blocked,NULL,&zero)<0&&errno==EINTR){}}
 if(sigprocmask(SIG_SETMASK,&previous,NULL)&&!error)error=-errno;
 return error;
}
static inline int rt_view_send(int channel,int descriptor)
{
 struct rt_view_offer offer={descriptor};return rt_view_write(channel,&offer,sizeof(offer));
}
static inline int rt_view_receive(int channel,int producer,int *descriptor)
{
 struct rt_view_offer offer={-2};ssize_t got;
 do{got=read(channel,&offer,sizeof(offer));}while(got<0&&errno==EINTR);
 if(got<0)return -errno;
 if(got!=sizeof(offer)||offer.descriptor < -1)return -EPROTO;
 if(offer.descriptor<0){*descriptor=-1;return 0;}
 int fd=syscall(SYS_pidfd_getfd,producer,offer.descriptor,0);
 if(fd<0)return -errno;
 *descriptor=fd;return 0;
}
#endif
