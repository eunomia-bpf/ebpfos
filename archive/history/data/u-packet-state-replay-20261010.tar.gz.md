# u-packet-state-replay-20261010.tar.gz

Recorded 2026-10-10 from `results/u-packet-state-replay-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 8,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/module-packet-count-versus-frame.md](../../../docs/lessons/module-packet-count-versus-frame.md):

> On 2026-10-10 98c9234e retained a negative replay of `bpf_is_state_visited` using WK's frozen `001808Z` recipe. Fifteen packet sites spanned nine functions. Both the old and corrected packet plugins still failed the root's stack limit; no object was emitted or loaded. Evidence: `results/u-packet-state-replay-20261010.tar.gz`, retained `summary.json`, and the frozen U table.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-packet-state-replay-20261010/state-visited/baseline-codegen.log`: error: kernel-src/kernel/bpf/states.c:1212:41: in function bpf_is_state_visited i32 (ptr, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-packet-state-replay-20261010/state-visited/baseline-codegen.log`: error: kernel-src/kernel/bpf/states.c:0:0: in function bpf_is_state_visited i32 (ptr, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-packet-state-replay-20261010/state-visited/baseline-codegen.log`: error: kernel-src/include/linux/bpf_verifier.h:1029:9: in function bpf_is_state_visited i32 (ptr, i32): Looks like the BPF stack limit is exceeded. Please move large on stack variables into BPF per-cpu array map. For non-kernel uses, the stack can be increased using -mllvm -bpf-stack-size.
- `u-packet-state-replay-20261010/state-visited/types.log`: pointer_result_abi format_callchain
- `u-packet-state-replay-20261010.tar.gz:artifact-counts`: regular_files=12
- `u-packet-state-replay-20261010.tar.gz:artifact-counts`: member_bytes=43725

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 12 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-packet-state-replay-20261010.tar.gz.001.csv](u-packet-state-replay-20261010.tar.gz.001.csv).
