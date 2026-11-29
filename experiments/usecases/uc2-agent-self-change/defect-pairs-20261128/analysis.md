# Function versions and final verdicts

2026-11-28, DEFECT. Item 11/12. Images, Native, kernel
`c6426300d83284b1a41d6fc039ca20944912e017`, producer and verifier are unchanged.
Paper files are untouched. This record distinguishes pair outcomes, version
slots and entry variants; these denominators are not interchangeable.

## Retained outcomes

The 103-pair record cited by the task (`8e06b96e1e`) is retained in
`../real-bugs/final-isolation-20261122/{pairs,slots,entries}.csv`.
`causes.csv` records all groups. Of 103 pairs, 26 were rejected on both sides
and 11 verified on both sides. The remaining 66 pairs have at least one
undecided side: 28 infrastructure/infrastructure, 22 unrecorded/unrecorded,
5 incomplete/incomplete, 9 rejected/infrastructure, 1 infrastructure/rejected,
and 1 incomplete/rejected. There is no observed rejected/verified pair.

Of 206 version slots, 63 are rejected, 22 verified, 66 infrastructure,
44 unrecorded and 11 incomplete. Thus 121 slots lack a terminal verifier
decision. The 168 entry variants separately record 52 pointer-provenance
refusals, 6 call-structure refusals, 2 each memory-bounds, offset-bounds,
stack and other refusals, 22 acceptances, 69 infrastructure outcomes and
11 incomplete outcomes. Multiple variants explain why entry counts cannot
be substituted for slot counts. All 103 retained pair attributions are
`unestablished`; a refusal family alone does not identify the upstream defect.

The 40-pair record (`292a673a6e`) is retained in
`../memory-safety-fixes-20261127/paired-verdicts.csv` and
`ordinary-verdicts.csv`: 32 both rejected, 4 both verified, 1 both
infrastructure, 1 rejected/producer_failure, 1 both producer_failure,
1 rejected/verified. All 32 both-rejected records say `fault_site_refusal=no`.
The four both-verified functions are `dup_task_struct`, `inet_csk_accept`,
`ext4_find_inline_entry`, and `ext4_group_desc_csum`.

The differing pair is `647b81ddefc6364290e67bf33c89d54971f8995e`,
`tcp_sk_exit_batch`: old `rejected/-13`, new `verified/0`. The old first
diagnostic is at instruction 8, `tcp_ipv4.c:3559`; the retained correspondence
is `no`. This is an observed verdict difference, not evidence of detection
of that repair. The 3 undecided pairs retain their producer/infrastructure
outcomes rather than being counted as verifier refusals.

## Selection and replay

Selection is being made from repair semantics and retained complete original
loads, before any new replay. Results will name both verdict codes and the
old diagnostic's correspondence to the changed line. No positive detection
claim follows from an unrelated diagnostic or an incomplete load.

### Function versions 2026-11-29

| Code | Versions |
|---|---:|
| CODEGEN_ERROR | 2 |
| NO_EMITTED_ENTRY | 2 |
| PRODUCED | 104 |
| PRODUCER_ERROR | 24 |

`producer-versions.csv`: 66 pairs, 132 versions; `component-site-config.json`: 104 producer paths, 28 missing records.

`2425`: 16 pairs, 13 groups, 6 GiB, returncode 0. `copy_process`, `map_kptr_match_type`: old/new `PRODUCED`. `4d2cc77d`: frozen-source patch projection.

`2426`: `PREPARE_ONLY`, returncode 0, 108 selected paths, 24 missing records. `STALE_PACKAGE_PATH`: 4 paths. `30ce6c3d`: producer-returned package paths; `cb3d416c`: emitted targets. `VERIFIER_REPLAY_NOT_RUN`; `HUNK_MAP_NOT_RECORDED`.

`2433`: `PREPARE_ONLY`, returncode 0, 104 selected paths, 28 missing records. `SOURCE_OVERLAY_EMPTY`: 22 pairs, 44 versions; these production snapshots have no version-specific source overlays. `2438`: `CANCELLED_BEFORE_START`, KVM runs 0; queue data `/workspaces/store/queue/job-2438/cancelled-task.json`.

`b52feb83`: local projection source paths. Focused path diagnostic: 22 pairs, 50 source roots, 22 before/after source differences. `2440` versus `2425`: `SOURCE_OVERLAY_PATHS`, 22 pairs, 44 versions, 19 groups, 6 GiB, returncode 0; empty source overlays 0. No verifier replay.

`host-prepare-2440` versus `2433`: corrected version-specific source overlays; existing host `--prepare-only`, returncode 0, 104 entries, 28 missing records. Raw output: `/workspaces/store/trees/edit-loop-native/raw/defect-pairs-20261129/replay-after-2440/host-prepare.log`. Next guest run uses these prepared inputs; previous queued guest `2438` was cancelled before start.


`2441` versus queued guest `2438`: `SOURCE_OVERLAY_PATHS_22_PAIRS_44_VERSIONS`; existing host `--prepare-only` passed before submission (`host-prepare-2440`, returncode 0). First actual guest attempt, 104 entries, 52 pairs; 28 missing records retain production-gap status. Kernel, Native and verifier settings unchanged.

2026-11-29: 2441 completed with an inner guest return code 137 and 12 OOM kills. The partial loader table has 104 versions: 73 incomplete, 15 load_infrastructure and 16 rejected. Another 28 versions have no loadable producer entry. These are incomplete pair verdicts. The named runner repair selects the existing file-backed retained log buffer; image, Native, verifier, memory, CPU and log settings stay unchanged. Raw outputs remain at the path in runner-faults.csv.
