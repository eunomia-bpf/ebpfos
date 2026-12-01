# u-bitmap-regression-20261011.tar.gz

Recorded 2026-10-10 from `results/u-bitmap-regression-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bitmap-scan-regression-20261011.md](../../archive/experiments/u-imports/bitmap-scan-regression-20261011.md):

> Raw: `results/u-bitmap-regression-20261011/`, compressed source, compiler
> products, commands, failures, verifier logs and serial output. The
> 2,064-row CSV extracts verdicts, every
> host control, every final differential result and image identities; it does
> not promote this bounded execution check to a proof of the whole kernel.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bitmap-regression-20261011/bpf/execute.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -E2BIG
- `u-bitmap-regression-20261011/bpf/execute.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -E2BIG
- `u-bitmap-regression-20261011/bpf/execute.log.gz`: libbpf: failed to load object '/source.o'
- `u-bitmap-regression-20261011/artifacts/host-joined/source.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-bitmap-regression/products/cttz.so", "-passes=ebpfos-lower-cttz,verify", ".build/u-bitmap-regression/host-joined/source.ll", "-o", ".build/u-bitmap-regression/host-joined/source-lower.bc"], "rc": 0}
- `u-bitmap-regression-20261011/artifacts/host-joined/joined-without-exit-proof.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-bitmap-regression/products/cttz.so", "-passes=ebpfos-lower-cttz,verify", ".build/u-bitmap-regression/host-joined/joined-without-exit-proof.ll", "-o", ".build/u-bitmap-regression/host-joined/joined-without-exit-proof-lower.bc"], "rc": 0}
- `u-bitmap-regression-20261011/artifacts/host-joined/no-progress.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-bitmap-regression/products/cttz.so", "-passes=ebpfos-lower-cttz,verify", ".build/u-bitmap-regression/host-joined/no-progress.ll", "-o", ".build/u-bitmap-regression/host-joined/no-progress-lower.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 205 regular files and read 71 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bitmap-regression-20261011.tar.gz.001.csv](u-bitmap-regression-20261011.tar.gz.001.csv).
