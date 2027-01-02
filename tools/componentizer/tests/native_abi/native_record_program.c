// SPDX-License-Identifier: GPL-2.0-only OR MIT
#include <linux/types.h>
#include <bpf/bpf_helpers.h>
#include "native_record.h"
extern struct byte_first p_nr_first(word) __ksym;
extern struct byte_second p_nr_second(word) __ksym;
extern struct byte_only p_nr_only(word) __ksym;
extern struct byte_both p_nr_both(word) __ksym;
extern struct byte_wide p_nr_wide(word) __ksym;
extern struct byte_array p_nr_array(word) __ksym;
extern struct byte_prefix p_nr_prefix(word) __ksym;
extern const struct native_record_ops *p_nr_operations(word) __ksym;
SEC("syscall") int native_first(struct fixture_context *s)
{ word x=s->input;struct byte_first r=p_nr_first(x);s->result=r.bytes?(word)r.bytes[0]*3+r.tag*5:~(word)0;return 0; }
SEC("syscall") int indirect_first(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->first) fn=p_nr_operations(x)->first;if(!fn)return 1;struct byte_first r=fn(x);s->result=r.bytes?(word)r.bytes[0]*3+r.tag*5:~(word)0;return 0; }
SEC("syscall") int native_second(struct fixture_context *s)
{ word x=s->input;struct byte_second r=p_nr_second(x);s->result=r.bytes?r.tag*3+(word)r.bytes[16]*5:~(word)0;return 0; }
SEC("syscall") int indirect_second(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->second) fn=p_nr_operations(x)->second;if(!fn)return 1;struct byte_second r=fn(x);s->result=r.bytes?r.tag*3+(word)r.bytes[16]*5:~(word)0;return 0; }
SEC("syscall") int native_only(struct fixture_context *s)
{ word x=s->input;struct byte_only r=p_nr_only(x);s->result=r.bytes?r.bytes[0]:~(word)0;return 0; }
SEC("syscall") int indirect_only(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->only) fn=p_nr_operations(x)->only;if(!fn)return 1;struct byte_only r=fn(x);s->result=r.bytes?r.bytes[0]:~(word)0;return 0; }
SEC("syscall") int native_both(struct fixture_context *s)
{ word x=s->input;struct byte_both r=p_nr_both(x);s->result=r.first&&r.second?(word)r.first[0]*3+(word)r.second[0]*5:~(word)0;return 0; }
SEC("syscall") int indirect_both(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->both) fn=p_nr_operations(x)->both;if(!fn)return 1;struct byte_both r=fn(x);s->result=r.first&&r.second?(word)r.first[0]*3+(word)r.second[0]*5:~(word)0;return 0; }
SEC("syscall") int native_wide(struct fixture_context *s)
{ word x=s->input;struct byte_wide r=p_nr_wide(x);s->result=r.bytes?(word)r.bytes[0]*5+r.tag*3+r.extra*7:~(word)0;return 0; }
SEC("syscall") int indirect_wide(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->wide) fn=p_nr_operations(x)->wide;if(!fn)return 1;struct byte_wide r=fn(x);s->result=r.bytes?(word)r.bytes[0]*5+r.tag*3+r.extra*7:~(word)0;return 0; }
SEC("syscall") int native_array(struct fixture_context *s)
{ word x=s->input;struct byte_array r=p_nr_array(x);s->result=r.bytes[0]&&r.bytes[1]&&r.bytes[2]?(word)r.bytes[0][0]*3+(word)r.bytes[1][0]*5+(word)r.bytes[2][0]*7+r.tag*11:~(word)0;return 0; }
SEC("syscall") int indirect_array(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->array) fn=p_nr_operations(x)->array;if(!fn)return 1;struct byte_array r=fn(x);s->result=r.bytes[0]&&r.bytes[1]&&r.bytes[2]?(word)r.bytes[0][0]*3+(word)r.bytes[1][0]*5+(word)r.bytes[2][0]*7+r.tag*11:~(word)0;return 0; }
SEC("syscall") int native_prefix(struct fixture_context *s)
{ word x=s->input;struct byte_prefix r=p_nr_prefix(x);s->result=r.bytes?(word)r.bytes[0]*5+r.tag*3+r.extra*7:~(word)0;return 0; }
SEC("syscall") int indirect_prefix(struct fixture_context *s)
{ word x=s->input;typeof(p_nr_operations(x)->prefix) fn=p_nr_operations(x)->prefix;if(!fn)return 1;struct byte_prefix r=fn(x);s->result=r.bytes?(word)r.bytes[0]*5+r.tag*3+r.extra*7:~(word)0;return 0; }
SEC("syscall") int bad_native_null(struct fixture_context *s)
{ s->result=p_nr_first(s->input).bytes[0];return 0; }
SEC("syscall") int bad_indirect_null(struct fixture_context *s)
{ typeof(p_nr_operations(0)->first) fn=p_nr_operations(0)->first;if(!fn)return 1;s->result=fn(s->input).bytes[0];return 0; }
SEC("syscall") int bad_native_write(struct fixture_context *s)
{ struct byte_first r=p_nr_first(s->input);if(r.bytes)*(volatile char *)r.bytes=1;return 0; }
SEC("syscall") int bad_indirect_write(struct fixture_context *s)
{ typeof(p_nr_operations(0)->wide) fn=p_nr_operations(0)->wide;if(!fn)return 1;struct byte_wide r=fn(s->input);if(r.bytes)*(volatile char *)r.bytes=1;return 0; }
__attribute__((noinline,btf_decl_tag("ret:record-ro:0:1"))) struct byte_first native_escape(word x)
{ return p_nr_first(x); }
SEC("syscall") int bad_native_escape(struct fixture_context *s)
{ s->result=native_escape(s->input).bytes[0];return 0; }
char _license[] SEC("license")="GPL";
