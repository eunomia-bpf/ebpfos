// SPDX-License-Identifier: GPL-2.0-only
// Native private-inode protocol diagnostic; not a compiler or concurrent writer.
#include <linux/module.h>
#include <linux/iversion.h>
#include <linux/slab.h>
#include <linux/preempt.h>

enum phase { INITIAL, RECHECK, TRY, DONE };
enum event { READ_INITIAL, BARRIER, READ_AGAIN, WRITER, COMPARE, ANSWER };
struct observation { u64 a, b, c; unsigned int event, success; };
struct cursor { u64 expected; unsigned int phase; int answer; };
struct reader {
 struct inode inode;
 struct cursor s;
 struct observation trace[1024];
 unsigned int events, attempts, failures, barriers, actions, calls, pending;
 unsigned int kind, hold, cpu, preempt, context_bad;
 bool force;
};
static void note(struct reader *r, unsigned int event, u64 a, u64 b, u64 c, bool success)
{
 if (r->events < ARRAY_SIZE(r->trace))
  r->trace[r->events] = (struct observation){a,b,c,event,success};
 ++r->events;
}
static void init_reader(struct reader *r, u64 seed, bool force, unsigned int kind, unsigned int hold)
{
 memset(r, 0, sizeof(*r));
 atomic64_set(&r->inode.i_version, seed);
 r->force=force; r->kind=kind; r->hold=hold; r->s.answer=-1;
 r->cpu=smp_processor_id(); r->preempt=preempt_count();
}
// Stage a legal raw-version write or a queried-bit change on a private inode.
// No independent CPU runs this hook. Each reader gets the identical schedule.
static void writer(struct reader *r, bool second_read)
{
 u64 old=inode_peek_iversion_raw(&r->inode), value;
 if (second_read) {
  if (r->kind != 5) return;
  value=old | I_VERSION_QUERIED;
 } else {
  if (r->attempts >= r->hold) return;
  value=old + I_VERSION_INCREMENT;
  if (r->kind == 1) value &= ~I_VERSION_QUERIED;
  if (r->kind == 2) value |= I_VERSION_QUERIED;
  if (r->kind == 3) value ^= I_VERSION_QUERIED;
  if (r->kind == 4) value=old ^ (1ULL << 63);
 }
 atomic64_set(&r->inode.i_version, value);
 note(r, WRITER, old, value, second_read, false);
}
static u64 read_initial(struct reader *r)
{
 u64 v=inode_peek_iversion_raw(&r->inode);
 note(r,READ_INITIAL,v,0,0,false); return v;
}
static u64 read_again(struct reader *r)
{
 u64 v;
 smp_mb(); ++r->barriers; note(r,BARRIER,0,0,0,false);
 writer(r,true); v=inode_peek_iversion_raw(&r->inode);
 note(r,READ_AGAIN,v,0,0,false); return v;
}
static bool compare(struct reader *r, u64 *expected, u64 value)
{
 u64 before=*expected; bool ok;
 writer(r,false); ++r->attempts;
 ok=atomic64_try_cmpxchg(&r->inode.i_version,expected,value);
 r->failures += !ok; note(r,COMPARE,before,value,*expected,ok); return ok;
}
static int finish(struct reader *r, int answer)
{
 r->s.answer=answer; r->s.phase=DONE; note(r,ANSWER,answer,0,0,false); return answer;
}
// libfs.c body with hooks only at its actual reads and compare-exchange sites.
static noinline int source_reader(struct reader *r)
{
 u64 cur=read_initial(r), new;
 if (!r->force && !(cur & I_VERSION_QUERIED)) cur=read_again(r);
 do {
  if (!r->force && !(cur & I_VERSION_QUERIED)) return finish(r,0);
  new=(cur & ~I_VERSION_QUERIED)+I_VERSION_INCREMENT;
 } while (!compare(r,&cur,new));
 return finish(r,1);
}
static noinline int step(struct reader *r, unsigned int budget)
{
 unsigned int work;
 ++r->calls;
 for (work=0; work<budget && r->s.phase != DONE; ++work) {
  ++r->actions;
  switch (r->s.phase) {
  case INITIAL:
   r->s.expected=read_initial(r);
   r->s.phase=!r->force && !(r->s.expected & I_VERSION_QUERIED) ? RECHECK : TRY;
   break;
  case RECHECK: r->s.expected=read_again(r); r->s.phase=TRY; break;
  case TRY:
   if (!r->force && !(r->s.expected & I_VERSION_QUERIED)) finish(r,0);
   else if (compare(r,&r->s.expected,(r->s.expected & ~I_VERSION_QUERIED)+I_VERSION_INCREMENT)) finish(r,1);
   break;
  default: break;
  }
 }
 if (r->s.phase != DONE) ++r->pending;
 r->context_bad += r->cpu != smp_processor_id() || r->preempt != preempt_count();
 return r->s.answer; // -1 is pending, not false.
}
// Diagnostic negative: it discards the observed old word on failed CAS.
static noinline int stale_expected(struct reader *r)
{
 u64 initial=read_initial(r), expected;
 unsigned int n;
 if (!r->force && !(initial & I_VERSION_QUERIED)) initial=read_again(r);
 for (n=0;n<256;++n) {
  expected=initial;
  if (!r->force && !(expected & I_VERSION_QUERIED)) return finish(r,0);
  if (compare(r,&expected,(expected & ~I_VERSION_QUERIED)+I_VERSION_INCREMENT)) return finish(r,1);
 }
 return -2; // diagnostic watchdog: no source answer, never installed as Linux behavior.
}
static noinline int add_substitution(struct reader *r)
{
 u64 cur=read_initial(r);
 if (!r->force && !(cur & I_VERSION_QUERIED)) cur=read_again(r);
 if (!r->force && !(cur & I_VERSION_QUERIED)) return finish(r,0);
 writer(r,false); ++r->attempts;
 // Even a prechecked add cannot clear the flag or re-evaluate a failed CAS.
 atomic64_add(I_VERSION_INCREMENT,&r->inode.i_version);
 return finish(r,1);
}
static int __init probe_init(void)
{
 static const u64 seeds[]={0,1,2,3,0x7fffffffffffffffULL,0x8000000000000000ULL,~0ULL-1,~0ULL};
 static const unsigned int holds[]={0,1,5,65}, budgets[]={1,4,16};
 struct reader *a,*b,*c,*d; struct inode *stable;
 unsigned int si,force,kind,hi,bi,id=0,bad_total=0;
 a=kvzalloc(sizeof(*a),GFP_KERNEL); b=kvzalloc(sizeof(*b),GFP_KERNEL);
 c=kvzalloc(sizeof(*c),GFP_KERNEL); d=kvzalloc(sizeof(*d),GFP_KERNEL);
 stable=kzalloc(sizeof(*stable),GFP_KERNEL);
 if (!a || !b || !c || !d || !stable) { bad_total=1; goto out; }
 pr_info("IVMETA,cursor_bytes=%zu,reader_bytes=%zu,source=inode_maybe_inc_iversion\n",sizeof(struct cursor),sizeof(*a));
 for(si=0;si<ARRAY_SIZE(seeds);++si) for(force=0;force<2;++force)
 for(kind=0;kind<6;++kind) for(hi=0;hi<ARRAY_SIZE(holds);++hi)
 for(bi=0;bi<ARRAY_SIZE(budgets);++bi) {
  unsigned int bad=0, calls=0, stable_bad=0; u64 aw,bw,cw,dw,stable_word;
  int ar,br,cr,dr,sr; struct cursor relocated;
  preempt_disable();
  init_reader(a,seeds[si],force,kind,holds[hi]); init_reader(b,seeds[si],force,kind,holds[hi]);
  init_reader(c,seeds[si],force,kind,holds[hi]); init_reader(d,seeds[si],force,kind,holds[hi]);
  ar=source_reader(a);
  do {
   br=step(b,budgets[bi]);
   if (br < 0) { relocated=b->s; memset(&b->s,0,sizeof(b->s)); b->s=relocated; }
  } while(br < 0 && ++calls<512);
  cr=stale_expected(c); dr=add_substitution(d);
  aw=inode_peek_iversion_raw(&a->inode); bw=inode_peek_iversion_raw(&b->inode);
  cw=inode_peek_iversion_raw(&c->inode); dw=inode_peek_iversion_raw(&d->inode);
  bad += ar != br || aw != bw || a->events != b->events || a->events>ARRAY_SIZE(a->trace);
  if(a->events<=ARRAY_SIZE(a->trace)) bad += memcmp(a->trace,b->trace,a->events*sizeof(a->trace[0])) != 0;
  bad += b->context_bad;
  // Exported Linux body is a separate stable-input oracle, not a staged schedule.
  atomic64_set(&stable->i_version,seeds[si]); sr=inode_maybe_inc_iversion(stable,force);
  stable_word=inode_peek_iversion_raw(stable);
  stable_bad=sr != (force || (seeds[si]&1)) || stable_word != (sr ? (seeds[si]&~1ULL)+2 : seeds[si]);
  preempt_enable(); bad+=stable_bad; bad_total+=bad;
  pr_info("IVCASE,%u,%u,%u,%u,%u,%u,%llu,%d,%llu,%u,%u,%u,%u,%u,%u,%u,%u,%u,%d,%llu,%u,%d,%llu,%u,%u\n",
   id++,si,force,kind,holds[hi],budgets[bi],seeds[si],ar,aw,a->attempts,a->failures,a->barriers,a->events,
   b->actions,b->calls,b->pending,b->context_bad,bad,cr,cw,(cr!=ar || cw!=aw),dr,dw,(dr!=ar || dw!=aw),stable_bad);
 }
 pr_info("IVDONE,cases=%u,bad=%u\n",id,bad_total);
out:
 kvfree(a);kvfree(b);kvfree(c);kvfree(d);kfree(stable);
 return bad_total ? -EINVAL : 0;
}
static void __exit probe_exit(void) {}
module_init(probe_init); module_exit(probe_exit); MODULE_LICENSE("GPL");
