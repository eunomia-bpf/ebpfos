# u-native-trust-contracts-20261014

Recorded 2026-10-10 from `results/u-native-trust-contracts-20261014`. Run date 2026-10-14 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/native-trust-contracts-20261014/analysis.md](../../archive/experiments/u-imports/native-trust-contracts-20261014/analysis.md):

> Raw evidence is `results/u-native-trust-contracts-20261014/`:
> `selection.json.gz`, `prefixes.json.gz`, `objects.json.gz`, `identity.json.gz`,
> `scope-0-*`, `scope-1-*`, `scope-2-*`, `scoped-object-hashes.json.gz` and
> `readback.json.gz`. Every verdict, contract and differential record
> is extracted by report.py. All 58 paired KVM loads finish with
> complete terminal receipts. Thirty-six unchanged objects retain the same
> paired behavior; the eleven changed objects reject their callers before their
> own bodies are checked, so they receive no own-body credit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-native-trust-contracts-20261014/scope-0-5808-after.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-native-trust-contracts-20261014/scope-0-5808-after.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-native-trust-contracts-20261014/scope-0-5808-after.load.log.gz`: libbpf: failed to load object '/5808-after.o'
- `u-native-trust-contracts-20261014/initial-owned-map/execution-bpf-before.txt.gz`: libbpf: prog 'trusted_entry': BPF program load failed: -EINVAL
- `u-native-trust-contracts-20261014/initial-owned-map/execution-bpf-before.txt.gz`: libbpf: prog 'trusted_entry': failed to load: -EINVAL
- `u-native-trust-contracts-20261014/initial-owned-map/execution-bpf-before.txt.gz`: libbpf: failed to load object '/fixture-before.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 518 regular files and read 167 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-native-trust-contracts-20261014.001.csv](u-native-trust-contracts-20261014.001.csv), [u-native-trust-contracts-20261014.002.csv](u-native-trust-contracts-20261014.002.csv), [u-native-trust-contracts-20261014.003.csv](u-native-trust-contracts-20261014.003.csv), [u-native-trust-contracts-20261014.004.csv](u-native-trust-contracts-20261014.004.csv), [u-native-trust-contracts-20261014.005.csv](u-native-trust-contracts-20261014.005.csv), [u-native-trust-contracts-20261014.006.csv](u-native-trust-contracts-20261014.006.csv), [u-native-trust-contracts-20261014.007.csv](u-native-trust-contracts-20261014.007.csv), [u-native-trust-contracts-20261014.008.csv](u-native-trust-contracts-20261014.008.csv).
