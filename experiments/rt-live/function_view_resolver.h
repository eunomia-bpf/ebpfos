/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FUNCTION_VIEW_RESOLVER_H
#define RT_FUNCTION_VIEW_RESOLVER_H
#include <errno.h>
#include <linux/types.h>
#include <sys/syscall.h>
#include <unistd.h>
#include "function_view_update.h"
/* One process owner serializes the connected request/response pipes. Normal
 * pipe SIGPIPE semantics apply. The privileged resolver uses a pidfd for the
 * requester to copy its selected base; that descriptor stays stable while the
 * owner is locked. A reply names a live, inspectable courier holding an
 * already checked view. The courier keeps it until the requester's ack.
 * pidfd_getfd enforces ordinary ptrace permissions and returns a cloexec fd.
 * The resolver itself need not become inspectable by the requester.
 */
struct rt_function_view_resolution { __u32 native_function,version; __u64 generation; };
struct rt_function_view_resolution_request {struct rt_function_view_resolution request;__s32 base;};
struct rt_function_view_offer {__s32 owner,descriptor,error;};
struct rt_function_view_resolver {int request_fd,response_fd;struct rt_function_view_resolution request;};
static inline int rt_function_view_transfer(int descriptor,void *data,unsigned size,int writing)
{
 char *next=(char *)data;
 while(size){
  ssize_t count=writing?write(descriptor,next,size):read(descriptor,next,size);
  if(count<0&&errno==EINTR)continue;
  if(count<0)return -1;
  if(!count){errno=ECONNRESET;return -1;}
  next+=count;size-=count;
 }
 return 0;
}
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
 if(rt_function_view_transfer(resolver->request_fd,&request,sizeof(request),1))return -1;
 if(rt_function_view_transfer(resolver->response_fd,&offer,sizeof(offer),0))return -1;
 descriptor=rt_function_view_pull(&offer);error=errno;
 if(rt_function_view_transfer(resolver->request_fd,&ack,1,1)){
  error=errno;if(descriptor>=0)close(descriptor);errno=error;return -1;
 }
 errno=error;return descriptor;
}
#endif
