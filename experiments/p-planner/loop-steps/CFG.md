# Multiple loop blocks and scalar returns (2026-10-05)

`p-loop-steps` now preserves all exits of a natural loop with one latch and
no nested loops. The budget check goes on its backedge, so early exits retain
their original meaning. Pure pre-loop invariants are reconstructed from the
same arguments. SSA exit merges retain the first-entry value on paths that
bypass the loop; pre-loop memory snapshots remain unsupported.

The linked root gets a private continuation argument and is inlined into its
entry. On yield, the entry returns before running its completion postlude or
publishing a source result. This supports integer returns as well as void.
The pass also adds this guard when an isolated, previously checkpointed void
body is linked to its entry. Ordinary callers of that entry are rejected:
they need continuation propagation. The production `--loop-plugin` option
still rejects stack output staging.

## Checks

The native differential passes **4,000 cases**: the previous scalar,
aggregate and generated-entry cases, plus 1,000 multi-block scalar-return
cases. The new cases cover zero iterations, chunk boundaries, early exits,
memory/canaries, one-time initialization and exactly one result publication.
The generated-entry cases now exercise linking an already checkpointed body.
Pointer state, cached pre-loop memory, bounded loops and a nested entry with
an ordinary caller remain unchanged. Transformed fixtures emit BPF.
The production CLI also emits the non-void canonical root object; its
native argument accessor is not exercised by the private-memory checks.

The four-vCPU KVM pair runs the same 129-iteration scalar-return fixture:

| Object | Compiled / admitted | Entries / logical calls | Completion postludes |
| --- | --- | --- | --- |
| Original | 1 / 1 | 55 / 55 | 55 |
| Bounded steps | 1 / 1 | 183 / 61 | 61 |

The final counter is 128 in both cases; BusyBox output matches. The original
fixture is already admitted, so this comparison is **+0 / +0 / +0**. The
counter for completion postludes is atomic: an initial non-atomic test counter
lost increments across CPUs. A clone-attribute fix makes the root inline
after LLVM copies its original `noinline` attribute; the initial out-of-line
object failed stock verification with `R1 !read_ok`.

The canonical `set_dumpable` source regression is still admitted, with
**48 entries / 48 calls**, private flags equal to 1 and all other words zero.

## Actual cut root: `down_read_trylock` (5009)

The full source body comes from the pinned linked IR, extracted as one
function, then processed by the existing section, machine-import and MC
passes. Its two-block retry loop now checkpoints one 64-bit observed value.
The same-image KVM pair uses private semaphore storage, not a live native
semaphore:

| Object | Compiled / admitted | Stock first failure |
| --- | --- | --- |
| Original source | 1 / 0 | `infinite loop detected at insn 16` |
| Stepped source | 1 / 0 | `BPF_EXIT instruction in main prog cannot be used inside bpf_preempt_disable-ed region` |

The source's preemption scope spans the loop. It cannot be returned across
a program boundary without caller-held scope support. The scope operations
remain intact and stock verification rejects the yield. This root gains
**+0 compiled / +0 admitted / +0 composed**; no replacement execution is
claimed. The CFG restriction is removed, but admission is not achieved.

Raw evidence: `results/p-loop-cfg-20261005/`, especially
`{scalar-control,scalar-final,void-current,down-control,down-scope}/` and
`compiler/final-differential.log`. LLVM/Clang 18.1.3; reused Linux 7.1.8
mechanism image SHA-256
`fdbcccaffc174a184149d0f28484eef18e477f08fe55ff26292a27a144cbe3a6`.
The image has LTO disabled and the previously recorded concurrent V additions.
No new kernel build or verifier change was made.

Latest pinned selected cut is cited unchanged: **892 compiled / 222 actual
program admissions** (115 source-bearing, 107 probes) / **28 composed**,
from M2 STATUS and the separate address-entry route oracle. This opt-in
extension is not applied to that selection and its image lacks the step
services: main-metric movement **+0 / +0 / +0**. Next is carrying paired
scope state across L1 steps; nested loops and iterator lowering remain open.
