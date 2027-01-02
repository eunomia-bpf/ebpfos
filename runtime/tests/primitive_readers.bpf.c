// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#define GLOBAL __attribute__((noinline))
#if CASE == 7
const volatile unsigned char short_word=17;
#elif CASE == 1 || CASE == 2
volatile unsigned long source_address=CASE==2;
#endif
#define NONNULL __attribute__((btf_decl_tag("arg:nonnull")))
#define UNTRUSTED __attribute__((btf_decl_tag("arg:untrusted")))
#if CASE == 4
GLOBAL unsigned reader(unsigned *p) { *p=17;return *p; }
#elif CASE == 5
GLOBAL unsigned reader(unsigned **p) { return **p; }
#elif CASE == 6 || CASE == 7 || CASE == 8
GLOBAL unsigned reader(const unsigned *p NONNULL) { return *p; }
#elif CASE == 9
GLOBAL unsigned reader(unsigned *p UNTRUSTED) { *p=17;return *p; }
#elif CASE == 10
GLOBAL unsigned reader(const unsigned char *p,unsigned offset) { return p[offset]; }
#elif CASE == 11
GLOBAL const volatile unsigned *reader(const volatile unsigned *p) { (void)*p;return p; }
#elif CASE == 12
struct object {unsigned value;};
GLOBAL unsigned reader(const struct object *p) { return p->value; }
#elif CASE == 13
GLOBAL unsigned writer(unsigned *p) { *p=17;return *p; }
GLOBAL unsigned reader(unsigned *p) { return writer(p); }
#elif CASE == 14
GLOBAL unsigned bounded(const unsigned *p NONNULL) { return *p; }
GLOBAL unsigned reader(const volatile unsigned *p UNTRUSTED) { unsigned n=*p;return n+bounded((const unsigned *)p); }
#elif CASE == 1
GLOBAL unsigned reader(const volatile unsigned *p) { return p ? *p : 23; }
#elif CASE == 3
GLOBAL unsigned leaf(const volatile unsigned *p) { return *p; }
GLOBAL unsigned reader(const volatile unsigned *p) { return leaf(p); }
#else
GLOBAL unsigned reader(const volatile unsigned *p) { return *p; }
#endif
SEC("syscall") __attribute__((optnone)) int entry(void *ctx)
{
 unsigned word=17;
#if CASE == 1 || CASE == 2
 return reader((void *)source_address);
#elif CASE == 8
 return reader((void *)0);
#elif CASE == 5
 unsigned *pointer=&word;return reader(&pointer);
#elif CASE == 7
 const volatile unsigned char *pointer=&short_word;
 asm volatile("" : "+r"(pointer));
 return reader((void *)pointer);
#elif CASE == 10
 const unsigned char bytes[]={0,0,0,17};return reader(bytes,3);
#elif CASE == 11
 return reader(&word)!=0;
#elif CASE == 12
 struct object object={17};return reader(&object);
#else
 return reader(&word);
#endif
}
char LICENSE[] SEC("license")="GPL";
