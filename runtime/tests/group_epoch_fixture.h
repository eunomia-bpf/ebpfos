/* SPDX-License-Identifier: GPL-2.0-only */
/* Second independent population for the multi-population epoch diagnostic. */
static union {struct v_epoch_old old;struct v_epoch_new next;} second_objects[3];
static void *second_targets[3];static unsigned char second_backup[3*BYTES];
static struct rt_epoch_snapshot second_snapshot={.targets=second_targets,.backup=second_backup,.capacity=3,.record_bytes=BYTES};
struct second_frame {struct rt_epoch_population_header header;unsigned char data[3*BYTES];};
static struct second_frame second_source,second_target;
static unsigned int second_layout,second_saved_layout,second_applies,second_undoes;
static int fail_second,bad_second;
#ifdef RT_DYNAMIC_SPANS
static int overlap_second;
module_param(overlap_second,int,0600);
#endif
module_param(second_layout,uint,0400);module_param(second_applies,uint,0400);module_param(second_undoes,uint,0400);
module_param(fail_second,int,0600);module_param(bad_second,int,0600);
static int second_prepare(void *buffer,unsigned int bytes)
{
 int error=rt_epoch_snapshot_begin(&second_snapshot,buffer,bytes);if(error)return error;
 second_saved_layout=second_layout;++second_applies;
 struct rt_epoch_snapshot *previous[]={&snapshot};
 for(unsigned int i=0;i<3;++i){
  void *payload=&second_objects[i];
#ifdef RT_DYNAMIC_SPANS
  if(READ_ONCE(overlap_second)&&i==0&&snapshot.count)
   payload=(unsigned char *)snapshot.targets[0]+(overlap_second==2?BYTES/2:0);
#endif
  error=rt_epoch_snapshot_add_disjoint(&second_snapshot,buffer,payload,previous,1);if(error)return error;
 }
 rt_epoch_snapshot_finish(&second_snapshot,buffer);
 if(READ_ONCE(bad_second))((struct second_frame *)buffer)->header.count=4;
 return 0;
}
static int second_commit(const void *buffer,unsigned int bytes,unsigned int reverse)
{
 const struct second_frame *frame=buffer;int error;
 if(reverse>1||bytes!=sizeof(*frame)||!second_snapshot.ready||frame->header.count!=3)return -EINVAL;
 for(unsigned int i=0;i<3;++i){
  if(READ_ONCE(fail_second)==i+1){memcpy(second_snapshot.targets[i],frame->data+i*BYTES,BYTES);return -ECANCELED;}
 }
 error=rt_epoch_snapshot_commit(&second_snapshot,buffer,bytes);if(!error)second_layout=reverse?0:1;return error;
}
static int second_restore(void)
{if(second_snapshot.ready){rt_epoch_snapshot_restore(&second_snapshot);second_layout=second_saved_layout;++second_undoes;}return 0;}
__bpf_kfunc_start_defs();
__bpf_kfunc int bpf_v_second_prepare(void *buffer,unsigned int buffer__sz){return second_prepare(buffer,buffer__sz);}
__bpf_kfunc int bpf_v_second_commit(const void *buffer,unsigned int buffer__sz,unsigned int reverse){return second_commit(buffer,buffer__sz,reverse);}
__bpf_kfunc int bpf_v_second_restore(void){return second_restore();}
__bpf_kfunc_end_defs();
static unsigned int native_started;
static int group_conversion(unsigned int action,bool reverse)
{
 int error=0,other;
 if(action==RT_EPOCH_UNDO){
  if(native_started>=2)error=second_restore();
  if(native_started>=1){other=conversion(RT_EPOCH_UNDO,reverse);if(!error)error=other;}
  native_started=0;return error;
 }
 if(action!=RT_EPOCH_APPLY)return -EINVAL;
 native_started=1;error=conversion(RT_EPOCH_PREPARE_ONLY,reverse);if(error)return error;
 native_started=2;error=second_prepare(&second_source,sizeof(second_source));if(error)return error;
 if(second_source.header.count>3)return -E2BIG;
 second_target.header=second_source.header;
 for(unsigned int i=0;i<second_source.header.count;++i){
  ++native_conversions;
  error=reverse?gm_migrate_reverse_generated(second_source.data+i*BYTES,BYTES,second_target.data+i*BYTES,BYTES):
   gm_migrate_generated(second_source.data+i*BYTES,BYTES,second_target.data+i*BYTES,BYTES);
  if(error)return error;
 }
 error=conversion(RT_EPOCH_COMMIT_ONLY,reverse);if(error)return error;
 return second_commit(&second_target,sizeof(second_target),reverse);
}
static int second_set(const char *text,const struct kernel_param *unused)
{unsigned long value;int error=kstrtoul(text,10,&value);if(error)return error;if(second_layout)second_objects[1].next.a=value;else second_objects[1].old.a=value;return 0;}
static const struct kernel_param_ops second_ops={.set=second_set};
module_param_cb(second,&second_ops,NULL,0200);
static ssize_t second_read(struct file *file,char __user *buffer,size_t bytes,loff_t *offset)
{return simple_read_from_buffer(buffer,bytes,offset,second_objects,sizeof(second_objects));}
static const struct proc_ops second_proc_ops={.proc_read=second_read};
static int second_init(void)
{
 for(unsigned int i=0;i<3;++i){second_objects[i].old.a=31+i;second_objects[i].old.b=41+i;}
 return proc_create("dyn_epoch_second",0400,NULL,&second_proc_ops)?0:-ENOMEM;
}
