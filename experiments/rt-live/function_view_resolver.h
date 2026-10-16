/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_RESOLVER_H
#define RT_FUNCTION_VIEW_RESOLVER_H
#include <errno.h>
#include <linux/types.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "function_view_update.h"
/* One process owner serializes the connected request/response pipes. Writes
 * suppress only a newly generated SIGPIPE in this thread, preserving its mask
 * and previously pending signal. The privileged resolver uses a pidfd for the
 * requester to copy its selected base; that descriptor stays stable while the
 * owner is locked. A reply names a live, inspectable courier holding an
 * already checked view. The courier keeps it until the requester's ack.
 * pidfd_getfd enforces ordinary ptrace permissions and returns a cloexec fd.
 * The resolver itself need not become inspectable by the requester.
 */
struct rt_function_view_resolution { __u32 native_function,version; __u64 generation; };
struct rt_function_view_resolution_request {struct rt_function_view_resolution request;__s32 base;};
struct rt_function_view_offer {__s32 owner,descriptor,error;};
/* Zero-initialize this record. timeout_ms=0 retains an unlimited wait; positive values bound the complete
 * exchange, including partial messages. A transport failure poisons this
 * connection: a late offer must never become the next request's response.
 * The caller still owns both descriptors and supplies a new connection for a
 * retry. An ordinary admission refusal, fully acknowledged, is reusable. */
struct rt_function_view_resolver {int request_fd,response_fd;struct rt_function_view_resolution request;int timeout_ms,failed;};
static inline int rt_function_view_transfer_until(int descriptor,void *data,unsigned size,int writing,
 const struct timespec *deadline)
{
 char *next=(char *)data;int result=-1,error,pending=0,masked=0;
 sigset_t blocked,previous,signals;
 if(writing){
  sigemptyset(&blocked);sigaddset(&blocked,SIGPIPE);
  error=pthread_sigmask(SIG_BLOCK,&blocked,&previous);if(error){errno=error;return -1;}masked=1;
  if(sigpending(&signals))goto done;
  pending=sigismember(&signals,SIGPIPE);
 }
 while(size){
  if(deadline){
   struct timespec now;long long remaining,milliseconds;int ready;
   if(clock_gettime(CLOCK_MONOTONIC,&now))goto done;
   remaining=(deadline->tv_sec-now.tv_sec)*1000000000LL+deadline->tv_nsec-now.tv_nsec;
   if(remaining<=0){errno=ETIMEDOUT;goto done;}
   milliseconds=(remaining+999999)/1000000;
   struct pollfd event={descriptor,(short)(writing?POLLOUT:POLLIN),0};
   ready=poll(&event,1,milliseconds>INT_MAX?INT_MAX:(int)milliseconds);
   if(ready<0&&errno==EINTR)continue;
   if(ready<0)goto done;
   if(!ready){errno=ETIMEDOUT;goto done;}
  }
  /* One writer owns the pipe. Keep writes within POSIX's minimum PIPE_BUF,
   * so a writable pipe cannot block on a large message after polling. */
  unsigned chunk=writing&&size>_POSIX_PIPE_BUF?_POSIX_PIPE_BUF:size;
  ssize_t count=writing?write(descriptor,next,chunk):read(descriptor,next,chunk);
  if(count<0&&errno==EINTR)continue;
  if(count<0&&(errno==EAGAIN||errno==EWOULDBLOCK)&&deadline)continue;
  if(count<0)goto done;
  if(!count){errno=ECONNRESET;goto done;}
  next+=count;size-=count;
 }
 result=0;
done:
 error=errno;
 if(masked){
  if(result<0&&error==EPIPE&&!pending){
   const struct timespec zero={0,0};
   while(sigtimedwait(&blocked,0,&zero)<0&&errno==EINTR){}
  }
  pthread_sigmask(SIG_SETMASK,&previous,0);
 }
 errno=error;return result;
}
static inline int rt_function_view_transfer(int descriptor,void *data,unsigned size,int writing)
{return rt_function_view_transfer_until(descriptor,data,size,writing,0);}
static inline int rt_function_view_pull(const struct rt_function_view_offer *offer)
{
 int peer,result,error;
 if(offer->error){errno=offer->error;return -1;}
 peer=syscall(SYS_pidfd_open,offer->owner,0);if(peer<0)return -1;
 result=syscall(SYS_pidfd_getfd,peer,offer->descriptor,0);error=errno;close(peer);errno=error;return result;
}
/* prepare callback for rt_function_view_update_prepared. The resolver derives
 * from the supplied current base and preserves unaffected checked exports.
 * Neither peer changes objects in this mm. The usual apply/rollback contract
 * remains in force; remote admission runs before selection changes. No raw
 * code address is transferred and no ordinary call enters this protocol.
 */
static inline int rt_function_view_resolve(int selected,void *argument)
{
 struct rt_function_view_resolver *resolver=(struct rt_function_view_resolver *)argument;
 struct rt_function_view_resolution_request request={resolver->request,selected};
 struct rt_function_view_offer offer={0};int descriptor,error;char ack='a';
 struct timespec limit,*deadline=0;
 if(resolver->failed){errno=EPIPE;return -1;}
 if(resolver->timeout_ms<0){errno=EINVAL;return -1;}
 if(resolver->timeout_ms){
  if(clock_gettime(CLOCK_MONOTONIC,&limit))return -1;
  limit.tv_sec+=resolver->timeout_ms/1000;limit.tv_nsec+=(resolver->timeout_ms%1000)*1000000L;
  if(limit.tv_nsec>=1000000000L){limit.tv_nsec-=1000000000L;limit.tv_sec++;}deadline=&limit;
 }
 if(rt_function_view_transfer_until(resolver->request_fd,&request,sizeof(request),1,deadline))goto failed;
 if(rt_function_view_transfer_until(resolver->response_fd,&offer,sizeof(offer),0,deadline))goto failed;
 descriptor=rt_function_view_pull(&offer);error=errno;
 if(rt_function_view_transfer_until(resolver->request_fd,&ack,1,1,deadline)){
  error=errno;if(descriptor>=0)close(descriptor);errno=error;goto failed;
 }
 errno=error;return descriptor;
failed:
 resolver->failed=1;return -1;
}
#endif
