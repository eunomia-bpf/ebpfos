# u-tagged-btf-fix-20261006.tar.gz

Recorded 2026-10-10 from `results/u-tagged-btf-fix-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

> The final-image table now emits **two raw-spinlock pairs and four kfunc IDs**,
> matching the generated definitions used for the instrumented image byte for
> byte. The image SHA-256 is
> `b52235807a62030c9f800fa9785af05dd21f60b30e9f4b75fbafd26e0a2e6cc1`.
> Host evidence, BTF records, build command and logs:
> `results/u-tagged-btf-fix-20261006.tar.gz`. The 981-root matching-image
> codegen and four-vCPU stock-KVM admission are running separately in
> `results/u-tagged-context-20261005/`; this step has **no measured admission
> or composition delta yet**. The latest completed U round remains 761
> compiled / 20 admitted / 17 clean running on the older 1,009-root dd9ff
> cohort, which is not a same-image control for this change.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-tagged-btf-fix-20261006/native-build-3.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0xc6e0: data relocation to !ENDBR: __do_trace_x86_fpu_xstate_check_failed+0x0
- `u-tagged-btf-fix-20261006/native-build-3.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x5ac9c: data relocation to !ENDBR: bpf_selem_unlink_nofail+0x0
- `u-tagged-btf-fix-20261006/native-build-3.log.gz`: vmlinux.o: warning: objtool: .eh_frame+0x6e298: data relocation to !ENDBR: __do_trace_mm_vmscan_kswapd_reclaim_fail+0x0
- `u-tagged-btf-fix-20261006/pairs.tsv`: rows=3
- `u-tagged-btf-fix-20261006.tar.gz:artifact-counts`: regular_files=12
- `u-tagged-btf-fix-20261006.tar.gz:artifact-counts`: member_bytes=352683

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-tagged-btf-fix-20261006/pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-tagged-btf-fix-20261006.tar.gz.001.csv](u-tagged-btf-fix-20261006.tar.gz.001.csv).
