# p-fault-observation-20261009.tar.gz

Recorded 2026-10-10 from `results/p-fault-observation-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 651,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> | Rule or remaining requirement | Functions newly admitted | Differential test |
> | --- | --- | --- |
> | MC PREFETCHT0, Linux type 1 fallthrough recovery (`csum_partial_copy_generic`) | 0 measured; newly lifts and compiles (695 BPF instructions). Scoped stock load rejects incomplete pointer BTF before body verification (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; following null read and plain null hint reject. Exception occurrence/cache timing unmeasured. Raw: `results/p-prefetch-20261009.tar.gz`, `results/p-prefetch-kvm-20261009.tar.gz` |
> | MC MOVNTI32/64 + SFENCE (`copy_to_nontemporal`) | 0 measured; newly lifted and compiled. Stock load stops before body checking at incomplete pointer BTF (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; undersized/null destination rejection. Actual faults/concurrent ordering untested. Raw: `results/p-stream-20261009.tar.gz` |
> | MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprints and recovery CFG (`copy_to_kernel_nofault`) | 0 in the scoped check; all four stores lift, remaining GS load needs U; WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Fault recovery untested. Raw: `results/p-stores-20261009.tar.gz` |
> | MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,938 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero d [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 6 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-fault-observation-20261009.tar.gz.001.csv](p-fault-observation-20261009.tar.gz.001.csv).
