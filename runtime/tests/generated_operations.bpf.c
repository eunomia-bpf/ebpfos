// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>
#ifndef STEP
#define STEP 330
#endif
#ifdef SOURCE_DYNAMIC_HOLDER
#define CALLBACK __attribute__((noinline,no_instrument_function))
#else
#define CALLBACK __attribute__((noinline))
#endif
#if defined(SOURCE_NATIVE) && defined(SOURCE_NATIVE_METHOD_NAMES)
#ifdef SOURCE_NATIVE_METHOD_SWAP
long v_ops_step(long value) __asm__("v_ops_other");
long v_ops_other(long value) __asm__("v_ops_step");
#else
long v_ops_step(long value) __asm__("v_ops_native_step");
long v_ops_other(long value) __asm__("v_ops_native_other");
#endif
#endif
CALLBACK long v_ops_step(long value) { return value+STEP; }
CALLBACK long v_ops_other(long value) { return value+440; }
#if defined(SOURCE_TABLE) || defined(SOURCE_DYNAMIC_HOLDER)
struct v_operations {long (*step)(long);long (*other)(long);};
#endif
#ifdef SOURCE_DYNAMIC_HOLDER
#ifdef SOURCE_NATIVE_ENTRY_NAMES
void v_ops_initialize(struct v_operations *out) __asm__("v_ops_native_initialize");
#endif
__attribute__((noinline)) void v_ops_initialize(struct v_operations *out) {
 out->step=v_ops_step;out->other=v_ops_other;
}
#endif
#ifdef SOURCE_TABLE
#ifdef SOURCE_LOCAL_TABLE
#define TABLE_STORAGE static
#else
#define TABLE_STORAGE
#endif
#if defined(SOURCE_NATIVE) && defined(SOURCE_NATIVE_TABLE_NAMES)
#define TABLE_NAME __asm__("v_ops_native_callbacks")
#else
#define TABLE_NAME
#endif
#ifdef SOURCE_NESTED_TABLE
struct callback_holder {
 unsigned long tag;
#ifdef SOURCE_UNION_TABLE
 union {
  struct {void (*step)(void);void (*other)(void);} a_incompatible[2];
  struct v_operations aliases[2], methods[2];
  struct {void (*step)(void);void (*other)(void);} z_incompatible[2];
  unsigned long words[4];
 };
#else
 struct v_operations methods[2];
#endif
};
TABLE_STORAGE const struct callback_holder v_ops_callbacks[2] TABLE_NAME __attribute__((used)) = {
 {.tag=11,.methods={{v_ops_step,v_ops_other},{v_ops_step,v_ops_other}}},
 {.tag=22,.methods={{v_ops_step,v_ops_other},{v_ops_step,v_ops_other}}}
};
#else
TABLE_STORAGE const struct v_operations v_ops_callbacks TABLE_NAME __attribute__((used)) = {v_ops_step,v_ops_other};
#endif
#endif
#ifndef SOURCE_DISCOVERY
SEC("component/v_ops_step") int step(unsigned long *ctx) { return v_ops_step(ctx[0]); }
SEC("component/v_ops_other") int other(unsigned long *ctx) { return v_ops_other(ctx[0]); }
char LICENSE[] SEC("license") = "GPL";
#endif
#ifdef SOURCE_NATIVE
int main(void) {
#ifdef SOURCE_DYNAMIC_HOLDER
 struct v_operations out;v_ops_initialize(&out);
 return out.step(7)!=7+STEP || out.other(9)!=449;
#else
 return v_ops_step(7)!=7+STEP || v_ops_other(9)!=449;
#endif
}
#endif
