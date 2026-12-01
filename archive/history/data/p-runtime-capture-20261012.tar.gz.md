# p-runtime-capture-20261012.tar.gz

Recorded 2026-10-10 from `results/p-runtime-capture-20261012.tar.gz`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/runtime-capture-20261012.md](../../../experiments/p-asm-files/runtime-capture-20261012.md):

> Initial recapture expectations failed identically in both guests because pure
> asm results were reused; the corrected once-captured family passes. Failed
> host builds, plugin registration, obsolete unit selection and recovered
> first-source snapshots remain recorded. Guests were bounded, parent-owned
> and powered off. Canonical assets stayed in place.
>
> Raw: `results/p-runtime-capture-20261012/`; key CSV.

Recorded command/input/tool observations:

- `p-runtime-capture-20261012/differential-v1/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026
- `p-runtime-capture-20261012/differential-v1/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct 12 15:47:19 UTC 2026
- `p-runtime-capture-20261012/differential-v2/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026

Observed results (source statements, including failed attempts):

- `p-runtime-capture-20261012/all-assembly-final-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-runtime-capture-20261012/all-assembly-final-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-runtime-capture-20261012/all-assembly-final-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-runtime-capture-20261012/native-build-v4.log`: Kernel: arch/x86/boot/bzImage is ready  (#18)
- `p-runtime-capture-20261012/native-build-v5.log`: Kernel: arch/x86/boot/bzImage is ready  (#19)
- `p-runtime-capture-20261012/plugin-build.log`: In file included from tools/componentizer/plan/x86_ir_pass.cpp:29:

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 349 regular files and read 164 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-runtime-capture-20261012.tar.gz.001.csv](p-runtime-capture-20261012.tar.gz.001.csv).
