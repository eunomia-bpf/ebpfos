# i-retired-native-20261006.tar.gz

Recorded 2026-10-10 from `results/i-retired-native-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 58,634,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> The now-unused owned `.build/i-module-asm` variant is removed after preserving
> its exact historical native image/ELF/map, configurations and runtime metadata
> in `results/i-retired-native-20261006.tar.gz` (**31 hash-verified files /
> 58,628,968 compressed bytes**), with a separate SHA256 manifest. This image
> archive preserves the previously cited step-44 native control; compiler
> snapshots and BPF objects were already archived. Current M2 assets are borrowed
> read-only and remain untouched. All completed owned result directories are
> compressed; no owned kernel build remains active.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-retired-native-20261006/runtime-inputs/native-btf-functions.txt`: __bpf_trace_bpf_xdp_link_attach_failed
- `i-retired-native-20261006/runtime-inputs/native-btf-functions.txt`: __bpf_trace_mm_vmscan_kswapd_reclaim_fail
- `i-retired-native-20261006/boundary-config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify
- `i-retired-native-20261006/boundary-config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `i-retired-native-20261006/boundary-config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `i-retired-native-20261006/runtime-inputs/native-btf-functions.txt`: tty_ldisc_failto
- `i-retired-native-20261006.tar.gz:artifact-counts`: regular_files=31
- `i-retired-native-20261006.tar.gz:artifact-counts`: member_bytes=116211243

The extract contains 10,445 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 31 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-retired-native-20261006.tar.gz.001.csv](i-retired-native-20261006.tar.gz.001.csv), [i-retired-native-20261006.tar.gz.002.csv](i-retired-native-20261006.tar.gz.002.csv).
