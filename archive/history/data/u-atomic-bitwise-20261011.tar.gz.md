# u-atomic-bitwise-20261011.tar.gz

Recorded 2026-10-10 from `results/u-atomic-bitwise-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/atomic-bitwise-20261011.md](../../archive/experiments/u-imports/atomic-bitwise-20261011.md):

> # Atomic bitwise retry and non-null caller checks
>
> Raw: `results/u-atomic-bitwise-20261011/`; focused four-vCPU KVM, 1 GiB,
> unchanged budgets. Canonical original Linux and L1 run separately.
>
> | Rule | Functions newly admitted in focused control | Differential test |
> |---|---|---|
> | Ordinary-memory bitwise CAS recovery | `__acpi_release_global_lock`, stock and L1; 24→5 body slots, two globals, 8 processed | 4,096 sequential pairs and 32 four-CPU rounds (8,192 concurrent calls per arm); zero differences |
> | Reject literal NULL at an existing non-null global memory contract | No admission gain; valid body retained, invalid caller rejects at 2: `arg#0 is expected to be non-NULL` | Same admitted valid body above |

Recorded command/input/tool observations:

- `u-atomic-bitwise-20261011/new-ir.log.gz`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !11, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)
- `u-atomic-bitwise-20261011/old-ir.log.gz`: !10 = distinct !DICompileUnit(language: DW_LANG_C11, file: !11, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `u-atomic-bitwise-20261011/kernel-build.log.gz`: Enable full Section mismatch analysis (DEBUG_SECTION_MISMATCH) [N/y/?] (NEW)
- `u-atomic-bitwise-20261011/kernel-build.log.gz`: Make section mismatch errors non-fatal (SECTION_MISMATCH_WARN_ONLY) [N/y/?] n
- `u-atomic-bitwise-20261011/invalid-argument.log.gz`: {"argv": ["/workspaces/repository/.build/u-percpu-core-next/invalid", "/workspaces/repository/.build/u-percpu-core-next/release-new/driver.bc", "/workspaces/repository/.build/u-percpu-core-next/invalid.bc"], "rc": 0}
- `u-atomic-bitwise-20261011/host-final.json.gz`: [0].passed=true
- `u-atomic-bitwise-20261011/host-final.json.gz`: [1].passed=true
- `u-atomic-bitwise-20261011/host.json.gz`: [31].passed=true
- `u-atomic-bitwise-20261011/host.json.gz`: [32].passed=true
- `u-atomic-bitwise-20261011/host.json.gz`: [33].passed=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 84 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-atomic-bitwise-20261011.tar.gz.001.csv](u-atomic-bitwise-20261011.tar.gz.001.csv).
