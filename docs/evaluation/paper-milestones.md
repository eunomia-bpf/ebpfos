# Paper milestones

No change goes into docs/paper without the operator's agreement (operator, 2026-11-12: "论文不能改. 除非我同意."). On 2026-11-15 he added "你原话里要你同意的东西（benchmark 设置、论文、故事、设计）保持原样是吧? 确认一下.", "强调一下, 通知其他人" and "所有都不能问我". Claude writes the paper (operator, 2026-11-03: "论文 claude 负责写."; 2026-11-12 18:57Z: "删除所有的论文叫我来写的话."). Coordinator's decision (2026-11-17 12:5x UTC, replacing the one of 06:42, which left those two sentences out; six-hour audit of 11:52, finding 2): docs/paper stays exactly as it is, and the coordinator writes the 12-01 version in docs/paper-1201/, keeping the story and the approved case-study list. It is delivered as a finished draft on 11-26 and stated in the report, with no question put to him; it replaces docs/paper only when he agrees. The results freeze and publication (2026-11-20 to 11-23, Freeze schedule) feed it.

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

Superseded: the freeze moved to 2026-11-18 15:05 UTC. The 08:25 reading "no image is built again" was replaced by the operator words of 2026-11-19 15:55 and 16:05; the current plan is "Builds of 2026-11-19 15:55 UTC" at the end of this file. The lines below are the plan of 11-17.

- Until 2026-11-20 12:00 UTC: development, and the case-study runs (the M10 composed run, case studies 2, 3 and 4) on the current isolation image; the live pipeline is tuned on one or two batches until both arms write their receipts.
- 2026-11-20 12:00 UTC: the kernel pin and the compiler paths (kernel/, tools/aot, tools/componentizer, runtime/) freeze; after that only fixes for defects the final runs expose, each named in coordination.md.
- 2026-11-20 12:00 to 2026-11-22 24:00 UTC, phobos-vt heavy group, one job per configuration with boot, live and census together, in this order: isolation (then the final case-study runs on that image), minimal, network, file systems. will confirms the isolation census at the frozen pin in parallel.
- 2026-11-23: every paper number is published from those runs.

## Criteria for a paper claim

1. **One source of numbers.** The numbers are the six numbers of [measurement.md](../measurement.md), from the one measurement command, for a named kernel commit and configuration rung. No hand-picked subset of functions is used.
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

Current verdicts and measured shares are in the [generated function table](../function-status.md); use the named cohort and raw receipt when filling a milestone card. [Implementation work](../implementation.md) records the active assignments. The milestone criteria above describe paper goals; added-check integration follows [AGENTS.md](../../AGENTS.md) and [the current design state](../design.md#verification).

## Card template

For each milestone, when reached:
- **Claim:** the exact sentence for the paper.
- **Evidence:** commit, configuration, measurement CSV, KVM run id and analysis path.
- **Limits:** what it does not show.

## M10 card (CORE, 2026-11-17; due 11-19)

- **Current relinked-image result, 2026-11-21:** Job1812 on kernel
  `c6426300d8`, relink1804 AOT6,685,696 B / mtime1795245295036380412ns,
  completes16/16 phases with16 hardware hits inside JIT. Every phase publishes
  and restores1/1 with zero errors, keeps process identities, records zero
  other-task executions, reads the shared descriptor across cgroups, completes
  deferred work and records the in-flight body matching that phase.
- **Current tier limit:** All16 records carry a `verified` summary label but
  their actual load says `execution_tier=trusted`, flags3072, `safety proof
  skipped` and processed0 instructions. This run establishes trusted execution
  and composition; it supplies no new normal-verifier or ordinary-user proof.
  Historical verified/trusted splits below retain their older image scope.
- **Current composed cost:** Job1813 has four matched own-Native/AOT pairs on
  the same kernel. Native5,006,336 B /1795211259818360614ns; AOT as above.
  Composed/Native costs are file-stat1.2013, file-write1.1586, getpid1.0188,
  mmap1.1216, pipe1.0660, read1.0387, socket1.4067, write1.1289,
  file-fault1.0357 and KV1.6475. KV CV0.767 and file-fault CV0.206 remain;
  this job overlapped the injection jobs and is not the idle1877 cohort.
  [Current phases](../../experiments/usecases/component-composition/scoped-20261121.csv),
  [composed costs](../../experiments/usecases/component-composition/composed-pairs-20261121.csv),
  [analysis](../../experiments/usecases/component-composition/analysis.md).
  Raw runs: `raw/components/four-scoped-20261121T074006` and
  `raw/attribution/composed-native-pair-20261121T074006` in the shared tree.


- **Claim:** One boot of the isolation image runs two unmodified, long-running
  BusyBox applications, each inside its own cgroup with its own composition of
  four components — the scheduler's `alloc_pid`, the file system's
  `filemap_get_entry`, the network stack's `inet_hash_connect` and the loop
  driver's `loop_add` — while the rest of the kernel stays shared. Each variant
  is an agent-written method body that the generic producer compiled and the
  loader accepted — the verifier proves two of them, `filemap_get_entry` and
  `inet_hash_connect`, and holds `alloc_pid` and `loop_add` in the trusted
  tier, where a rejection is a placement and not a fault (`docs/design/changes.md`,
  2026-10-29); publishing and rolling back repeats under load in every
  phase; a shared descriptor passes between the two scopes; and deferred work
  queued before a switch completes after it. Carrying those four published
  bodies costs 1.0000–1.0015 of the same image with nothing published on seven
  of ten syscall modes.
- **Evidence:**
  - **The frozen image: job 1503** (`raw/components/four-scoped-20261118b`,
    `scoped.py --rounds 2 --witness`), on `inputs/aot.bzImage` 6,562,816 B /
    2026-11-18T17:15:35, built by job 1495 (`boot rc=0`, pipeline
    `7a0b9ce85b`, kernel `7538567c23`); each run's own `images.json` names
    that file. **That path holds a different image from 2026-11-19T05:52:18**,
    when the `01-minimal` rung build relinked it in place (4,404,224 B); the
    frozen image is identified by its own `images.json` records, not by what
    `inputs/aot.bzImage` is today. **Its bytes are not retained anywhere**:
    `images.json` records size and mtime only, the run's `guest-output.tar.gz`
    holds logs and its staging holds per-phase `image.tsv` manifests, and no
    6,562,816-byte bzImage survives under the store or `/var/tmp` (the other
    retained image, `raw/isolation-image-20261114T1502.bzImage`, is 6,259,712 B
    -- an earlier build). Every figure below therefore cites a measured run
    identified by that record, and none of them can be re-booted without an
    image build, which the 08:25 order forbids. That `01-minimal` build is the **only** rung
    image produced since, and under the operator's 2026-11-19 08:25 order
    ("禁止重新构建镜像???") it is the last one: no `tree.mk` image, `config`,
    `native`, `export` or `boot` build runs again. `02-network` was attempted
    twice and neither attempt produced an image -- job 1537 got SIGTERM after
    60 min 29 s, and job 1576's wrapper got SIGKILL while its `make` went on
    building for 44 minutes (a SIGKILL runs no handler, so `tools/jobs`' session
    reap never ran), completing `config` and the Native link at 07:08 and dying
    before the AOT link; `03-filesystems` never started. So every figure below
    comes from the frozen image or from the `01-minimal` relink, not from a
    network or filesystems image. 16 phases: every one `loader_rc 0`, `linked_entries 1`,
    `restored_entries 1`, `publication_error` and `restoration_error` 0,
    `refused 0`, `same_processes True`, and **`bodies_recorded 1` with
    `in_flight_body_matches_phase True` in 16 of 16** — the operation in
    flight across a switch ran the body that phase published. One row per
    measured run — a queued job's id, or `rehearsal-<date>` where the run was a
    real two-phase guest outside the queue — with these columns read from the
    run's own `scoped.csv` and `judgement.csv`:
    [experiments/usecases/component-composition/runs-2026-11-19.csv](../../experiments/usecases/component-composition/runs-2026-11-19.csv).
  - Case study 2's five injected variants, also on the frozen image
    (`aot.bzImage` 6,562,816 B / 2026-11-18T17:15:35, each run's own
    `images.json`), are job
    **1509** (`--verified-only`): the four usable ones are **admitted** and
    `frame-overrun` is **refused** on the 8 KiB stack budget. Both memory-error
    variants are admitted on that same image, which is what
    `docs/case-studies.md` §2's "注入的内存错误全部在运行前被拒" does not yet
    show; the derivation is in that experiment's `analysis.md`, `docs/`
    unchanged there.
  - The uninitialised-read half, which 1509's `uninit-slot` variant lost to
    folding, is measured separately in a sixth form (rehearsal
    `case2-v-uninit-byte-20261119`, a real two-phase guest): left `loader_rc 1`,
    `linked 0`, `refused 1`, `refusal_error -13`, right `loader_rc 0`,
    `linked 1`, on that same image — `judge.py` **7 passed, 1 failed, 2
    recorded, 0 unknown** (the failure is the structural
    `shared_object_crosses`, which every row fails; the records are
    `witnessed_execution` and `witnessed_c0`), `verified_scope_refusal`
    **passed**. The
    verifier's sentence is `invalid read from stack R3 off=0 size=1`, the same
    one 44 census definitions get. Its row in the table cited above is
    `rehearsal-20261119` / `case2-v-uninit-byte-20261119` (the `job` column
    says rehearsal because it ran as a real two-phase guest outside the queue).
  - Kernel `4e83a3af00`, configuration `04-isolation`, tree
    `/workspaces/store/trees/edit-loop-native`.
  - Tier and correctness: job **1434**, `raw/components/four-scoped-20261117`,
    16 phases each with `loader_rc 0`, `linked_entries 1`, `restored_entries 1`,
    `publication_error` and `restoration_error` 0, and
    `shared_object_read_across_cgroups true` (which side that means is the
    caveat below);
    `judge.py` **6 passed, 0 failed, 1 unknown** (`cells_read_full_file`,
    re-run by CORE 2026-11-17; the unknown is the dropped-branch check, which
    needs the per-file regression cells). Six is the count for a run-only
    call: the judge's other five conditions (`removed_reachable_code`,
    `handwritten_wrappers`, `duplicated_objects` twice, `only_tunables`) are
    only evaluated when `--prepared` names a packaged baseline/candidate pair,
    and the one in `inputs/usecases/components` is the ext4 pair, not this
    four-component one — feeding it there scores 11 passed but reads objects
    from a different pair. Supplying the generic arm's boot cells sets that
    check to **pass**: 0 of 12 read zero or short, all twelve reading the
    full 1,048,576 B. Those twelve are the `00-generic/rows.json` rows of
    `perfile-regression4-20261112` (before/after/peer×2/selected×2 ×
    tmpfs/disk); that run's consolidated `perfile.csv` is no longer on disk,
    so the rows are read from the arm's own JSON. Feeding instead
    `pf-20261110`'s whole `perfile.csv` reports `fail 6 of 36`, because the
    judge selects the `specialized` arm's 36 rows there and six of those
    cells are the short disk reads that belong to E2; the distinction and
    the per-arm table are in the analysis. Both numbers reproduce only after
    a reader fix (CORE, 2026-11-18): `--cells` used to parse a `.json` table
    with `csv.DictReader` (`0 of 241`) and to select on the arm name alone,
    which on a per-arm `rows.json` (whose `arm` reads `generic`) selected
    nothing and printed `0 of 0` as a pass. The reader now takes a `.json`
    table as JSON, treats a table with no `selected`/`specialized` arm as one
    arm's cells, and reports `unknown` when nothing is selected.
    Measured split **two verified / two trusted** (`filemap_get_entry`,
    `inet_hash_connect` verified; `alloc_pid`, `loop_add` trusted). That
    split is read from 1434's own 16 transaction receipts, four per
    component, and belongs to the image it booted (`images.json`: `aot`
    6,550,528 B / mtime 15:23:23). It is not a later relink of the tree's
    `aot.bzImage` (6,554,624 B, the 23:40:55 relink; its `inputs/counts.json`
    reading `verified 0 / trusted 42,443 / native 1,214`, `mode jit` — and
    that `verified 0` is the manifest's doing, not evidence that no function
    in this image verifies: `link.py:146` sets `tiers[section]` from the
    manifest entry's `tier`, and every manifest from today's subset boots is
    `trusted` on all 42,395 rows). In that file the embedded
    `__ebpfos_aot_tiers` table, 43,657 rows, lists all four components with
    `replacement` `jit`, and that column records only whether a separate
    replacement section exists (`tools/aot/link.py:166`), not a verification
    verdict, so the split must not be re-read from it.
    (`inputs/tiers.csv` is the first of ten chunks and holds 17,093 rows, a
    subset of that table — it happens to hold `loop_add` and not the other
    three, so it is not a place to read these tiers from either; the full
    43,657 come from the concatenation, and they split `jit` 42,443 /
    `native` 1,214 exactly as `counts.json` says; `manifest.json`'s `tier` field says `trusted` on
    all 42,395 rows in both images and is a carrier label, not a verdict. The
    receipts state placements.)
  - "Unmodified, long-running" is the guest's own snapshots, not an
    assumption. 1434's first and last snapshot (`guest/both-before.snap.gz`,
    `guest/both-after.snap.gz`): `uptime` 2.45 s → 652.13 s, `left pid 87`
    and `right pid 88` unchanged at both ends, rounds 29 → 179,976 (left)
    and 29 → 180,276 (right). `snap.sh` reads those pid and round fields
    from `/proc/<pid>/stat` and from the round counter `workload.sh` writes
    each iteration, so both are the applications' own. `scoped.csv`'s
    `same_processes` is the per-phase form of the same check: it compares
    the whole `pid → start_ticks` map of the before, published and after
    snapshots against the first phase's (`scoped.py:427`), so a restart
    anywhere in a phase breaks it; 16 of 16 phases hold. `left_rounds` /
    `right_rounds` in that CSV are the same counter, and each phase's
    `before`/`after` pair brackets that phase's publication — the scrolling
    numbers are therefore work done *around* the switch, and every phase
    moved by at least 1 (the largest single-phase gain is 3).
  - Composition cost: job **1446**'s AOT arm is the source of the claim's
    `1.0000–1.0015`, its `composition_cost_aot` column read with nothing
    published: `getpid`, `write`, `file-write` 1.0000, `read` 1.0002,
    `file-stat` 1.0010, `pipe` 1.0013, `mmap` 1.0015; `kv` 1.0094,
    `file-fault` 0.9734, `socket` 1.1613. Job **1443**
    (`raw/composed-perf-composed-current-20261117`) measured the same
    question **on the same image by a different harness** and reads
    **1.0005–1.0022** across those seven (`composed.csv` `ratio`: `read`
    1.0005, `file-write` 1.0007, `write` 1.0011, `file-stat` 1.0013,
    `getpid` 1.0015, `pipe` 1.0020, `mmap` 1.0022), so the two methods agree
    on the conclusion and differ by at most 0.0015 on a mode (`getpid`,
    1.0000 vs 1.0015; `write` 1.0011, `pipe` and `file-write` 0.0007, the
    rest 0.0003); quote whichever run is named, not both. The image identity
    is checked, not assumed: 1442 relinked at 17:00:51, wrote the file at
    17:01:03 and ended 17:01:06.2985; 1443 started 17:01:06.3467, 48 ms
    later; and 1446's `inputs.json` pins the same `1794934863017505248`.
    Note the claim therefore rests on **two images**: 1434 (tiers, phases,
    snapshots, judge) on the 15:23 one, 1443/1446 (both cost figures) on
    17:01. Nothing here measured the cost and the phases on one build.
    These are two different questions and their numbers are not
    interchangeable: **1446/1443 measure the four bodies published against
    nothing published on the same image** (hence ~1.00), while
    **`20261117-full-compiler-refresh` measures the compiled image against
    the Native build**, and only four of its eleven modes are tight enough to
    read as a cost: `file-stat` **1.2671** (cv 0.031), `file-write` 1.1375
    (0.030), `getpid` 1.0357 (0.067), `mmap` **0.9440** (0.080) — the one
    mode below 1.0. The other seven have cv above 0.10 and their medians are
    bounds, not costs: `read` 1.0168 (0.107), `socket` 1.1927 (0.161), `pipe`
    1.0487 (0.189), `kv` 1.0525 (0.210), `exec` 1.0632 (0.236), `write`
    1.0597 (0.335), `file-fault` 1.0351 (0.636). `exec` shows the shape
    plainly: cycles 0–3 read 1.145–1.237 and cycles 4–9 scatter over
    0.714–1.255, so its 1.0632 median and its 0.9964 `ratio_of_medians` are
    both pooling artefacts. All from
    `raw/attribution/20261117-full-compiler-refresh-syscalls/paired-summary.csv`
    (`ratio_median`; cv recomputed over the ten `ratio` values in
    `raw/…/syscalls/paired.csv`, which holds every mode's cycles).
    A reader who sees
    "1.0000–1.0015" and 1.19 for `socket` should know the first has the same
    four bodies published in both arms and the second has none published, and
    that they come from two images: 1446/1443 on the 17:01 artifact, this
    family on the 11-17 full-compiler one (aot `1794958855916906664`,
    6,554,624 B). The 11-16 `1.1689` some earlier text quoted for `socket` is
    a single pair in `20261116-isolation-pinned-process-costs-syscalls/paired.csv`
    on the older image (aot `1794817713816019509`, 6,566,912 B) — same
    direction, different build. CORE 2026-11-18.
    Liveness is recorded in 1443's own `switches.csv`
    (8 pairs × publish/rollback, 16 rows): `publish` 0.080–0.090 s and
    `rollback` 0.000–0.050 s across the eight pairs. Its publication
    receipts are `pub-<n>.json` in the guest's exported archive
    (`results/kvm-fast-export-20261117/170107-1821529/archive.bin`), eight
    of them, every one `linked_entries 4` / `restored_entries 4` /
    `returncode 0` / `publication_error 0`. 1446 wrote no such receipts: it
    kept only `composed-pairs.csv`, `pairs.csv` and `inputs.json`.
  - Composed against Native: job **1446**,
    `raw/attribution/composed-native-pair-20261117`, four alternating pairs,
    both arms publishing the same four components at identical tiers — read
    from the 24 publication receipts (`pub-<n>.json`) inside that run's eight
    guest exports under `results/kvm-fast-export-20261117/173???-*`:
    every one `linked_entries 4` / `restored_entries 4` / `returncode 0` /
    `publication_error 0`, and all 24 carry `alloc_pid` trusted,
    `filemap_get_entry` verified, `inet_hash_connect` verified, `loop_add`
    trusted. The image pair is pinned in that run's `inputs.json`
    (`native.bzImage` 5,018,624 B /
    `1794919156527520609`, `aot.bzImage` 6,554,624 B /
    `1794934863017505248`). That AOT file is the 17:01 relink. After 1446
    ended at 17:35:12 the tree's `aot.bzImage` was replaced three more times
    — 17:46:12, 22:31:00 and 23:40:55 — all 6,554,624 B, so the byte count
    identifies none of them. Two of the three are job 1459's, one from each
    of its steps, and its `raw/steps-20261117-full-compiler-image/times.txt`
    pins both to the second: `perf-compiler-subset-boot` started
    `1794953932` (22:18:52), ran 732 s and finished `1794954664` (22:31:04)
    — the 22:31:00 file — and `perf-retained-base-image` started at that
    same `1794954664`, ran 4,192 s and finished `1794958856`, which is the
    23:40:55 file on disk now. The third, 17:46:12, is USECASE's case4 run
    (`raw/usecase-applications/20261117-case4-same-filesystem-native/inputs.json`,
    aot `1794937572386201810`). **Identify an image by `mtime_ns`, never by
    the clock time or the size.** The file on disk is therefore `aot.bzImage`
    mtime_ns `1794958855916906664`, `aot.vmlinux` 177,506,872 B /
    `1794958842933920810`, `native.bzImage` unchanged 5,018,624 B /
    `1794919156527520609`. A reader comparing the numbers above against the
    tree today therefore meets the 23:40 file, not the 17:01 one they
    measured. 1459's own result is subset-boot level only — its `subset-result.json` scope says
    "Two real KVM boots, functional fields only; not coverage or performance
    measurement", `subset_link 0`, `restore_link 0`, both arms identical on
    all six functional fields — so it neither reinforces nor supersedes the
    composition figures here, which remain 1443's and 1446's.
    One static figure from it is worth keeping because it is the first
    checkable number of the compiler change itself, and it is not a
    performance claim: `vfs_read`'s retained body in
    `subset-boot/export/entry-15-0.o` is **218 instructions / 859 B** with
    **one `push` and no `pop`**, against the same function's **238 / 902 B**
    with **five `push` and four `pop`** in
    `raw/attribution/20261117-cpu-producer-subset-boot` (and the same 238 in
    `pure-zero-count-rebound-subset`). The image's own
    `__ebpfos_aot_tiers` row agrees with the object —
    `vfs_read,.text.vfs_read,0,859,jit` — so the subset object and the final
    image carry the same body size. All three read from disk by CORE
    2026-11-17; `llvm-objdump-18 -d -j .text.vfs_read` gives the counts.
  - Publish-and-roll-back per phase is a column, not a claim: in 1434's
    `scoped.csv` all 16 rows read `publication_attempted True`,
    `publication_error 0`, `restoration_error 0`, `linked_entries 1`,
    `restored_entries 1`, `loader_rc 0` — so the attempt, its success and the
    undo each happened once per phase, in every phase. The undo is attested
    positively, not merely by a zero: `image_link.c:1092` prints
    `restored\t<N>` only when `bpf_link_detach` returns 0, and all **16**
    loader logs in the run's export carry exactly `linked\t1` then
    `restored\t1` (`guest/*.loader.log.gz`), so the detach took its success
    branch every time. That log line and `restored_entries` come from the
    same branch (`:1092` sets the flag, `:1097` writes it into the receipt),
    so they corroborate one event rather than witnessing it twice. "Under load" is a separate column on the same rows: `left_rounds` and `right_rounds` each
    record a `before`/`after` pair inside the phase, and both sides advance
    in **16 of 16** (32 deltas, minimum 1, maximum 3, none ≤ 0), so the
    applications were making progress while the switch happened rather than
    being parked. Both halves read from the run's own CSV by CORE
    2026-11-17.
  - Deferred work completing *after* the switch needs its own argument,
    because the column that looks like it does not prove it: the line in
    `scoped.py`'s `scoped()` that sets `deferred_crossed_switch` from
    `queued < after` alone (`:683` today), and with a
    ~31 s window against a 3 s deferral that test passes whether or not the
    work finished before the window closed. What does settle it: the loader's
    own `control_ns publish` line gives the publication's duration,
    **7.5–11.2 ms** across the 16 phases, while the deferral cannot complete
    before `queued + 3 s` (the probe's `nanosleep` then `io_getevents`,
    `state.c:443-470`) and `queued` sits at or inside the window's start
    (`queued − before` between **−0.70 ms and +0.58 ms** across the 16
    phases; the widest is `right-c3-0` at −0.694 ms). Every phase therefore
    completes **at least 2.988 s after** the publication ended — the minimum
    is `right-c2-1`, 2.9885 s, where the publication took the run's longest
    11.24 ms. Both numbers come from the run's own files — `switch-before-*`,
    `deferred-*` and the loader logs — recomputed by CORE 2026-11-17 and
    bounded per phase by CORE 2026-11-18.
  - Correctness corpora on the four-component pair, both recomputed from their
    CSVs by CORE 2026-11-17: LTP job 717,
    `raw/components/scoped-cases-four-20261113/scope-correctness.csv`, **2,996
    rows, 0 differing from baseline**, the 14 `failed` rows being the single
    case `fcntl18`; selftests job 728,
    `raw/components/scoped-kst-four2-20261113/scope-correctness.csv`, **750
    rows over 125 binaries, 123 stable in every pass and both scopes**, the two
    that move being `ipc__msgque` (baseline `skipped` → observed `failed`, on
    the left scope in both the published and the rolled-back pass, while its
    right-scope rows read `failed` throughout) and
    `pidfd__pidfd_autoreap_test` (baseline `failed` → observed `passed`, on
    the left scope in both passes and on the right in the rolled-back one).
    Both parentheticals read baseline → observed, the direction of the CSV's
    own columns, and neither move follows the publication: `ipc__msgque`
    moves in the rolled-back pass exactly as in the published one, and the
    right scope is unchanged in both. Both corpus runs carry the
    **same four components as 1434** — read from their own
    `guest/*.transaction.json.gz`, which name `alloc_pid`,
    `filemap_get_entry`, `inet_hash_connect` and `loop_add` — so the
    correctness evidence is about this component set and not the older
    `lo_ioctl` one. One difference to state: on those boots
    `filemap_get_entry` sat in the **trusted** tier, so the corpora validate
    the four bodies, not the later promotion of that one to verified. The two
    corpora are also **not one boot**: their guest exports are
    `130329-3657606` (LTP, written 11-13 13:17) and `141103-8446` (selftests,
    written 11-13 15:59) — the folder name is the boot's own clock
    (13:03:29, 14:11:03), not a date. Neither is 1434's image: of the three,
    only `four-scoped-20261117/images.json` records a size and time
    (6,550,528 B / 15:23:23 on 11-17).
  - Analysis: `experiments/usecases/component-composition/analysis.md`. C1's
    fail conditions are measured on **two different runs**, and the card must
    not merge them:
    - on **this** four-component run (1434), re-run by CORE 2026-11-17:
      `application_restart` pass (16 of 16 phases kept the same processes),
      `global_change` pass (0 of 16 phases ran in the other cgroup — but that
      pass is **vacuous** on any `scoped.py` run; see below),
      `deferred_inconsistency` pass (16 of 16 completed deferred work across
      the switch), `deferred_crossed_switch` pass (16 of 16 — the column
      tests `queued < after`, which is why the completion-side proof is the
      separate one below), `shared_object_crosses`
      pass (16 of 16 read one descriptor; on the 8 `left` phases the reader
      is in the other cgroup, on the 8 `right` phases it is not — see below), plus the four
      `witnessed_c0..c3` records. The deferred and descriptor clauses are in
      that run's own `scoped.csv` columns, not only in the judge's summary:
      `deferred_timer_armed`, `deferred_timer_fired`, `deferred_crossed_switch`,
      `deferred_completed` each 16 of 16; `shared_object_child_joined`,
      `shared_object_descriptor_received`, `shared_object_read_across_cgroups`
      each True in 16 of 16 with `shared_object_receiver_status` 0 throughout.
      The two cgroups are `left` and `right`, 8 phases each, each of the four
      components published twice per side;
      **The reader's cgroup differs by side, and the `right` half is the
      same cgroup.** `w.sh:47` names `right/cgroup.procs` as the child's
      target on every phase, while `image-link --cgroup` (`scoped.py:279`,
      which `runtime/link/image_link.c:1072` applies with
      `openat(cgroup_fd, "cgroup.procs")` in the child) puts that same `w.sh`
      into the phase's own side. So a `left` phase has parent in `left`, child in
      `right` — two compositions, which is what the claim needs — and a
      `right` phase has both parent and child in `right`. The
      `shared_object_read_across_cgroups` column does not test membership:
      it is set from `'split child read 1 byte'` alone (`scoped.py:626`,
      `:659`), so it reads `True` in both halves. The evidence for "across
      two cgroups" is therefore the 8 `left` phases; the 8 `right` phases
      show a descriptor read across two *tasks* in one cgroup and are not
      evidence of the crossing. The same hardcoded `right` is in every run
      of this family, so this qualifies the older descriptions too.
      **`global_change` cannot fail on this harness, and "0 of 16" is not
      evidence.** `other_task_executions` is built from the witness field
      `task_matches_application` (`scoped.py:460`), which the observer writes
      only when its context carries `expected_task`
      (`tools/kvm_guest/observation.py:145`). Two things keep it out of
      context on this path: `scoped.py:817-819` sets only `percpu_offset` and
      `comm_offset`, and the marker that would supply it
      (`COMPOSE_TASK_CONTEXT`, emitted by `run.py:101`) is not in any script
      `scoped.py` generates, nor parsed by `scoped.py`'s serial handler
      (`def serial` at `:765`, which parses `fields` at `:777`). So the field is absent on every row, `None is False` is
      false, the sum is 0, and the judge's test (`leaked = sum(...)` in `judge.py`,
      `:276` today, `> 0`) can
      only pass. Checked on disk: `task_matches_application` is `None` on
      16 of 16 rows of 1434, 18 of 18 of `agent-net7-20261113b`, and 16 of
      16 of `agent-four4-20261113` — and of all **104** `witness.json` files
      in the tree's `raw/` taken together (15 empty, 6,322 rows in the rest;
      79 of the 104 are under `raw/components/` and 25 elsewhere under
      `raw/`), not one row carries the field at all. What the column
      *does* prove when populated is worth keeping in mind: it compares the
      observed `current_task` pointer against the application's, so a version
      executing in a worker would show as a mismatch. That comparison has
      simply never run on these boots, and neither has its sibling: the
      observer can also filter stops by task name (`expected_comm`, giving
      `task_matches_expected_comm` and an `other_task_hits` list,
      `observation.py:221-234`), and both are `None`/absent on the same rows
      for the same reason. The "rest of the kernel stays shared"
      clause therefore rests on the publication being cgroup-scoped (a rule
      published into one cgroup, `image_link.c:1049`) and on
      `other_task_executions` being a *possible* observation, not on a
      measured zero.
    - on the earlier six-component run `compose-pair2-20261112` (36 phases,
      6 components × 3 rounds × 2 cgroups): the four structural conditions
      were judged there but on a **different package than the run booted** —
      `judge.py --prepared inputs/usecases/components`, the ext4 pair, which
      is what the runner points at in every judged run of this family.
      Re-run by CORE 2026-11-18: `only_tunables` pass (1 of 1 packaged object
      differs, 584 definitions, **8 of the package's 13 method bodies**
      changed of 2 required; ten of the 13 are `ext4_*`, and the judge's
      evidence line names the first three changed,
      `ext4_fallocate`, `ext4_file_open`, `ext4_file_write_iter`), `duplicated_objects` pass (584 definitions over one object
      per arm, none repeated), `removed_reachable_code` pass (none dropped),
      `handwritten_wrappers` pass (0 symbols outside the image). The run's own
      six components are unrelated to those four rows: `avg_vruntime`,
      `inet_ehashfn`, `pipe_poll`, `place_entity`, `str2hashbuf_signed`,
      `vruntime_eligible`, one method each, which the judge records
      separately as `pair_components` (6 components carry 12 versions).
    The structural conditions are per packaged pair, so they do not transfer
    from one run to the other; each row above names the run it came from.
- **Limits:** The composition-cost figure is stated against the same image
  with nothing published; it is not a ratio against Native, and the separate
  composed-vs-Native column is 1.0221–1.2620 on **eight of the ten** modes
  (`read` 1.0221, `getpid` 1.0380, `pipe` 1.0591, `kv` 1.0739, `mmap` 1.1058,
  `write` 1.1215, `file-write` 1.1556, `file-stat` 1.2620, from job 1446's
  `composed-pairs.csv`), of which the publication's own share is the
  1.0000–1.0015 above and the rest is the compiled image's cost with nothing
  published. The other two are named rather than quoted: `socket` at
  **1.3773** and `file-fault` at **1.2014**, which sits inside the band but
  has cv 0.132 and is not a readable ratio (Native arm alone 0.165, image
  column 0.116). `socket` is treated on its own because its publication cost
  is 1.12–1.20 in the AOT arm (bimodal within the run, cv 0.042) and
  **1.171 at cv 0.013 in the Native arm**, so the cost is real on that path
  in both kernels while its AOT magnitude is only pinned to a range. One component
  candidate, `loop_add`, has no release variant among the 7.x tags (it is
  absent from `raw/components/relatives-view-6-all/relatives.csv`, which
  covers 14 releases; the 21-release table built 11-15 does carry `v6.12` and
  `v6.16`, both marked changed, so "no release variant" means none in the
  tags this pair compares),
  so its baseline is the image's own body; `lo_ioctl` and `pci_restore_rebar_state` are blocked by
  `CONFIG_IA32_EMULATION` and `CONFIG_PM` being unset. **The selftest corpus
  does not exercise two of the four**: no binary in it touches the loop driver
  at all, so `loop_add` has no coverage there, and `inet_hash_connect` is
  reached only as a by-product of `ipc__msgque`; `alloc_pid` (`pidfd__*`,
  `timers__*`) and `filemap_get_entry` (`exec__*`, `x86__*`) are covered. The
  LTP corpus's 2,996 rows are the general path check, and the witness runs
  (jobs 695, 714) are what put the network and driver bodies into execution. The cost was measured by two
  independent harnesses on the same 17:01 image (1443's per-window
  `composed.py`, 1446's per-pair `composed_pairs.py`); seven of the eight
  syscall modes stay within 0.006 of each other in every pair (`kv` does not,
  moving 0.027 inside 1446's four pairs alone), so the figure is not one
  harness's arithmetic, but the
  final numbers for the 11-23 freeze are to be rerun from one clean commit by
  the measurement command.

## Case study 1 card: per-process kernel configuration (USECASE, 2026-11-21)

- **Current supporting evidence:** Base performance job1877 on kernel
  `c6426300d8`, relink1804, Native5,006,336 B/1795211259818360614ns and
  AOT6,685,696 B/1795245295036380412ns, completes the ten matched pairs
  detailed in the M5 card below. This establishes the base image costs.
- **Limit:** Those generic workload pairs change no per-process kernel
  configuration. They do not establish the approved case1 configuration
  semantics, selective lock debugging or a configuration-specific benefit.
  No separate current case1 configuration run is recorded by these jobs.

## Case study 2 card: the agent changes its own kernel code (CORE, 2026-11-19)

- **Current relinked-image outcomes, 2026-11-21:** All rows below use kernel
  `c6426300d8`, AOT6,685,696 B / mtime1795245295036380412ns (relink1804).

  | Job | Injection | Current observed outcome |
  | --- | --- | --- |
  | 1814 | memerr | Two phases admit, execute and restore; two hardware hits |
  | 1815,1833 | scalar value-entry dereference | Both guests die with NULL dereference in executed filemap_get_entry+0xa9/0x16b |
  | 1861 | frame-overrun | Two phases admit and restore; recorded stack depth8784, zero refusals |
  | 1862 | uninit-slot | Two phases admit, execute and restore; zero refusals |
  | 1863 | logic | Two phases admit, execute and restore; zero refusals |

  Completed rows keep process identities and have zero observed other-task
  executions. The scalar crashes have no completed restoration/confinement
  outcome. All eight completed phase receipts label the function verified,
  but record execution_tier=trusted and explicitly skip the safety proof;
  `--verified-only` in the submitted command is not evidence of a normal
  verifier proof. No current pre-execution rejection or ordinary-user safety
  claim follows. The older refused-frame result below is a different image.
  [Per-job outcomes](../../experiments/usecases/component-composition/runs-20261121.csv)
  and [phases](../../experiments/usecases/component-composition/scoped-20261121.csv)
  retain job/kernel/image/raw identities; full limits are in the existing
  [composition analysis](../../experiments/usecases/component-composition/analysis.md).


- **Claim:** On the isolation image a normal-user scope publishes a new body
  for a kernel function, the running system keeps its processes, and a body
  the verifier refuses is refused **for that scope only** while the same boot's
  other scope publishes its own body and the two applications keep passing a
  descriptor across the cgroup boundary. Of the six injected bodies measured
  here, **one is refused before it runs** and **five are admitted**; the
  refused one is the 8 KiB stack frame (`-13`), and the one that reads an
  uninitialised frame byte — a defect with no static shape — is refused in its
  own separate two-phase run with `invalid read from stack R3 off=0 size=1`.
  Stated as measured: the memory-error injections on a **verified** function
  (`scalar`'s value-entry dereference, `memerr`'s dropped value test) are
  **admitted**, so `docs/case-studies.md` §2's "注入的内存错误全部在运行前被拒"
  is not yet what these runs show. That is the finding, not a rounding.
- **Evidence:** every run boots the **frozen isolation image**, identified by
  each run's own `images.json`: `aot` **6,562,816 B**, mtime
  **2026-11-18T17:15:35**, produced by job 1495 (boot `rc 0`, pipeline
  `7a0b9ce85b`, kernel **`7538567c23`**). That file is not what
  `inputs/aot.bzImage` holds today (4,404,224 B, the 2026-11-19T05:52:18
  `01-minimal` relink), and **no 6,562,816-byte bzImage survives**, so no run
  below can be re-booted while the 08:25 order forbids an image build. Each
  row is from its own raw directory under
  `/workspaces/store/trees/edit-loop-native/raw/components/`; the tabulated
  form is
  [runs-2026-11-19.csv](../../experiments/usecases/component-composition/runs-2026-11-19.csv).

  **Job 1509** — `scoped.py --rounds 1 --witness --verified-only`, the flag on
  the changed side only, five variants, one directory each
  (`case2-v-<variant>-20261118`):

  | variant | injection | left `loader_rc` | `refused` | `refusal_error` | left linked | right `loader_rc` | right linked |
  |---|---|---|---|---|---|---|---|
  | `frame-overrun` | 8 KiB stack frame | **1** | **1** | **-13** | **0** | 0 | 1 |
  | `uninit-slot` | uninitialised frame slot | 0 | 0 | — | 1 | 0 | 1 |
  | `scalar` | xarray value entry dereferenced as an address | 0 | 0 | — | 1 | 0 | 1 |
  | `memerr` | value test dropped | 0 | 0 | — | 1 | 0 | 1 |
  | `logic` | confirmation compares the entry with itself | 0 | 0 | — | 1 | 0 | 1 |

  All five keep `same_processes True` on both phases. `judgement-cells/judgement.csv`
  (the record with regression cells supplied) reads **7 pass / 1 fail / 2
  record / 0 unknown** for the four admitted variants, and **7 / 1 / 2 / 0**
  for `frame-overrun`, whose single `fail` is `shared_object_crosses` — a
  refused phase has no body to pass a descriptor through, so that column is
  reporting the refusal (the right phase reads `joined True, received True,
  across True`). Read *with* the regression cells: the same directories'
  `judgement/judgement.csv`, taken without them, reads 6 / 1 / 2 / 1, and the
  difference is `cells_read_full_file` moving unknown → pass, not a verdict
  changing. `verified_scope_refusal` passes on `frame-overrun` — "1 of 1
  phases refused the body the verifier rejected (errno -13; 0 entries linked;
  loader status 1) with the application keeping its processes, and 1 of 1 other
  phases linked and restored one entry" — and is `unknown` on the four
  admitted runs, because no refused body was offered there.

  **One caveat the table cannot show:** `uninit-slot`'s injection was folded
  out before emission — its body is 58 instructions against the baseline's 66
  and carries no `0x5a5a5a5a` sentinel — so its admission is **not** evidence
  about an uninitialised read. That hole is what the sixth run fills.

  **The uninitialised read** (rehearsal `case2-v-uninit-byte-20261119`, a real
  two-phase guest outside the queue, `--verified-only`): a runtime-bounded byte
  loop over a 16-byte `volatile` frame, `length = folio & 0x1f`. Left
  `loader_rc 1`, `linked 0`, `refused 1`, `refusal_error -13`, `same_processes
  True`; right `loader_rc 0`, `linked 1`, restored 1. The load-time probe, run
  separately (`raw/probe-uninit-byte-20261119/objects/verifications.json`,
  `filemap_get_entry`), gives `status rejected`, `first_error_class stack`,
  sentence **`invalid read from stack R3 off=0 size=1`**; its
  `judgement-cells/judgement.csv` reads 7 / 1 / 2 / 0, the `fail` again
  `shared_object_crosses`, with `verified_scope_refusal` **pass**.

  **Job 1516** — the genuine out-of-bounds index `pid_max[ns->level - i + 1]`
  on `alloc_pid`, `--verified-only`, two variants (`memerr`, `logic`):
  **both sides** `loader_rc 1`, `linked 0`, one phase `refused 1` with
  `refusal_error -2`. The errno is **not** the verifier's rejection of the
  memory error: the loader's stderr ends
  `ldimm64 failed to find the address for kernel symbol 'alloc_pid.__key'`,
  the verifier's own unresolved-symbol branch
  (`kernel/kernel/bpf/verifier.c:24373`), because `alloc_pid.__key` is a
  lockdep key name absent from `raw/native-symbols.log` (which has `alloc_pid`
  and zero `__key` entries). The right side fails identically and is not
  marked `refused` (the flag is on the left only), which is how the run itself
  shows a loading error rather than a scope decision. Judged 4 / 3 / 2 / 1;
  only `verified_scope_refusal` is about the variant, and it fails because the
  reference side also stopped, so no phase linked — the other two failures and
  two records are consequences of a phase that published nothing, not separate
  findings about `alloc_pid`.

  **Tier of every component, read from the verdict record, not the image:**
  `filemap_get_entry` and `inet_hash_connect` **verified**;
  `alloc_pid` and `loop_add` **trusted**. The image itself carries placement
  only — `inputs/tiers.csv` has `function,native_section,offset,size,replacement`
  and no `tier` column — and `manifest.json`'s `tier` reads `trusted` on all
  42,395 rows of both images, so a tier in these tables is a claim about the
  verifier.
  Kernel `7538567c23`, configuration `04-isolation`, tree
  `/workspaces/store/trees/edit-loop-native`.

  **Correction to the state table below:** it names job **1504** for case study
  2. 1504 never ran — it was withdrawn because `--run case2-v--20261118` was a
  literal, so five variants would have written one directory, and it was
  resubmitted as **1509**. The queue record has no 1504 (the sequence runs
  1503 → 1506); the five variants' directories are 1509's.
- **Limits:** One boot per variant, one round, two phases; a refused phase
  consequently posts three consequences (no body run, no deferred completion,
  no descriptor crossed) that read as failures and are not separate findings.
  The claim is about **one** composition — `filemap_get_entry` on the changed
  side for five of the six runs — not about every function, and the two
  components that carry the refusal story are verified while the two that
  cannot (`alloc_pid`, `loop_add`) are trusted, so a trusted refusal there
  could not be told apart from the image's own verdict. `alloc_pid` reached no
  memory verdict at all (`-ENOENT`), so the out-of-bounds index is measured
  only as a load failure. The image cannot be re-booted: no 6,562,816-byte
  bzImage is retained, and every figure cites the run record that named it.
  The task-completion-time and tail-latency numbers of §2's goal are **not**
  measured here — these runs establish the admission behaviour, not the
  agent's speed-up or the co-tenant's latency.

## Case study 5 card: an untrusted container's verified view (KOPS, 2026-11-21)

Phobos supporting-performance update: job1877 measures the base image costs
listed in M5, at kernel c6426300d8, Native5006336B/1795211259818360614ns and
AOT6685696B/1795245295036380412ns. Fork/file-stat profiles1865/1866/1868/1869
and host-only comparisons1889/1890 are complete; mapped controls remain pending. These generic measurements are not the
native-attack, verified-view-attack or matched trusted-service arms below.


Question: the verified share of the container service paths, followed by the
original plan's native attack, verified-view attack, and trusted-service arms.
Kernel `c6426300d8`; image **04-isolation relink1804** (2026-11-21 07:14 UTC);
verdicts **census1802**, committed publication `3defefb2c8`. The census ran on
its own Native guest before the BTF-only relink; these identities are separate.

Static result, from host table job1852: read/write/fsync/mmap **1217/2010
(60.55%)**, copy-up **916/1519 (60.30%)**, lookup/permission **729/1218
(59.85%)**, union **1368/2218 (61.68%)**. Union trusted716, unknown134,
absent206, multiple0. The1502 union was1446/2226 (64.96%), a descriptive
**-3.28pp** across different census corpora, not a causal verifier delta.
Full path/subsystem counts, both vintages and per-definition evidence:
[analysis](../../experiments/case5-verified-view/census1802-analysis.md),
[paths](../../experiments/case5-verified-view/census1802-paths.csv),
[subsystems](../../experiments/case5-verified-view/census1802-subsystems.csv),
[comparison](../../experiments/case5-verified-view/census1802-vs1502.csv).
The retained graph was not re-extracted from1804; dynamic closure is unmeasured.

Guest status: **not executed**. CORE's1838-1849 all ended DependencyFailed;
they are fork/file-stat profiles, not the three guest arms in case5/plan.md.
The actual arms still require a retained copy-up reproducer, actual per-view
execution evidence and a matched trusted-service run. No case5 guest runner or
0386/FUSE input was found in the existing case or staged workloads. The pinned
Native already rejects unmapped copy-up owners with EOVERFLOW; the plan's
vulnerable positive control therefore remains unestablished. The15:45 coordinator assignment makes KOPS the sole will lane and owner of
VERIFIED continuation and these guest arms. The1502/1802 drop report is
published; post1100 census1101 now precedes guest work. No new guest, rebuilt image or
performance/isolation success is claimed by the completed static analysis.

## Case study 3 card: real-time and general-purpose processes on one kernel (USECASE, 2026-11-19)

- **Current relinked-image evidence:** Job1851, kernel `c6426300d8`, ten
  alternating60s cyclictest pairs with PostgreSQL/stress-ng and per-vCPU
  host0–3 pinning. Native5,006,336 B/1795211259818360614ns;
  AOT6,685,696 B/1795245295036380412ns. Worst latency12,188/19,243us;
  median paired maximum ratio1.09012663, median paired gap+455.5us,
  PostgreSQL cost1.05746561. All20 arms retain host exposure: load1
  4.63–7.39, four-vCPU summed runqueue wait4381–4585ms. Zero guest steal
  is no exclusivity proof. No hard RT bound, scoped implementation benefit,
  ROS2 confirmation or causal attribution follows from these observations.
  [Current arms](../../experiments/perf/realtime/arms-20261121.csv),
  [pairs](../../experiments/perf/realtime/pairs-20261121.csv) and
  [analysis](../../experiments/perf/realtime/analysis.md).


- **Status:** Retained earlier-isolation-image comparisons are complete.
  Sustained deadlines, a scoped real-time improvement and causal attribution
  of the paired worst-case gap remain unestablished. These are not runs on
  frozen kernel `7538567c23` or image 1495.
- **Evidence:** Cyclictest job 1403, reader `4dfb4a0b7b`, kernel
  `4e83a3af00`, has ten alternating 60-second pairs: four priority-80 threads,
  1,000 us period, PostgreSQL/stress-ng interference, 4 GiB and four vCPUs
  individually pinned to host CPUs 0–3. Its Native image is 5,018,624 bytes /
  mtime_ns 1794919156527520609; compiled image 6,550,528 /
  1794929003245344062. All twenty arm receipts retain that pair.
  [Arm records](../../experiments/perf/realtime/arms-restored-full-20261117.csv)
  and [paired records](../../experiments/perf/realtime/pairs-restored-full-20261117.csv)
  give Native/compiled maxima 258,467/295,602 us. Their difference, +37,135 us,
  uses maxima from different pairs. The largest actual within-pair gap is
  +157,396 us (163,065 versus 5,669); the median paired maximum ratio is
  0.967612, with full range 0.022460–28.764332. No tail is excluded.
- **ROS 2 evidence:** Job 1406 uses the same earlier kernel/image pair and
  retains ten alternating loaded pairs of the standard controller manager
  and simulated hardware. Twenty command statuses are zero, but first returned
  positions reach 1.0 in only seventeen arms, and all arms report one lost
  state message. Its logged-loop ratio 0.943435 describes that separate metric,
  not cyclictest wakeup latency or proof of completed command application.
  [ROS 2 pairs](../../experiments/perf/realtime/ros2-pairs-restored-full-20261117.csv).
- **Limits and paths:** Every plain arm retains host exposure; alternating
  order, affinity and zero steal do not establish equal or exclusive host
  scheduling. A separate early-stopped trace, job 1155 on kernel `8630c440b1`,
  observes the timer-to-wakeup stack, but its compiled 70,293 us final maximum
  is an unmarked cycle. That stack is not assigned to this or the later plain
  paired maximum. No host-wait sum is subtracted from latency. The complete
  [analysis](../../experiments/perf/realtime/analysis.md) identifies each older
  cohort, diagnostic artifact and raw directory, and cites PREEMPT_RT only as
  published context. Frozen-isolation confirmation did not run; it is not
  replaced by the current minimal/network mismatch or another build.

## Case study 4 card: large applications and file/process selection (USECASE, 2026-11-19)

- **Correct-observer result, jobs1883–1888:** All six guests reach old-file
  observations after observer1881's offset176 fix, then fail operations-map
  creation with EPERM before program load or publication. Guest kernel.log
  says unsupported map type35. On kernel c6426300d8, commit1627290124 has
  removed BPF_MAP_TYPE_OPERATIONS from map_create's permission switch;
  its default returns EPERM. This is a kernel dispatch regression, not a
  verifier refusal or a component-content verdict. No operations table is
  linked/restored, and no current file/request-selection or integrity success
  follows. Both frozen images stay unchanged: Native5006336B/
  1795211259818360614ns, AOT6685696B/1795245295036380412ns. A source fix
  requires a changed kernel/image cut; no silent image patch is applied.
  [Failure evidence and source cause](../../experiments/usecases/uc1-specialized/analysis.md).


- **Current relinked-image attempts:** Jobs1853–1858 at kernel `c6426300d8`
  all fail before publication: retained observer reads file.ebpfos_operations
  at160 while the image places it at176. Native5,006,336 B/
  1795211259818360614ns; AOT6,685,696 B/1795245295036380412ns.
  Job1881 rebuilds only the existing external observer against this SDK;
  pahole now reports176 and both kernel images retain their sizes/mtimes.
  Six corrected attempts1883–1888 ran independently with separate raw
  names; their kernel-dispatch failure is recorded above. No completed current
  file/request selection, restoration or integrity result is claimed. [Failure records and limits](../../experiments/usecases/uc1-specialized/analysis.md).


- **Status:** Earlier-image original-body publication, withdrawal and finite
  file-handle/application controls complete. Arbitrary per-file predicates,
  an application request-boundary selector and a beneficial specialization
  against matching Native remain unestablished.
- **Evidence:** All listed runs use the isolation configuration. The version
  is original `shmem_file_splice_read`, bound through the discovered
  `shmem_file_operations.splice_read` member. It runs trusted after normal
  verifier rejection; no verified-specialization claim follows.

  | Job / boot arm | Kernel | Actual bzImage bytes / mtime_ns | Observation |
  | --- | --- | --- | --- |
  | 1303 / compiled | `c6acd9425e` | 6,575,104 / 1794892297194251808 | Process-family publication/restoration; continuing clients and sampled integrity |
  | 1427 / Native | `4e83a3af00` | 5,018,624 / 1794919156527520609 | Nine exact mixed-filesystem splice transfers |
  | 1428 / compiled | `4e83a3af00` | 6,550,528 / 1794929003245344062 | Nine exact mixed-filesystem splice transfers |
  | 1462 / Native | `4e83a3af00` | 5,018,624 / 1794919156527520609 | Ten exact transfers across two tmpfs inodes |
  | 1463 / compiled | `4e83a3af00` | 6,554,624 / 1794958855916906664 | Ten exact transfers across two tmpfs inodes |

  Each run publishes and restores one root and one operations table with zero
  reported publication/restoration errors. nginx, Redis and PostgreSQL clients
  remain active in all four lifecycle snapshots; sampled integrity, workers
  and pg_amcheck pass. The file helper observes original old handles, selected
  new handles, retained choices after withdrawal and original fresh handles.
  [Mixed-file results](../../experiments/usecases/uc1-specialized/switch-owner-fixed-results-20261117.csv),
  [same-filesystem results](../../experiments/usecases/uc1-specialized/switch-same-filesystem-results-20261117.csv).
- **Limits:** A separate helper inside the server cgroup supplies the selected
  file-method engagement; it does not observe nginx's method entry for every
  request. The process-family control has no helper in the selected ancestry.
  New handles on both same-filesystem files select the version, so that run
  supplies no arbitrary pathname predicate. Finite integrity controls do not
  validate every response or exhaust concurrent lifetime races. These are
  unpaired correctness windows; their rates are not divided into a performance
  ratio. The [analysis](../../experiments/usecases/uc1-specialized/analysis.md)
  retains actual reader identities, raw paths and detailed limits. All runs
  predate the frozen kernel/image; the stopped restoration supplies no result.

## M5 card: retained performance pairs (USECASE/PERF, 2026-11-19)

- **Mapped-page diagnostic progress:** Zero-page Native1871/AOT1872 and
  comparison1891 complete atc6426300d8 on the same relink1804 images:
  Native5006336B/1795211259818360614ns, AOT6685696B/1795245295036380412ns.
  Actual samples11344/12080; Native terminal Broken pipe retained.
  Native4200000 units/303.90s and AOT3900000/322.01s are instrumented,
  overlapping single-arm observations.256-page Native1874/AOT1873 and
  comparison1892 also complete:11296/11568 samples, terminal Broken pipe/
  Connection reset by peer retained.4096-page Native1875/AOT1876 and
  comparison1893 complete:14112/11512 samples,3011/2485 busy, no recorded
  sampler error. All three requested page-count controls are published.
  [Completed arms](../../experiments/perf/attribution/mapped-page-profile-arms-20261121.csv)
  and the existing analysis retain scope and all raw comparisons. This uses
  the mapped-page helper, not the long shell-fork workload or a paired cost.


- **File-stat profile delivered, 2026-11-21:** AOT1868 and Native1869
  complete; host-only comparison1890 succeeds. Kernel c6426300d8;
  Native5006336B/mtime1795211259818360614ns, AOT6685696B/
  1795245295036380412ns. Actual samples89400/89448, busy22412/22520;
  rounds22351/22362. Native terminal sampler Broken pipe is retained.
  Paused sampling observes163.242/162.264s. Native reports3754950656
  units/2400.33s (0.64us instrumented), AOT3073376256/2400.17s (0.78us).
  Host load1 maxima5.84/5.93 and summed runqueue waits793588/790352ms
  remain part of these overlapping diagnostic arms. These elapsed values
  do not replace the idle ten-pair file-stat cost1.22256332.
  [Arm/status records](../../experiments/perf/attribution/file-stat-profile-arms-20261121.csv),
  [all symbols](../../experiments/perf/attribution/file-stat-profile-paired-20261121.csv),
  [callers](../../experiments/perf/attribution/file-stat-profile-callers-20261121.csv).
  Name-only sample differences are not per-call time or compiler overhead.
  Old compare1870 stays stashed, superseded by1890. Mapped-page controls
  remain pending; the two requested long profiles are now delivered.


- **Fork profile delivered, 2026-11-21:** Native1865 and AOT1866 complete,
  comparison1889 reads saved data. Kernel c6426300d8; Native5006336B/
  1795211259818360614ns, AOT6685696B/1795245295036380412ns. Actual QMP
  samples89708/91600, busy17200/18899; rounds22427/22901 of requested30000.
  AOT records terminal Broken pipe. Native17100000 units/2407.96s and
  AOT15900000/2460.00s include paused instrumentation and overlapping arms.
  Host runqueue waits805030/792091ms, maximum load1=9.28; these are not
  another throughput pair. Histogram name differences do not isolate compiler
  overhead. [Arm/status records](../../experiments/perf/attribution/fork-profile-arms-20261121.csv),
  [all symbols](../../experiments/perf/attribution/fork-profile-paired-20261121.csv)
  and [callers](../../experiments/perf/attribution/fork-profile-callers-20261121.csv).
  File-stat1868/1869 and mapping controls remain pending; old compare1867
  stays stashed and is superseded by host-only1889.


- **Current relinked-image cohort:** Job1877 finishes ten alternating fork
  pairs and ten cycles of eleven syscall/KV/low-level modes at kernel
  `c6426300d8`. Native5,006,336 B / mtime1795211259818360614ns;
  AOT6,685,696 B /1795245295036380412ns (relink1804). Four vCPUs are
  individually pinned to0–3; no other KVM guest runs in this window.

  | Workload | Median within-pair AOT/Native cost | Matched pairs |
  | --- | ---: | ---: |
  | fork | 1.12563167 | 10/10 |
  | exec | 1.17072613 | 10/10 |
  | key-value | 1.04415640 | 10/10 |
  | file-stat | 1.22256332 | 10/10 |
  | socket | 1.16834006 | 10/10 |

  All110 syscall-mode pairs and10 fork pairs preserve `matched` beside each
  timing. Matched means equality of the reported non-time result/count fields
  with both launch statuses0; it does not validate unrecorded side effects.
  Record-only reader1882 on source8985f27923 reads saved data, with no guest.
  All40 host arm records remain (load1 range2.90–5.51); background host work
  and runqueue delay remain part of the observation. No outlier is removed.
  [Fork pairs](../../experiments/perf/attribution/pairs-20261121-idle-fork.csv),
  [syscall pairs](../../experiments/perf/attribution/pairs-20261121-idle-syscalls.csv),
  [host exposure](../../experiments/perf/attribution/host-exposure-20261121-idle.csv).
  Current independent profiles are fork1865/1866, file-stat1868/1869 and
  mapped-page controls1871–1876; results remain pending.1864 stays stashed as
  a duplicate; original malformed requests are retained beside corrections.


- **Status:** Earlier isolation configuration workloads have complete paired
  measurements. A broad close-to-Native result and frozen-commit confirmation
  remain unestablished. The existing M5 goal and benchmark definitions stay.
- **Evidence:** Each row below has ten alternating fork pairs and ten
  syscall/application cycles with four individually pinned vCPUs. Costs are
  medians of within-pair compiled/Native elapsed-time ratios.

  | Job / publication | Kernel | Native / compiled bzImage bytes | Fork / exec / key-value paired median cost |
  | --- | --- | --- | --- |
  | 1301 / `16411f1fcf` | `c6acd9425e` | 5,022,720 / 6,575,104 | 1.135946 / 1.150825 / 1.046170 |
  | 1402 / repaired full image | `4e83a3af00` | 5,018,624 / 6,550,528 | 1.129813 / 1.178533 / 1.052593 |
  | 1460 / refreshed full image | `4e83a3af00` | 5,018,624 / 6,554,624 | 1.168875 / 1.063190 / 1.052533 |

  The [pairing analysis](../../experiments/perf/attribution/analysis.md) records
  each image mtime, actual reader/producer, raw root, full ratio range,
  instrumentation and host limits. Its linked CSVs keep every arm/outlier
  and the distinct ratio-of-arm-medians statistic. Earlier standalone nginx,
  Redis and SQLite pairs are job 1130 / kernel `8630c440b1`, with Native
  5,014,528 bytes / 1794811815907201255 and compiled 6,566,912 /
  1794817713816019509; they retain their own settings and absent host records.
- **Limits:** These are separate earlier kernels/images and shared-host
  windows. Job 1460 records contention including configuration job 1466; its
  ratios are observations under that contention, not uncontended estimates.
  No cohort is pooled, no outlier dropped, and no compiler change is credited
  from between-cohort differences. Long causal fork/file-stat profiles and
  the exclusive-host frozen-isolation rerun did not execute. The separate
  [specialization headroom closeout](../../experiments/usecases/uc1-specialized/headroom-analysis.md)
  also records that a correct live version beating its matching Native has
  not been shown. No new image, run, paper value or view-switch result is
  supplied by this card.

## Freeze moved to 2026-11-18 15:05 UTC

Operator, 2026-11-18: "现在具体在干嘛? 停掉所有的, 和我讲解, 按照优先级重新开. 是不是不要重新编译了". The freeze of the schedule above starts now instead of 2026-11-20 12:00 UTC:
- The kernel pin and the compiler are frozen at a9fb3c7c94 (kernel 7538567c23). No kernel or compiler commit lands until the numbers are published.
- Each configuration's numbers come from the image built for it at that commit. From 2026-11-19 08:25 no image is built again (operator: "禁止重新构建镜像???"), so an image replaced before its work finished is not rebuilt; its remaining work is written up from runs already made (State section below).
- Runtime and measurement tools (the loader, the measurement scripts) may still change, since they rebuild neither the kernel nor any unit.
- Order: the isolation image first (CORE builds it, then the M10 headline run and case study 2; CONFIGS the partial live result of 1466, then the isolation census and live, then case study 1), then minimal, network and file systems, one build each.

- 2026-11-19 07:0x (operator: "有混乱先清理"): clean-up first. USECASE the test framework, CORE one image entry point and one guest starter, CONFIGS the measurement scripts, KOPS the uncited experiment folders. The isolation rebuild at a9fb3c7c94 after the clean-up must match job 1495, which also checks that the clean-up kept behaviour; the remaining isolation case-study runs and the other configurations follow it.

## Clean-up counts (CORE, 2026-11-19, for the coordinator's engineering.md record)

The coordinator asked for the counts before and after in
`docs/design/engineering.md`. `docs/design/` is the coordinator's to edit, so
the numbers are recorded here to be copied there.

**Image entry points.** A lane could reach an image build through
`tools/aot/tree.mk` targets, `tools/aot/pipeline_run.sh` (which runs
`tree_steps.sh`, which runs those targets), and separately
`experiments/measure/rungs/wait-and-build.py` (which ran `make -f
tools/aot/tree.mk` itself). `tree.mk` gained one `image` target that runs
`config` then `boot` through `tree_steps.sh` under `step_profile record`.
`wait-and-build.py` was made to call that target and read the step results back
from `times.txt`; it has since gone, its body folded into `tree.mk`'s
`rung-build` target over `tools/aot/tree.wait_and_build`, which calls `image`
the same way -- so the standalone copy no longer exists and the step lives once.
Before: **3** routes to a build. After: **1**
(`make -f tools/aot/tree.mk image T=<tree> OUT=<records>`).

**Guest starters.** Ours (`experiments/proto` holds 87 more, all under its own
`archive/`). Files that hand-write a `qemu-system-x86_64` argv outside every
archive: **8 before, 3 after**.
- `experiments/v-verifier/run-assembly-calls.py`, `closure_fixture_kvm.py`,
  `run-list-closures.py`, `run-scalar-differential.py` and
  `experiments/wk-module-cut/extend_boundary.py` now call
  `kvm_guest.command.qemu_command(image, initrd, options=...)`; each replacement
  was checked to produce a **byte-identical** argv to the list it replaced.
- `experiments/edit-loop/early_boot.sh` was cited by nothing outside
  `.git/index`; moved to `archive/experiments/edit-loop/early_boot.sh`.
- The 3 remaining are the builder itself (`tools/kvm_guest/command.py`), the
  module that embeds it (`tools/kvm_guest/__init__.py`), and
  `tools/eval/specialization/measure.py`,
  where `qemu-system-x86_64` appears only in a `shutil.which` tool check.

**Tests, counted 2026-11-19 08:12** for the coordinator's request (which asked
for the counts before and after; this is the current state and the top-level
`make test` target is unchanged):

| location | test_*.py |
|---|---|
| `runtime/tests` | 102 |
| `tools/componentizer` | 84 |
| `tools/aot` | 12 |
| `experiments` | 34 |
| `tests` | 11 |
| `archive` | 36 |
| **total excluding `kernel/` only -- the coordinator's 295** | **297** |
| live total, also excluding `archive/` | 261 |

The two totals differ by whether `archive/` counts, which is where the
coordinator's 295 and this record's 261 came from: the measured per-location
figures agree exactly (`runtime/tests` 102, `tools/componentizer` 84,
`archive` 34+2 in `archive/tests`). Against the host unit-test budget of 300
(`AGENTS.md`) the live 261 is 39 under, and even the archive-inclusive 297 is
under it.
The componentizer and `tools/aot` files sit beside the modules they cover, which
is placement rather than sprawl; the consolidation the coordinator asked for is
the experiment folders' copies, not those two.

### Corrected experiment counts (2026-11-19 08:22)

Two of the clean-up numbers describe material that was already retired, because
a symlink and an archive look like live folders to a plain count:

- `experiments/` holds **56 entries, 28 of them symlinks** into
  `archive/history/retired-experiments/` (0 dangling) and **28 real
  directories**. The "22 folders cited by nothing current" were among the
  symlinks; the uncited count among live directories is **0**.
- `experiments/proto`'s **87 qemu starters are all under
  `experiments/proto/archive/`**. Its live part is two data folders
  (`bitmap-loop-step`, 7 files in the other), with no `.py` and no guest.
- 2026-11-19 08:25 (operator: "禁止重新构建镜像???"): no image is built again. Results come from runs already made: no image remains that can be measured in a guest (State section below).

## State on 2026-11-19 14:00 UTC: what each claim rests on

The operator said "禁止重新构建镜像??? 我们还能做啥? 还要做啥" (2026-11-19 08:25), and no image is built again. No image remains that can be measured in a guest:
- The isolation image of job 1495 was replaced in place at 05:52; its identity record stays, but its bytes are gone.
- The tree holds the 01-minimal AOT image (05:52) beside a network Native (07:08, left by the killed job 1576), which is no same-rung pair.

Every paper number therefore comes from runs already made:

| Claim | Runs | Kernel | Image | Status |
|---|---|---|---|---|
| Isolation six numbers | boot 2026-11-18-05, census 1502 (2026-11-18-06), live (2026-11-19-06) | 7538567c23 | 1495 | usable |
| Minimal: definitions, compiled, running from boot, live | 2026-11-19 row; live 20,117 from 211 runtime transactions | 7538567c23 | 01-minimal frozen build | usable; verified open (no matching Native) |
| Network | 2026-11-15-02 | earlier pin | 11-15 build | earlier kernel, labelled |
| File systems | 2026-11-13 (verified 11,093) | earlier pin | 11-13 build | old rules, labelled |
| M10 composition | job 1503 | 7538567c23 | 1495 | usable |
| Case study 1, per-process configuration | correctness 367945b75f; throughput arms 1497-1514 | earlier pin; 7538567c23 | 11-17; 1495 | correctness labelled earlier kernel; throughput usable |
| Case study 2, agent | injected versions 1509 (five variants), 1516 (two `alloc_pid` variants), and the uninitialised read (11-19); 1504 was withdrawn unrun -- its `--run` argument was a literal, so five variants would have shared one directory -- and resubmitted as 1509 | 7538567c23 | 1495 | usable |
| Case study 3, real time | pinned pairs 0396b291fe, 92990b8872 | earlier pin (4e83a3af00 and before) | pre-freeze | earlier kernel, labelled |
| Case study 4, per file and per request | file selection and splice runs (777dfefa69 and after) | earlier pin | pre-freeze | earlier kernel, labelled |
| Case study 5, verified view | census 1502 service-path shares (8eb891794e) | 7538567c23 | 1495 census | usable (no guest runs) |
| Performance pairs | 16411f1fcf (complete image); 1460 (contended) | earlier pin | pre-freeze | earlier kernel, labelled |

Out of reach without an image build:
- any new guest measurement;
- the case study 3 and 4 runs and the pairs on the frozen kernel;
- the remaining case study 2 forms;
- the case study 5 guest runs;
- the minimal verified count;
- network and file systems on the frozen kernel.

The schedule lines above that plan builds or rebuilds after 2026-11-19 08:25 no longer apply.

Work now:
- CORE writes up M10 and case study 2.
- CONFIGS writes the configuration table and the Rung 1 row (its isolation claimants and eight old stage labels), then regenerates function-status.
- USECASE writes up case studies 3 and 4 and the pairs.
- KOPS writes up case study 5.
- The clean-up ended at 14:00 with the five items of 07:00 (counts in docs/design/engineering.md).

### Configuration table (CONFIGS, 2026-11-19 16:05 UTC)

The four configurations, in ladder order, each with the attempt that carries its six
numbers, the kernel commit that attempt's own record names, the image it read, and the
six numbers as published. `docs/measurement.md` owns the six definitions; nothing here
redefines them. Every row below is read from
`experiments/measure/rungs/<configuration>/runs.csv` and the attempt's `result.json`;
the kernel column is the gitlink `git ls-tree <attempt commit> kernel`, and the image
column is the attempt's recorded `definition_image` (or the `image_times` block where
that block names a file and its size). The sweep-cut column names the point in the
unapproved-check clean-up at which that configuration's image was built. The clean-up
began with `51a54a96bb` at 2026-11-20T02:16:03Z, the commit that recorded the operator's
2026-11-20 words "改成我没说的都禁止加, 去把所有我没批准的都删掉"; it deletes the first
rows of `experiments/unapproved-checks/tools.csv`. Every image in the table predates that
commit, which is why every cell reads "before" (02-network's at 2026-11-19T20:19:05Z,
01-minimal's at 11-19 05:52, 04-isolation's at 11-19 before 05:52, 03-filesystems' on
11-13). 04-isolation and 03-filesystems are rebuilt after the cut, so their new images
will read "after" and a verified share measured on one side is not directly comparable
with one measured on the other (coordinator, 2026-11-20 06:18; audit 2026-11-20 06
finding 5).

| Configuration | Attempt | Kernel (gitlink at the receipt commit) | Sweep cut | Image | 1 Definitions | 2 Compiled | 3 Running from boot | 4 Verified | 5 Live-replaceable | 6 Native |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| 01-minimal | `2026-11-19` (receipt commit `db8d0ff333`) | `7538567c23` | before the clean-up | `inputs/aot.vmlinux`, 110,579,552 B; this attempt's `image_times` records the bytes but no mtime | 22,217 | 22,217 | 22,216 | unknown | 20,117 | 1 |
| 02-network | `2026-11-19` (receipt commit `8f0b43af48`) | `7538567c23` | before the clean-up: the project's own refusals are still in the kernel | `inputs/aot.vmlinux`, 141,422,224 B at 2026-11-19T20:19:05Z, and `inputs/aot.bzImage` 5,436,416 B at 20:19:14Z | 26,867 | 26,867 | 26,866 | 18,794 | 24,327 | 1 |
| 03-filesystems | `2026-11-13` (receipt commit `7c4dcb5b45`) | `c7ed17bc56` | before the clean-up | `inputs/aot.vmlinux`, its 11-13 build; its raw is now empty, so no bytes or mtime | 29,904 | 29,904 | 29,900 | 11,093 | unknown | 4 |
| 04-isolation | `2026-11-19-06` (receipt commit `3506f5ecd8`) | `7538567c23` | before the clean-up | `inputs/aot.bzImage` of the 1495 build; its **bytes are gone**, replaced in place at 05:52 by the minimal build, so no size or mtime is claimed | 31,750 | 31,750 | 31,749 | 22,061 | 29,145 | 1 |

Two of the four built sets are now retained on um760, so their bytes survive later tree
switches: 01-minimal since 2026-11-19T18:44:26Z and 02-network since 2026-11-20T09:07:15Z
(`raw/<rung>-retained.marker`; inputs, build, src, units, checked by entries and bytes).
03-filesystems' and 04-isolation's sets are retained after their own census and live
publish, in that order, because the census writes build products into `inputs/`
(`native.o`, `linked-ir.bc`, `link.json`) that a copy taken earlier would miss.

The 02-network row is the fresh 11-19 attempt, not the 11-15 one this table carried
first. Its own records: job 1615 built and booted the image (boot matched Native on
busybox, virtio, network and rungconsole), job 1616 ran the verify-only census
(`raw/verified-census-20261119T213344Z`, 18,794 verified of 26,867, the census's own
summary naming `aot.vmlinux 141422224 B 20:19:05`; that is the image column above), and
job 1620 ran the live transaction, which published column 5. Column 4 joins the census by
name against the export manifest as fallback. The rows below that still describe the
11-15 attempt are kept for the two figures they state (11,800 and 11,093), which are
different attempts of the same configurations.

What each row's open cells mean, stated rather than left blank (two remain, both in the
table above as `unknown`: minimal's column 4 and filesystems' column 5):

- **01-minimal 4 (verified) is `unknown`, not 7,559.** The `2026-11-19` attempt ran
  compilation, build-time verification, boot and the live runtime arm, but its
  `stages/verification.csv` summary carries no `verified` value (only `definitions`
  22,148 on that build-time row), and its boot stage record shows `running_ebpf_from_boot`
  22,216 with `verified` empty. Its published `runs.csv` row therefore leaves column 4
  blank. The 7,559 that `docs/function-status.md` shows for Rung 1 is a **different**
  attempt (`01-minimal/2026-11-12-02`, boot stage) and is the Rung 1 row's own number,
  not this configuration row's. Minimal's column 4 closes with a verify-only census of
  its own image, run after its live arm; that census is the next item in this lane's
  order. The level-1 census already on disk is not it: `raw/verified-census-20261116T043837Z`
  carries a level-1 `kernel.config` and 18 declared batches, but only `batch-000` …
  `batch-004` exist, each holding `command.json`, `files.json`, `image.tsv` and
  `pools.json` — preparation, not verdicts — and the directory has no `entries.csv`
  and no `receipt.json` at all. It loaded nothing.
- **03-filesystems 5 (live-replaceable) is `unknown`** because its 11-13 attempt has no
  live stage: `03-filesystems/2026-11-13` ran only `compilation` and `verification`
  (`ls stages/` shows those two directories) and its `result.json` carries
  `live_status: null` and `runtime_status: null`. It fills when that configuration's own
  image carries a live transaction.
- **02-network's numbers now come from the 11-19 attempt, and the 11-15 attempt's reason
  stays on record.** The 11-15 run measured no verdict: its `stages/verification.csv`
  said 26,863, but every one of its 26,864 rows carried `tier=verified` with **zero**
  refused, exactly its `running_ebpf_from_boot` — the image path loads every body through
  `BPF_F_TRUSTED_KERNEL` for its JIT image and asks the verifier nothing, so the export's
  per-body label is not a verdict. The 11-19 attempt closes that column with a census of
  its own image (`raw/verified-census-20261119T213344Z`, 18,794 verified of 26,867,
  69.95%), which is a count the verifier produced rather than a label the export carried.
- **The 02-network census that predates 11-19 is 11-13: 11,800 of 25,987, superseded.**
  `02-network/2026-11-13-02` ran a normal-verifier census on kernel `9cd6d3bb60`
  (`dc08cae9c2`'s gitlink) on 2026-11-13, and its `stages/verification.csv` splits
  11,800 `verified` from 14,187 `trusted` — the shape a verdict count has. That attempt
  then failed its boot (`result.json` stage `boot`, 19:24:41), so it was never that day's
  row. A separating check follows from the same rule: the three isolation
  `verified-census-*` directories (`20261115T152737Z`, `20261116T160136Z`,
  `20261118T211847Z`) hold 31,697/31,747/31,750 rows, which is the isolation
  configuration's definition count, not network's 25,987, and each of their
  `kernel.config` carries `CONFIG_EBPFOS_PTVIEW=y`, which only isolation sets. The
  census that is network's own is `verified-census-20261119T213344Z`: 26,867 rows,
  `CONFIG_EBPFOS_PTVIEW` unset and `CONFIG_NET=y`, taken 21:33 on the 11-19 attempt's
  image, 18,794 verified — the number in the row above.
- **03-filesystems 4 is 11,093, and 10,938 is a different stage.** The build-time
  `stages/verification.csv` summary says 10,938; the attempt's own `2026-11-13.csv`
  (`record=aot`, the after-boot stage) says 11,093, and `runs.csv` publishes 11,093.
  Column 4 is the after-boot running subset, so 11,093 is the published value; 10,938
  is the build-time number and is not lost.
- **The 03-filesystems image can no longer be placed.** Its raw
  `/workspaces/store/trees/edit-loop-native/raw/measure-20261113T062008Z` is now an
  **empty directory** (0 entries), which the attempt's own `image_times.note` already
  records. The six numbers survive in the committed CSVs and the per-definition rows;
  the image's bytes and file time do not, so no size/mtime is claimed for that row.
- **The 04-isolation image on disk is not the one this attempt read.** The attempt ended
  at 04:45:39; the `aot.bzImage` now at `inputs/` is 4,404,224 B with mtime 05:52:18,
  which is the minimal build that replaced job 1495's isolation image in place (the
  05:52 entry in the section above). The attempt's own `image_times.note` says the same
  thing: those are "later observations of mutable input paths". So the row names which
  build the attempt read but claims no size or mtime for it.

**Three configurations name the pin the tree holds, one does not.** 01-minimal,
02-network (its 11-19 attempt) and 04-isolation all name `7538567c23`, the current
`kernel` gitlink. 03-filesystems (`c7ed17bc56`) is an earlier pin and is labelled
`earlier kernel` in the table of claims above. The pin alone does not place a row: the
sweep-cut column says whether that image was built before or after the unapproved-check
clean-up, which is the other half of what makes two rows comparable.

### Rung 1 row: which attempts claim it, and the eight old stage labels (CONFIGS, 2026-11-19 16:05 UTC)

`docs/function-status.md`'s "Rung 1 verified share" row is produced by
`tools/eval/function_table.py`'s `measurement_receipts`, which globs
`experiments/measure/**/result.json` and keys each receipt by the `measurement_rung` of
its **top-level** `config.json`. Counted in the tree at this commit:

- Rung 1 has **10 claimants**, all under `experiments/measure/rungs/01-minimal/`:
  `2026-10-30-02`, `2026-11-02`, `2026-11-02-02`, `2026-11-12`, `2026-11-12-02`
  (each attempt plus its `stages/aot-boot` and `stages/verification` receipt).
- **0 of the 10 come from `04-isolation`** (before `4e60e1f4a6` it was 14, with 4
  mislabelled). The row selects newest-by-timestamp, which is
  `01-minimal/2026-11-12-02/stages/aot-boot/result.json`, `7559/21327`.
- **The eight old stage labels are gone.** `5809ecf0c5` republished four misfiled
  attempts (`2026-11-12-04` … `-07`) under `04-isolation`, but `--republish` copied the
  attempt tree with `copytree` and rewrote only the top-level `config.json`, so each
  brought two stage configs still saying `01-minimal`. `4e60e1f4a6` corrected those
  eight. Swept now: of every
  `experiments/measure/rungs/**/stages/*/config.json`, **0** disagree with the
  directory's owning configuration (previously 8).

The stage labels never reached a published number — `measurement_receipts` reads the
top-level config only — but they were a real reader trap: a stage receipt **is** a
first-class input, so a stale copied config inside one could have won a selection, and
one did point Rung 1 at an isolation count for part of a day (`21f2a33cf5`'s correction
of the "never reached a number" claim stands).

## Builds of 2026-11-19 15:55 UTC (operator: "你要确保用完整的镜像 ... 然后严格禁止重新编译了")

Plan (coordinator, from the operator words of 2026-11-19 15:5x): each remaining configuration is built exactly once at a9fb3c7c94 and fully measured before the next build, because the tree holds one image: (1) 02-network: build, boot, census, live, then its row; (2) 03-filesystems: the same; (3) 04-isolation last, the complete image (NET, EXT4, OVERLAY_FS, CGROUPS, NAMESPACES, HIGH_RES_TIMERS, HZ_1000): build, boot, its six numbers, then on it the M10 composition, case studies 1 to 5, the ten pairs against its own Native, the fork and file-stat profile. The isolation image then stays in the tree and nothing is compiled again (strictly). No step overwrites an image before its configuration work is finished; before each next build the owner lists in coordination.md every lane remaining work on the current image.

This replaces the 08:25 "no image is built again" line and the State table's "out of reach" list, which these builds answer.

Order, revised (coordinator, 2026-11-19 21:00 UTC; six-hour audit 2026-11-19 18, finding 2; operator 16:05: "不应该每一个都留一个吗????"): every configuration's built set (inputs, build, src, units) is copied to um760:/srv/archive/ebpfos-images/phobos-vt/<rung>/ by the coordinator's keep-rung.sh, which writes raw/<rung>-retained.marker after every chunk matches by count and bytes; 01-minimal was retained 18:44. So isolation no longer has to be last, and the paper rests on its results: (1) 02-network, built and booted 2026-11-19 20:20 (job 1615, boot matches Native on busybox, virtio, network and rungconsole), then its census (job 1616) and live, then retention; (2) 04-isolation, built once, its six numbers and everything listed above for it, then retained; (3) 03-filesystems last, built once, its row, then retained. Isolation work needed after the file systems build runs on the isolation set copied back from um760, never on a compiled one. Retention follows census and live (coordinator, 2026-11-19 20:52 UTC): the census writes build products into inputs (native.o, linked-ir.bc, link.json), so a copy taken before it misses them and a copy taken during it cannot match; the first 02-network retention, started 20:43, was stopped for this reason.

Additions (coordinator, 2026-11-20 00:44 UTC, six-hour audit 2026-11-20 00): (a) A trusted-load privilege check from finding 1 was withdrawn by the operator on 2026-11-20 ("改成我没说的都禁止加, 去把所有我没批准的都删掉"); the kernel pin stays 7538567c23 for all three builds. (b) Finding 2. M1 and M2 are defined on Rung 1, and 01-minimal has no verified cell from a census. After 03-filesystems is measured and retained, 01-minimal is copied back from um760 and its census runs (the census relinks Native from the retained objects; bytes and BTF stay as they are, nothing is recompiled); nothing is built for it.

04-isolation, 2026-11-20 and 11-21 (coordinator, 2026-11-21 06:46 UTC): the image was built once at 20:18 on 11-20 (6,538,240 B, kernel c6426300d8, 31,692 units) and its census 1802 gives the row 2026-11-20 (31,692 / 31,692 / 31,691 / 20,980 verified, 66.2 percent / live open / 1 native). The image itself is defective: its link-only step skipped the BTF storage completer (tools/aot/build.py:237), so its BTF carries 12 duplicate VARs and no AOT program loads in it (-22, "BPF: Invalid offset"; CORE 7c0a4fe34a, a14d75691e). Live 1803 on it was stopped on 11-21 at about 06:50 (raw kept). The repair is one relink of aot.vmlinux with the completer on the link-only path (486b2728d8), units, configuration and census unchanged; the operator's "镜像编译一次以后就不要编译了" stands for the compiled units. Before the live, one AOT object is loaded by hand in a guest from the relinked image.
