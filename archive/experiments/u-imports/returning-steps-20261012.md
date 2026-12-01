# Returning implementations for the BusyBox loop blockers

The generic C++ compiler cut emits finite implementations of `_find_next_bit`
and `pcpu_next_md_free_region`. Their primitives and sixteen-call groups load
on the same L1 image with real read helpers and unchanged verifier limits.
This is **zero original-function or BusyBox closure gains**: ordinary callers
still need compiled continuation propagation and context-preserving completion.
WK's next containing measurement remains required for acceptance.

The maintainer ranked both functions as blockers of 850 BusyBox-path
functions, with overlap, at 53/1,012 closure-complete. Neither belongs in the
native set for this work. The existing bitmap population/cursor proof runs
generically during lowering, but cannot bound this array scan: its next word
is a fresh load, rather than one word with a decreasing population. No array
length, signed allocator starting index or Linux-wide capacity is capped.

## Compiler change

[`returning_loop_steps.h`](../../tools/componentizer/idioms/returning_loop_steps.h)
generalizes PX2's [bitmap search](../proto/archive/loops/bitmap-search-verified-steps/README.md)
and [allocator hint](../../../experiments/proto/archive/loops/percpu-hint-verified-steps/README.md) cuts.
[`returning_steps.cpp`](../../tools/componentizer/whole_kernel/returning_steps.cpp)
selects any function by its compilation-unit name, clones its body, spills
cross-block values and locals, cuts natural-loop backedges, and emits a
status-returning implementation with an additional private record argument.
There are no function-name cases in the rule. Groups make ordinary calls to
the independently verified primitive and stop on completion.

PHI edge stores run before pending returns, including critical edges split
by demotion. Original exits and effects remain. The record saves phase and
result separately; pending, completed and invalid statuses are 0, 1 and 2.
Completed records cause no further source effects. Original arguments must
remain unchanged across physical entries. Escaping/variable-sized local
storage, unsupported carried values and uncovered cycles refuse.

Pointer spills retain pointer type; argument-relative addresses are rebuilt
from their original bases. Pointer-to-integer encoding is not introduced.
The source's checked BTF argument annotations and physical formal types/names
are preserved, including artificial formals created by earlier ABI lowering.
Duplicate descriptions merge their existing annotations. Source `nocapture`
promises are removed from the physical steps/groups because the record can
retain an argument after a pending return. No pointer authority or lifetime
is inferred from saved scalar bits. The rule and its correspondence argument
live in [constant-loop-counts.md](../../docs/idioms/constant-loop-counts.md).

## Scoped KVM verdicts

Both arms share each selected source, frozen consumers, LLVM 18.1.3/BPF v3,
image, read-helper bodies and source writer permissions. The inputs are the
retained canonical extraction units 15259 and 11698, not a new whole-image
preparation. Source/image/compiler hashes are in the adjacent CSV and
compressed identities. No source entry executes in these load checks.

| Function / form | Actual load rc | BPF slots | Processed instructions | Total states | Record bytes |
|---|---:|---:|---:|---:|---:|
| `_find_next_bit`, unsplit | -7 | 112 | 90,304 | 1,251 | — |
| `_find_next_bit.step` | 0 | 155 | 192 | 15 | 104 |
| `_find_next_bit.group`, 16 calls | 0 | 266 | 303 | 27 | 104 |
| `pcpu_next_md_free_region`, unsplit | -7 | 130 | 311,268 | 3,084 | — |
| allocator step | 0 | 178 | 206 | 12 | 176 |
| allocator group, 16 calls | 0 | 289 | 317 | 24 | 176 |

Both unsplit controls report **8,193 jumps** here. WK's earlier bitmap
infinite-loop diagnostic comes from its different measurement context; it is
not relabeled as this run. Final loads return rc0/errno0, with named independent
successes for each offered step/group and its real read globals. FUNCINFO
membership is not used as admission evidence. Limits remain 1,000,000 processed
instructions. Failed verbose baseline attempts at 8/16 MiB (bitmap) and
8/16/32 MiB (allocator) remain failures; complete logs use 32 and 64 MiB.

## Separate-native control

The generic cut's scalar, nested and nonescaping volatile-local loops complete
**2,048/2,048** ordered results on separately booted native Linux and L1/BPF
guests. Source effect counts and the read captured once before the loop also
match. Independent unsigned-64-bit source equations check every result and
effect count. The BPF run uses 12,688 pending returns and 18,832 entries,
including 2,048 completed-record and 2,048 invalid-phase checks. Zero errors.
All six primitive/group globals load; total verifier work is 564 instructions
and 52 states. These finite samples are not an all-input equivalence proof.

Host compiler controls separately compare 1,200 scalar/nested/pointer/local
completions across 16,521 pending returns. They check pointer writes, captured
reads, completed and invalid records, preserved original ABI, escape refusal,
typed pointer stores without encoding, and removal of stale `nocapture`.
Host results are diagnostics. Original Linux bitmap/allocator entries and
live allocator locks, references, IRQ or preemption scopes never execute.

## Counterexamples and remaining integration

The first clones omitted retained parameter variables and BTF rejected unnamed
arguments. Restoring names alone omitted existing argument annotations: bitmap
steps rejected nullable pointer arithmetic; allocator steps rejected an
incomplete pointee. The final rule preserves both descriptions and contracts.
A later host merge hit LLVM's typed DINodeArray iterator on ordinary BTF tag
tuples; reading raw metadata operands fixes it. Final four core objects and
the differential object are byte-identical to the successful KVM inputs.

The differential harness first used a traffic-control entry, unavailable on
this networking-disabled image. Its syscall repair loaded, but the fixture
requested unsupported test-run repetition and executed no entry. Removing
that option completes the run. An earlier extraction omitted definitions of
referenced globals; the final fixture explicitly retains them. A report
equation initially omitted the nested loop's prelude effect and was corrected
before extracting the CSV. All failed guests/loads remain compressed.

Source completion needs a private, disjoint invocation record; original
arguments and lifetimes; the same CPU, interrupt/preemption context, locks,
references, RCU scopes and code epoch; and verified continuation propagation
through ordinary callers. Typed pointer transport must satisfy the existing
verifier checks. The compiler leaves original functions/calls intact and emits
`ebpfos.returning-steps` metadata (source, eight-byte slot count and completed phase) for
that integration. A userspace test-run loop supplies only diagnostic re-entry.
There is no compiled kernel completion dispatcher in this change, no timing
claim, no whole-image batch and no original admission credit.

**Annotations added: 0; workstream total: 1. New KOperations: 0.** No kernel change,
verifier weakening, budget increase, destination-nullability promotion or
new source pointer/field contract. Zone and ring remain native-set entries;
their replacements and remaining typed-store compiler work remain open.

[Measurements](returning-steps-20261012.csv). Compressed raw:
`results/u-returning-steps-20261012/`, including all scope attempts, full named
logs, separate guest outputs, derived inputs, products and compiler sources.
Images/IR/BTF are read in place. L1 image SHA256
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
native image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.

Replay uses the retained selected units/frozen consumers named in
[`returning-steps-20261012.py`](returning-steps-20261012.py): phases `build`,
`prepare`, `scope`, `differential`; extraction is
[`returning-steps-extract-20261012.py`](returning-steps-extract-20261012.py).
The recorded execution ran these components in the repairs described above;
the fully assembled four-phase sequence has not been rerun as one command.
