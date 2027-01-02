// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
typedef unsigned long word;
struct label_context { word input, reserved[21], result; };
extern word _text[];
extern void (*_etext[])(void);
extern char __start_rodata[],__end_rodata[];
__attribute__((noinline)) word keep_label_addr(word address,word x)
{ return address^(x*7+0x83a594b2c1d0e6f7UL); }
SEC("syscall") int label_address(struct label_context *s)
{ s->result=(word)_text+(s->input&63);return 0; }
SEC("syscall") int label_delta(struct label_context *s)
{ s->result=(word)_etext-(word)_text+s->input;return 0; }
SEC("syscall") int label_store(struct label_context *s)
{ s->result=(word)__end_rodata;return 0; }
SEC("syscall") int label_call(struct label_context *s)
{ s->result=keep_label_addr((word)__start_rodata,s->input);return 0; }
SEC("syscall") int bad_label_read(struct label_context *s)
{ s->result=_text[s->input&1];return 0; }
SEC("syscall") int bad_label_write(struct label_context *s)
{ _text[s->input&1]=s->input;return 0; }
SEC("syscall") int bad_label_call(struct label_context *s)
{ s->result=((word(*)(word))_text)(s->input);return 0; }
char _license[] SEC("license")="GPL";
