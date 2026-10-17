// SPDX-License-Identifier: GPL-2.0-only
// Exercise the actual cold closure walk, including callback and loader edges.
#include <linux/bpf.h>
#include <cassert>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include <vector>
#define BPF_PSEUDO_KOP_CALL 4
#define BPF_TAIL_CALL 0xf0
#define GFP_KERNEL 0
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
struct bpf_prog;
struct bpf_prog_aux {
 bpf_prog **func = nullptr;
 unsigned func_cnt = 0, real_func_cnt = 0;
 bool exception_boundary = false, tail_call_reachable = false;
 bool exception_cb = false, requires_rcu = false;
 void *priv_stack_ptr = nullptr;
};
struct bpf_prog {
 bpf_prog_aux *aux;
 unsigned long bpf_func;
 bool jited = true;
 unsigned len = 0;
 bpf_insn insnsi[4]{};
};
static unsigned *kvmalloc_array(unsigned n, unsigned size, int) { return static_cast<unsigned *>(malloc(n * size)); }
static bool *kvcalloc(unsigned n, unsigned size, int) { return static_cast<bool *>(calloc(n, size)); }
static void kvfree(void *p) { free(p); }
static bool bpf_pseudo_func(const bpf_insn *p)
{ return p->code == (BPF_LD | BPF_DW | BPF_IMM) && p->src_reg == BPF_PSEUDO_FUNC; }
static void __bpf_call_base() {}
static void arch_bpf_timed_may_goto() {}
struct bpf_func_proto { void (*func)(); };
static const bpf_func_proto *bpf_base_func_proto(bpf_func_id, bpf_prog *) { return nullptr; }
#include "../../../kernel/kernel/ebpfos/function_native_context.h"
int main()
{
 bpf_prog_aux aux[4]{};
 bpf_prog functions[] = {{&aux[0], 100}, {&aux[1], 200}, {&aux[2], 300}, {&aux[3], 400}};
 bpf_prog *graph[] = {&functions[0], &functions[1], &functions[2], &functions[3]};
 aux[0].func = graph; aux[0].func_cnt = aux[0].real_func_cnt = 4;
 unsigned checks = 0;
 auto check = [&](bool expected) { assert(entry_context(&functions[0], 200) == expected); ++checks; };
 check(true);
 // The diagnostic loader's assumption cannot contaminate an independent export.
 aux[0].requires_rcu = true; check(true);
 aux[1].requires_rcu = true; check(false); aux[1].requires_rcu = false;
 functions[1].len = 1;
 functions[1].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 2 };
 check(true); aux[2].requires_rcu = true; check(false);
 // Address-taken callbacks retain the same context duty as direct callees.
 functions[1].insnsi[0] = { .code = BPF_LD | BPF_DW | BPF_IMM, .src_reg = BPF_PSEUDO_FUNC, .off = 2 };
 check(false); aux[2].requires_rcu = false; check(true);
 // Recursive edges terminate, and a duty anywhere in the SCC still refuses.
 functions[2].len = 1;
 functions[2].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 1 };
 check(true); aux[2].requires_rcu = true; check(false);
 functions[1].insnsi[0].off = 4; check(false);
 std::cout << "native context closure: " << checks << " controls passed\n";
}
