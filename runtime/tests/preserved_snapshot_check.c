/* SPDX-License-Identifier: GPL-2.0-only */
/* Host diagnostic: the excluded region is inaccessible throughout the epoch. */
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#include "../link/epoch_snapshot.h"
int main(void)
{
 unsigned int page=sysconf(_SC_PAGESIZE),bytes=3*page;
 unsigned char *object=mmap(NULL,bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(object!=MAP_FAILED);memset(object,0xc3,bytes);
 unsigned int frame_bytes=sizeof(struct rt_epoch_population_header)+bytes;
 void *frame=malloc(frame_bytes);unsigned char *backup=malloc(bytes);void *targets[1];
 const struct rt_epoch_range preserved[]={{page,page}};
 struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=1,.record_bytes=bytes,
  .preserved=preserved,.preserved_count=1};
 assert(!mprotect(object+page,page,PROT_NONE));
 assert(!rt_epoch_snapshot_begin(&snapshot,frame,frame_bytes));
 assert(!rt_epoch_snapshot_add(&snapshot,frame,object));rt_epoch_snapshot_finish(&snapshot,frame);
 for(unsigned int i=page;i<2*page;++i)assert(!rt_epoch_records(frame)[i]&&!backup[i]);
 memset(rt_epoch_records(frame),0x5a,bytes); /* Even poisoned excluded bytes cannot be committed. */
 assert(!rt_epoch_snapshot_commit(&snapshot,frame,frame_bytes));
 assert(object[0]==0x5a&&object[bytes-1]==0x5a);
 rt_epoch_snapshot_restore(&snapshot);assert(object[0]==0xc3&&object[bytes-1]==0xc3);
 assert(!mprotect(object+page,page,PROT_READ|PROT_WRITE));
 for(unsigned int i=0;i<bytes;++i)assert(object[i]==0xc3);
 const struct rt_epoch_range bad[][2]={{{page,0},{0,0}},{{bytes,1},{0,0}},{{page,page},{page,1}}};
 for(unsigned int i=0;i<3;++i){snapshot.preserved=bad[i];snapshot.preserved_count=i==2?2:1;
  assert(rt_epoch_snapshot_begin(&snapshot,frame,frame_bytes)==-22&&!snapshot.ready&&!snapshot.count);}
 free(frame);free(backup);munmap(object,bytes);return 0;
}
