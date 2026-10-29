/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <string.h>
#ifdef BEFORE_FIX
#include "../link/epoch_snapshot.h"
#else
#include "../link/epoch_capture.h"
#endif
struct frame {struct rt_epoch_population_header header;unsigned char data[16];};
#define CHECK(c) do {if(!(c)){fprintf(stderr,"%d: %s\n",__LINE__,#c);return 1;}}while(0)
int main(void)
{
 unsigned char values[2][16],backup[2][16],saved[2][16];void *targets[2][1];
 struct frame frames[2];struct rt_epoch_snapshot snapshots[2]={
  {.targets=targets[0],.backup=backup[0],.capacity=1,.record_bytes=16},
  {.targets=targets[1],.backup=backup[1],.capacity=1,.record_bytes=16}};
 memset(values,0x5a,sizeof(values));memcpy(saved,values,sizeof(values));
#ifdef BEFORE_FIX
 snapshots[0].backup=values[0];
 CHECK(!rt_epoch_snapshot_begin(&snapshots[0],&frames[0],sizeof(frames[0])));
 CHECK(!rt_epoch_snapshot_add(&snapshots[0],&frames[0],values[0]));
 rt_epoch_snapshot_finish(&snapshots[0],&frames[0]);memset(frames[0].data,0x11,16);
 CHECK(!rt_epoch_snapshot_commit(&snapshots[0],&frames[0],sizeof(frames[0])));
 rt_epoch_snapshot_restore(&snapshots[0]);
 printf("rollback_lost_original,%d\n",memcmp(values[0],saved[0],16)!=0);return 0;
#else
 struct rt_epoch_snapshot *set[]={&snapshots[0],&snapshots[1]};
 for(unsigned mode=0;mode<6;++mode){
  memset(backup,0xa5,sizeof(backup));memset(frames,0xc3,sizeof(frames));
  for(unsigned i=0;i<2;++i){
   snapshots[i].backup=backup[i];
   CHECK(!rt_epoch_snapshot_enumerate(&snapshots[i],&frames[i],sizeof(frames[i])));
   CHECK(!rt_epoch_snapshot_enumerate_add(&snapshots[i],values[i]));
   rt_epoch_snapshot_enumerate_finish(&snapshots[i]);
  }
  CHECK(backup[0][0]==0xa5&&frames[0].data[0]==0xc3);
  if(mode==0)snapshots[0].backup=values[0];
  if(mode==1)snapshots[0].backup=values[1];
  if(mode==2)snapshots[1].backup=backup[0];
  if(mode==3)snapshots[1].frame=values[0];
  if(mode==4)snapshots[1].backup=(unsigned char *)&snapshots[0];
  if(mode==5)snapshots[1].frame=targets;
  CHECK(rt_epoch_snapshot_capture_all(set,2)==-17);
  CHECK(!memcmp(values,saved,sizeof(values)));CHECK(!snapshots[0].captured&&!snapshots[1].captured);
 }
 for(unsigned i=0;i<2;++i){
  snapshots[i].backup=backup[i];
  CHECK(!rt_epoch_snapshot_enumerate(&snapshots[i],&frames[i],sizeof(frames[i])));
  CHECK(!rt_epoch_snapshot_enumerate_add(&snapshots[i],values[i]));rt_epoch_snapshot_enumerate_finish(&snapshots[i]);
 }
 CHECK(!rt_epoch_snapshot_capture_all(set,2));CHECK(!memcmp(backup,saved,sizeof(saved)));
 CHECK(!snapshots[0].ready&&!snapshots[1].ready);
 CHECK(!rt_epoch_snapshot_prepare_captured(&snapshots[0],&frames[0],sizeof(frames[0])));
 // Re-entering prepare must not overwrite the undo data with a newer value.
 memset(values[0],0x77,16);CHECK(!rt_epoch_snapshot_capture_all(set,2));CHECK(backup[0][0]==0x5a);
 CHECK(!rt_epoch_snapshot_prepare_captured(&snapshots[1],&frames[1],sizeof(frames[1])));
 for(unsigned i=0;i<2;++i){memset(frames[i].data,0x11+i,16);CHECK(!rt_epoch_snapshot_commit(set[i],&frames[i],sizeof(frames[i])));}
 rt_epoch_snapshot_restore(set[1]);rt_epoch_snapshot_restore(set[0]);CHECK(!memcmp(values,saved,sizeof(values)));
 puts("enumeration_capture_and_rollback,passed");return 0;
#endif
}
