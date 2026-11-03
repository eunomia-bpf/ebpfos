// SPDX-License-Identifier: GPL-2.0-only
// Exercise the actual cold closure walk, including callback and loader edges.
#include <linux/bpf.h>
#include <cassert>
#include <cstdlib>
#include <cstdint>
#include <iostream>
#include <vector>
#define BPF_PSEUDO_KOP_CALL 4
#define MAX_BPF_FUNC_ARGS 12
#define BPF_TAIL_CALL 0xf0
#define GFP_KERNEL 0
#define pr_warn(...) ((void)0)
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
struct bpf_prog;
struct bpf_prog_aux {
 bpf_prog **func = nullptr;
 unsigned func_cnt = 0, real_func_cnt = 0;
 bool exception_boundary = false, tail_call_reachable = false;
 bool exception_cb = false, requires_rcu = false;
 bool trusted_kernel = false;
 bool ebpfos_component = false, native_frame = false, native_callx_context = false;
 void *priv_stack_ptr = nullptr;
};
struct bpf_prog {
 bpf_prog_aux *aux;
 unsigned long bpf_func;
 bool jited = true;
 unsigned len = 0;
 bpf_insn insnsi[16]{};
 bpf_prog_type type = BPF_PROG_TYPE_UNSPEC;
 bpf_attach_type expected_attach_type = static_cast<bpf_attach_type>(0);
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
struct bpf_insn_aux_data { bool rcu_call_seen = false, rcu_call_unprotected = false; };
struct bpf_subprog_info { unsigned start = 0; bool requires_rcu = false; };
struct bpf_verifier_env {
 bpf_prog *prog; bpf_insn_aux_data *insn_aux_data;
 unsigned subprog_cnt; bpf_subprog_info *subprog_info;
};
static bool bpf_pseudo_call(const bpf_insn *p)
{ return p->code == (BPF_JMP | BPF_CALL) && p->src_reg == BPF_PSEUDO_CALL; }
using u32 = unsigned;
using u8 = __u8;
using s8 = __s8;
#include "../../../kernel/kernel/bpf/native_rcu_requirements.h"
#include "../../../kernel/kernel/ebpfos/function_native_context.h"
int main()
{
 bpf_prog_aux aux[4]{};
 bpf_prog functions[] = {{&aux[0], 100}, {&aux[1], 200}, {&aux[2], 300}, {&aux[3], 400}};
 bpf_prog *graph[] = {&functions[0], &functions[1], &functions[2], &functions[3]};
 aux[0].func = graph; aux[0].func_cnt = aux[0].real_func_cnt = 4;
 unsigned checks = 0;
 bpf_insn_aux_data visits[16]{};
 auto check = [&](bool expected) {
  bpf_prog combined{&aux[0], 0}; combined.len = 16;
  bpf_subprog_info info[5]{};
  // The test model stores four instruction slots per function; production
  // uses the actual post-fixup function starts and the stock auxiliary array.
  for (unsigned i = 0; i < 4; ++i) {
   info[i] = {i * 4, aux[i].requires_rcu};
   for (unsigned j = 0; j < 4; ++j) combined.insnsi[i * 4 + j] = functions[i].insnsi[j];
  }
  info[4].start = 16;
  bpf_verifier_env env{&combined, visits, 4, info};
  bpf_native_rcu_requirements(&env);
  bool direct[4];
  for (unsigned i = 0; i < 4; ++i) {direct[i] = aux[i].requires_rcu; aux[i].requires_rcu = info[i].requires_rcu;}
  assert(entry_context(&functions[0], 200) == expected);
  for (unsigned i = 0; i < 4; ++i) aux[i].requires_rcu = direct[i];
  ++checks;
 };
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
 functions[2].len = 0; functions[2].insnsi[0] = {};
 functions[1].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 2 };
 // Every visit must be explicitly protected; unseen or one unsafe path refuses.
 visits[4].rcu_call_seen = true; check(true);
 visits[4].rcu_call_unprotected = true; check(false);
 visits[4].rcu_call_seen = false; check(false);
 visits[4].rcu_call_unprotected = false; check(false);
 visits[4].rcu_call_seen = true;
 // Taking an address is never a protected call, regardless of bookkeeping.
 functions[1].insnsi[0].code = BPF_LD | BPF_DW | BPF_IMM;
 functions[1].insnsi[0].src_reg = BPF_PSEUDO_FUNC; check(false);
 functions[1].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 2 };
 // A protected edge can discharge the complete transitive duty.
 aux[2].requires_rcu = false; aux[3].requires_rcu = true;
 functions[2].len = 1;
 functions[2].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 3 }; check(true);
 visits[4].rcu_call_unprotected = true; check(false);
 // Reverse-order propagation reaches a fixed point, including cycles.
 functions[3].len = 1;
 functions[3].insnsi[0] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = 2 }; check(false);
 visits[4].rcu_call_unprotected = false; check(true);
 aux[1].requires_rcu = true; check(false);
 // Pure object callbacks use the same closure, with every helper/kfunc
 // forbidden. Unreachable load-only functions cannot add a context duty.
 unsigned pure_checks=0;
 auto pure=[&](bool expected){assert(entry_context_pure(&functions[0],200)==expected);++pure_checks;};
 for(unsigned i=0;i<4;++i){functions[i].len=0;aux[i].requires_rcu=false;}
 aux[0].requires_rcu=true;functions[0].len=1;
 functions[0].insnsi[0]={.code=BPF_JMP|BPF_CALL,.imm=12};pure(true);
 aux[3].priv_stack_ptr=&aux[3];pure(true);
 functions[1].len=1;
 functions[1].insnsi[0]={.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_CALL,.off=2};pure(true);
 aux[2].requires_rcu=true;pure(false);aux[2].requires_rcu=false;
 aux[2].priv_stack_ptr=&aux[2];pure(false);aux[2].priv_stack_ptr=nullptr;
 functions[2].jited=false;pure(false);functions[2].jited=true;
 aux[2].exception_cb=true;pure(false);aux[2].exception_cb=false;
 for(unsigned type:{0u,unsigned(BPF_PSEUDO_KFUNC_CALL),unsigned(BPF_PSEUDO_KOP_CALL)}){
  functions[2].len=1;functions[2].insnsi[0]={.code=BPF_JMP|BPF_CALL,.src_reg=__u8(type)};pure(false);
 }
 functions[2].len=0;functions[1].insnsi[0].off=4;pure(false);
 functions[1].insnsi[0]={.code=BPF_LD|BPF_DW|BPF_IMM,.src_reg=BPF_PSEUDO_FUNC,.off=3};pure(false);
 aux[3].priv_stack_ptr=nullptr;pure(true);
 functions[1].insnsi[0]={.code=BPF_JMP|BPF_TAIL_CALL};pure(false);
 functions[1].len=0;aux[1].requires_rcu=true;pure(false);aux[1].requires_rcu=false;
 pure(true);
 std::cout << "pure object context closure: " << pure_checks << " controls passed\n";
 // Native sequences and callx retain source trust, never pure-binding status.
 for (unsigned i=0;i<4;++i) {aux[i]={};functions[i]={&aux[i],100*(i+1)};}
 aux[0].func=graph;aux[0].func_cnt=aux[0].real_func_cnt=4;
 aux[0].trusted_kernel=true;functions[1].len=1;
 functions[1].insnsi[0]={.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_NATIVE_SEQ};
 assert(entry_context(&functions[0],200));assert(!entry_context_pure(&functions[0],200));
 aux[0].trusted_kernel=false;assert(!entry_context(&functions[0],200));
 aux[0].trusted_kernel=true;aux[1].requires_rcu=true;
 assert(!entry_context(&functions[0],200));aux[1].requires_rcu=false;
 functions[1].len=2;functions[1].insnsi[1]={.code=BPF_JMP|BPF_CALL,.imm=99};
 assert(!entry_context(&functions[0],200));functions[1].len=1;
 functions[1].insnsi[0].src_reg=15;assert(!entry_context(&functions[0],200));
 functions[1].insnsi[0].src_reg=BPF_PSEUDO_NATIVE_SEQ;
 // A native component is itself func_info[0], with no diagnostic caller.
 aux[1].func=graph+1;aux[1].func_cnt=aux[1].real_func_cnt=1;
 aux[1].trusted_kernel=aux[1].ebpfos_component=aux[1].native_frame=true;
 functions[1].type=BPF_PROG_TYPE_TRACING;functions[1].expected_attach_type=BPF_TRACE_REPLACE;
 assert(entry_context(&functions[1],200));assert(!entry_context_pure(&functions[1],200));
 aux[1].trusted_kernel=false;assert(!entry_context(&functions[1],200));
 functions[1].insnsi[0]={.code=BPF_JMP|BPF_CALL|BPF_X};
 assert(!entry_context(&functions[1],200));aux[1].native_callx_context=true;
 assert(entry_context(&functions[1],200));assert(!entry_context_pure(&functions[1],200));
 aux[1].native_callx_context=false;assert(!entry_context(&functions[1],200));
 aux[1].trusted_kernel=true;
 assert(entry_context(&functions[1],200));assert(!entry_context_pure(&functions[1],200));
 // The summary belongs to each reachable function, not the whole object.
 aux[1].trusted_kernel=false;aux[1].native_callx_context=true;
 aux[1].func_cnt=aux[1].real_func_cnt=2;
 functions[1].insnsi[0]={.code=BPF_JMP|BPF_CALL,.src_reg=BPF_PSEUDO_CALL,.off=1};
 functions[2].len=1;functions[2].insnsi[0]={.code=BPF_JMP|BPF_CALL|BPF_X};
 assert(!entry_context(&functions[1],200));aux[2].native_callx_context=true;
 assert(entry_context(&functions[1],200));assert(!entry_context_pure(&functions[1],200));
 // Exhaust all three-node graphs: missing evidence, safe/unsafe direct
 // edges and address edges. A path oracle independently visits only edges
 // that do not discharge the incoming requirement, including cyclic graphs.
 unsigned graphs = 0;
 for (unsigned graph = 0; graph < 15625; ++graph) {
  unsigned edges[3][3]{}; unsigned bits = graph;
  for (unsigned from = 0; from < 3; ++from)
   for (unsigned to = 0; to < 3; ++to) if (from != to) {edges[from][to] = bits % 5; bits /= 5;}
  for (unsigned required = 0; required < 8; ++required) {
   bpf_prog program{&aux[0], 0}; program.len = 9;
   bpf_insn_aux_data facts[9]{}; bpf_subprog_info info[4]{};
   for (unsigned from = 0; from < 3; ++from) {
    info[from] = {from * 3, bool(required & (1 << from))};
    for (unsigned to = 0; to < 3; ++to) {
     unsigned kind = edges[from][to], slot = from * 3 + to;
     if (!kind) continue;
     program.insnsi[slot] = { .code = BPF_JMP | BPF_CALL, .src_reg = BPF_PSEUDO_CALL, .off = short(to) };
     facts[slot].rcu_call_seen = kind != 1;
     facts[slot].rcu_call_unprotected = kind == 2;
     if (kind == 4) {program.insnsi[slot].code = BPF_LD | BPF_DW | BPF_IMM; program.insnsi[slot].src_reg = BPF_PSEUDO_FUNC;}
    }
   }
   info[3].start = 9;
   bpf_verifier_env env{&program, facts, 3, info}; bpf_native_rcu_requirements(&env);
   for (unsigned root = 0; root < 3; ++root) {
    bool visited[3]{}; std::vector<unsigned> pending{root}; bool needs = false;
    for (unsigned n = 0; n < pending.size(); ++n) {
     unsigned from = pending[n]; if (visited[from]) continue; visited[from] = true;
     needs |= bool(required & (1 << from));
     for (unsigned to = 0; to < 3; ++to) if (edges[from][to] && edges[from][to] != 3) pending.push_back(to);
    }
    assert(needs == info[root].requires_rcu); ++graphs;
   }
  }
 }
 std::cout << "native RCU graph path comparisons: " << graphs << " passed\n";
 std::cout << "native context closure: " << checks << " controls passed\n";
}
