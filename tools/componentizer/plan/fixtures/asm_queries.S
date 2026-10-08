/* SPDX-License-Identifier: GPL-2.0-only */
.text
.globl query_cpuid_pair
.type query_cpuid_pair,@function
query_cpuid_pair:
 pushq %rbx
 movl %edi,%eax
 movl %esi,%ecx
 cpuid
 shlq $32,%rbx
 orq %rbx,%rax
 popq %rbx
 retq
.size query_cpuid_pair,.-query_cpuid_pair
.section .note.GNU-stack,"",@progbits
