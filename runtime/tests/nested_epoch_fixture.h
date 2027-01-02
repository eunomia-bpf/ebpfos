/* SPDX-License-Identifier: GPL-2.0-only OR MIT */
/* Same source allocator, with nested integer fields beside live state. */
static void nested_create(struct dyn_object *object,unsigned long seed,bool wide)
{
 for(unsigned j=0;j<2;++j){
  if(wide){object->value.next.data.cells[j].c=seed+object->id+j;
   object->value.next.data.cells[j].d=object->id*2+j;}
  else {object->value.old.data.cells[j].c=seed+object->id+j;
   object->value.old.data.cells[j].d=object->id*2+j;}
 }
}
static void nested_change(struct dyn_object *object,unsigned long value,bool wide)
{
 for(unsigned j=0;j<2;++j){
  if(wide)object->value.next.data.cells[j].c+=value;
  else object->value.old.data.cells[j].c+=value;
 }
}
static int nested_set(const char *text,const struct kernel_param *unused)
{
 unsigned long value;int error=kstrtoul(text,10,&value);struct dyn_object *last;
 if(error)return error;if(!live||!layout)return -EINVAL;
 last=list_last_entry(&objects,struct dyn_object,node);
 last->value.next.data.cells[1].d=value;return 0;
}
static const struct kernel_param_ops nested_ops={.set=nested_set};
module_param_cb(nested,&nested_ops,NULL,0200);
