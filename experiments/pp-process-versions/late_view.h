/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include <unistd.h>
#include <errno.h>
/* Only cold process coordination uses this shared page and pipe message.
 * The imported view remains an ordinary file reference. */
struct pp_late_progress {unsigned long batches[2];};
struct pp_late_notice {int owner,descriptor;unsigned version;
#ifdef PP_DELEGATED_VIEWS
 int supervisor;
#endif
};
static int pp_late_transfer(int descriptor,void *data,unsigned bytes,int writing)
{
 unsigned char *p=(unsigned char*)data;
 while(bytes){
  ssize_t count=writing?write(descriptor,p,bytes):read(descriptor,p,bytes);
  if(count<0&&errno==EINTR)continue;
  if(count<=0)return -1;
  p+=count;bytes-=count;
 }
 return 0;
}
