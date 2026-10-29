/* SPDX-License-Identifier: GPL-2.0-only */
/* Host diagnostic of the same stopped-epoch adapter used by the KVM case. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../link/epoch_snapshot.h"
struct frame {struct rt_epoch_population_header header;unsigned char data[32];};
static unsigned checks;
#define CHECK(c) do {++checks;if(!(c)){fprintf(stderr,"line %d: %s\n",__LINE__,#c);return 1;}} while(0)
int main(void)
{
 unsigned char allocation[96],saved[96],backup[64],other_backup[64];
 void *targets[2],*other_targets[2];struct frame frame,other_frame;
 struct rt_epoch_snapshot first={.targets=targets,.backup=backup,.capacity=2,.record_bytes=16};
 struct rt_epoch_snapshot other={.targets=other_targets,.backup=other_backup,.capacity=2,.record_bytes=16};
 memset(allocation,0x5a,sizeof(allocation));memcpy(saved,allocation,sizeof(saved));
 CHECK(!rt_epoch_snapshot_begin(&first,&frame,sizeof(frame)));
 CHECK(!rt_epoch_snapshot_add(&first,&frame,allocation));
 int duplicate=rt_epoch_snapshot_add(&first,&frame,allocation+8);
 printf("overlapping_span_admission,%d\n",duplicate);
#ifdef BEFORE_FIX
 if(!duplicate){
  rt_epoch_snapshot_finish(&first,&frame);memset(frame.data,0x11,16);memset(frame.data+16,0x22,16);
  CHECK(!rt_epoch_snapshot_commit(&first,&frame,sizeof(frame)));
  printf("first_object_overwritten_by_second,%d\n",allocation[8]==0x22);
 }
 return 0;
#else
 CHECK(duplicate==-17);CHECK(first.count==1);CHECK(!memcmp(allocation,saved,sizeof(saved)));
 CHECK(rt_epoch_snapshot_add(&first,&frame,allocation)==-17);
 CHECK(rt_epoch_snapshot_add(&first,&frame,allocation+15)==-17);
 CHECK(!rt_epoch_snapshot_add(&first,&frame,allocation+16));
 rt_epoch_snapshot_finish(&first,&frame);
 struct rt_epoch_snapshot *previous[]={&first};
 CHECK(!rt_epoch_snapshot_begin(&other,&other_frame,sizeof(other_frame)));
 CHECK(rt_epoch_snapshot_add_disjoint(&other,&other_frame,allocation,previous,1)==-17);
 CHECK(rt_epoch_snapshot_add_disjoint(&other,&other_frame,allocation+24,previous,1)==-17);
 CHECK(other.count==0);CHECK(!memcmp(allocation,saved,sizeof(saved)));
 CHECK(!rt_epoch_snapshot_add_disjoint(&other,&other_frame,allocation+32,previous,1));
 CHECK(!rt_epoch_snapshot_add_disjoint(&other,&other_frame,allocation+48,previous,1));
 rt_epoch_snapshot_finish(&other,&other_frame);
 memset(frame.data,0x33,sizeof(frame.data));memset(other_frame.data,0x44,sizeof(other_frame.data));
 CHECK(!rt_epoch_snapshot_commit(&first,&frame,sizeof(frame)));
 CHECK(!rt_epoch_snapshot_commit(&other,&other_frame,sizeof(other_frame)));
 CHECK(allocation[0]==0x33&&allocation[31]==0x33&&allocation[32]==0x44&&allocation[63]==0x44);
 rt_epoch_snapshot_restore(&other);rt_epoch_snapshot_restore(&first);
 CHECK(!memcmp(allocation,saved,sizeof(saved)));
 // A stale snapshot is not a population prepared in the current transaction.
 CHECK(!rt_epoch_snapshot_begin(&other,&other_frame,sizeof(other_frame)));
 CHECK(rt_epoch_snapshot_add_disjoint(&other,&other_frame,allocation+32,previous,1)==-22);
 CHECK(rt_epoch_snapshot_add(&other,&other_frame,0)==-22);
 CHECK(rt_epoch_snapshot_add(&other,&other_frame,(void *)(UINTPTR_MAX-7))==-22);
 // The exclusive allocation extent includes spare capacity beyond live fields.
 struct {struct rt_epoch_population_header header;unsigned char data[16];} small;
 first.record_bytes=8;first.target_bytes=8;first.storage_bytes=32;
 CHECK(!rt_epoch_snapshot_begin(&first,&small,sizeof(small)));
 CHECK(!rt_epoch_snapshot_add(&first,&small,allocation));
 CHECK(rt_epoch_snapshot_add(&first,&small,allocation+16)==-17);
 CHECK(!rt_epoch_snapshot_add(&first,&small,allocation+32));
 // Reused addresses belong to a fresh enumeration, never an earlier snapshot.
 rt_epoch_snapshot_finish(&first,&small);rt_epoch_snapshot_restore(&first);
 CHECK(!rt_epoch_snapshot_begin(&first,&small,sizeof(small)));
 CHECK(!rt_epoch_snapshot_add(&first,&small,allocation));
 printf("checks,%u\n",checks);return 0;
#endif
}
