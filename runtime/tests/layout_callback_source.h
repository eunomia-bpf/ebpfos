/* SPDX-License-Identifier: GPL-2.0-only */
/* Same source in the native image, module and replacement versions. */
#ifndef LAYOUT_CALLBACK_TYPES
#define LAYOUT_CALLBACK_TYPES
struct cb_a {unsigned long value;};
struct cb_b {unsigned long value, spare;};
struct cb_ops {void (*destroy)(void *);};
extern const struct cb_ops cb_methods;
extern void *cb_allocate(unsigned long) __attribute__((malloc,alloc_size(1)));
extern void cb_observe(void *,unsigned long,unsigned long);
void cb_dispose_a(void *);
void cb_dispose_b(void *);
void cb_invoke(void (*)(void *),void *);
unsigned long cb_release_a(unsigned long);
unsigned long cb_release_b(unsigned long);
#endif
#ifndef CB_NAME
#define CB_NAME(name) name
#endif
#ifndef CB_A_DELTA
#define CB_A_DELTA 1
#endif
#define CB_ENTRY __attribute__((__noinline__,__no_instrument_function__,__patchable_function_entry__(5,0)))
void CB_NAME(cb_dispose_a)(void *);
void CB_NAME(cb_dispose_b)(void *);
void CB_NAME(cb_invoke)(void (*)(void *),void *);
unsigned long CB_NAME(cb_release_a)(unsigned long);
unsigned long CB_NAME(cb_release_b)(unsigned long);
CB_ENTRY void CB_NAME(cb_dispose_a)(void *p) {cb_observe(p,CB_A_DELTA,0);}
CB_ENTRY void CB_NAME(cb_dispose_b)(void *p) {cb_observe(p,1,1);}
CB_ENTRY void CB_NAME(cb_invoke)(void (*f)(void *),void *p) {f(p);}
CB_ENTRY unsigned long CB_NAME(cb_release_a)(unsigned long seed)
{
 struct cb_a *p=cb_allocate(sizeof(*p));if(!p)return 0;
 p->value=seed;cb_invoke(cb_dispose_a,p);return seed;
}
CB_ENTRY unsigned long CB_NAME(cb_release_b)(unsigned long seed)
{
 struct cb_b *p=cb_allocate(sizeof(*p));if(!p)return 0;
 p->value=seed;p->spare=0;cb_methods.destroy(p);return seed;
}
#ifdef CB_DEFINE_TABLE
const struct cb_ops cb_methods={.destroy=cb_dispose_b};
#endif
