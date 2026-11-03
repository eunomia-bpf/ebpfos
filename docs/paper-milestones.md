# Paper milestones

A result goes into the paper only when it meets every criterion below (operator, 2026-10-31: "这套标准和里程碑可以, 写进去"). Each milestone has a card. Fill in the card's evidence when the milestone is reached; until then its status says what is missing.

## Deadline

OSDI '27: abstract registration 2026-12-01 22:59 UTC, full paper 2026-12-08 22:59 UTC, both hard ([preliminary call for papers](https://www.usenix.org/node/321091)). The call says reviewers may first read only the opening pages, with details published at least a month before the deadline.

## Schedule

Set by the coordinator on 2026-11-03.

| Date | Goal |
|---|---|
| 2026-11-10 | First paper draft with marked gaps; rung 3 passes A and B |
| 2026-11-15 | Rung 4 passes A and B; runtime path and AOT live replacement work; first M8 and M9 results |
| 2026-11-22 | Freeze: tree clean, tests at most 300; final numbers rerun from one clean commit |
| 2026-11-24 | Abstract text ready |
| 2026-12-01 | Abstract registration |
| 2026-12-08 | Full paper |

Rungs 5 and 6 are extra and do not block submission.

## Criteria for a paper claim

1. **One source of numbers.** The numbers are the six numbers of [measurement.md](measurement.md), from the one measurement command, for a named kernel commit and configuration rung. No hand-picked subset of functions is used.
2. **Real runs.** The result comes from a real KVM run in which BusyBox and the evaluation workloads produce the same output as native Linux of the same configuration.
3. **Reproducible.** The code, configuration and measurement recipe are committed, and the inputs live in persistent directories, not `/var/tmp`. Raw results are retained, with `analysis.md` and a small CSV.
4. **Tiers kept apart.** Verified, trusted and native are reported separately. A safety claim covers only the verified tier; trusted code is claimed only as running as eBPF.
5. **Limits stated.** What is not covered, and each native cause, is listed.

## Milestones

| # | Milestone | Paper claim | Evidence required | Status |
|---|---|---|---|---|
| M1 | Rung 1, the minimal BusyBox kernel: the AOT image boots, every compiled definition runs as eBPF, and outputs match native | "Linux boots running eBPF" | The rung-1 six numbers; TEST function check (B) passing; the KVM run id | Mostly reached: A and B pass on Native49/AOT51, and numbers are published (baf73e9a40): 21,236 definitions, 21,236 compiled, 21,236 running, 2,042 verified, 0 native. Open: live-replaceable; the runtime path fails |
| M2 | Rung 1: the verified share reaches the threshold | The size of the verified tier, which carries the safety claim | Six numbers with verified separate from trusted; verifier logs for trusted functions | Open: 9.6% verified on rung 1. Threshold, set by the coordinator on 2026-11-03 under the operator's delegation: at least 30% of running definitions on rung 1 at the freeze, with 50% as the stretch. The paper reports the actual share either way |
| M3 | Rungs 2 to 4 (network, filesystems, containers) boot with matching outputs | Real subsystems are covered | Per-rung six numbers; checks (A) and (B) per rung | Open: rung 2 passes A and fails B at early boot (`queued_spin_lock_slowpath`); rung 3 A started; rung 4 not started |
| M4 | On the AOT image: live replacement, and different versions per container over shared data | Live evolution and per-scope versions | Live-replaceable count; switch and rollback times; the per-scope KVM check | Open: mechanism shown on the startup and full-configuration AOT images (LIVEAOT, AOTDEMO); the AOT51 live-entry check returns -2 before publication |
| M5 | Performance against native: microbenchmarks, application workloads, and view-switch cost | Performance close to native | Timed runs on the same hardware and inputs; PCID-capable host for view switching | Open: first rung-1 results in experiments/perf/2026-11-02-rung1, on a shared host without PCID |
| M6 | The full configuration (rung 6) boots | Whole-kernel coverage (stretch) | Rung-6 six numbers and KVM run | Open: the full-configuration AOT link boots, but its bodies are not yet compiled in |
| M7 | The formal results map to the implementation | Formal guarantees | For each theorem F1 to F6, the mechanism and code it covers | Open: proofs exist; formal/mapping.md covers most of F1, and F2 to F6 are not mapped |
| M8 | Core use case: kernel functions specialized automatically per file, process or request | Automatic, statically admitted specialization of ordinary Linux internals, with no added dispatch | Paired KVM runs against stock and AOT, a case where it does not help, tier of each specialized function; experiments/usecases/uc1-specialized | Open: UC1 lane started 2026-11-03 |
| M9 | Core use case: a process safely changes its own kernel code | Admitted changes take effect for one scope only; harmful proposals are refused or contained | At least 5 useful and 10 harmful proposals, non-interference run, switch and rollback times; experiments/usecases/uc2-agent-self-change | Open: UC2 lane started 2026-11-03 |

## Card template

For each milestone, when reached:
- **Claim:** the exact sentence for the paper.
- **Evidence:** commit, configuration, measurement CSV, KVM run id and analysis path.
- **Limits:** what it does not show.
