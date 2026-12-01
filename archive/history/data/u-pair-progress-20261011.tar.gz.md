# u-pair-progress-20261011.tar.gz

Recorded 2026-10-10 from `results/u-pair-progress-20261011.tar.gz`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/scalar-pair-progress-20261011.md](../../archive/experiments/u-imports/scalar-pair-progress-20261011.md):

> Raw: `results/u-pair-progress-20261011/` (compressed source, commands, failures
> and separate guest outputs); key CSV.
> All **33** paired products are recorded; only `assembly.so` and `loop-counts.so`
> differ. No own whole-image round ran. The two remote CPU regressions and core
> zone allocation/lifetime/phase proofs remain open; boot/BusyBox is untested.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-pair-progress-20261011/host-pic-refusal.log.gz`: /usr/bin/ld: final link failed: bad value
- `u-pair-progress-20261011/host-pic-refusal.log.gz`: clang-18: error: linker command failed with exit code 1 (use -v to see invocation)
- `u-pair-progress-20261011/publication-crlf.csv.gz`: outcomes[0].verdict=reject
- `u-pair-progress-20261011/load/intrinsic.log.gz`: libbpf: failed to load object '/intrinsic.o'
- `u-pair-progress-20261011/host.json.gz`: status=match
- `u-pair-progress-20261011/scalar-driver-host-test.log.gz`: 1567 host diagnostic pairs; zero differences; three unsupported result kinds refused

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 184 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-pair-progress-20261011.tar.gz.001.csv](u-pair-progress-20261011.tar.gz.001.csv).
