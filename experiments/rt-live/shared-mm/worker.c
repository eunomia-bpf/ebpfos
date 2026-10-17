// SPDX-License-Identifier: GPL-2.0-only
// Native userspace stimulus only. CLONE_VM processes never enter libc after
// clone: they have separate stacks/descriptor tables but deliberately share mm.
#include "worker.h"
#include "../task_views.h"
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <errno.h>
#include <stdint.h>
extern unsigned long compact(unsigned long,unsigned long,unsigned long,unsigned long);
extern unsigned long segregated(unsigned long,unsigned long,unsigned long,unsigned long);
static long call6(long n,long a,long b,long c,long d,long e,long f) {
 register long r10 __asm__("r10")=d,r8 __asm__("r8")=e,r9 __asm__("r9")=f;
 long r;__asm__ volatile("syscall":"=a"(r):"a"(n),"D"(a),"S"(b),"d"(c),"r"(r10),"r"(r8),"r"(r9):"rcx","r11","memory");return r;
}
#define SC(n,a,b,c,d,e,f) call6(SYS_##n,(long)(a),(long)(b),(long)(c),(long)(d),(long)(e),(long)(f))
static unsigned get(unsigned *p){return __atomic_load_n(p,__ATOMIC_ACQUIRE);}
static void put(unsigned *p,unsigned n){__atomic_store_n(p,n,__ATOMIC_RELEASE);}
int (*rt_mm_clock)(int,void *);
static unsigned long clock_ns(void){struct timespec t={0};if(rt_mm_clock(CLOCK_MONOTONIC_RAW,&t)){SC(exit,30,0,0,0,0,0);__builtin_unreachable();}return t.tv_sec*1000000000UL+t.tv_nsec;}
static int wait_for(unsigned *p,unsigned n){unsigned long end=clock_ns()+10000000000UL;struct timespec t={0,100000};
 while(get(p)<n){if(clock_ns()>end)return -1;SC(nanosleep,&t,0,0,0,0,0);}return 0;}
static void row(struct rt_mm_worker *w,int phase,int version,int kind,unsigned long input,unsigned long expected,long result,int pass){
 unsigned g=w->group,n=w->shared->count[g]++;
 if(n>=RT_MM_CASES){++w->shared->errors[g];return;}
 struct rt_mm_row *r=&w->shared->rows[g][n];
 *r=(struct rt_mm_row){SC(getpid,0,0,0,0,0,0),SC(getpgrp,0,0,0,0,0,0),g,phase,version,kind,input,expected,result,pass};
 if(!pass)++w->shared->errors[g];
}
static int select_view(struct rt_mm_worker *w,int fd){
 if(w->oracle)return 0;
 unsigned key=0;struct rt_task_request r={0};r.operation=2;r.descriptor=fd;
 union bpf_attr a={0};a.map_fd=w->manager_map;a.key=(uintptr_t)&key;a.value=(uintptr_t)&r;
 long error=SC(bpf,BPF_MAP_UPDATE_ELEM,&a,sizeof(a),0,0,0);if(error)return error;
 a=(union bpf_attr){0};a.test.prog_fd=w->manager_program;
 error=SC(bpf,BPF_PROG_TEST_RUN,&a,sizeof(a),0,0,0);if(error)return error;
 a=(union bpf_attr){0};a.map_fd=w->manager_map;a.key=(uintptr_t)&key;a.value=(uintptr_t)&r;
 error=SC(bpf,BPF_MAP_LOOKUP_ELEM,&a,sizeof(a),0,0,0);return error?error:r.result;
}
static int version(unsigned g,unsigned p){
 return p==0||p==5?-1:p==1?(int)g:p==2?(int)(g+2):p==3?(g?3:-1):(int)(3-g);
}
static unsigned long hint(int v,unsigned long a,unsigned long n,unsigned long flags){
 if(flags&(MAP_FIXED|MAP_FIXED_NOREPLACE))return a;
 return v<2?(a&~4095UL):v==2?compact(a,n,3,flags):segregated(a,n,3,flags);
}
static long mapping(struct rt_mm_worker *w,int v,unsigned long addr,unsigned long len,unsigned flags,int fd,unsigned long offset){
 unsigned long argument=w->oracle?hint(v,addr,len,flags):addr;
 return SC(mmap,argument,len,3,flags,fd,offset);
}
static int transfer(struct rt_mm_worker *w){
 if(!w->group){put(&w->shared->transferred,1);return 0;}
 int source=w->backing;SC(close,w->backing,0,0,0,0,0);w->backing=-1;
 if(wait_for(&w->shared->transferred,1))return -1;
 long owner=SC(pidfd_open,get(&w->shared->leaders[0]),0,0,0,0,0);
 if(owner<0)return owner;
 long fd=SC(pidfd_getfd,owner,source,0,0,0,0);SC(close,owner,0,0,0,0,0);
 if(fd<0)return fd;w->backing=fd;return 0;
}
// Both versions use Linux's original VMA lock and commit rules. Address hints
// may differ; exact-address requests must retain their original domain.
static int conflicts(struct rt_mm_worker *w,unsigned p,int v){
 unsigned g=w->group;struct rt_mm_shared *s=w->shared;
 unsigned flags=MAP_SHARED|MAP_FIXED_NOREPLACE;
 unsigned long raw=0x7800000000UL+p*0x1000000UL+0x12345;
 long r=mapping(w,v,raw,12288,flags,w->backing,0);
 row(w,p,v,13,raw,-EINVAL,r,r==-EINVAL);
 // A faulty older policy can turn a refused exact request into a successful
 // allocation. Reap it explicitly; do not call that a successful rollback.
 if(r>=0)SC(munmap,r,12288,0,0,0,0);
 unsigned long peer=s->alias[1-g]+4096;
 r=mapping(w,v,peer,12288,flags,w->backing,0);
 row(w,p,v,14,peer,-EEXIST,r,r==-EEXIST&&*(unsigned*)s->alias[1-g]==0x1000+1-g+p);
 if(r>=0)SC(munmap,r,12288,0,0,0,0);
 // Compete for one page-aligned but deliberately non-size-aligned interval.
 // The winner is nondeterministic; exactly one success and one EEXIST is the
 // invariant. No userspace lock is held around either actual mmap syscall.
 unsigned long address=0x7a00000000UL+p*0x1000000UL+4096;
 put(&s->collision_ready[g],p+1);if(wait_for(&s->collision_ready[1-g],p+1))return 31;
 s->claim[g]=mapping(w,v,address,12288,flags,w->backing,32768);
 put(&s->collision_done[g],p+1);if(wait_for(&s->collision_done[1-g],p+1))return 32;
 int winner=s->claim[g]==(long)address,loser=s->claim[g]==-EEXIST;
 int good=(winner&&s->claim[1-g]==-EEXIST)||(loser&&s->claim[1-g]==(long)address);
 row(w,p,v,15,address,1,s->claim[g],good);
 if(!good){if(s->claim[g]>=0)SC(munmap,s->claim[g],12288,0,0,0,0);return 0;}
 if(winner)*(unsigned*)address=0x6000+p;
 put(&s->collision_read[g],2*p+1);if(wait_for(&s->collision_read[1-g],2*p+1))return 34;
 row(w,p,v,16,0,0,0,*(unsigned*)address==0x6000+p);
 put(&s->collision_read[g],2*p+2);if(wait_for(&s->collision_read[1-g],2*p+2))return 35;
 // The losing process removes the other version's VMA and takes the same
 // interval. The original winner reads it and then releases it. Committed
 // mappings belong to the common mm, not to the version that made them.
 if(loser){
  long unmap=SC(munmap,address,12288,0,0,0,0);
  long absent=SC(mprotect,address,12288,PROT_READ,0,0,0);
  long next=mapping(w,v,address,12288,flags,w->backing,32768);
  good=unmap==0&&absent==-ENOMEM&&next==(long)address;
  row(w,p,v,17,address,-ENOMEM,absent,good);
  if(!good)return 36;
  *(unsigned*)address=0x7000+p;put(&s->transfer_done[g],2*p+1);
  if(wait_for(&s->transfer_done[1-g],2*p+2))return 37;
 }else{
  if(wait_for(&s->transfer_done[1-g],2*p+1))return 38;
  good=*(unsigned*)address==0x7000+p;
  long unmap=SC(munmap,address,12288,0,0,0,0);
  row(w,p,v,18,0,0,unmap,good&&unmap==0);
  put(&s->transfer_done[g],2*p+2);
 }
 return 0;
}
int rt_mm_worker_run(void *argument){
 struct rt_mm_worker *w=argument;unsigned g=w->group;struct rt_mm_shared *s=w->shared;
 long error=SC(setpgid,0,0,0,0,0,0);row(w,0,-1,0,0,0,error,error==0);
 put(&s->leaders[g],SC(getpid,0,0,0,0,0,0));put(&s->ready[g],1);if(wait_for(&s->ready[1-g],1))return 20;
 error=transfer(w);row(w,0,-1,1,0,0,error,error==0);if(error)return 21;
 // Both leaders see writes through another task's address, proving one live
 // address space (in addition to the kernel CLONE_VM contract).
 unsigned long kept=0;
 for(unsigned p=0;p<6;++p){
  int v=version(g,p);error=select_view(w,v<0?-1:w->views[v]);row(w,p,v,2,0,0,error,error==0);if(error)return 22;
  put(&s->selected[g],p+1);if(wait_for(&s->selected[1-g],p+1))return 23;
  if(kept){int ok=*(unsigned*)kept==0x1000+g+p-1;row(w,p,v,3,0,0,0,ok);error=SC(munmap,kept,16384,0,0,0,0);if(error)return 24;}
  for(unsigned n=0;n<12;++n){
   unsigned long len=(3+n%7)*4096UL,raw=0x4000000000UL+g*0x10000000UL+p*0x1000000UL+n*0x80000UL+0x12345;
   unsigned long want=hint(v,raw,len,MAP_SHARED);long r=mapping(w,v,raw,len,MAP_SHARED,w->backing,0);
   int ok=(unsigned long)r==want;if(r>=0){((unsigned*)r)[8+g]=0x1000+g+p;ok&=((unsigned*)r)[8+g]==0x1000+g+p;ok&=SC(munmap,r,len,0,0,0,0)==0;}
   row(w,p,v,4,raw,want,r,ok);
  }
  unsigned long raw=0x5000000000UL+g*0x10000000UL+p*0x1000000UL+0x12345,want=hint(v,raw,16384,MAP_SHARED);
  long r=mapping(w,v,raw,16384,MAP_SHARED,w->backing,g*16384UL);kept=r>=0?(unsigned long)r:0;
  if(kept)*(unsigned*)kept=0x1000+g+p;
  row(w,p,v,5,raw,want,r,(unsigned long)r==want);if(!kept)return 25;
  s->alias[g]=kept;put(&s->complete[g],2*p+1);if(wait_for(&s->complete[1-g],2*p+1))return 26;
  int ok=*(unsigned*)s->alias[1-g]==0x1000+1-g+p;row(w,p,v,7,0,0,0,ok);
  // Modify the peer-created VMA tree, including a split then merge. Only a
  // disjoint interior page changes, so both tasks remain valid layout users.
  error=SC(mprotect,s->alias[1-g]+4096,4096,PROT_READ,0,0,0);
  ok=error==0&&*(unsigned*)(s->alias[1-g]+4096)==0;
  error=SC(mprotect,s->alias[1-g]+4096,4096,PROT_READ|PROT_WRITE,0,0,0);
  row(w,p,v,8,0,0,error,ok&&error==0);
  if(conflicts(w,p,v))return 29;
  // A fork inherits its creator's selected graph, closes all producer views,
  // and exercises the actual syscall. Shared output survives its separate mm.
  long child=SC(fork,0,0,0,0,0,0);
  if(child==0){for(unsigned k=0;k<4;++k)if(w->views[k]>=0)SC(close,w->views[k],0,0,0,0,0);
   unsigned long a=0x7000000000UL+g*0x10000000UL+p*0x1000000UL+0x12345,e=hint(v,a,12288,MAP_SHARED);
   long m=mapping(w,v,a,12288,MAP_SHARED,w->backing,0);int good=(unsigned long)m==e;
   if(m>=0)good&=SC(munmap,m,12288,0,0,0,0)==0;row(w,p,v,6,a,e,m,good);
   SC(exit,good?0:1,0,0,0,0,0);__builtin_unreachable();
  }
  int status=-1;long waited=child<0?child:SC(wait4,child,&status,0,0,0,0);row(w,p,v,9,0,0,0,waited==child&&status==0);
  long bad=mapping(w,v,raw,4096,MAP_SHARED,w->backing,1);row(w,p,v,10,0,-EINVAL,bad,bad==-EINVAL);
  if(!w->oracle){error=select_view(w,999999);row(w,p,v,11,0,-EBADF,error,error==-EBADF);}
  // A refused cold selection must leave the entire previous component in
  // place. Exercise both exports before any next selection can mask a change.
  unsigned long after_raw=raw+0xc00000UL,after_want=hint(v,after_raw,12288,MAP_SHARED);
  long after=mapping(w,v,after_raw,12288,MAP_SHARED,w->backing,0);
  int retained=after==(long)after_want;if(after>=0)retained&=SC(munmap,after,12288,0,0,0,0)==0;
  row(w,p,v,21,after_raw,after_want,after,retained);
  // Small automatic samples include mmap+munmap+loop. They do not isolate the
  // binding or allocator's cost; observers are deliberately absent here.
  if(!w->functional){unsigned long start=clock_ns();ok=1;
  for(unsigned n=0;n<16;++n){long m=mapping(w,v,raw+0x800000UL,12288,MAP_SHARED,w->backing,0);ok&=m>=0;if(m>=0)ok&=SC(munmap,m,12288,0,0,0,0)==0;}
  row(w,p,v,12,16,0,clock_ns()-start,ok);
  }
  put(&s->complete[g],2*p+2);if(wait_for(&s->complete[1-g],2*p+2))return 27;
 }
 error=select_view(w,-1);row(w,6,-1,2,0,0,error,error==0);
 if(kept)SC(munmap,kept,16384,0,0,0,0);SC(close,w->backing,0,0,0,0,0);SC(close,w->socket,0,0,0,0,0);
 return s->errors[g]?28:0;
}
