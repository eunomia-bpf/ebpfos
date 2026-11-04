# Caller bounds did not constrain an independently verified global loop

Separating a callee for independent stock verification can discard a loop
bound established by its caller. Equal emitted loop instructions therefore
need not have equal admission results across static and global linkage.

## What happened

The [global loop-bounds prototype](../../experiments/proto/archive/loops/global-loop-bounds/README.md)
passed either a masked count (0–63) or constant 63 to an eight-slot unsigned
recurrence loop. In canonical stock KVM on 2026-10-10, both global versions
reached 1,000,001 processed instructions and 10,003 total/peak states.
[54832f2f](https://github.com/eunomia-bpf/ebpfos/commit/54832f2f)
records LLVM 18.1.3/O2/BPF v3 and stock Linux 7.1.8 #10 (`2d3e88d9f`),
one-vCPU KVM with ordinary program BTF and a raw `sys_enter` entry.

The static masked-count version had identical emitted loop bytes but loaded
with 336 processed instructions and eight total/peak states. The static
constant version loaded with 327; LLVM had specialized its count into the
callee and removed that parameter, so that pair also changed instructions.
Two global source controls, with their own explicit guard or mask, loaded
with 332 processed instructions each and named global success. All four
accepted entries matched 2,048 native oracle cases each; rejects never ran.

Initial level-one logs filled 32 MiB buffers and returned ENOSPC while
retaining the instruction-budget failure. Statistics-only logging of just
the two rejected objects returned E2BIG with the same proof counts. Both
rounds are retained under `results/proto-global-loop-bounds-20261010/`,
compressed; see the existing [log-capacity lesson](px2-verifier-log-capacity.md).
This changed diagnostics only, not verifier rules or limits. The
[history report](../history/2026-10-10-proto-global-loop-bounds-rounds.md)
retains the recipe and scope.

## Root cause

Ordinary scalar global prototypes did not transport the caller's range into
independent verification. Static caller context and independent global
contracts are different proof boundaries, even for equal loop bytes.
The masked pair isolates this more closely than the constant pair, whose
LLVM specialization also changed the code. This experiment does not test
a new scalar-range contract.

## Options and trade-offs

Retaining static linkage carries caller facts into verification and admitted
this loop without changing source behavior; repeated caller analysis can
cost proof work, as the [repeated-call control](px2-repeated-loop-proof-work.md)
measures. Independently verified globals can share proof work but need an
adequate contract or a bound in their own source. Recovering such a contract
would require compiler work and a sound argument using what stock BTF and
verification actually express; it remains unimplemented here. The explicit
source guard/mask admitted these controls but changes behavior for
out-of-range callee inputs. Imposing either on arbitrary Linux would break
[Design P4](../../docs/design.md). Equal code size does not isolate runtime speed;
the experiment measures proof work and correctness only.

## Decision and rule location

No product rule or Linux function admission is claimed. Function/global
verification boundaries remain in [Design Compilation and Components](../../docs/design.md);
stock budgets and semantic equality remain in [AGENTS.md](../../AGENTS.md).
Use static caller context where independent verification lacks the source
facts; this diagnostic does not authorize a synthetic bound or verifier change.

## Notice it early

Inspect the optimized callee's own inputs and linkage before assuming a
caller mask reaches its proof. Compare exact callee bytes, BTF/call metadata,
named successes and processed work; retain rejected logs without executing
rejected objects. Check specialization before treating a constant-input
pair as a comparison of verification boundaries alone.

## Related lessons

[Repeated-loop proof work](px2-repeated-loop-proof-work.md),
[global success attribution](global-verification-attribution.md),
[log capacity](px2-verifier-log-capacity.md),
[typed-memory contracts](typed-memory-model.md).

## Real allocator recurrence, 2026-10-11

The [allocation-order boundary prototype](../../experiments/proto/archive/native-abi/zone-order-call-boundary/README.md)
loads the archived real `__zone_watermark_ok` body in stock canonical KVM.
Its unsigned order becomes a signed outer-loop start; the existing signed
upper test alone does not exclude negative starts over an unrestricted u32.
A synthetic diagnostic caller supplies order 0–10, leaving the actual body
unchanged. The static bounded control admits with 2,402 processed instructions
and 54 total states. Its 156 emitted slots are byte-identical to global
unbounded, global bounded and static unbounded controls, all rejected at
`The sequence of 8193 jumps is too complex.` The globals process 323,447 and
323,448 instructions with 3,854 states; static unbounded processes 323,445
with 3,853. Inner three-visit unrolling is unnecessary for bounded static
admission: it admits at 170 slots, 2,015 processed instructions and 62 states.

Only the two global roots have named independent checks, and neither succeeds.
The two admitted static roots use caller context; the entry and three read
helpers remain global. Five loads, zero executions, no valid-object or
all-Linux-caller proof. The synthetic range does not authorize a Linux guard
or a new scalar contract. Splitting at basic-block boundaries still needs
facts that survive the resulting verification boundary.
[Analysis and CSV](../../experiments/proto/archive/native-abi/zone-order-call-boundary/analysis.md),
raw `results/proto-zone-order-call-boundary-20261011/final-corrected/loads/`.

## Core bitmap extent, 2026-10-11

The [bitmap word-loop prototype](../../experiments/proto/archive/loops/bitmap-word-loop/analysis.md)
measures the real saved `_find_next_bit` body in six stock canonical KVM loads.
Only the diagnostic caller's `nbits` is bounded to 0–512; `start` remains
unrestricted and the source's `start < nbits` condition narrows the read path.
The unchanged static root admits with 344 processed instructions and 28 states,
while global unbounded/bounded and static unbounded controls reject for an
infinite loop after 243/244/255 processed instructions. All four emit the same
110-slot root body. Thus this loop's shifted word-index comparison is tractable
with the tested caller extent; a shape rewrite is unnecessary for that contract.

Ordinary induction cleanup still emits identical bytes and proof counts.
Eight-visit unfolding admits at 220 slots, 340 processed instructions and
28 states, with stack 8 bytes versus 16. This is code/proof work, not timing.
The two independent global checks still reject; static admissions do not
establish independent root admission or an all-Linux-caller extent. Six loads,
zero executions, no valid backing-object proof. Raw
`results/proto-bitmap-word-loop-20261011/retry/loads/`; adjacent analysis/CSVs
retain all verdicts and the preceding host failure.

## Real memcmp word and byte loops, 2026-10-11

The [memcmp length prototype](../../experiments/proto/archive/native-abi/memcmp-length-proof/analysis.md)
loads ten controls of one saved WK body in canonical stock KVM. All ten
compiler-emitted roots are byte-identical at 51 BPF slots and zero stack.
Unchanged static caller ranges 0–7, 0–8, 0–64, 0–512 and 0–4,096 admit at
185, 416, 2,918, 25,430 and 205,526 processed instructions respectively.
Both the word scan and byte fallback are tractable with these caller facts;
ordinary loop/induction cleanup changes neither bytes nor counts.

Global unrestricted, global caller-bounded 0–64 and static unrestricted
reject at the 8,193-jump limit, processing 155,827, 155,828 and 155,818
instructions with 1,653 total/peak states. The 0–4,096 static admission
processes more instructions but peaks at 141 states. Processed work, total
states and pending-path limits are distinct; this finite grid establishes
neither a maximum admissible length nor a scaling theorem. The two globals
have named independent root failures; static success supplies no such proof.

The below-word range also demonstrates verifier dead-code elimination:
its successful translated program is 39 slots and has two globals, versus
81 slots and three globals once the word path is reachable. The source root
remains 51 emitted slots. Loaded/translated counts must not be mistaken for
uniform compiler body size or a measured speedup. The original read helpers
and scalar-tail ABI remain present; no BPF entry executes, kernel-object
authority or all-Linux-caller length fact is established, and no source cap
or product transformation is installed. Raw:
`results/proto-memcmp-length-proof-20261011/`, with adjacent analysis and CSVs.
Splitting still needs facts that survive independent verification under
Design P3/P4; changing the caller in a diagnostic cannot supply them.


## Static linkage also loses a global pointer contract, 2026-10-11

The [radix restart prototype](../../experiments/proto/archive/native-abi/radix-retry-ranking/analysis.md)
loads a saved `__radix_tree_lookup` body in four stock KVM controls. Original
and ordinary four-way partial-unroll globals reject at the same root-restart
cycle: 49 processed instructions, four total/peak states, instruction 28.
Root size grows from 51 to 105 slots; both source loops remain. Inner code
growth supplies no bound on the root restart. The globals' named independent
checks are retained, and no BPF entry is executed.

Static linkage has equal body bytes within each pair, but stops earlier at
15 processed instructions and one state. The log reports `arg#0 type tag is
not supported in static functions`; the map-backed entry's head is a scalar
and its shift-byte dereference rejects with invalid scalar memory access.
The global prototype instead receives `untrusted_ptr_xarray` and its head
as `rdonly_untrusted_mem`. Caller context can retain scalar ranges in prior
controls, but cannot itself supply this global pointer annotation or recover
a pointer stored in a map as arbitrary bits. A static failure before the
loop says nothing about whether that loop would be bounded with a valid
caller pointer contract. Fixing bounds and preserving pointer facts are
separate obligations at a function boundary.

Raw: `results/proto-radix-retry-ranking-20261011/`; adjacent admission,
BTF, shape, layout and guest CSVs retain exact messages and scope. Native
staged-reader correctness is measured separately and supplies neither
stock pointer authority nor a generic lowering or WK gain. Retain typed
facts under the actual entry and subprogram contract; changing linkage alone
is not a general way to admit source pointer walks under Design P3/P4.

The [actual radix returning cut](../../experiments/proto/archive/loops/radix-lookup-verified-steps/analysis.md)
on October 12 reuses that exact saved unit and cuts both real backedges.
Its diagnostic nofault memory contract differs from the earlier typed-root
controls; the matched unsplit still rejects for an infinite loop after 137
processed instructions. Primitive/group now verify independently at 519/567,
and 640 separate-native/JIT completions preserve answer, both outputs and every
source read/write event. The record uses 248 bytes, including the two caller
output cells. This supplies executed compiler-cut evidence for the selected
body, without resolving original source pointer/RCU lifetime or predicting a
WK gain. The old typed-root refusals and new diagnostic results retain their
different entry contracts rather than forming one verifier-cost delta.
