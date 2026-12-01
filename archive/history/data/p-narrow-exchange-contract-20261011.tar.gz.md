# p-narrow-exchange-contract-20261011.tar.gz

Recorded 2026-10-10 from `results/p-narrow-exchange-contract-20261011.tar.gz`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/narrow-exchange-contract-20261011.md](../../../experiments/p-asm-files/narrow-exchange-contract-20261011.md):

> Key data and
> all 1,024 paired cases cite
> `results/p-narrow-exchange-contract-20261011/` (compressed as
> `results/p-narrow-exchange-contract-20261011.tar.gz`). LLVM 18.1.3;
> the configured product image is kernel `66167d80e` (base `a79e8e343`).
> Only the two affected original WK `052645` bodies are checked here.

Recorded command/input/tool observations:

- `p-narrow-exchange-contract-20261011/clang-18-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-narrow-exchange-contract-20261011/registration-debug-fixed.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 08:07:02 UTC 2026
- `p-narrow-exchange-contract-20261011/registration-debug-level8.log`: Booting from ROM...Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 08:07:02 UTC 2026

Observed results (source statements, including failed attempts):

- `p-narrow-exchange-contract-20261011/compiler-build-1.log`: /workspaces/repository/.build/p-narrow-exchange-contract-20261011/compiler-source/tools/componentizer/idioms/../btf_image.h:4:10: fatal error: 'bpf/btf.h' file not found
- `p-narrow-exchange-contract-20261011/family/admission-short-span-execution.log`: libbpf: prog 'write_closure_driver': BPF program load failed: -EACCES
- `p-narrow-exchange-contract-20261011/compiler-build-1.log`: 1 error generated.
- `p-narrow-exchange-contract-20261011/scoped-final-recovered.log`: KVM batch complete; admitted 0
- `p-narrow-exchange-contract-20261011/scoped-final-recovered.log`: focused stock verdicts {5067: {'function': 'queued_spin_lock_slowpath', 'compiled': True, 'instructions': 157, 'admitted': False, 'verification': 'libbpf_failure', 'verifier_message': "libbpf: failed to find BTF for extern '__do_trace_contention_end.5501': -2", 'stock_verifier_attempted': False, 'own_body_verdict': 'not_checked'}, 9829: {'function': 'resilient_queued_spin_lock_slowpath', 'compiled': True, 'instructions': 283, 'admitted': False, 'verification': 'libbpf_failure', 'verifier_message': "libbpf: failed to find BTF for extern 'check_deadlock_AA' [26] section: -2", 'stock_verifier_attempted': False, 'own_body_verdict': 'not
- `p-narrow-exchange-contract-20261011/scoped-final.log`: FileNotFoundError: [Errno 2] No such file or directory: '/workspaces/repository/results/wk-20261011T052645Z/rows/5067.json.gz'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 197 regular files and read 131 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-narrow-exchange-contract-20261011/scoped-candidate.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-narrow-exchange-contract-20261011.tar.gz.001.csv](p-narrow-exchange-contract-20261011.tar.gz.001.csv).
