# Producing drain records at actual compiled task entries

The next runtime part is `runtime/link/compiled/execution.c`. It produces the
execution records consumed by the admitted drain scanner. Creation marks a
pending segment with its code version and a fresh incarnation; activation
marks it executing. Completion clears the holder/version after the source
calls finish, while preserving the incarnation for reuse detection. Legal
suspend/resume transitions are represented, but actual suspended-frame
handover is not established by this test.

Writers claim an even inventory generation with compare/exchange, exposing
an odd generation while updating records. A sequentially consistent
compare/exchange publishes the preceding stores and releases the writer.
Snapshot queries refuse an odd generation. Creation and snapshot return
scalar values, so output pointers cannot alias the inventory state. Counters
refuse exhaustion before their signed scalar result could become an error
or an old identity could be reused. These are entry/scheduling/re-entry
operations; ordinary Linux min/max calls contain none of this bookkeeping.
Slot membership and lifetime remain supplied by the owner, and entry
admission closure and executable-reference acquisition remain separate.

Final raw: `results/rt-boundary-records-20261012-06/`, untracked. Earlier
attempts `-01/` through `-05/` remain alongside it. All source snapshots,
small original IR, compiler/pass commands, emitted objects/LLVM/disassembly,
contracts/diagnostics, KVM serial, verifier records, state outputs and timings
are compressed. [Key CSV](boundary.csv), [complete snapshots](boundary-cases.csv)
and [timings](boundary-timings.csv) are each below 1 MB; `extract_boundary.py`
reproduces them. No canonical IR/BTF/image is copied, and no whole-image
batch or kernel/verifier change occurs here.

Attempts `-01` and `-02` stop at the typed ELF linker. The provider's
`ebpfos_drain_consider` record argument is represented as `void *` by the
existing scalar-reader ABI rule; the original logical signature survives in
`ebpfos.source.value-abi` LLVM metadata. Its separate declaration still has
`const struct ebpfos_execution_record *`. The retained contract reports in
`-01` show both actual prototypes and layout dictionaries. Compiling both
through the same passes does not repair the separate-package disagreement.
The typed linker is not weakened. The following closure test assembles the
known source units before lowering, preserving their source calls and
verifying the actual complete bodies. General separate-object packaging
still needs agreement on both the logical contract and actual verifier ABI;
this test does not complete that missing work.

Attempt `-03` assembles the source closure but fails to build the observer:
the global `rt_boundary_data` hides its C++ type name. The explicit `struct`
tag fixes it. No guest runs in `-01`–`-03`. Before the first KVM run, source
review also replaces acquire-only `__sync_lock_test_and_set` unlock with a
fully ordered compare/exchange; the initial source is retained in `-01`.

Attempt `-04` passes the KVM schedule, then a host counterexample finds a
functional API bug. Passing `&inventory.generation` as creation's output
pointer is legal for the old signature. Starting at generation two, creation
returns success but overwrites the claimed generation three with incarnation
one; unlock no longer matches, and subsequent snapshot refuses `-EAGAIN`.
The recorded tuple is result 0 / generation 1 / incarnation 1 / pending
holder 4 / snapshot error -11. This unsafe input is not executed in BPF or
used to publish code. Returning the incarnation directly fixes the interface
in end-state C, rather than adding an alias check. Attempt `-05` repeats the
KVM schedule successfully. The final API also returns snapshot generations
directly, removing public output-pointer aliases altogether; `-06` repeats
the complete final measurement.

The final measurement uses LLVM 18.1.3, archived WK `20261011T235356Z` passes,
four-vCPU KVM and the retained L1 image
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Both native and compiled guests use that image separately. Product producer,
scanner, Linux bodies and test entries use the project lowering. Final ELF
preparation preserves types/annotations/scopes, pairs BTF names with ELF
symbols and omits native unwind attributes. The original selected Linux IR
is reused from RT's small earlier extract. Native mode calls those original
Linux bodies with the same inputs; the new runtime C is compiled for x86.
Independent assertions check blockers, stale completion, identities, source
call counts and checked locals, alongside the native/compiled comparison.

The C++ observer binds three actors to CPUs 1, 2 and 3, with inspection on
CPU 0. Each compiled actor produces its record, calls Linux's original min
export, announces its first result, and remains inside one actual BPF entry
before a second direct source call. The stock `bpf_loop` helper holds that
test entry while executing its compiled callback; it supplies no product
admission, publication or retirement policy. Native mode uses a bounded C
callback loop for the same hold. Both retain four checked local words across
the hold. Test timeout is an explicit failure, not successful truncation of
source work. No native pause service, executor gate or replacement hook is used.

The observer supplies the compiled entry's actual resident min export
description as the version label. It is held by the owning libbpf object;
the label is not an independently callable capability. The native run uses
a symbolic label. CSV comparison projects each record to whether its label
matches its expected binding; raw compiled export IDs remain recorded.
All other record, generation, incarnation, result and six sample fields match.
There are three independent long-lived min/max objects, as the source has
no internal synchronization for concurrently mutating one object.
This run exercises the min entry, not the max entry or Linux networking callers.

Both compiled entries admit. Worker: 7,534 processed instructions, 655 total
states / 830 peak, maximum 11 states per instruction; 1,061 loaded BPF
instructions, 4,578 JIT bytes and eight JIT functions. Controller: 487
processed instructions, 41 total/peak states. Both retain the 1,000,000 limit.
The worker's min export is global subprogram index 5, BTF function ID 10 in
resident BTF 13 of program 5. IDs are diagnostic values, not reusable code
authority or a lifetime proof.

Eight trials execute 24 task segments / 48 source calls per guest and yield
117 complete observations: zero failures and zero native/compiled differences.
All three held segments produce three task blockers and `-EBUSY`. Joining
actors one at a time gives two, one, then zero blockers; only the last scan
returns zero. On each of seven reused-slot trials, an old incarnation's
completion returns `-ESTALE` and all three new segments remain active.
The current state is preserved; no old snapshot is restored. Incarnations
reach eight and the inventory generation reaches 158 in both runs.

Release → three joins and inspections takes, in nanoseconds:

| Separate guest | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Native | 230127 | 1306356 | 5261755 |
| Compiled | 195714 | 201210 | 425640 |

These eight samples include the observer, stock test-run/helper execution,
thread scheduling/joins and scans. Different hold implementations and the
native spread prevent treating them as source-call cost or a speedup. They
are not switch latency: no second code version is published. Boundary
operations add work at entry/re-entry; ordinary-call overhead is unmeasured.

This extends explicit-record tests to records produced during actual in-flight
compiled task entries. It does not discover every Linux task/IRQ/NMI/device
holder or prove progress when a nested context interrupts its writer. A busy
writer must not be spun on by a context that prevents it resuming. Actual
suspended-frame transport, closed admission and prelude drain, all-context
inventory/lifetime closure, joint code publication/retirement, effect ledger,
layout migration and rollback remain open. Even a zero result is only an
inspection result until those source/owner obligations are established.
