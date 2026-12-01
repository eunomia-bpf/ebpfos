# A loaded value could not replace the source fault status

Stock admission and a recovered load value do not identify whether the original source access succeeded. If a later Linux effect depends on its fault flag, guessing success from a value can both suppress required stores and issue stores the source would skip.

## What happened

On 2026-10-10 [081fd009](https://github.com/eunomia-bpf/ebpfos/commit/081fd009) recorded this constructed source-protocol control on dirty Linux #63/Clang 18.1.3 in four-vCPU KVM. This workstream did not rerun it.

The [fault-dependent store prototype](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md)
tested one native exception load followed by a store only on success. Five
stock-admitted compiled controls executed 3,840 calls in real KVM. An
explicit helper-status control preserved all 512 native store decisions
across 768 calls. Four deliberately wrong controls guessed success from
read admission or the returned value; together they missed 384 stores and
issued 768 extra stores.

The separate [store-event oracle lesson](store-event-versus-final-value.md)
records 128 valid reads whose missing stores left equal final words.
Other inputs showed that valid zero and source-sentinel
values also cannot classify faults. Real guard-page and crossing loads
recovered with zero, not a source success flag.

## Root cause

The cause here is deliberate information loss in the negative controls,
not a discovered product compiler defect. The exact source fault flag
controls a source effect. Its preservation needs the original instruction
and exception continuation contract, as required by [design P4](../../docs/design.md).
For diagnostics, compare the executed effects as well as their final data.
The helper's boolean success decision matched this small protocol; its
zero/error result still differed from native sentinel/1 and establishes no
general helper substitution or KOperation implementation.

## Options and trade-offs

The explicit helper status preserved the tested success/store decision at the cost of a helper and status branch. Its failure result remains `0/-EFAULT`, unlike the native initialized value and flag 1, so it cannot replace a source contract that observes those results. Guessing from zero, a sentinel or admission is smaller in some controls but contradicted valid-data and fault cases. Exact instruction/exception lowering costs compiler and machine-contract work while preserving the full source observations; no implementation was demonstrated by these fixtures. [Design P1/P3/P4](../../docs/design.md) keeps stock verification unchanged and source effects faithful. Component sizes include instrumentation; no runtime speed or whole-image gain was measured.

## Decision and rule location

[The prototype and CSV](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md) own the bounded protocol comparisons. [Design P4](../../docs/design.md) and the [user-copy idiom](../history/idioms/user-copies.md) own exact source success and exception continuation semantics. No product helper substitution rule was adopted.

## Notice it early

Exercise mapped zero, the source sentinel, the destination's existing word and true guard/crossing faults. Compare source status, conditional effect count and final value separately. A safe admitted read is not evidence that the native fault predicate was retained.

## Related lessons

[Store events versus final values](store-event-versus-final-value.md), [fault contracts](fault-semantics.md), [exception-table types](exception-table-types.md), [SMAP before fixup](../../docs/dev/lessons/smap-before-exception-fixup.md).

Raw: `results/px3-fault-conditional-store-20261010-01/`; its committed
CSV extract is next to the prototype README. The destination was private
volatile memory; device access and concurrent observers were not tested.

## Sized-buffer recurrence, 2026-10-12

[Sized-buffer controls/CSV](../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md) audits canonical nofault IR: failed wide loads still store retained output at lines 52, 85 and 118; byte failures skip the store. Byte REP also changes the original width order under overlapping buffers and faults. This is source evidence, not a new fault execution; the passing REP differential uses valid private spans only.

The [copy-count follow-up/CSV](../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) reads the same selected nofault IR and the existing fault lifter’s tied-output handling: a failed wide load can retain an incoming seed that aliases source-address bits, and its following store is ordinary and unprotected. A new scalar window must preserve that seed and status; forcing zero or using a fault-store opcode would change observable source effects. This remains source-only evidence; the passing differential covers valid private spans. The retained selected IR is compressed in `results/v-unsigned-result-20261012/nofault-source-audit.ll.gz`.

[Fixed-width windows/CSV](../../experiments/v-verifier/BUFFER-MOV-20261012.md) found two unsafe seed matches during review: an additional raw-result user would observe address bits instead of zero on fault, and pointer identity alone could match stale or overwritten status. Six host counterexamples now require the seed select's sole observable use and a fresh same-block status read with no intervening writes/calls. Wrapped aggregate register results retain their independent status field. All four widths match 16,384 separate-native valid-span pairs; hardware faults remain unexecuted.
