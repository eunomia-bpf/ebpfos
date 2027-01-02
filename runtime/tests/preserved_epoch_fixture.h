/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Private source population with real live list, lock and reference fields. */
static LIST_HEAD(preserved_objects);
static const struct rt_epoch_range preserved_ranges[]=GM_PRESERVED_RANGES;
static void preserved_create(struct dyn_object *object)
{
 struct v_preserved_state *state=&object->value.old.stable;
 spin_lock_init(&state->lock);refcount_set(&state->refs,1);state->owner=object;
 list_add_tail(&state->node,&preserved_objects);
}
static void preserved_change(struct dyn_object *object)
{
 struct v_preserved_state *state=&object->value.old.stable;
 spin_lock(&state->lock);refcount_inc(&state->refs);state->owner=object_cache;
 refcount_dec(&state->refs);spin_unlock(&state->lock);
}
static void preserved_remove(struct dyn_object *object)
{list_del(&object->value.old.stable.node);}
static int preserved_valid(void)
{
 struct dyn_object *object;struct list_head *node=preserved_objects.next;unsigned int count=0;
 list_for_each_entry(object,&objects,node){
  struct v_preserved_state *state=&object->value.old.stable;
  if(node!=&state->node||node->next->prev!=node||node->prev->next!=node||
     refcount_read(&state->refs)!=1||!state->owner||
     (state->owner!=object&&state->owner!=object_cache)||!spin_trylock(&state->lock))return 0;
  spin_unlock(&state->lock);node=node->next;++count;
 }
 return count==live&&node==&preserved_objects&&node->prev->next==node;
}
static int preserved_get(char *buffer,const struct kernel_param *unused)
{return scnprintf(buffer,PAGE_SIZE,"%d\n",preserved_valid());}
static const struct kernel_param_ops preserved_ops={.get=preserved_get};
module_param_cb(preserved_valid,&preserved_ops,NULL,0400);
static int preserved_frame(const struct rt_epoch_snapshot *snapshot,const void *frame)
{
 const unsigned char *data=rt_epoch_const_records(frame);
 for(unsigned int i=0;i<snapshot->count;++i)for(unsigned int r=0;r<snapshot->preserved_count;++r)
  for(unsigned int j=0;j<snapshot->preserved[r].bytes;++j){
   unsigned int at=i*snapshot->record_bytes+snapshot->preserved[r].offset+j;
   if(data[at]||snapshot->backup[i*rt_epoch_snapshot_storage_bytes(snapshot)+snapshot->preserved[r].offset+j])return -EUCLEAN;
  }
 return 0;
}
