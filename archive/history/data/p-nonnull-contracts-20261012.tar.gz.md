# p-nonnull-contracts-20261012.tar.gz

Recorded 2026-10-10 from `results/p-nonnull-contracts-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/nonnull-contracts-20261012.md](../../../experiments/p-asm-files/nonnull-contracts-20261012.md):

> Raw: `results/p-nonnull-contracts-20261012/`, retained compressed as
> `results/p-nonnull-contracts-20261012.tar.gz`; key CSV.
> All fresh KVM controls used fixture-free Linux 7.1.8 #28, kernel `fd131b2a4`,
> canonical configuration and the frozen IDTR-round plugins; exact image/BTF
> hashes and commands are retained. Prior differential runs are cited, not
> re-executed. Guests used `GuestProcess`, bounded timeout, power-off and host
> cleanup; no owned guest survives. No whole-image run or canonical asset copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-nonnull-contracts-20261012/destination-nonempty/admission-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-nonnull-contracts-20261012/destination-nonempty/admission-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-nonnull-contracts-20261012/destination-empty/admission-verifier.log`: processed 7 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-nonnull-contracts-20261012/destination-empty-controller.log`: FAMILY_LOAD_ONLY_PASS executed_cases=0
- `p-nonnull-contracts-20261012/window-controller.log`: CONTROL,token_byte_read,rejected,13,"access beyond struct bpf_ebpfos_user_access_window at off 0 size 1"
- `p-nonnull-contracts-20261012/window-controller.log`: CONTROL,window_grants_no_null_authority,rejected,13,"R1 invalid mem access 'scalar'"
- `p-nonnull-contracts-20261012/window-controller.log`: CONTROL,ordinary_kfunc_open,rejected,13,"KOperation btf_id 28320 cannot be called as a kernel function"

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 120 regular files and read 90 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-nonnull-contracts-20261012.tar.gz.001.csv](p-nonnull-contracts-20261012.tar.gz.001.csv).
