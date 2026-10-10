# p-fault-init-20261009.tar.gz

Recorded 2026-10-10 from `results/p-fault-init-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 10,412,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> The stock privileged loader also permits uninitialized stack reads
> (`CAP_PERFMON`); an extra initialization guard was discarded. The restored
> proof repeated 1,024 KVM pairs with zero differences and both rejection
> controls. Diagnostic raw: `results/p-fault-init-20261009.tar.gz`.

Recorded command/input/tool observations:

- `p-fault-init-20261009/after/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #24 SMP PREEMPT Fri Oct  9 16:53:55 UTC 2026
- `p-fault-init-20261009/after/native-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #23 SMP PREEMPT Fri Oct  9 16:40:33 UTC 2026
- `p-fault-init-20261009/after-byte/bpf-kvm.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #25 SMP PREEMPT Fri Oct  9 16:58:36 UTC 2026

Observed results (source statements, including failed attempts):

- `p-fault-init-20261009/after/bpf-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-fault-init-20261009/after/bpf-execution.log`: libbpf: prog 'write_closure_driver': failed to load: -EACCES
- `p-fault-init-20261009/after/bpf-execution.log`: libbpf: failed to load object '/closure.o'
- `p-fault-init-20261009.tar.gz:artifact-counts`: regular_files=116
- `p-fault-init-20261009.tar.gz:artifact-counts`: member_bytes=12032035
- `p-fault-init-20261009.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 1,803 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 116 regular files and read 94 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-fault-init-20261009.tar.gz.001.csv](p-fault-init-20261009.tar.gz.001.csv).
