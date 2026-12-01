# u-percpu-global-contracts-20261011.tar.gz

Recorded 2026-10-10 from `results/u-percpu-global-contracts-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/percpu-global-contracts-20261011.md](../../archive/experiments/u-imports/percpu-global-contracts-20261011.md):

> Raw **`results/u-percpu-global-contracts-20261011/`**, compressed and retained;
> every verdict/message,
> identities,
> differential CSV.
> Canonical Clang final: **77 cases, 21 admit / 56 reject**, with matching native
> field tags, unchanged configuration and no private fixture.
> Committed build and queued WK handoff.
> GCC final: **62 required cases, 17 admit / 45 reject**; 15 additional primitive
> loads are diagnostics with absent native field tags, **not** qualified safety
> controls. Actual program BTF
> loads; globals are independently checked. Scalar 7, NULL and wrong pointees at
> current-task stores reject, as do missing/other-global authority, wrong-space
> arguments, direct template reads, and modeled reference/RCU erasure. Writers
> and negative controls load only; no real CPU-number/current-task state changes.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-percpu-global-contracts-20261011/controller-first.log.gz`: AssertionError: ('primitives', b'1\n')
- `u-percpu-global-contracts-20261011/controller-first.log.gz`: matrix ARGUMENT case=struct-trusted-ordinary-unused admitted=1 errno=0 executed=0
- `u-percpu-global-contracts-20261011/controller-first.log.gz`: ARGUMENT case=struct-trusted-ordinary-read admitted=1 errno=0 executed=0
- `u-percpu-global-contracts-20261011/controller-first.log.gz`: ARGUMENT case=struct-trusted-user-unused admitted=0 errno=22 executed=0
- `u-percpu-global-contracts-20261011/controller-final.log.gz`: OPERAND case=offset_argument admitted=0 errno=13 executed=0 global=1
- `u-percpu-global-contracts-20261011/controller-final.log.gz`: OPERAND case=global_chain admitted=1 errno=0 executed=1 global=1
- `u-percpu-global-contracts-20261011/production-lower.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/kop-bindings.so", "-load-pass-plugin=/workspaces/repository/.build/u-cpu-bindings-next/tools/assembly.so", "-passes=ebpfos-koperation-bindings,p-x86-lower,verify", "/workspaces/repository/.build/u-percpu-global-contracts/production/source.bc", "-o", "/workspaces/repository/.build/u-percpu-global-contracts/production/lowered.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 310 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-percpu-global-contracts-20261011.tar.gz.001.csv](u-percpu-global-contracts-20261011.tar.gz.001.csv).
