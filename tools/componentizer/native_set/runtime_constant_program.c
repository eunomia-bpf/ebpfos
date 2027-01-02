// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
struct runtime_context {
 unsigned long input,reserved[21],value,shifted,source;
};
#ifdef NATIVE_ORACLE
#define IMPORT __ksym
#define ENTRY runtime_oracle
#else
#define IMPORT
#define ENTRY runtime_candidate
#endif
extern unsigned long p_runtime_native_word(void) IMPORT;
extern unsigned int p_runtime_native_shift(unsigned int) IMPORT;
#ifdef NATIVE_ORACLE
extern void p_runtime_change_source(unsigned long,unsigned int) __ksym;
extern unsigned long p_runtime_source_word(void) __ksym;
SEC("syscall") int runtime_change(struct runtime_context *s)
{ p_runtime_change_source(s->input,s->reserved[0]);s->source=p_runtime_source_word();return 0; }
#endif
SEC("syscall") int ENTRY(struct runtime_context *s)
{ s->value=p_runtime_native_word();s->shifted=p_runtime_native_shift(s->input);return 0; }
char _license[] SEC("license")="GPL";
