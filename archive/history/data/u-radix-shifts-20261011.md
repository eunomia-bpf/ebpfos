# u-radix-shifts-20261011

Recorded 2026-10-10 from `results/u-radix-shifts-20261011`. Run date 2026-10-11 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/scalar-shift-counts-20261011.md](../../archive/experiments/u-imports/scalar-shift-counts-20261011.md):

> Raw: `results/u-radix-shifts-20261011/` (compressed source, compiler recipes,
> objects, failed controls and separate guest outputs). Key CSV
> records every differential pair, verdict, 33 paired compiler products and
> identities. Only `loop-counts.so` differs; the new pass also enters the shared
> recipe before physical subprogram finalization. No own full-image round was
> run. WK `175901Z` already includes the four earlier halving gains; this rule
> needs its next containing full run. The two remote CPU-offset regressions
> remain open, and all-eBPF boot/BusyBox is untested.

Recorded command/input/tool observations:

- `u-radix-shifts-20261011/integrated-missing-cu.log.gz`: 0.	Program arguments: opt-18 -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/induction.so -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/loop-counts.so -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/scaled.so -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/rounded.so -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/identities.so -load-pass-plugin=/workspaces/repository/.build/u-radix-shifts/products/roundtrips.so -load-

Observed results (source statements, including failed attempts):

- `u-radix-shifts-20261011/rule.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -ENOSPC
- `u-radix-shifts-20261011/rule.log.gz`: libbpf: prog '__wk_load_test': failed to load: -ENOSPC
- `u-radix-shifts-20261011/completion.json.gz`: counter_extension_landed=false
- `u-radix-shifts-20261011/completion.json.gz`: annotations_total=1
- `u-radix-shifts-20261011/execution/bpf-before-normalization/execute.log.gz`: libbpf: prog '__v_scalar_driver': BPF program load failed: -E2BIG
- `u-radix-shifts-20261011/execution/bpf-before-normalization/execute.log.gz`: libbpf: prog '__v_scalar_driver': failed to load: -E2BIG
- `u-radix-shifts-20261011/execution/bpf-before-normalization/execute.log.gz`: libbpf: failed to load object '/source.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 137 regular files and read 39 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-radix-shifts-20261011.001.csv](u-radix-shifts-20261011.001.csv).
