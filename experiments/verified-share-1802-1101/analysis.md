# Completed will census1101 against published phobos1802

Will's normal-load census1101 finished all17 batches: **22,099 verified entries
out of31,696 (69.7217%)**. Published phobos1802 has20,980/31,692 (66.1997%).
The observed difference is+1,119 verified entries,+4 total entries and+3.5221
percentage points. This is a comparison of two retained observations with
different kernels and regenerated corpora; it does not establish the effect
of an individual verifier/compiler change or change the six measurement definitions.

The setup is recorded in [config.json](config.json). Census1101 ran on will's
existing Native image from1096, kernel`a8b5e8dcc95f1110df09880ae34ec15a852ddca1`,
5,010,432B,mtime_ns1795218738408465442. Corpus1100 re-lowered the shared units.
The guest is **not** phobos's`c6426300d8` image (5,006,336B,
mtime_ns1795211259818360614). Settings remained6144MiB guest memory,4 parallel
loads,60 CPU seconds per load,16 workers. Job1101/trial1795275568176296840
started15:39:28UTC and ended19:51:44UTC on2026-11-21,returncode0;
[progress.json](progress.json) records17/17 batches and31,696 rows.
[transport-failures.json](transport-failures.json) is empty.

| Current raw status | Entries |
|---|---:|
| verified |22099|
| rejected |7322|
| incomplete |1551|
| budget_exceeded |724|
| load infrastructure |0|

The receipt also reports42,254 bodies including private subprogram copies,
25,183 verified bodies. These are different denominators from entry programs.
The retained census runs normal BPF_PROG_LOAD and invokes the kernel JIT; it
does not establish a trusted retry, exported JIT image, AOT link or workload boot.

## Exact-name reconciliation

The existing comparison reader was extended with optional published-baseline
inputs, keeping its original1502/1802 defaults. Comparison code`f8c1dc9b1b`,
job1121/trial1795291533439807421,returncode0. It reads the Git-published1802
verification pages under`experiments/measure/rungs/04-isolation/2026-11-20/stages/`
(publication`3defefb2c8`) and will's full retained
`batch-*/objects/verifications.json` concurrently. No new guest or build runs.
The exact command is the`command` array in config.json. Queue request/receipt
are retained alongside this report. Current refusal sentences use the existing
full-diagnostic extractor, not the shortened entries.csv field.

The join uses exact function names, never object ordinals. There are31,501
common names,191 old-only and195 new-only names. Candidate renames are not
substituted for exact matches.

| Contribution | Gains | Losses | Net |
|---|---:|---:|---:|
| Common names entering/leaving verified |1286|174|+1112|
| New-only/old-only verified names |164|157|+7|
| Total |1450|331|**+1119**|

Among common names20,649 remain verified. The174 losses are52 new rejections,
121 incomplete loads and1 CPU-budget result. The1,286 gains comprise776
previously published trusted-tier entries and510 previously unknown-tier entries.
These are observations of normal verification results, not formal proof tiers.
All transitions, including unchanged results and membership changes, are in
[status-transitions.csv](status-transitions.csv); exact names and retained
causes are in the paginated changed-definitions and denominator-changes tables.

## Limits and next work

The old publication's stage`status` column says`verified` for the whole stage,
including nonverified functions. The reader correctly uses per-function
`verified == 1`. It preserves old tier/cause and reports all other old rows as
`nonverified`: it does not reconstruct raw budget/incomplete/rejected statuses
or raw diagnostic classes from that stage status. Consequently the two sides
of refusal-classes.csv use different levels of detail; its old class zeros
are not evidence that the corresponding old raw failure class was absent.
The exact verified-membership reconciliation above needs no such reconstruction.

Current source compilation records do not supply source paths; old publication
paths include generated frames-*.tsv names. Source-group and source-history
attribution were therefore not compared. The summary's zero source-group slot
fields mean no comparison was made, as its scope field states. No C-source
deletion or rename claim follows. The previous1502-to1802 RCU signature mapping
is not applied to this different kernel/corpus interval; all gains/losses here
remain unassigned to individual commits.

Raw data remains at
`/workspaces/store/trees/edit-loop-native/raw/verified-census-post1100-20261121T153927Z`.
The committed receipt, classes, progress and comparison pages preserve the
completed result; every generated CSV is below1MB. Phobos inputs were read
through Git. No paper, design, runtime check, gate, image or benchmark setting
changed. This census supplies empirical context only; KOPS continues the finite
aligned TSO/typed-state correspondence proofs. Case5 guest runs require the
actual inputs supplied by USECASE; none were supplied in this step.
