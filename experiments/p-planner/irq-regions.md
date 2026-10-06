# Opcode-bound local IRQ regions (2026-10-06)

The C++ x86 pass binds an entire local save/restore region through LLVM MC:
`PUSHF64 / POP64r`, `CLI`, and an IF-bit-guarded `STI`. Constraints bind the
flag output; decoded opcodes select the transition. Templates are not matched.
Stock `bpf_local_irq_save/restore` carry the verifier's stack flag token.
No kernel change, verifier change, new descriptor or per-template KOperation.

The saved flags may feed only an AND with 512 and its equality/inequality
branch. The restore must postdominate the disable, and its enable block must
contain only STI. Join PHIs must select the same value from both source edges.
Exported flags, unmatched exits, extra instructions, differing join values
and section directives remain unchanged. Resource tokens are not serialized
into continuation frames; the existing loop split rejects their live storage.

## Matching canonical cut measurement

LLVM 18.1.3 / Linux 7.1.8, kernel `c850dcfc0`, frozen instrumented image:
`/workspaces/canonical/20261006-c850dcfc0/unified-4b8b168e/`.
Image SHA256: `45921f40df156573e8299f4c3b81ba141231c668b97e2c9bfb32758405a2e13d`.
The comparator applies only this IRQ patch to R's frozen `4b8b168e` C++
recipe. The earlier PAUSE/graph step is excluded from this causal comparison.

| 992-root cut | Compiled | Stock admitted / bound | Clean running | Calls | Fallbacks |
|---|---:|---:|---:|---:|---:|
| Completed matching control | 768 | 22 / 22 | 21 | 4,973 | 0 |
| IRQ-only patch | 778 | 22 / 22 | 21 | 5,054 | 0 |

**Change: +10 compiled / +0 admitted / +0 composed running.**
All 768 prior objects are byte-identical; the admitted set is unchanged.
The complete candidate load checks all 778 objects, then binds all 22 admissions
in one composed KVM run. Native BusyBox output matches; workload passes;
both candidate guests exit zero, four vCPUs / 2 GiB, shared KVM lock held.
The differing call totals are workload coverage variation, not compiler credit.
None of the newly lifted roots is admitted or executed.

## Roots and remaining failures

The C++ IR/MC census finds 15 complete regions across 13 cut roots. Three
unreadable no_cfi units retain their recorded extraction/lowering failure.
Ten roots move from x86 codegen rejection to stock load:

| Roots | New first failure |
|---|---|
| raise_softirq | permission: __do_trace_softirq_raise |
| flush_smp_call_function_queue | permission: __flush_smp_call_function_queue |
| perf_event_exec | permission: perf_pin_task_context |
| get_random_u16, get_random_u32, get_random_u64 | permission: crng_make_state |
| invoke_rcu_core | cpumask variable offset |
| lru_add_drain_cpu | mem_or_null access |
| crng_make_state | scalar argument expected stack pointer |
| rcu_core | too many different kernel function calls |

The other matched roots still fail: current_save_fsgs (FS segment MOV),
default_send_IPI_single_phys (other architecture asm), sched_balance_rq
(dynamic stack). Candidate first codegen failures retain 28 invalid-token
roots, CX outputs 15 / inputs 3, RSP outputs 7, AX outputs 1 / inputs 3,
four section-patched SHR forms and one each ES/FS MOV. These are first-failure
root counts, not a complete unlifted-opcode/site inventory. Bare CLI/STI,
exported flags and native user-access thunks still need their context binding.

## Verification limits and evidence

Four forms compile both original native templates and lifted IR. LLVM verify
and BPF codegen pass; a host IRQ-state model checks 400,000 cases, including
initial IF=0/1. Seven negative fixtures preserve incomplete regions.
CLI/STI are privileged: no userspace execution differential for those opcodes
is claimed. The state model is a diagnostic, not native opcode execution;
no legacy exact IRQ rule is retired on that evidence.

Raw: `results/p-next-20261006.tar.gz`: frozen C++ patch/configuration,
MC census, complete object identity comparison, stock/compiler failures,
matching control guest, and full candidate stock/composed guests. Initial
wrong-native-address and overly restrictive join-PHI trials are diagnostics.
Completed P objects/plugins and old variants were retired; no large IR/images
or deleted product Python generators are included. Arena compat isolates;
it does not establish verification or a new execution gain.
