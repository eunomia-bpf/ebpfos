# Narrow memory exchanges

[Key data](narrow-exchange-contract-20261011.csv) and
[all 1,024 paired cases](narrow-exchange-contract-20261011.cases.csv) cite
`results/p-narrow-exchange-contract-20261011/` (compressed as
`results/p-narrow-exchange-contract-20261011.tar.gz`). LLVM 18.1.3;
the configured product image is kernel `66167d80e` (base `a79e8e343`).
Only the two affected original WK `052645` bodies are checked here.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| MC XCHG8/16rm binds exact byte/halfword atomic exchanges, with or without explicit LOCK | **0 originals; two newly compile** at 157/283 BPF instructions. Loads stop at unresolved callees; WK credit pending | **1,024/1,024 separate native/eBPF KVM matches**; short-buffer and unmarked raw-entry controls reject. Family: 528 processed instructions, seven subprograms; 19 host methods pass |

The two ordinary proof instructions load the old value into R0 and store
the low source-width bits of R2 through R1. Existing checks enforce bounds,
stored scalar type and source write authority. Native emission performs one
implicitly locked memory XCHG with register MOV scaffolding; it returns the
zero-extended old value and preserves R1–R5 and flags/DF. There is no widened
memory access or verifier change. An initial registration returns `E2BIG`;
the final pair registers once in the common hook with an ID-scoped context
filter. Allowed contexts and stock capacities remain unchanged.

The family uses both widths, implicit/explicit LOCK, odd-address halfwords
and all neighboring guards. These sequential cases do not test contention.
Original load attempts stop before stock verification: `queued_spin_lock_slowpath`
needs `__do_trace_contention_end.5501`; `resilient_queued_spin_lock_slowpath`
needs `check_deadlock_AA`. Neither executes. Existing all-120 coverage
remains 35 lifted / 47 aliases / 38 unavailable plus five caller variants;
this rule addresses inline exchanges, and no separate whole-image run occurs.

WK handoff: matching compiler plugins and image/BTF under
`.build/p-narrow-exchange-contract-20261011/`. Raw retains the stopped libbpf
include-path build and its checked repair, source snapshots and exact inputs.
The debug boot also reports existing `locked_bits_init=-7`; U owns that
separate registration failure. A retired WK row lookup is recovered from
the already captured inputs, without changing the compiler cohort.
