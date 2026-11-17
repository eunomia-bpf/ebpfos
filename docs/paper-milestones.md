# Paper milestones

No change goes into docs/paper without the operator's agreement (operator, 2026-11-12: "论文不能改. 除非我同意."). On 2026-11-15 he added "你原话里要你同意的东西（benchmark 设置、论文、故事、设计）保持原样是吧? 确认一下.", "强调一下, 通知其他人" and "所有都不能问我". assistant writes the paper (operator, 2026-11-03: "论文 assistant 负责写."; 2026-11-12 18:57Z: "删除所有的论文叫我来写的话."). Coordinator's decision (2026-11-17 12:5x UTC, replacing the one of 06:42, which left those two sentences out; six-hour audit of 11:52, finding 2): docs/paper stays exactly as it is, and the coordinator writes the 12-01 version in docs/paper-1201/, keeping the story and the approved case-study list. It is delivered as a finished draft on 11-26 and stated in the report, with no question put to him; it replaces docs/paper only when he agrees. The results freeze and publication (2026-11-20 to 11-23, Freeze schedule) feed it.

## Target

The finished paper goes on the website on 2026-12-01, written to the standard of a top systems venue such as OSDI (operator, 2026-11-12: "我们要求 12.1 挂 website 完稿, 按照 osdi 的标准要求."). The coordinator set these dates working back from it:

| Date | Goal |
|---|---|
| 2026-11-19 | The headline composition experiment (M10) has a full run with real component variants; performance has multi-pair runs and application workloads |
| 2026-11-23 | Results freeze: every paper number rerun from one clean commit and published by the measurement command |
| 2026-11-26 | Complete draft with every section, figure and number, shown to the operator for agreement |
| 2026-11-30 | Agreed changes in; PDF built from source |
| 2026-12-01 | On the website |

A result goes into the paper only when it meets every criterion below (operator, 2026-10-31: "这套标准和里程碑可以, 写进去"). Each milestone has a card. Fill in the card's evidence when the milestone is reached; until then its status says what is missing.

### Freeze schedule (coordinator, 2026-11-17; six-hour audit 2026-11-16 23:52, finding 5)

- Until 2026-11-20 12:00 UTC: development, and the case-study runs (the M10 composed run, case studies 2, 3 and 4) on the current isolation image; the live pipeline is tuned on one or two batches until both arms write their receipts.
- 2026-11-20 12:00 UTC: the kernel pin and the compiler paths (kernel/, tools/aot, tools/componentizer, runtime/) freeze; after that only fixes for defects the final runs expose, each named in coordination.md.
- 2026-11-20 12:00 to 2026-11-22 24:00 UTC, phobos-vt heavy group, one job per configuration with boot, live and census together, in this order: isolation (then the final case-study runs on that image), minimal, network, file systems. will confirms the isolation census at the frozen pin in parallel.
- 2026-11-23: every paper number is published from those runs.

## Criteria for a paper claim

1. **One source of numbers.** The numbers are the six numbers of [measurement.md](measurement.md), from the one measurement command, for a named kernel commit and configuration rung. No hand-picked subset of functions is used.
2. **Real runs.** The result comes from a real KVM run in which BusyBox and the evaluation workloads produce the same output as native Linux of the same configuration.
3. **Reproducible.** The code, configuration and measurement recipe are committed, and the inputs live in persistent directories, not `/var/tmp`. Raw results are retained, with `analysis.md` and a small CSV.
4. **Tiers kept apart.** Verified, trusted and native are reported separately. A safety claim covers only the verified tier; trusted code is claimed only as running as eBPF.
5. **Limits stated.** What is not covered, and each native cause, is listed.

## Milestones

M2 retains the coordinator-set target recorded on 2026-11-03: at least 15% of running rung-1 definitions, with 26% as the stretch. The measured share comes from the named cohort in the generated function table.

| # | Milestone | Paper claim | Evidence required  |
|---|---|---|--- |
| M1 | Rung 1, the minimal BusyBox kernel: the AOT image boots, every compiled definition runs as eBPF, and outputs match native | "Linux boots running eBPF" | The rung-1 six numbers; TEST function check (B) passing; the KVM run id  |
| M2 | Rung 1: the verified share reaches the threshold | The size of the verified tier, which carries the safety claim | Six numbers with verified separate from trusted; verifier logs for trusted functions  |
| M3 | Rungs 2 to 4 (network, filesystems, containers) boot with matching outputs | Real subsystems are covered | Per-rung six numbers; checks (A) and (B) per rung  |
| M4 | On the AOT image: live replacement, and different versions per container over shared data | Live evolution and per-scope versions | Live-replaceable count; switch and rollback times; the per-scope KVM check  |
| M5 | Performance against native: microbenchmarks, application workloads, and view-switch cost | Performance close to native | Timed runs on the same hardware and inputs; PCID-capable host for view switching  |
| M7 | The formal results map to the implementation | Formal guarantees | For each theorem F1 to F6, the mechanism and code it covers  |
| M8 | Kernel functions defined per request and per combination of file and process, with a measured performance gain on real workloads (operator: "对每个 request / 每个文件和进程的组合定义特定的内核 function, 性能改进") | Automatic, statically admitted specialization of ordinary Linux internals, with no added dispatch | Paired KVM runs against stock and AOT on real workloads, tier of each specialized function; experiments/usecases/uc1-specialized  |
| M9 | A process, such as an agent, safely changes its own kernel code | A process can change kernel code for its own scope after static admission. Admission catches bugs, and leaves malice out of scope | A real agent with a measured result on a real workload; non-interference run; switch and rollback times; experiments/usecases/uc2-agent-self-change  |
| M10 | Components are replaced and composed per process | The whole OS is dynamically composable: processes run different compositions and share the rest | The component-level experiment in docs/paper/experiments.md (C1)  |

Current verdicts and measured shares are in the [generated function table](function-status.md); use the named cohort and raw receipt when filling a milestone card. [Implementation work](implementation.md) records the active assignments. The milestone criteria above describe paper goals; added-check integration follows [AGENTS.md](../AGENTS.md) and [the current design state](design.md#verification).

## Card template

For each milestone, when reached:
- **Claim:** the exact sentence for the paper.
- **Evidence:** commit, configuration, measurement CSV, KVM run id and analysis path.
- **Limits:** what it does not show.
