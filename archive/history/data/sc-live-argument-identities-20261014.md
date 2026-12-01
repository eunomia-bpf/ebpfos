# sc-live-argument-identities-20261014

Recorded 2026-10-10 from `results/sc-live-argument-identities-20261014`. Run date 2026-10-14 (name); workstream SC. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/sc-static-calls/LIVE-ARGUMENT-IDENTITIES-20261014.md](../../archive/experiments/sc-static-calls/LIVE-ARGUMENT-IDENTITIES-20261014.md):

> Paired queries read canonical IR/BTF in place, with coherent compiler snapshot
> `eb81cd3cf` plus this change; other bodies remain lazy. WK's prepared derivative
> retired before the queries. This canonical source stage differs from the preceding
> prepared-IR report (13 rather than 14 calls); no cross-stage delta is claimed.
> M2's existing source reachability ranks the repaired function at **0 CORE /
> 17 image / 4 BusyBox**, an overlapping priority count. The largest current
> indirect group remains 75 unknown-writer roots (1,581 / 14,887 / 852 in the
> preceding ranking). Latest WK `181433Z`
> retains 78/1,012 closures, with no own-body admission gains or losses; its
> 122 indirect roots and normalized groups are unchanged. Whole-image acceptance
> belongs to WK. Key counts and scoped calls.
> Raw queries, complete tools, controls and withheld zero-gain embedding diagnostics:
> `results/sc-live-argument-identities-20261014/evidence.tar.gz`. No new KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-live-argument-identities-20261014/parent-publication.json.gz`: content_sha256.tools/componentizer/static_calls/pass.cpp=650add2b98c6514deb0389edc19e2b21e1685328f2aecedf77ba4756ad2cf3f6
- `sc-live-argument-identities-20261014/validation.json.gz`: product_overlay.tools/componentizer/static_calls/pass.cpp=650add2b98c6514deb0389edc19e2b21e1685328f2aecedf77ba4756ad2cf3f6
- `sc-live-argument-identities-20261014/validation.json.gz`: admitted_controls=93
- `sc-live-argument-identities-20261014/validation.json.gz`: admitted_argument_facts_unchanged=true
- `sc-live-argument-identities-20261014/validation.json.gz`: newly_admitted=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-live-argument-identities-20261014/key-data.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-live-argument-identities-20261014.001.csv](sc-live-argument-identities-20261014.001.csv).
