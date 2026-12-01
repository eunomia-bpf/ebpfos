# sc-static-allocation-identities-20261014

Recorded 2026-10-10 from `results/sc-static-allocation-identities-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/STATIC-ALLOCATION-IDENTITIES-20261014.md](../../archive/experiments/sc-static-calls/STATIC-ALLOCATION-IDENTITIES-20261014.md):

> Paired compilation uses identical selected WK prepared units and all 37
> bodies, frozen compiler sources `837c1a95f673` plus this rule, and WK's recorded
> pipeline/boundary. LLVM 18.1.3; KVM image `2ffcf02c2e54`, descriptor BTF
> `bfa8c9a99cbd`, four CPUs / 4,096 MiB; limits unchanged. Baseline/candidate
> share every pass except type recovery. WK owns the next full barrier table
> and closure-complete count. Raw recipes, sources, failed setup attempts,
> paired outputs and KVM triplets: `results/sc-static-allocation-identities-20261014/`;
> compressed host evidence is `evidence.tar.gz`. Canonical artifacts were reused.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-static-allocation-identities-20261014/parent-publication.json.gz`: content_sha256.tools/componentizer/btf_type_pass.cpp=7ca4904f6e31d976854ed0b8a4f995b390463a15063e84cacf1756ca3f0a3b7f

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 21 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-static-allocation-identities-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-static-allocation-identities-20261014.001.csv](sc-static-allocation-identities-20261014.001.csv).
