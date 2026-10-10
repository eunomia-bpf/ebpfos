# Destination alignment changes bytes retained after native copy retry

Learned in PX1's [mapping-copy-alignment prototype](../../experiments/proto/mapping-copy-alignment/README.md).
The [analysis](../../experiments/proto/mapping-copy-alignment/analysis.md)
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

The guest reports ERMS=0 and FSRM=0 in its boot feature bitmap. The native
x86 helper's corresponding word-copy path stores an initial word and then
aligns the destination before more word copies. Overlap and source-page-
straddling accesses explain the measured pattern. The actual instruction
registers were not traced, and this bounded relation is not a rule for all
CPUs, lengths or copy implementations.

For switching and restart, distinguish stores already visible in a stopped
copy buffer from stores that native continuation will retain. File/object
lifetime protects the entered callback; it does not freeze source-address
meaning or destination history. A blanket whole-prefix preservation model
misses these observed native outcomes. Changed alignment alone need not be
a compiler bug: preserving Linux's allowed concurrent behavior requires a
separate semantics argument, not a universal byte-boundary assumption.
Native writers independently retained code/data here; code retirement and
entry-level replay were not tested.
