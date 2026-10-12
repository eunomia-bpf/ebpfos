// SPDX-License-Identifier: GPL-2.0-only
// Generic union/bitfield ABI control; observes the complete 16-byte object.
typedef unsigned long word;
union payload {
 word words[2];
 struct { word low:3, middle:5, high:56; word untouched; } bits;
};
__attribute__((noinline)) word update_union(union payload *p,word n) {
 p->words[0]^=n;
 p->bits.low=n;
 p->bits.middle=n>>3;
 return p->bits.high;
}
struct request { word argument[5], result; };
__attribute__((section("syscall"))) int __v_scalar_driver(struct request *r) {
 union payload p={.words={r->argument[1],r->argument[2]}};
 word result=update_union(&p,r->argument[0]);
 r->argument[0]=p.words[0];r->argument[1]=p.words[1];
 r->argument[2]=p.bits.low;r->argument[3]=p.bits.middle;
 r->argument[4]=p.bits.high;r->result=result;
 return 0;
}
char control_license[] __attribute__((section("license")))="GPL";
