# Core assembly hubs

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic exception-load rule now compiles `sized_strscpy` in the normal WK
pipeline. Its independent stock check rejects nullable-pointer arithmetic (V).
Admission and closure gains await WK’s next full run.
Blocking counts overlap (WK's completed ranking); they are not gains.

| Rule or remaining requirement | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC PREFETCHT0, Linux type 1 fallthrough recovery (`csum_partial_copy_generic`) | 0 measured; newly lifts and compiles (695 BPF instructions). Scoped stock load rejects incomplete pointer BTF before body verification (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; following null read and plain null hint reject. Exception occurrence/cache timing unmeasured. Raw: [results/p-prefetch-20261009.tar.gz](../../results/p-prefetch-20261009.tar.gz), [results/p-prefetch-kvm-20261009.tar.gz](../../results/p-prefetch-kvm-20261009.tar.gz) |
| MC MOVNTI32/64 + SFENCE (`copy_to_nontemporal`) | 0 measured; newly lifted and compiled. Stock load stops before body checking at incomplete pointer BTF (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; undersized/null destination rejection. Actual faults/concurrent ordering untested. Raw: [results/p-stream-20261009.tar.gz](../../results/p-stream-20261009.tar.gz) |
| MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprints and recovery CFG (`copy_to_kernel_nofault`) | 0 in the scoped check; all four stores lift, remaining GS load needs U; WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Fault recovery untested. Raw: [results/p-stores-20261009.tar.gz](../../results/p-stores-20261009.tar.gz) |
| MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,938 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejection |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-prefetch-20261009.tar.gz](../../results/p-prefetch-20261009.tar.gz), [results/p-prefetch-kvm-20261009.tar.gz](../../results/p-prefetch-kvm-20261009.tar.gz), [results/p-stream-20261009.tar.gz](../../results/p-stream-20261009.tar.gz), [results/p-stores-20261009.tar.gz](../../results/p-stores-20261009.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-p-asm-files-rounds.md#hubs).
