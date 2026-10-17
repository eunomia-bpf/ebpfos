# Destination alignment changes bytes retained after native copy retry

Bytes already visible in a stopped native copy are not necessarily a prefix that continuation will retain. Destination alignment changed both the original bytes overwritten on retry and which replacement source pages faulted, so a fixed page-boundary model would misdescribe Linux. The [alignment control](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) establishes this finite case without claiming compiler equivalence.

## What happened

On 2026-10-10, [2f9f057d](https://github.com/eunomia-bpf/ebpfos/commit/2f9f057d3694123c8cbdc809c11ec27cfcee1cf6) published the following native KVM control.

Learned in PX1's [mapping-copy-alignment prototype](../../experiments/proto/archive/process-versions/mapping-copy-alignment/README.md).
The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md)
cites `results/px1-mapping-copy-alignment-20261010a/` and its adjacent
32-row, 38,555-byte CSV, including every blocked/final destination byte.
This is native Linux behavior, not a compiler fix or BPF admission result.

The preceding retry-copy control observed a four-byte transition before
the faulting page boundary. Varying the actual kernel destination address
modulo eight from zero to seven showed that boundary depended on alignment.
Across 32 KVM cases, a source prefix of p=8 or 32 bytes and destination
offset d yielded p−d retained original bytes, then 64+d replacement bytes.
Every copy reported zero uncopied bytes, and cold/prefaulted replacement
pages gave the same byte pattern.

For p=8, the blocked destination already held all eight original bytes.
Resumption overwrote its last d bytes. For p=32, the blocked destination
held 32−d original bytes followed by sentinels; resumption retained that
prefix and filled the remainder from the replacement. Aligned cold cases
needed only a replacement page-one callback; unaligned cold cases also
faulted on replacement page zero. Thus destination alignment affected both
retained data and later source-page accesses. The 103-byte allocation's
outside-range sentinels stayed intact, and all 64 objects, 192 pages and
32 explicit file pins were released.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) identifies native Linux 7.1.8 #63, GCC/g++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2, four requested vCPUs and 512 MiB. It retains three exact serial-notice repairs in the parsing view and unchanged compressed raw. Its longest full UNMAP ioctl, 105.130730 ms, includes entry waiting; the separately measured native unmap body spans 6.11–50.85 µs. Repeated module-total columns are one run summary, not quantities to sum across 32 rows. These observations do not measure replacement or compiler cost.

## Root cause

The guest reports ERMS=0 and FSRM=0 in its boot feature bitmap. The native
x86 helper's corresponding word-copy path stores an initial word and then
aligns the destination before more word copies. Overlap and source-page-
straddling accesses explain the measured pattern. The actual instruction
registers were not traced, and this bounded relation is not a rule for all
CPUs, lengths or copy implementations.

## Options and trade-offs

- **Treat the blocked bytes as an immutable original prefix:** simple restart bookkeeping, but contradicts the measured overwritten tail for unaligned eight-byte prefixes. It fails Linux fidelity in this control; [full byte observations](../../experiments/proto/archive/process-versions/mapping-copy-alignment/measurements.csv) are the evidence.
- **Align the destination or stage the whole copy privately:** can change the observed pattern and adds effort/copy cost. Neither is an established faithful lowering of an unchanged concurrent Linux operation; [design.md](../design.md#not-part-of-the-design) excludes per-call staged writeback as a coexistence route.
- **Preserve the actual copy and its retry state:** respects the source's address lookup and visible stores, but requires a semantics argument for any compiler transformation and separate lifetime handling. Stock admission was not tested; no representation or runtime performance winner follows from this native experiment. This fits [design P4 and safe switching](../design.md#safety).

## Decision and rule location

For switching and restart, distinguish stores already visible in a stopped
copy buffer from stores that native continuation will retain. File/object
lifetime protects the entered callback; it does not freeze source-address
meaning or destination history. A blanket whole-prefix preservation model
misses these observed native outcomes. Changed alignment alone need not be
a compiler bug: preserving Linux's allowed concurrent behavior requires a
separate semantics argument, not a universal byte-boundary assumption.
Native writers independently retained code/data here; code retirement and
entry-level replay were not tested.

[Design.md](../design.md#what-is-proven-and-how) owns faithful lowering and the distinction between preserved Linux lifetime discipline and proven memory properties. [AGENTS.md](../../AGENTS.md) owns execution-evidence scope. The [prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) is the observation record; no product compiler rule changed.

## Notice it early

Record the measured destination alignment, complete buffer before and after retry, original/replacement page callbacks and returned count independently. Vary alignment before treating one prior byte boundary as universal, and separate native-body timestamps from calls that wait for entry. This proposed review method follows the [32-case evidence](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md).

## Related lessons

[Mapping retry copies](px1-mapping-retry-copy.md), [short-copy progress and padding](px1-mapping-copy-short.md), [saved byte addresses](retry-byte-address-versus-field-migration.md), [last fault records](last-fault-field-is-not-first-retry.md), and [per-call staging](copy-in-staging.md).
