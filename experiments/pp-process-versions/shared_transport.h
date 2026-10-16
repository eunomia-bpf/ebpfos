/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <sys/socket.h>
#include <string.h>
#include <unistd.h>
#ifdef PP_PIPE_CHANNELS
static int shared_send(int channel,char tag,int descriptor)
{if(descriptor>=0)return -1;return write(channel,&tag,1)==1?0:-1;}
static int shared_receive(int channel,char expected,int *descriptor)
{char tag;if(descriptor)return -1;return read(channel,&tag,1)==1&&tag==expected?0:-1;}
#else
/* SOCK_SEQPACKET keeps a descriptor and its phase token in one message. */
static int shared_send(int socket,char tag,int descriptor)
{
 struct iovec data={&tag,1};
 union {struct cmsghdr alignment;char bytes[CMSG_SPACE(sizeof(int))];} control;
 struct msghdr message;memset(&message,0,sizeof(message));
 message.msg_iov=&data;message.msg_iovlen=1;
 if(descriptor>=0){
  memset(&control,0,sizeof(control));message.msg_control=control.bytes;message.msg_controllen=sizeof(control);
  struct cmsghdr *header=CMSG_FIRSTHDR(&message);header->cmsg_level=SOL_SOCKET;header->cmsg_type=SCM_RIGHTS;header->cmsg_len=CMSG_LEN(sizeof(int));
  memcpy(CMSG_DATA(header),&descriptor,sizeof(descriptor));
 }
 return sendmsg(socket,&message,MSG_NOSIGNAL)==1?0:-1;
}
static int shared_receive(int socket,char expected,int *descriptor)
{
 char tag=0;struct iovec data={&tag,1};
 union {struct cmsghdr alignment;char bytes[CMSG_SPACE(sizeof(int))];} control;
 struct msghdr message;memset(&message,0,sizeof(message));memset(&control,0,sizeof(control));
 message.msg_iov=&data;message.msg_iovlen=1;message.msg_control=control.bytes;message.msg_controllen=sizeof(control);
 if(recvmsg(socket,&message,MSG_CMSG_CLOEXEC)!=1)return -1;
 struct cmsghdr *header=CMSG_FIRSTHDR(&message);int fd=-1;
 if(header && header->cmsg_level==SOL_SOCKET && header->cmsg_type==SCM_RIGHTS && header->cmsg_len==CMSG_LEN(sizeof(int)))memcpy(&fd,CMSG_DATA(header),sizeof(fd));
 if(tag!=expected || message.msg_flags&(MSG_TRUNC|MSG_CTRUNC) || (descriptor==NULL)!=(fd<0)){
  if(fd>=0)close(fd);return -1;
 }
 if(descriptor)*descriptor=fd;
 return 0;
}
#endif
