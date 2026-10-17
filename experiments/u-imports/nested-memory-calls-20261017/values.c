// SPDX-License-Identifier: GPL-2.0-only
// Private source-level control for pointer loads, NULL guards and field writes.
struct timespec64 { long tv_sec,tv_nsec; };
__attribute__((noinline)) unsigned update_cell(struct timespec64 *p __attribute__((btf_decl_tag("arg:nonnull"))),unsigned long a,unsigned long b) {
 if(!p)return ~0U;
 volatile unsigned char *bytes=(void *)&p->tv_sec;
 bytes[0]=(unsigned char)a;bytes[2]=(unsigned char)b;bytes[3]=(unsigned char)(b>>8);
 p->tv_nsec=(long)((unsigned long)p->tv_nsec+b);
 return (unsigned)((unsigned long)p->tv_sec^(unsigned long)p->tv_nsec);
}
__attribute__((noinline)) unsigned relay_one(struct timespec64 *p,unsigned long a,unsigned long b) { return update_cell(p,a,b); }
__attribute__((noinline)) unsigned relay_two(struct timespec64 *p,unsigned long a,unsigned long b) { return relay_one(p,a,b); }
#ifndef NATIVE
struct guarded { volatile unsigned long before;struct timespec64 cell;volatile unsigned long after; };
__attribute__((section("syscall"))) unsigned update_entry(unsigned long *input) {
 struct guarded value={input[0]^0x1020304050607080UL,{(long)input[0],(long)input[1]},input[1]^0x8877665544332211UL};
 struct timespec64 * volatile saved=&value.cell;
 if(!(input[2]&1))saved=(void *)0;
 #ifdef UNGUARDED_CONTRACT
 unsigned result=relay_two(saved,input[0]^input[1],input[1]);
#else
 struct timespec64 *selected=saved;
 unsigned result=~0U;if(selected)result=relay_two(selected,input[0]^input[1],input[1]);
#endif
 input[22]=(unsigned long)value.cell.tv_sec;input[23]=(unsigned long)value.cell.tv_nsec;
 input[24]=value.before;input[25]=value.after;
 return result;
}
char loaded_storage_license[] __attribute__((section("license")))="GPL";
#endif
