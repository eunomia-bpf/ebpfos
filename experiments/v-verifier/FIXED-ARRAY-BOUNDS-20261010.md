# Bounds for direct fixed-array accesses

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Bound only the index of a full scalar-cell access into an actual fixed global array. Require `inbounds` or a nonwrapping signed scale; preserve pointer values, memory operations and ordering. | WK delta pending; no new Linux admission claimed. Scoped checks compile `open_softirq` (ten callback cells) and `amd_pmu_addr_offset` (two 64-cell caches), with three bounded GEPs. Both already compiled before this change. | 4,096 separate native/eBPF KVM pairs, zero differences across six output words; 120 distinct results. Four compiled exports independently verified, 480 instructions processed. Their own exports initialize inputs and expose both updated caches and installed slot values. |

[CSV extract](FIXED-ARRAY-BOUNDS-20261010.csv). Raw:
`results/v-array-offsets-20261010/`, archived as
`results/v-array-offsets-20261010.tar.gz`. Only these two Linux functions ran
through WK's normal compiler stages and required assembly checks; no Linux
load loop or whole-image round. The completed WK table remains
`wk-20261010T035509Z`: the cache body rejects for an unbounded signed offset;
`open_softirq` stops at its callback prototype, addressed by the preceding
code-value ABI rule. This change addresses its remaining access index.
The preceding scalar regression repair still awaits WK's next admission delta.

The extent comes from the allocated global, rather than a declared subarray or
caller promise. An unsigned remainder equals the original index for every
defined supported access. Escaping pointers, further pointer arithmetic, partial accesses,
weak/external extents, atomic and per-CPU storage remain excluded. Non-`inbounds`
wide indices can wrap into valid cells, so they are left unchanged. Host controls
cover five supported functions, fifteen exclusions, repeat-pass stability and
100 comparisons, including forty wrapping accesses. Initial controls exposed a
duplicate IR symbol, an inserted repeat remainder and an unresolved diagnostic
library declaration; corrected controls pass ([repeat-pass lesson](../../archive/lessons/known-bits-remainder-interval.md)). Final compiler outputs exactly
match the executed bitcode and earlier scoped objects.

LLVM 18.1.3/BPF v3; stock verifier rules and limits unchanged. Native canonical
Linux and test-run-enabled Linux 7.1.8 #108 boot separately; image/compiler
hashes are in the CSV. Pointer-provenance contracts remain held; this rule adds
no pointer or write authority and changes no per-CPU lowering.
