# Evaluation, 2026-10-16

[Five paper questions](../../docs/paper/STATUS.md) have focused experiments.
The latest follow-up completes fourteen KVM guests, with one earlier candidate
refused at symbol binding before verification. Raw:
`results/ev-eval-20261016-07/`. It records 608 fixed-work timings, 2,000 resource
cases and 930 matching entry-byte checks. No whole-image batch runs. The
borrowed image remains partial native Linux with the inherited 2,048-subprogram
cap; this is not a complete compiled kernel or pristine upstream-budget result.

| Question | Latest measured evidence | Analysis and CSV |
|---|---|---|
| Coverage | 230 installed, 72 observed compiled entries including 42 scheduler logic entries; 47/1,012 canonical BusyBox entries observed | [Coverage](coverage/descriptor-analysis.md), [every entry](coverage/descriptor-entry-hits.csv) |
| Overhead | Ordinary 230-entry workload pair; memory source spans native/unchanged/revised medians 90/100/110 ns in separate observed guests | [Overhead](overhead/budget-analysis.md), [workloads](overhead/budget-ratios.csv), [spans](overhead/budget-call-spans.csv) |
| Switching | Twelve ordinary 230-entry switches: median 9.47 ms, range 2.51–29.86 ms; disruption and native tails retained | [Switching](switching/budget-analysis.md), [requests](switching/budget-requests.csv), [disruption](switching/budget-disruption.csv) |
| Safety | 930 entry-byte checks pass; the same unsafe memory replacement rejects in five guests; stale update and binding rollback pass | [Safety](safety/budget-analysis.md), [checks](safety/budget-checks.csv), [completions](safety/budget-completions.csv) |
| Usefulness | Agent's resource-aware ordinary-memory revision keeps a 59.7–61.2% protection-loop gain in three pairs and avoids the previous early ENOMEM in tested pressure cases; small-process metadata/unmap cost remains | [Policy](usefulness/budget-analysis.md), [benefit/control](usefulness/budget-benefit.csv), [resource cases](usefulness/budget-resource-summary.csv) |

Usefulness targets already linked `is_mergeable_anon_vma`, which has no
extension hook. The agent proposes a C condition, compiles it against matching
image types, links it into retained compiler output, verifies it and switches
it at the original Linux entry. This is a scoped revision of retained output,
not a whole modified-source compiler run. No scheduler policy is used.
A native changed-policy oracle and broader resource bound remain open.

Exact CLI arrays are retained as raw `*-orchestration.json.gz`. The three
ordinary one-entry pairs are `pilot-02` and `repeated/repeat-{00,01}`;
`observed` adds removable source observation, `aa` switches identical code,
`coverage` counts the 230-entry cohort and `plain230` measures it ordinarily.
The failed `pilot` is retained separately. `--resource-workload` changes only
the guest Linux mapping limit, then restores it. It changes no verifier budget
or host setting. Runtime candidate and original inputs are retained under
`results/ev-eval-20261016-07/candidate/`; real compiler tools and executed
sources are archived alongside the raw guest output. Extract with
`python3 experiments/eval/budget_report.py --raw results/ev-eval-20261016-07`.

Outstanding paper evidence includes complete-subsystem execution, matched
per-call source states, repeated ordinary large-cohort costs, general in-flight
switching/retirement safety, a native changed-policy oracle and broader
usefulness workloads. The current source observers and bounded tests do not
establish these properties. [Superseded scheduler work](usefulness/superseded-scheduler.md)
remains historical; scheduler policies are excluded from the current experiment.

## Previous 224-entry and resource follow-up

Ten guests in `results/ev-eval-20261016-06/` observe 70 compiled entries,
measure ordinary switch median 12.42 ms, and retain copy-to-copy workload
variation. [Coverage](coverage/union-analysis.md),
[overhead](overhead/union-analysis.md), [switching](switching/union-analysis.md),
[safety](safety/union-analysis.md), [resource costs](usefulness/resource-analysis.md).
The earlier broad memory policy's 63–64% protection benefit doubled VMA count
and failed after 256/512 pressure pairs. That failure motivates the revised
policy; its evidence remains intact. Report extraction uses `followup_report.py`.

## Earlier 185-entry cohort

The follow-up runs fourteen focused KVM guests plus one preliminary compiled
probe, with zero controller errors. Raw: `results/ev-eval-20261016-02/`.
It keeps the same image and unchanged verifier/JIT rules, with the inherited
2,048-subprogram-cap limitation. All five research questions have executed
experiments; policy evolution and complete-subsystem execution remain open.

| Question | Follow-up result | Analysis and CSVs |
|---|---|---|
| Coverage | 185 installed; 55 observed during fixed work, including 25 scheduler originals of 144 installed / 827 source functions | [Every-entry analysis](coverage/all-entry-analysis.md), [counts](coverage/all-entries.csv) |
| Overhead | Three independent native/compiled pairs; 448 fixed-work timings across all labeled groups; source timing sampled both at startup and across the full run | [Repetitions](overhead/repeated-analysis.md), [sampling](overhead/sampling-analysis.md), [native ratios](overhead/guest-ratios.csv) |
| Switching | Ordinary 185-entry switch medians 5.86 / 11.55 / 11.05 ms across three guests | [Switching](switching/repeated-analysis.md), [requests](switching/repeated-requests.csv) |
| Safety | Seven faulty versions of the real replacement reject before publication; 2,960 active/restored entry-byte checks pass | [Real replacement rejection](safety/real-replacement-analysis.md), [checks](safety/real-replacement-checks.csv) |
| Usefulness | A live accounting optimization reduces the 100,000-getrusage workload time by 20.2–31.6% in three ordinary guests | [Accounting improvement](usefulness/accounting-analysis.md), [effects and identical-code controls](usefulness/accounting-benefit.csv) |

The C++ evaluation transformation reuses the checked wide-division recognizer
on the actual retained component, adds no authority and preserves the complete
wide fallback. It runs at the normal Linux entry alongside 184 other bindings.
Identical-code control changes are -1.8% / +3.8%, and full-run source-span
medians are native 40 / unchanged 240 / optimized 40 ns. No consistent BusyBox
speedup or scheduler-policy improvement is claimed. The exact optimized ELF,
writer table and normal runtime manifest are retained in
`results/ev-eval-20261016-02/candidate/` for RT/U.

Use the earlier reproduction command with SCH's
`results/sch-core-20261016-02/current-functions.json.gz` for both manifest
arguments, and `--next-manifest results/ev-eval-20261016-02/candidate/functions.json`.
`--repeat 3 --arm native-plain --arm compiled-plain` performs the ordinary
pairs; `--arm native-counted --arm compiled-counted` counts every entry.
`--reservoir-observer --arm native-observed --arm compiled-observed` samples
source calls across the run. The actual commands, executed source snapshots,
variant-build diagnostics and all rejected-code logs remain in raw. Report:
`python3 experiments/eval/extend_report.py --raw results/ev-eval-20261016-02`.
The follow-up analyses distinguish all scopes and retain the initial results.

## First cohort, retained separately

Four focused KVM guests completed with zero controller errors: separate native
and compiled Linux, each with removable call observers disabled and enabled.
All use the same Linux 7.1.8 image, four vCPUs, 2 GiB, and actual TSC readbacks.
Clang/LLD are 18.1.3. Raw output, commands, build logs, manifests, verifier logs,
JIT bytes and guest outputs: `results/ev-eval-20261016-01/` (untracked).

| Question | First executed result | Analysis and small extracts |
|---|---|---|
| Coverage | 184 entries installed, including 143/827 scheduler originals; 15 selected scheduler entries observed | [Coverage](coverage/analysis.md), [functions](coverage/functions.csv) |
| Overhead | 54,084 call spans; 96 fixed-work timing samples across all four arms | [Overhead](overhead/analysis.md), [calls](overhead/per-call.csv), [workloads](overhead/workloads.csv) |
| Switching | 12 loaded switches per compiled arm; ordinary-path median 11.99 ms for all 184 entries | [Switching](switching/analysis.md), [requests](switching/requests.csv), [disruption](switching/disruption.csv) |
| Safety | Invalid memory access and invalid binding rejected; stale update refused; workload failure restores 184 entries and recovery workload passes | [Safety](safety/analysis.md), [checks](safety/checks.csv) |
| Usefulness | Ten optimized versions linked live, 319 fewer root-code bytes; runtime improvement unestablished | [Usefulness](usefulness/analysis.md), [versions](usefulness/versions.csv), [code](usefulness/code.csv) |

The evaluated path is the operator-authorized native boundary and on-demand
linking stage in [native-set.md](../../docs/native-set.md). This is a partially
replaced native Linux kernel. The image retains the historical 2,048-subprogram
cap; upstream's cap is 256. Neither full scheduler execution nor admission with
upstream budgets is established. This experiment changes no kernel, verifier,
JIT, budget or product compiler. Its C/C++ files are evaluation transport and
userspace workloads; Python builds, packages and reports.

`controller.cpp` reuses RT's real libbpf loader, source field-authority setup
and typed binding interface. Native and compiled arms run BusyBox CPU hotplug,
file/process/signal work, eight ordinary RR workers, and a C benchmark with
100,000 getpid syscalls plus 10,000 pipe write/read pairs. A second BusyBox
process and a periodic userspace task run during twelve updates. Each arm
then measures eight fixed blocks of each workload. Compiled version order is
1,2,2,1,1,2,2,1. All 32 outputs for each workload match the separate native
output exactly. Ordinary timing arms have no source-call observers; heartbeat
measurement remains enabled in every arm. Observed arms select 16 entries
based on RT's previous workload, and retain missing, omitted and discarded
spans. They have substantial observer overhead and are reported separately.

The ten older/newer pairs come from RT's already executed private-argument
compiler optimization, without source-policy changes. Current 184-entry
artifacts come from RT's provider-closure result. Host/guest manifests record
the actual selections. Reusing earlier artifacts does not rerun their compiler
experiments or add a new WK admission count. The original artifact compiler and
execution restrictions remain in [RT's analysis](../rt-live/provider-analysis.md).

Reproduce while those retained RT inputs are available:

```sh
python3 experiments/eval/run.py \
  --manifest results/rt-provider-closure-20261016-01/current-functions.json.gz \
  --old-manifest results/rt-provider-closure-20261016-01/prior-arrival-baseline.json.gz \
  --image .build/rt-whole-scheduler-20261016-01/ondemand/image/arch/x86/boot/bzImage \
  --sdk .build/rt-scheduler-frontier-20261015-07/kernel-source \
  --libbpf .build/rt-scheduler-frontier-20261015-07/libbpf/libbpf.a \
  --authority .build/rt-scheduler-frontier-20261015-07/tools/field_authority.o \
  --authority-load .build/rt-scheduler-frontier-20261015-07/tools/field_authority_load.o \
  --scheduler-load .build/rt-scheduler-frontier-20261015-07/scheduler-load \
  --work .build/ev-eval-NEW --out results/ev-eval-NEW
python3 experiments/eval/extract.py --raw results/ev-eval-NEW
```

Use a fresh output/build path. `--arm` selects a single diagnostic arm; report
extraction needs all four. Extraction checks actual successful controller
outcomes, clocks, entry bytes and fixed workload output equality before writing
the CSVs. Load timing includes libbpf and diagnostic-log output; switch timing
includes request-map update, kernel operation and response readback. Neither
is relabeled as pure verifier or instruction-patching time. Independent guests,
small sample counts, source inputs/state, text placement, observer effects and
other lanes' host activity preclude a causal speedup claim.

Owned build scratch is removed after these analyses and CSVs are pushed. Raw
compressed evidence and small runtime artifacts remain under the cited result
path; no borrowed RT image, SDK or artifact is removed.

After result commit `2c7556162` was pushed, the owned build tree was removed: 1606 files, 223,221,719 logical bytes (227,934,208 allocated bytes). [Cleanup extract](cleanup.csv). `results/ev-eval-20261016-01/evaluation-tools.tar.gz` retains the executed controller, benchmark, BPF diagnostics, guest manifest and evaluator/RT source; each retained member was byte-checked before deletion. The complete raw KVM/report evidence remains. No borrowed input was deleted.

After follow-up result commit `d633b4509` was pushed, its owned build tree was removed: 5,863 files, 822,432,246 logical bytes (839,737,344 allocated bytes). [Follow-up cleanup extract](followup-cleanup.csv). The compressed raw guests, source snapshots, executed tools and arithmetic inputs remain in `results/ev-eval-20261016-02/`; the optimized runtime candidate remains directly available under its `candidate/` directory. No borrowed RT/SCH input was removed.

After result commit `43dc44657` was pushed, the owned `ev-eval-20261016-06`
build tree was removed. [Cleanup extract](union-cleanup.csv). Raw guest
logs, sources, all 2,726 actually packaged component/manifest members and
executed tools remain compressed and were byte-checked before deletion.
No borrowed image, SDK, runtime input or other lane’s build was removed.
The initial cleanup publication reused the earlier follow-up CSV filename;
repair commit `9e56abcde` restores that older extract byte-for-byte and names this
cohort’s extract `union-cleanup.csv`. Both deletion records remain available.

After result commits `8a71b49f5` and `097cab4cc` were pushed, the owned
`ev-eval-20261016-07` build tree was removed: 2,212 files, 539,266,618 logical
bytes and 545,624,064 allocated bytes. [Cleanup extract](budget-cleanup.csv).
The raw directory retains 1,932 actually packaged component/manifest members,
174 guest tools, compiler scratch, compiler binaries, executed sources and
all guest output. Archived members were byte-checked before deletion. The
reusable candidate remains directly available under `candidate/`; no borrowed
image, SDK, RT input or other lane's build was removed.
