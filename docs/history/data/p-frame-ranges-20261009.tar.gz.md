# p-frame-ranges-20261009.tar.gz

Recorded 2026-10-10 from `results/p-frame-ranges-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 151,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> | Rule or remaining requirement | Functions newly admitted | Differential test |
> | --- | --- | --- |
> | MC PREFETCHT0, Linux type 1 fallthrough recovery (`csum_partial_copy_generic`) | 0 measured; newly lifts and compiles (695 BPF instructions). Scoped stock load rejects incomplete pointer BTF before body verification (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; following null read and plain null hint reject. Exception occurrence/cache timing unmeasured. Raw: `results/p-prefetch-20261009.tar.gz`, `results/p-prefetch-kvm-20261009.tar.gz` |
> | MC MOVNTI32/64 + SFENCE (`copy_to_nontemporal`) | 0 measured; newly lifted and compiled. Stock load stops before body checking at incomplete pointer BTF (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; undersized/null destination rejection. Actual faults/concurrent ordering untested. Raw: `results/p-stream-20261009.tar.gz` |
> | MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprints and recovery CFG (`copy_to_kernel_nofault`) | 0 in the scoped check; all four stores lift, remaining GS load needs U; WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Fault recovery untested. Raw: `results/p-stores-20261009.tar.gz` |
> | MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,938 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero d [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-frame-ranges-20261009/assembly-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-frame-ranges-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 34: type/data 1, fixup section .text offset 150=1
- `p-frame-ranges-20261009/assembly-report.json`: failure_clusters.exception recovery required at offset 34: type/data 1, fixup section .text offset 70=1
- `p-frame-ranges-20261009/inline-build.log`: clang++-18: error: no such file or directory: 'tools/componentizer/plan/asm_inventory.cpp'
- `p-frame-ranges-20261009.tar.gz:artifact-counts`: regular_files=25
- `p-frame-ranges-20261009.tar.gz:artifact-counts`: member_bytes=584774

The extract contains 2,758 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 25 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-frame-ranges-20261009.tar.gz.001.csv](p-frame-ranges-20261009.tar.gz.001.csv).
