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
- `p-fault-init-20261009/restored/short-source-verifier.log`: processed 9 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `p-fault-init-20261009/restored.log`: {"native_cases": 1024, "bpf_cases": 1024, "differences": 0, "codegen_opt_level": "default", "ir_optimization": "default<O2>", "native_faults": 0, "short_source": "stock verifier rejected the eight-byte access to a seven-byte map", "null_source": "stock verifier rejected the numerical null source", "scope": "typed readable sources; type-3 and page-crossing type-20 recovery not exercised"}
- `p-fault-init-20261009/stock-policy.txt`: Both typed-call and added ordinary-byte-load diagnostics admitted the load-only control; no uninitialized program was executed.

The extract contains 1,789 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 116 regular files and read 93 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-fault-init-20261009.tar.gz.001.csv](p-fault-init-20261009.tar.gz.001.csv).
