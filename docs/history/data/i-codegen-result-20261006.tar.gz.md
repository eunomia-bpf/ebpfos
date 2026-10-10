# i-codegen-result-20261006.tar.gz

Recorded 2026-10-10 from `results/i-codegen-result-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 18,006,016 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> `results/i-codegen-result-20261006.tar.gz` retains **35,605 hash-verified
> files /18,002,759 compressed bytes**. All **823** exact ELF objects are
> separately hash-verified in
> `results/i-codegen-result-objects-20261006.tar.gz` (**216,797,328 bytes**).
> No image or large IR is copied to results. The owned build and unpacked
> results are deleted after verification; borrowed assets are untouched.

Recorded command/input/tool observations:

- `i-codegen-irq-20261006/10879-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified-6531/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-codegen/functions/10879/entry.bc -o /workspaces/repository/.build/i-codegen/functions/10879/entry-0.bc
- `i-codegen-irq-20261006/11471-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified-6531/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-codegen/functions/11471/entry.bc -o /workspaces/repository/.build/i-codegen/functions/11471/entry-0.bc
- `i-codegen-irq-20261006/11472-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified-6531/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-codegen/functions/11472/entry.bc -o /workspaces/repository/.build/i-codegen/functions/11472/entry-0.bc

Observed results (source statements, including failed attempts):

- `i-codegen-irq-20261006/10538-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `i-codegen-irq-20261006/1070-codegen.log`: error: kernel-src/mm/vma.c:0:0: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `i-codegen-irq-20261006/1070-codegen.log`: error: kernel-src/mm/vma.c:2849:11: in function mmap_region void (ptr): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `i-codegen-irq-20261006/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type
- `i-codegen-result-20261006.tar.gz:artifact-counts`: regular_files=35606
- `i-codegen-result-20261006.tar.gz:artifact-counts`: member_bytes=54734733

The extract contains 143,012 observation/field/table rows from 1850 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 35,606 regular files and read 18,726 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-codegen-irq-20261006/baseline-native-identities.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-codegen-irq-20261006/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-codegen-result-20261006.tar.gz.001.csv](i-codegen-result-20261006.tar.gz.001.csv), [i-codegen-result-20261006.tar.gz.002.csv](i-codegen-result-20261006.tar.gz.002.csv), [i-codegen-result-20261006.tar.gz.003.csv](i-codegen-result-20261006.tar.gz.003.csv), [i-codegen-result-20261006.tar.gz.004.csv](i-codegen-result-20261006.tar.gz.004.csv), [i-codegen-result-20261006.tar.gz.005.csv](i-codegen-result-20261006.tar.gz.005.csv), [i-codegen-result-20261006.tar.gz.006.csv](i-codegen-result-20261006.tar.gz.006.csv), [i-codegen-result-20261006.tar.gz.007.csv](i-codegen-result-20261006.tar.gz.007.csv), [i-codegen-result-20261006.tar.gz.008.csv](i-codegen-result-20261006.tar.gz.008.csv), [i-codegen-result-20261006.tar.gz.009.csv](i-codegen-result-20261006.tar.gz.009.csv), [i-codegen-result-20261006.tar.gz.010.csv](i-codegen-result-20261006.tar.gz.010.csv), [i-codegen-result-20261006.tar.gz.011.csv](i-codegen-result-20261006.tar.gz.011.csv), [i-codegen-result-20261006.tar.gz.012.csv](i-codegen-result-20261006.tar.gz.012.csv), [i-codegen-result-20261006.tar.gz.013.csv](i-codegen-result-20261006.tar.gz.013.csv), [i-codegen-result-20261006.tar.gz.014.csv](i-codegen-result-20261006.tar.gz.014.csv), [i-codegen-result-20261006.tar.gz.015.csv](i-codegen-result-20261006.tar.gz.015.csv), [i-codegen-result-20261006.tar.gz.016.csv](i-codegen-result-20261006.tar.gz.016.csv), [i-codegen-result-20261006.tar.gz.017.csv](i-codegen-result-20261006.tar.gz.017.csv), [i-codegen-result-20261006.tar.gz.018.csv](i-codegen-result-20261006.tar.gz.018.csv), [i-codegen-result-20261006.tar.gz.019.csv](i-codegen-result-20261006.tar.gz.019.csv).
