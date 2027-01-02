/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
#include "epoch_capture.h"
static int bad_workspace;
module_param(bad_workspace,int,0600);
static int capture_group(void);
static int collect(void *buffer,unsigned int bytes)
{
 snapshot.record_bytes=layout?sizeof(struct v_epoch_new):sizeof(struct v_epoch_old);
 snapshot.target_bytes=layout?sizeof(struct v_epoch_old):sizeof(struct v_epoch_new);
 snapshot.storage_bytes=sizeof(((struct dyn_object *)0)->value);snapshot.backup=backup;
 int error=rt_epoch_snapshot_enumerate(&snapshot,buffer,bytes);if(error)return error;
 struct dyn_object *object;
 list_for_each_entry(object,&objects,node){
  void *payload=&object->value;
#ifdef RT_DYNAMIC_SPANS
  if(READ_ONCE(overlap_population)&&snapshot.count==1)
   payload=(unsigned char *)saved_objects[0]+(overlap_population==2?BYTES/2:0);
#endif
  error=rt_epoch_snapshot_enumerate_add(&snapshot,payload);if(error)return error;
 }
 rt_epoch_snapshot_enumerate_finish(&snapshot);
 if(snapshot.count){
  if(bad_workspace==1)snapshot.backup=snapshot.targets[0];
  if(bad_workspace==4)snapshot.frame=snapshot.targets[0];
 }
 return 0;
}
