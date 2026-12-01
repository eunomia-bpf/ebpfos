# u-checked-nullability-inputs-20261014.tar.gz

Recorded 2026-10-10 from `results/u-checked-nullability-inputs-20261014.tar.gz`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/checked-nullability-inputs-20261014/analysis.md](../../archive/experiments/u-imports/checked-nullability-inputs-20261014/analysis.md):

> Raw compressed evidence: **`results/u-checked-nullability-inputs-20261014/`**.
> `controls-before.gz` retains the failing old-compiler assertion;
> `controls-after.gz` retains the passing suite; `scope-*` retains named level-2
> receipts and serial output for one 4-CPU, 4096-MiB KVM; `fixture-native-*` and
> `fixture-after-*` retain two separate 4-CPU, 1024-MiB execution guests.
> `identity.json.gz`, `compiler-controls.tar.gz` and `derived-products.tar.gz`
> retain actual binaries/source snapshots, commands and derived units. Matching
> L1 image/BTF remain `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`
> / `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`
> (checker `215e4ffe8`); separate native image remains
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> Both typing arms use the same frozen earlier U compiler sources; only this
> header differs. Other typing stages and the loader remain WK144219 tools.
> No canonical IR, BTF or image was copied; no whole-image batch ran.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-checked-nullability-inputs-20261014/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-checked-nullability-inputs-20261014/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-checked-nullability-inputs-20261014/scope-18278-before.load.log.gz`: libbpf: failed to load object '/18278-before.o'
- `u-checked-nullability-inputs-20261014/scope-14508-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-checked-nullability-inputs-20261014/scope-14508-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-checked-nullability-inputs-20261014/scope-14508-before.load.log.gz`: libbpf: failed to load object '/14508-before.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 307 regular files and read 91 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-checked-nullability-inputs-20261014.tar.gz.001.csv](u-checked-nullability-inputs-20261014.tar.gz.001.csv).
