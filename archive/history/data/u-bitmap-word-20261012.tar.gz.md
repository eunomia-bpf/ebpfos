# u-bitmap-word-20261012.tar.gz

Recorded 2026-10-10 from `results/u-bitmap-word-20261012.tar.gz`. Run date 2026-10-12 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/bitmap-word-20261012.md](../../archive/experiments/u-imports/bitmap-word-20261012.md):

> Raw: `results/u-bitmap-word-20261012/`, compressed complete serial/guest
> outputs, actual loader triplets including saturated attempts, source,
> objects, commands, controls and identities. Replay:
> bitmap-word-20261012.py. LLVM18.1.3; four-CPU,
> 1GiB KVM; candidate image `537ff7025036`, separate canonical native image
> `b068d04e3e74`, reused in place. Frozen U consumers remain unchanged except
> the zero-count plugin; full hashes are in the CSV. No canonical IR, BTF or
> image is copied. Latest WK fixed-hub check642267a97196 still reports0/0/0
> on9534c876d19e and does not measure this timer. Zone/ring nullability,
> publication/lifetime and retry-loop termination remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-bitmap-word-20261012/core-load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -ENOSPC
- `u-bitmap-word-20261012/core-load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -ENOSPC
- `u-bitmap-word-20261012/scope-check.log.gz`: {"argv": ["opt-18", "-load-pass-plugin=/workspaces/repository/.build/u-bitmap-word/cttz.so", "-passes=ebpfos-lower-cttz,verify", ".build/u-cleared-bitmap/actual-wk-unit.bc", "-o", ".build/u-bitmap-word/scope-check.bc"], "rc": 0}
- `u-bitmap-word-20261012/core-load.log.gz`: libbpf: failed to load object '/after.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 73 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-bitmap-word-20261012.tar.gz.001.csv](u-bitmap-word-20261012.tar.gz.001.csv).
