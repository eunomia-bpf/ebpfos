// SPDX-License-Identifier: GPL-2.0-only
#include "context_contract.h"
#include <errno.h>
#include <stdlib.h>
#include <string.h>

static int fail(struct rt_context_error *e,const char *why)
{ if(e)e->reason=why;errno=EPROTO;return -1; }
static int valid_state(const struct rt_context_program *p,const struct rt_context_state *s)
{
 if(s->kind<RT_CTX_TASK || s->kind>RT_CTX_BOOT ||
    (s->sleepable!=0 && s->sleepable!=1) || (s->irq_disabled!=0 && s->irq_disabled!=1) ||
    (p->resource_count && !s->held) || s->irq_depth>p->resource_count ||
    (s->irq_depth && !s->irq_stack))return 0;
 for(size_t i=0;i<p->resource_count;i++) {
  unsigned max=p->resources[i].kind==RT_CTX_IRQ_SAVE?2:1;
  if(s->held[i]>max || (s->held[i] && p->resources[i].kind==RT_CTX_SPIN_IRQ && !s->irq_disabled))return 0;
  size_t found=0;
  for(size_t j=0;j<s->irq_depth;j++)if(s->irq_stack[j]==i)found++;
  if(found!=(size_t)(p->resources[i].kind==RT_CTX_IRQ_SAVE && s->held[i]!=0))return 0;
 }
 for(size_t j=0;j<s->irq_depth;j++)if(s->irq_stack[j]>=p->resource_count)return 0;
 return 1;
}
static int same(const struct rt_context_program *p,const struct rt_context_state *a,
                const struct rt_context_state *b)
{
 if(a->kind!=b->kind || a->sleepable!=b->sleepable || a->irq_disabled!=b->irq_disabled ||
    a->irq_depth!=b->irq_depth)return 0;
 for(size_t i=0;i<p->resource_count;i++)if(a->held[i]!=b->held[i])return 0;
 for(size_t i=0;i<a->irq_depth;i++)if(a->irq_stack[i]!=b->irq_stack[i])return 0;
 return 1;
}
static int can_sleep(const struct rt_context_program *p,const struct rt_context_state *s)
{
 if((s->kind!=RT_CTX_TASK && s->kind!=RT_CTX_BOOT) || !s->sleepable || s->irq_disabled)return 0;
 for(size_t i=0;i<p->resource_count;i++)
  if(s->held[i] && (p->resources[i].kind==RT_CTX_SPIN || p->resources[i].kind==RT_CTX_SPIN_IRQ || p->resources[i].kind==RT_CTX_RCU))return 0;
 return 1;
}
/* A token present at both boundaries denotes the same ownership or read
 * scope, not a replacement acquired after dropping the caller's protection. */
static int inherited(const struct rt_context_program *p,const struct rt_context_function *f,
 const struct rt_context_state *s)
{
 for(size_t i=0;i<p->resource_count;i++)
  if(f->before.held[i] && f->after.held[i] && s->held[i]!=f->before.held[i])return 0;
 return 1;
}
static void copy_state(const struct rt_context_program *p,struct rt_context_state *out,
                       const struct rt_context_state *in,unsigned char *held,size_t *stack)
{
 *out=*in;out->held=held;out->irq_stack=stack;
 if(p->resource_count)memcpy(held,in->held,p->resource_count);
 if(in->irq_depth)memcpy(stack,in->irq_stack,in->irq_depth*sizeof(*stack));
}
static int transfer(const struct rt_context_program *p,struct rt_context_state *s,
 const struct rt_context_step *op,unsigned char *held,size_t *stack,struct rt_context_error *e)
{
 size_t r=op->resource;
 switch(op->operation) {
 case RT_CTX_CALL: {
  if(op->callee>=p->function_count)return fail(e,"missing callee contract");
  const struct rt_context_function *f=&p->functions[op->callee];
  if(!same(p,s,&f->before))return fail(e,"callee entry obligations differ");
  if(f->external && f->may_sleep && !can_sleep(p,s))return fail(e,"sleep in atomic context");
  copy_state(p,s,&f->after,held,stack);return 0;
 }
 case RT_CTX_SLEEP:
  return can_sleep(p,s)?0:fail(e,"sleep in atomic context");
 case RT_CTX_REQUIRE_IRQS_DISABLED:
  return s->irq_disabled?0:fail(e,"interrupts must be disabled");
 case RT_CTX_REQUIRE_IRQS_ENABLED:
  return !s->irq_disabled?0:fail(e,"interrupts must be enabled");
 case RT_CTX_DISABLE_IRQ:s->irq_disabled=1;return 0;
 case RT_CTX_ENABLE_IRQ:s->irq_disabled=0;return 0;
 default:break;
 }
 if(r>=p->resource_count)return fail(e,"missing resource");
 enum rt_context_resource_kind kind=p->resources[r].kind;
 switch(op->operation) {
 case RT_CTX_USE:
  return held[r]?0:fail(e,"required resource is absent");
 case RT_CTX_ACQUIRE:
  if(kind!=RT_CTX_SPIN && kind!=RT_CTX_SPIN_IRQ && kind!=RT_CTX_MUTEX && kind!=RT_CTX_RCU)
   return fail(e,"resource requires its own acquisition rule");
  if(held[r])return fail(e,"resource already held");
  if(kind==RT_CTX_MUTEX && !can_sleep(p,s))return fail(e,"blocking lock in atomic context");
  held[r]=1;return 0;
 case RT_CTX_RELEASE:
  if(kind==RT_CTX_IRQ_SAVE)return fail(e,"IRQ token requires restore");
  if(!held[r])return fail(e,"release without ownership");
  held[r]=0;return 0;
 case RT_CTX_GET_REF:
  if(kind!=RT_CTX_REF || op->other>=p->resource_count ||
     p->resources[op->other].kind!=RT_CTX_REF || !held[op->other] || held[r] ||
     strcmp(p->resources[r].object,p->resources[op->other].object))
   return fail(e,"reference acquisition lacks a live parent");
  held[r]=1;return 0;
 case RT_CTX_SAVE_IRQ:
  if(kind!=RT_CTX_IRQ_SAVE || held[r])return fail(e,"invalid IRQ save token");
  held[r]=1+s->irq_disabled;stack[s->irq_depth++]=r;s->irq_disabled=1;return 0;
 case RT_CTX_RESTORE_IRQ:
  if(kind!=RT_CTX_IRQ_SAVE || !held[r] || !s->irq_depth || stack[s->irq_depth-1]!=r)
   return fail(e,"IRQ restore order differs");
  s->irq_disabled=held[r]-1;held[r]=0;s->irq_depth--;return 0;
 default:return fail(e,"unknown context operation");
 }
}
static int apply(const struct rt_context_program *p,struct rt_context_state *s,
 const struct rt_context_step *op,unsigned char *held,size_t *stack,struct rt_context_error *e)
{
 if(transfer(p,s,op,held,stack,e))return -1;
 return valid_state(p,s)?0:fail(e,"IRQ-shared lock requires disabled interrupts");
}
int rt_context_check(const struct rt_context_program *p,struct rt_context_error *e)
{
 if(e)*e=(struct rt_context_error){};
 if(!p || !p->function_count || !p->functions || !p->entry_count || !p->entries ||
    (p->resource_count && !p->resources))return fail(e,"missing context certificate");
 for(size_t i=0;i<p->resource_count;i++) {
  const struct rt_context_resource *r=&p->resources[i];
  if(!r->name || !*r->name || !r->object || !*r->object || r->kind<RT_CTX_SPIN || r->kind>RT_CTX_SPIN_IRQ)
   return fail(e,"invalid resource declaration");
  for(size_t j=0;j<i;j++) {
   const struct rt_context_resource *other=&p->resources[j];
   if(!strcmp(r->name,other->name))return fail(e,"duplicate resource token");
   if((r->kind==RT_CTX_SPIN || r->kind==RT_CTX_SPIN_IRQ || r->kind==RT_CTX_MUTEX) &&
      (other->kind==RT_CTX_SPIN || other->kind==RT_CTX_SPIN_IRQ || other->kind==RT_CTX_MUTEX) && !strcmp(r->object,other->object))
    return fail(e,"lock aliases need one resource identity");
  }
 }
 /* Validate all call targets before any body can use their state arrays. */
 for(size_t i=0;i<p->function_count;i++) {
  const struct rt_context_function *f=&p->functions[i];if(e)e->function=f->name;
  if(!f->name || !*f->name || !valid_state(p,&f->before) || !valid_state(p,&f->after) ||
     f->before.kind!=f->after.kind || f->before.sleepable!=f->after.sleepable ||
     (f->external!=0 && f->external!=1) || (f->may_sleep!=0 && f->may_sleep!=1) ||
     (f->external?(f->block_count!=0):(!f->block_count || !f->blocks)))
   return fail(e,"invalid function context contract");
  if(f->external && f->may_sleep && !can_sleep(p,&f->before))return fail(e,"sleep in atomic context");
 }
 unsigned char *held=calloc(p->resource_count?p->resource_count:1,1);
 size_t *stack=calloc(p->resource_count?p->resource_count:1,sizeof(*stack));
 if(!held || !stack){free(held);free(stack);errno=ENOMEM;return -1;}
 int result=-1;
 for(size_t i=0;i<p->function_count;i++) {
  const struct rt_context_function *f=&p->functions[i];if(e){e->function=f->name;e->block=0;e->step=0;}
  if(f->external)continue;
  for(size_t j=0;j<f->block_count;j++) {
   const struct rt_context_block *b=&f->blocks[j];if(e){e->block=j;e->step=0;}
   if(!valid_state(p,&b->before) || !inherited(p,f,&b->before) || (b->step_count && !b->steps) ||
      (b->successor_count && !b->successors) ||
      b->before.kind!=f->before.kind || b->before.sleepable!=f->before.sleepable) {
    fail(e,"invalid block context");goto done;
   }
  }
  if(!same(p,&f->before,&f->blocks[0].before)){fail(e,"function entry context differs");goto done;}
  for(size_t j=0;j<f->block_count;j++) {
   const struct rt_context_block *b=&f->blocks[j];struct rt_context_state state;
   if(e)e->block=j;copy_state(p,&state,&b->before,held,stack);
   for(size_t k=0;k<b->step_count;k++) {
    if(e)e->step=k;
    if(apply(p,&state,&b->steps[k],held,stack,e))goto done;
    if(!inherited(p,f,&state)){fail(e,"return obligations differ: inherited token released");goto done;}
   }
   if(!b->successor_count && !same(p,&state,&f->after)){fail(e,"return obligations differ");goto done;}
   for(size_t k=0;k<b->successor_count;k++)
    if(b->successors[k]>=f->block_count || !same(p,&state,&f->blocks[b->successors[k]].before)) {
     fail(e,"control-flow join obligations differ");goto done;
    }
  }
 }
 for(size_t i=0;i<p->entry_count;i++) {
  const struct rt_context_entry *entry=&p->entries[i];
  if(!valid_state(p,&entry->before) || !valid_state(p,&entry->after) || entry->function>=p->function_count) {
   fail(e,"invalid entry context");goto done;
  }
  const struct rt_context_function *f=&p->functions[entry->function];if(e)e->function=f->name;
  if(!same(p,&entry->before,&f->before) || !same(p,&entry->after,&f->after)) {
   fail(e,"original caller context differs");goto done;
  }
 }
 result=0;
done:
 free(held);free(stack);return result;
}
