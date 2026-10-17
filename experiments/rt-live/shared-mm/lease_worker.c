// SPDX-License-Identifier: GPL-2.0-only
// Native stimulus only; the selected mmap bodies are the retained verified
// Linux-derived versions. No libc/TLS is touched in CLONE_VM workers.
#include "worker.c"
#include "lease_worker.h"
int rt_mm_lease_run(void *argument)
{
 struct rt_mm_lease_worker *l=argument;struct rt_mm_worker *w=&l->base;
 struct rt_mm_lease_shared *s=l->lease;unsigned g=w->group;int v=2+g;
 long rc=SC(setpgid,0,0,0,0,0,0);row(w,0,v,0,0,0,rc,rc==0);
 rc=select_view(w,w->views[v]);row(w,0,v,2,0,0,rc,rc==0);if(rc)return 40;
 for(unsigned n=0;n<4;++n)if(w->views[n]>=0)SC(close,w->views[n],0,0,0,0,0);
 // clone duplicates every descriptor, including probe and other managers'
 // fds. Keep only this worker's request transport and backing file; otherwise
 // an inherited probe/program fd could masquerade as a task code lease.
 unsigned keep[3],used=0;
 keep[used++]=w->backing;
 if(!w->oracle){keep[used++]=w->manager_map;keep[used++]=w->manager_program;}
 for(unsigned i=0;i<used;++i)for(unsigned j=i+1;j<used;++j)if(keep[j]<keep[i]){unsigned x=keep[i];keep[i]=keep[j];keep[j]=x;}
 unsigned first=0;int closed=1;
 for(unsigned i=0;i<used;++i){if(keep[i]>first)closed&=SC(close_range,first,keep[i]-1,0,0,0,0)==0;first=keep[i]+1;}
 closed&=SC(close_range,first,~0U,0,0,0,0)==0;
 row(w,0,v,20,0,0,0,closed);if(!closed)return 50;
 put(&s->closed[g],1);if(wait_for(&s->proceed[0],1))return 41;
 unsigned long raw=0x5200000000UL+g*0x1000000UL+0x12345;
 unsigned long want=hint(v,raw,16384,MAP_SHARED);
 rc=mapping(w,v,raw,16384,MAP_SHARED,w->backing,g*16384);
 row(w,0,v,4,raw,want,rc,rc==(long)want);if(rc<0)return 42;
 s->calls.alias[g]=rc;*(unsigned*)rc=0x9000+g;
 put(&s->calls.ready[g],1);if(wait_for(&s->calls.ready[1-g],1))return 43;
 if(!g){
  long child=SC(fork,0,0,0,0,0,0);if(child<0)return 44;
  if(!child){
   // The creator exits before this child calls the selected implementation.
   // Its private mm and descriptor table inherit the task-owned code lease.
   if(wait_for(&s->proceed[1],1))SC(exit,45,0,0,0,0,0);
   raw=0x5600000000UL+0x12345;want=hint(v,raw,12288,MAP_SHARED);
   rc=mapping(w,v,raw,12288,MAP_SHARED,w->backing,0);
   int good=rc==(long)want;if(rc>=0)good&=SC(munmap,rc,12288,0,0,0,0)==0;
   row(w,1,v,6,raw,want,rc,good);SC(close,w->backing,0,0,0,0,0);
   put(&s->child_called,1);if(wait_for(&s->proceed[2],1))good=0;
   SC(exit,good?0:46,0,0,0,0,0);__builtin_unreachable();
  }
  put(&s->child_pid,child);SC(close,w->backing,0,0,0,0,0);return 0;
 }
 // Group0 and its fork descendant are gone; the common mm still owns the
 // committed VMA. No producer view descriptor or group0 task remains.
 if(wait_for(&s->proceed[3],1))return 47;
 int good=*(unsigned*)s->calls.alias[0]==0x9000;
 row(w,2,v,7,0,0,0,good);
 rc=SC(mprotect,s->calls.alias[0]+4096,4096,PROT_READ,0,0,0);
 good=rc==0;rc=SC(mprotect,s->calls.alias[0]+4096,4096,PROT_READ|PROT_WRITE,0,0,0);
 row(w,2,v,8,0,0,rc,good&&rc==0);
 raw=0x5800000000UL+0x12345;want=hint(v,raw,12288,MAP_SHARED);
 rc=mapping(w,v,raw,12288,MAP_SHARED,w->backing,0);
 good=rc==(long)want;if(rc>=0)good&=SC(munmap,rc,12288,0,0,0,0)==0;
 row(w,2,v,4,raw,want,rc,good);SC(close,w->backing,0,0,0,0,0);
 for(unsigned n=0;n<2;++n){rc=SC(munmap,s->calls.alias[n],16384,0,0,0,0);row(w,2,v,19,0,0,rc,rc==0);}
 put(&s->survivor_called,1);if(wait_for(&s->proceed[4],1))return 48;
 rc=select_view(w,-1);row(w,3,-1,2,0,0,rc,rc==0);
 return s->calls.errors[g]?49:0;
}
