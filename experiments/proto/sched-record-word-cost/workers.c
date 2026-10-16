// SPDX-License-Identifier: GPL-2.0-only
// Signatures only. The C++ adapter replaces these bodies with a source load.
typedef unsigned long long u64;
struct task_struct;
#define TRUST __attribute__((btf_decl_tag("arg:trusted")))
#define ZERO __attribute__((btf_decl_tag("arg:max:0")))
__attribute__((noinline)) u64 record_before(struct task_struct *task TRUST,u64 index ZERO){return 0;}
__attribute__((noinline)) u64 record_after(struct task_struct *task TRUST,u64 index){return 0;}
__attribute__((noinline)) u64 record_before_twin(struct task_struct *task TRUST,u64 index ZERO){return 0;}
char LICENSE[] __attribute__((section("license"),used))="GPL";
