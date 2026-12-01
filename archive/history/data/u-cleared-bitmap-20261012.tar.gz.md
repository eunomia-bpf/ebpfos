# u-cleared-bitmap-20261012.tar.gz

Recorded 2026-10-10 from `results/u-cleared-bitmap-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/cleared-bitmap-source-20261012.md](../../archive/experiments/u-imports/cleared-bitmap-source-20261012.md):

> Raw: `results/u-cleared-bitmap-20261012/`, compressed complete KVM serial,
> actual loader/verifier triplets, compiler commands, scoped source/objects,
> caller facts and identities. Input is only the selected original function,
> or WK163930's retained prepared unit6347 in
> `results/wk-20261012T163930Z/units/6347.bc.gz`; canonical input and images
> stay in place. Both use the frozen U consumers, including the existing
> nonzero-cursor plugin and actual verbose-load recovery loader, against
> image `537ff7025036`, four CPUs/1GiB, unchanged verifier limits. The original
> entry is never executed. No native differential or new rule acceptance is
> claimed by these load-only diagnostics. Annotations+0/total1, new
> KOperations0; WK's next full measurement and zone/ring proofs remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-cleared-bitmap-20261012/baseline-load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-cleared-bitmap-20261012/baseline-load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-cleared-bitmap-20261012/baseline-load.log.gz`: libbpf: failed to load object '/before.o'
- `u-cleared-bitmap-20261012/prepare.log.gz`: IMPLICIT_INTEGER_RESULT_ABI functions=0
- `u-cleared-bitmap-20261012/prepare.log.gz`: CURSOR_RESULT_CONTRACTS functions=0
- `u-cleared-bitmap-20261012/prepare.log.gz`: FINITE_SYMBOL_RESULT_CONTRACTS functions=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 39 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-cleared-bitmap-20261012.tar.gz.001.csv](u-cleared-bitmap-20261012.tar.gz.001.csv).
