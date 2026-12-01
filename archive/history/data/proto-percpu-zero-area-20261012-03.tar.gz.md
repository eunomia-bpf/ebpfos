# proto-percpu-zero-area-20261012-03.tar.gz

Recorded 2026-10-10 from `results/proto-percpu-zero-area-20261012-03.tar.gz`. Run date 2026-10-12 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/px2-verifier-log-capacity.md](../../../docs/lessons/px2-verifier-log-capacity.md):

> The skipped allocator interval prototype/CSVs
> repeats this with a 16-MiB level-six buffer: the exact admitted step returns
> ENOSPC with 16,777,215 logged bytes in
> `results/proto-percpu-zero-area-20261012-03/`. Its success messages and final
> statistics do not make that load executable. Run `-05/` reloads the final
> execution objects on the same image with 64-MiB diagnostic storage. Complete
> 37,860,925/37,872,560-byte logs independently name the step/group and reproduce
> their 99,692/99,755 work counts. This load-only retry changes no bytecode or
> verifier budget; 6,070 separate native/JIT comparisons remain in `-04/`.

Recorded command/input/tool observations:

- `proto-percpu-zero-area-20261012-03/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-percpu-zero-area-20261012-03/compiled/control.log.gz`: libbpf: prog 'zero_area_entry': BPF program load failed: -ENOSPC
- `proto-percpu-zero-area-20261012-03/compiled/control.log.gz`: libbpf: prog 'zero_area_entry': failed to load: -ENOSPC
- `proto-percpu-zero-area-20261012-03/compiled/1-verifier.log.gz`: stack depth 0+0+0+0+0
- `proto-percpu-zero-area-20261012-03/compiled/1-verifier.log.gz`: processed 99692 insns (limit 1000000) max_states_per_insn 28 total_states 10470 peak_states 178 mark_read 0
- `proto-percpu-zero-area-20261012-03/compiled/kernel.log.gz`: [    0.483495] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-percpu-zero-area-20261012-03/compiled/control.log.gz`: libbpf: failed to load object '/1.o'
- `proto-percpu-zero-area-20261012-03/compiled-serial.log.gz`: PROTO_RESULTS_BEGIN
- `proto-percpu-zero-area-20261012-03/compiled-serial.log.gz`: PROTO_RESULTS_END

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 20 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-percpu-zero-area-20261012-03/compiled/admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-percpu-zero-area-20261012-03.tar.gz.001.csv](proto-percpu-zero-area-20261012-03.tar.gz.001.csv).
