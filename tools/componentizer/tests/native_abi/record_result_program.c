// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "record_result.h"
const char hex_asc[17]="0123456789abcdef";
#define KEEP __attribute__((noinline))
KEEP struct byte_first compiled_ro_first(word x)
{ asm volatile("":::"memory");return (struct byte_first){x&1?hex_asc+2:hex_asc+3,x*7}; }
KEEP struct byte_second compiled_ro_second(word x)
{ asm volatile("":::"memory");return (struct byte_second){x*11,hex_asc}; }
KEEP struct byte_only compiled_ro_only(word x)
{ asm volatile("":::"memory");return (struct byte_only){hex_asc+4}; }
KEEP struct byte_both compiled_ro_both(word x)
{ asm volatile("":::"memory");return (struct byte_both){hex_asc+1,hex_asc+2}; }
KEEP struct byte_wide compiled_ro_wide(word x)
{ asm volatile("":::"memory");return (struct byte_wide){hex_asc,x*13,(x+1)*17}; }
KEEP struct byte_array compiled_ro_array(word x)
{
 struct byte_array result;
 asm volatile("":::"memory");
 /* Keep the three symbol offsets visible as individual pointer stores
  * instead of copying an anonymous table of native addresses.
  */
 result.bytes[0]=hex_asc+1;
 result.bytes[1]=hex_asc+2;
 result.bytes[2]=hex_asc+3;
 result.tag=x;
 return result;
}
SEC("syscall") int ro_wide(struct fixture_context *s)
{ struct byte_wide r=compiled_ro_wide(s->input);s->result=(word)r.bytes[0]*5+r.tag*3+r.extra*7;return 0; }
SEC("syscall") int ro_array(struct fixture_context *s)
{ struct byte_array r=compiled_ro_array(s->input);s->result=(word)r.bytes[0][0]*3+(word)r.bytes[1][0]*5+(word)r.bytes[2][0]*7+r.tag*11;return 0; }
SEC("socket") int entry_wide(void *ctx) { return compiled_ro_wide(17).bytes[0]; }
SEC("socket") int entry_array(void *ctx) { return compiled_ro_array(17).bytes[2][0]; }
SEC("syscall") int ro_first(struct fixture_context *s)
{ struct byte_first r=compiled_ro_first(s->input);s->result=(word)r.bytes[0]*3+r.tag*5;return 0; }
SEC("syscall") int ro_second(struct fixture_context *s)
{ struct byte_second r=compiled_ro_second(s->input);s->result=r.tag*3+(word)r.bytes[16]*5;return 0; }
SEC("syscall") int ro_only(struct fixture_context *s)
{ s->result=compiled_ro_only(s->input).bytes[0];return 0; }
SEC("syscall") int ro_both(struct fixture_context *s)
{ struct byte_both r=compiled_ro_both(s->input);s->result=(word)r.first[0]*3+(word)r.second[0]*5;return 0; }
SEC("socket") int entry_first(void *ctx) { return compiled_ro_first(17).bytes[0]; }
SEC("socket") int entry_second(void *ctx) { return compiled_ro_second(17).bytes[0]; }
SEC("socket") int entry_only(void *ctx) { return compiled_ro_only(17).bytes[0]; }
SEC("socket") int entry_both(void *ctx) { return compiled_ro_both(17).first[0]; }
SEC("syscall") int bad_bounds(struct fixture_context *s)
{ s->result=compiled_ro_second(s->input).bytes[17];return 0; }
SEC("syscall") int bad_write(struct fixture_context *s)
{ *(volatile char *)compiled_ro_first(s->input).bytes='x';return 0; }
#define RO0 __attribute__((btf_decl_tag("ret:record-ro:0:1")))
KEEP RO0 struct byte_first forged_record(word x)
{ asm volatile("":::"memory");return (struct byte_first){(void *)x,13}; }
SEC("syscall") int bad_forged(struct fixture_context *s)
{ s->result=forged_record(s->input).bytes[0];return 0; }
KEEP RO0 struct byte_first borrowed_record(const char *input)
{ asm volatile("":::"memory");return (struct byte_first){input,13}; }
SEC("syscall") int bad_borrowed(struct fixture_context *s)
{ const char data='x';s->result=borrowed_record(&data).bytes[0];return 0; }
KEEP struct byte_first program_record(word x)
{ static const char bytes[]="program";asm volatile("":::"memory");return (struct byte_first){bytes,x}; }
SEC("syscall") int bad_program_storage(struct fixture_context *s)
{ s->result=program_record(s->input).bytes[0];return 0; }
KEEP const char *program_scalar(void)
{ static const char bytes[]="bridge";asm volatile("":::"memory");return bytes; }
KEEP RO0 struct byte_first bridge_record(word x)
{ asm volatile("":::"memory");return (struct byte_first){program_scalar(),x}; }
SEC("syscall") int bad_program_bridge(struct fixture_context *s)
{ s->result=bridge_record(s->input).bytes[0];return 0; }
KEEP __attribute__((btf_decl_tag("ret:record-ro:1:1"))) struct byte_second bad_second_record(word x)
{ const char *bytes=hex_asc;asm volatile("":::"memory");if(x&1)bytes=(const char *)x;return (struct byte_second){23,bytes}; }
SEC("syscall") int bad_second_branch(struct fixture_context *s)
{ s->result=bad_second_record(s->input).bytes[0];return 0; }
SEC("syscall") int bad_hidden_bounds(struct fixture_context *s)
{ s->result=compiled_ro_wide(s->input).bytes[17];return 0; }
SEC("syscall") int bad_hidden_write(struct fixture_context *s)
{ *(volatile char *)compiled_ro_wide(s->input).bytes='x';return 0; }
KEEP RO0 struct byte_wide hidden_borrowed(const char *p,word x)
{ asm volatile("":::"memory");return (struct byte_wide){p,x,x+1}; }
SEC("syscall") int bad_hidden_borrowed(struct fixture_context *s)
{ const char data='x';s->result=hidden_borrowed(&data,s->input).bytes[0];return 0; }
KEEP RO0 struct byte_wide hidden_overwrite(word x)
{ const char *bytes=hex_asc;asm volatile("":::"memory");if(x&1)bytes=(const char *)x;return (struct byte_wide){bytes,x,x+1}; }
SEC("syscall") int bad_hidden_overwrite(struct fixture_context *s)
{ s->result=hidden_overwrite(s->input).bytes[0];return 0; }
KEEP struct byte_wide hidden_program(word x)
{ static const char bytes[]="program";asm volatile("":::"memory");return (struct byte_wide){bytes,x,x+1}; }
SEC("syscall") int bad_hidden_program(struct fixture_context *s)
{ s->result=hidden_program(s->input).bytes[0];return 0; }
char _license[] SEC("license")="GPL";
