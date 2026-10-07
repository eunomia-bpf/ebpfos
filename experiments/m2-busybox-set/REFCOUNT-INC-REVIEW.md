# LTO increment/decrement closure review — 2026-10-07

**84→85/21,462 configured functions (0.3960%)** in recorded private caller
contexts. One new configured body, `refcount_inc.3570`, is admitted together
with repeated `refcount_dec_if_one` and the compiled fixture owner. This
adds one selection/1,024 pairs: **46 selections,75,840 pairs,zero differences**.
No general reference ownership, shared synchronization or subsystem admission
is inferred.

## Source, declarations and exact replay

Both original bodies are extracted from the saved matching `2d3e88d9f` linked
IR. They contain the source inline assembly and have no external source callee.
Committed producer `cbced828` supplies C++ section interpretation, LLVM MC
lowering, BTF/debug parameter declarations, subprogram placement and read-only
body reporting. M2 rebuilds those tools from frozen committed C++ and headers.
Fourteen recorded producer file hashes agree. Re-extracted source, prepared
closure/native oracle, generated types and write records, final IR and BPF
object all reproduce byte-for-byte. The read-only source/final graphs and
final-module name table reproduce too. No source instruction or verifier
semantics are changed by this review.

The initial replay omitted the producer's `P_X86_TABLE` environment variable
and the MC pass refused it. That orchestration failure remains in raw output;
the successful replay supplies the same empty opcode table used by U. It is
not a new source compilation failure or a stock-verifier rejection.

The nominal four-byte `refcount_struct.refs.counter` declaration supports three
write records: increment, volatile saturation and decrement. Matching BTF/debug
layouts grant no ownership or lifetime authority. The compiled fixture owns
the actual aligned private 24-byte instance across both calls. Zero, negative,
overflow and saturation branches remain in the source; `CONFIG_BUG=n` already
removes warning output in this configured input.

## Actual stock admission and LTO names

Object `99322c009cb39f0d007f42d73d83eab5d4140b25a26866eb95327621b2f699f1`
passes a fresh saved-canonical four-vCPU KVM load. Stock analysis processes166
instructions at the unchanged1,000,000 limit, max/total/peak states0/13/13.
Actual FUNC records contain the driver, `refcount_inc`, and
`refcount_dec_if_one`.

The LLVM symbol `refcount_inc.3570` has emitted debug/FUNC name `refcount_inc`.
The read-only C++ final-module table records that exact pair. M2 translates
loaded names through this table before comparing whole source/final closures,
and retains both the original BTF records and their LLVM-symbol interpretation.
There is no suffix stripping or whole-image name match. Ambiguous names,
another loaded name, and incomplete/unrelated module tables cannot supply
credit; four report controls cover those observed attribution risks.

U's earlier name-check control already loaded the same object and completed
execution. Its missing final summary was a reporting refusal, not a load
rejection. Those raw logs remain under `producer/name-control`; they are not
another selection or another batch of headline cases.

## Separate native oracle and bounded numeric review

Separate four-vCPU native/BPF guests in the recorded `e5604910b` stock test
image agree on all1,024 cases. The frozen independent bit-pattern review checks
all6,144 reported values per guest: result, untouched indicator, final,
intermediate and initial counts, and the guard value. Inputs have171 distinct
initial32-bit patterns. Two512-case banks reverse increment/decrement order;
there are2,048 source calls,4 successful one-to-zero decrements and526
saturated final counts. The fixture also checks both guards and explicit
padding through its untouched indicator; this is not an exported full-memory
snapshot or a contention/interleaving proof.

The original locked fetch-add, compare-exchange, source release ordering and
saturation stores are retained. Ownership acquisition, last-put destruction,
alias invalidation, concurrent reference protocols and task/object-view
switching remain unproved. Complete subsystem/switch/two-view KVM tests remain0.

## Closure accounting

Only `refcount_inc.3570` moves from closed/unverified to the qualified set.
No caller receives credit from this leaf or from the independently admitted
decrement. Disjoint barriers are490 without bodies,13,709 reaching unavailable
bodies,1,324 reaching unresolved indirect calls,5,854 closed/unverified and85
qualified. Conditional idiom coverage remains518 additional closure sets for
field writes and1,178 after adding globals, unknown static loop bounds and
per-CPU. The pilot adds no generally handled idiom.

[IDIOMS.md](IDIOMS.md) and [MILESTONE.md](MILESTONE.md) are recomputed with the
existing structured C++ graph, original source census and new scoped outcome.
The original BusyBox trace does not contain this LTO symbol. No large linked
IR or image is copied into results.

Raw: `results/m2-refcount-inc-round-20261007.tar.gz` retains the cited selected
source/closure/oracle/final IR and objects, frozen producers, replay commands,
exact reports, saved native/BPF cases, fresh canonical stock logs, source graph
and the recomputed closure/milestone data. Reproduce after extracting:

```sh
python3 experiments/m2-busybox-set/review-refcount-inc.py \
  --raw results/m2-refcount-inc-round-20261007
```
