# A volatile-load fixture expected a stronger memory summary than LLVM supplied

A source operation described as a load can still have a conservative LLVM effect summary. A test that demands read_only from that summary can reject a correct analysis without showing any source store.

## What happened

On 2026-10-06, the 18bde08e inlined-effect round initially expected read_only for a volatile load. LLVM mayWriteToMemory conservatively reported may_write; the fixture expectation was corrected and its diagnosis retained. The pass used that predicate directly for native memory-effect labels. All 38 fixtures and unchanged normalized IR then passed; no recorded KVM verdict changed. Raw: `results/m2-idiom-native-scopes-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Root cause

The fixture confused the source instruction’s direction with the precision guaranteed by LLVM’s memory-effect predicate. A conservative may-write classification is not evidence of an actual destination or ownership. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Options and trade-offs

Changing the analysis to force the fixture’s preferred answer would understate effects. Accepting LLVM’s conservative summary preserves optimization ordering and costs some descriptive precision. A finer classifier requires a separate sound volatile/atomic/call argument and retained raw instruction evidence; it cannot turn a summary into write permission. Today’s [source write model](../history/idioms/kernel-writes.md) preserves exact operations and unchanged stock checks. This expectation repair establishes no runtime performance result. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Decision and rule location

Only the test expectation was changed. [Design faithful lowering and exact write sets](../../docs/design.md) remains the authority; summaries must not manufacture access rights. [Assembly destination census](assembly-write-destination-census.md) concerns actual destinations rather than a may-write summary. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Notice it early

Inspect the predicate used by the pass and its actual answer for volatile fixtures. Test ordinary loads separately, and retain the instruction-level evidence before interpreting a may_write label as a Linux store. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-inlined-native-callee-api-effect-census), [commit](https://github.com/eunomia-bpf/ebpfos/commit/18bde08e).

## Recurrence: retained native bodies, 2026-10-13

The native read-only source proof initially rejects the volatile-load control
at assertion 96 (abort 134). The repaired proof recognizes load and fence
instructions while leaving their conservative LLVM attributes unchanged and
keeping opaque reads in callback analysis. Volatile/atomic loads and fences
pass; stores, atomic updates, opaque calls, undecoded assembly, scratch-stack
writes and indirect assembly outputs refuse. This is a source-storage effect
fact, never LLVM `readonly` or write authority. The paired check removes 13
false native write effects in ten WK bodies, preserving instructions,
operands and attributes. [Report/CSV](../archive/experiments/sc-static-calls/NATIVE-READ-EFFECTS-20261013.md)
cites compressed raw `results/sc-native-write-effects-20261013/`; no execution
or admission differential is claimed.
