# rt-direct-link-20261012-01.tar.gz

Recorded 2026-10-10 from `results/rt-direct-link-20261012-01.tar.gz`. Run date 2026-10-12 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/direct-analysis.md](../../archive/experiments/rt-component-runtime/direct-analysis.md):

> Raw outputs are untracked `results/rt-direct-link-20261012-01/` through
> `-07/`: compressed build commands, source snapshots, small selected LLVM
> inputs, emitted objects/disassembly, BTF contracts, KVM commands/serial,
> admission logs, resident export records and complete per-call observations.
> The CSV retains all attempt outcomes and the final key records,
> below 1 MB. Canonical IR, BTF and the L1 image are read in place. There is no
> whole-image batch or canonical input copy.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-direct-link-20261012-01/compiler-record.json.gz`: compiler.loop-counts.so=39de9b6677851c44c48976ceee2b9e0987677c43ad0bb04cea29eef96cb4d5be
- `rt-direct-link-20261012-01/caller-optimize.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/memory.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/bounds.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/cttz.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/returns.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/offsets.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/loop-counts.so
- `rt-direct-link-20261012-01/caller-types.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/types.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/abi.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/arg-packets.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/subprograms.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/fences.so", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/wide-int
- `rt-direct-link-20261012-01/caller-assembly-requirements.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/assembly.so", "-passes=p-x86-require-lowered,verify", "/workspaces/repository/results/rt-direct-link-20261012-01/work/types.bc", "-o", "/workspaces/repository/results/rt-direct-link-20261012-01/work/assembly-requirements.bc"], "rc": 0}
- `rt-direct-link-20261012-01/standard-link.log.gz`: libbpf: relocation against STT_SECTION in non-exec section is not supported!
- `rt-direct-link-20261012-01/caller-memory-lowering.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/results/rt-direct-link-20261012-01/work/compiler/assembly.so", "-passes=p-x86-memory-lower", "/workspaces/repository/results/rt-direct-link-20261012-01/work/optimize.bc", "-o", "/workspaces/repository/results/rt-direct-link-20261012-01/work/memory-lowering.bc"], "rc": 0}

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-direct-link-20261012-01.tar.gz.001.csv](rt-direct-link-20261012-01.tar.gz.001.csv).
