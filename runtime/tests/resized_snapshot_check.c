/* SPDX-License-Identifier: GPL-2.0-only */
#include <assert.h>
#include <limits.h>
#include <string.h>
#include "../link/epoch_snapshot.h"
struct frame {struct rt_epoch_population_header header;unsigned char data[128];};
int main(void)
{
 unsigned char objects[2][64],original[2][64],backup[128];void *targets[2];
 const struct rt_epoch_range stable[]={ {8,8} };
 struct rt_epoch_snapshot snapshot={.targets=targets,.backup=backup,.capacity=2,
  .record_bytes=24,.target_bytes=40,.storage_bytes=64,.preserved=stable,.preserved_count=1};
 struct frame source={0},target={0};
 for(unsigned reverse=0;reverse<2;++reverse){
  snapshot.record_bytes=reverse?40:24;snapshot.target_bytes=reverse?24:40;
  unsigned source_bytes=8+2*snapshot.record_bytes,target_bytes=8+2*snapshot.target_bytes;
  memset(objects,0xa5,sizeof(objects));memcpy(original,objects,sizeof(objects));
  memset(&source,0xcc,sizeof(source));memset(&target,0x71,sizeof(target));
  assert(rt_epoch_snapshot_begin(&snapshot,&source,source_bytes)==0);
  for(unsigned i=0;i<2;++i)assert(rt_epoch_snapshot_add(&snapshot,&source,objects[i])==0);
  assert(rt_epoch_snapshot_add(&snapshot,&source,objects[0])==-7);
  rt_epoch_snapshot_finish(&snapshot,&source);target.header=source.header;
  for(unsigned i=0;i<2;++i){
   for(unsigned j=0;j<snapshot.record_bytes;++j)
    assert(source.data[i*snapshot.record_bytes+j]==(j>=8&&j<16?0:0xa5));
   for(unsigned j=8;j<16;++j)assert(backup[i*64+j]==0);
  }
  /* A partial commit must restore the entire allocator extent, including
   * bytes outside either logical record, while live state stays in place. */
  rt_epoch_snapshot_write(&snapshot,objects[0],target.data);
  memset(objects[0]+8,0x53,8);rt_epoch_snapshot_restore(&snapshot);
  memcpy(original[0]+8,objects[0]+8,8);assert(!memcmp(objects,original,sizeof(objects)));
  assert(rt_epoch_snapshot_begin(&snapshot,&source,source_bytes)==0);
  for(unsigned i=0;i<2;++i)assert(rt_epoch_snapshot_add(&snapshot,&source,objects[i])==0);
  rt_epoch_snapshot_finish(&snapshot,&source);
  assert(rt_epoch_snapshot_commit(&snapshot,&target,target_bytes+1)==-22);
  assert(!memcmp(objects,original,sizeof(objects)));
  assert(rt_epoch_snapshot_commit(&snapshot,&target,target_bytes)==0);
  for(unsigned i=0;i<2;++i)for(unsigned j=0;j<64;++j)
   assert(objects[i][j]==(j>=8&&j<16?original[i][j]:j<snapshot.target_bytes?0x71:0));
  rt_epoch_snapshot_restore(&snapshot);assert(!memcmp(objects,original,sizeof(objects)));
 }
 snapshot.storage_bytes=23;assert(rt_epoch_snapshot_begin(&snapshot,&source,88)==-22);
 snapshot.storage_bytes=64;snapshot.target_bytes=12;
 assert(rt_epoch_snapshot_begin(&snapshot,&source,88)==-22);
 snapshot.target_bytes=40;snapshot.capacity=UINT_MAX;
 assert(rt_epoch_snapshot_begin(&snapshot,&source,88)==-7);
 return 0;
}
