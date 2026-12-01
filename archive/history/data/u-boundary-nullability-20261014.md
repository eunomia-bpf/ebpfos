# u-boundary-nullability-20261014

Recorded 2026-10-10 from `results/u-boundary-nullability-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/boundary-nullability-20261014/analysis.md](../../archive/experiments/u-imports/boundary-nullability-20261014/analysis.md):

> Raw compressed evidence: **`results/u-boundary-nullability-20261014/`**.
> `scope-*` is one4-CPU/4096-MiB KVM, named level-2 logs, unchanged limits;
> `controls-*` is a separate load-only guest; `fixture-after-*` and
> `fixture-native-*` are separate4-CPU/1024-MiB execution guests. The matching image
> is `c481874c98abc3bd365fe9127c825ab6fd5abfba7b9a40f6f1226c5addda618b`,
> BTF `3685344d118b69e3f7d322fb32b11f8aac8c5f373292519fd1823f8bd56b3a7d`,
> checker `215e4ffe8`; native image
> `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
> `identity.json.gz`, `compiler-controls.tar.gz`, `derived-products.tar.gz` and
> the exact recipe logs retain source/binary identities and selected inputs.
> Both type compilers use the same earlier U source snapshot, differing only in
> this rule. After restricting retained-fact forwarding for scalar buffers, the
> final compiler regenerated all20 paired ELFs and the representative exactly as
> measured; `measured-objects.json.gz` retains that comparison. No earlier source
> compiler identity is substituted for the final compiler or actual checked ELFs.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-boundary-nullability-20261014/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-boundary-nullability-20261014/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-boundary-nullability-20261014/scope-18278-before.load.log.gz`: libbpf: failed to load object '/18278-before.o'
- `u-boundary-nullability-20261014/scope-14508-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-boundary-nullability-20261014/scope-14508-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-boundary-nullability-20261014/scope-14508-before.load.log.gz`: libbpf: failed to load object '/14508-before.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 458 regular files and read 104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-boundary-nullability-20261014.001.csv](u-boundary-nullability-20261014.001.csv).
