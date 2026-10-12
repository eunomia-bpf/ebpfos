// SPDX-License-Identifier: GPL-2.0-only
// Generic integer-register adapter; observes both complete output words.
typedef unsigned long word;
static __attribute__((always_inline)) inline word update(word *output,word n,word old) {
 *output=old^(n*0x9e3779b97f4a7c15UL);
 return *output+n;
}
__attribute__((noinline)) word register_output(word address,word n,word old) {
 return update((word *)address,n,old);
}
struct request { word argument[5],result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *r) {
 word output=0;
 word result=register_output((word)&output,r->argument[0],r->argument[1]);
 r->argument[0]=output;r->argument[1]=result;
 r->argument[2]=output^result;r->result=result;
 return 0;
}
char control_license[] __attribute__((section("license")))="GPL";
