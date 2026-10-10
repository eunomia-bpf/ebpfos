# m2-global-ref-20261002.tar.gz

Recorded 2026-10-10 from `results/m2-global-ref-20261002.tar.gz`. Run date 2026-10-02 (name); lane M2; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-precanonical.md](../../../docs/history/m2-busybox-set-precanonical.md):

> - Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
> - ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
> - 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
> - Exact-form frontier under the current strict KOperation table: 924/1,077 matched executed functions have an unmapped form in their same-IR direct-call closure; 51 have just one distinct unmapped form. The shared preflight pass agreed on every executed function. Report: `frontier.md`; raw: `results/m2-busybox-frontier-20261001/`.
> - Selected rerun with newer committed P/U passes and the strict KOperation table on the saved matching LTO image: 111/1,077 compiled, 29/1,077 passed the stock verifier in two real 4-vCPU KVM guest batches. Earlier baseline: 145/30. The 18 initially incomplete classifier rows were retried under the same pinned pass revision. Report: `current.md`; raw: `results/m2-busybox-current-20261001/`.
> - Matching-image BusyBox LTO build (kernel `860ca4a0`, Clang/LLVM 18.1.3) booted in 4-vCPU KVM. All 1,038 traced functions join to that image's IR; 76 compiled to BPF and 6 passed its stock verifier. Raw: `results/m2-busybox-same-image-2 [context excerpt ends]

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-global-ref-20261002/direct.tsv`: rows=511
- `m2-global-ref-20261002/busybox-direct.tsv`: rows=4
- `m2-global-ref-20261002/native-globals.tsv`: rows=229
- `m2-global-ref-20261002/busybox-transitive.tsv`: rows=4
- `m2-global-ref-20261002.tar.gz:artifact-counts`: regular_files=9
- `m2-global-ref-20261002.tar.gz:artifact-counts`: member_bytes=134094

The extract contains 8,107 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9 regular files and read 9 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-global-ref-20261002/native-globals.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-global-ref-20261002/busybox-native-globals.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-global-ref-20261002.tar.gz.001.csv](m2-global-ref-20261002.tar.gz.001.csv).
