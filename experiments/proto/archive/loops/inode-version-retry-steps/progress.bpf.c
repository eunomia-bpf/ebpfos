// SPDX-License-Identifier: GPL-2.0-only
// Fixed private scalar fixture: stock progress check, not SMP ordering lowering.
typedef unsigned long long u64;
struct record { u64 word, expected; unsigned int force, phase; int answer; };
struct record state;
char _license[] __attribute__((section("license"),used))="GPL";
#define BARRIER() asm volatile("" ::: "memory")
__attribute__((section("syscall"),used)) int entry(void *unused)
{
#ifdef ORIGINAL
 u64 cur=*(volatile u64 *)&state.word, next, seen;
 if(!state.force && !(cur&1)) { BARRIER(); cur=*(volatile u64 *)&state.word; }
 do {
  if(!state.force && !(cur&1)) return 0;
  next=(cur&~1ULL)+2;
  seen=__sync_val_compare_and_swap(&state.word,cur,next);
  if(seen==cur) return 1;
  cur=seen;
 } while(1);
#else
 u64 seen, next;
 switch(state.phase) {
 case 0:
  state.expected=*(volatile u64 *)&state.word;
  state.phase=!state.force && !(state.expected&1) ? 1 : 2;
  return -1;
 case 1:
  BARRIER(); state.expected=*(volatile u64 *)&state.word; state.phase=2;
  return -1;
 case 2:
  if(!state.force && !(state.expected&1)) {state.answer=0;state.phase=3;return 0;}
  next=(state.expected&~1ULL)+2;
  seen=__sync_val_compare_and_swap(&state.word,state.expected,next);
  if(seen==state.expected) {state.answer=1;state.phase=3;return 1;}
  state.expected=seen;
  return -1;
 case 3: return state.answer;
 default: return -2;
 }
#endif
}
