# Bounds for scalar and bitmap storage

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover exact integer cells in scalar or nested global allocations before refining a full-cell access index | Scoped stock KVM: +2, `test_taint` and `cpuidle_governor_latency_req`, independently verified. Containing WK full-run delta pending | Actual Linux `test_taint`: 8,192 separate native/eBPF KVM pairs, zero differences; all 64 bit positions and 121 word patterns, each bit observed as both zero and one |

WK `162136` has zero admission losses. Both candidates reject a bitmap word
offset of 536,870,904 against a 12-byte map value. The existing array rule
missed their actual single-word allocations. The extension checks exact
integer leaves, record offsets and allocation size, retaining the original
loads and supported RMW ordering. Mixed/padded layouts, partial accesses,
wrapping arithmetic, escaping pointers and per-CPU storage remain excluded.
No pointer/write contract or verifier rule changes. The unchanged lowered
atomic call in `dirty_sched_domain_sysctl` still rejects.

`test_taint`'s load program shrinks 17→12 slots; stock work is 11 rejected→10
accepted instructions. Native source instructions and call attributes match
the original body. LLVM 18.1.3/BPF v3; stock/native Linux 7.1.8 #10 and separate
eBPF execution image #108. Host checks: 11 new pairs/12 exclusions; existing
suite: 654 pairs/34 exclusions. Repeat and native-target preservation pass.

Raw `results/v-scalar-storage-20261010/`, compressed as
`results/v-scalar-storage-20261010.tar.gz`, retains compiler binaries, derived
units, objects, commands and guest logs. It includes corrected host fixture
errors and an incorrect image filename that stopped QEMU before Linux boot.
Canonical IR/BTF/images were referenced in place. Only these three touched
functions received scoped checks; WK alone measures whole-image admission.
[Key CSV](SCALAR-STORAGE-BOUNDS-20261010.csv),
[effective inputs and paired results](SCALAR-STORAGE-BOUNDS-20261010-cases.csv).
