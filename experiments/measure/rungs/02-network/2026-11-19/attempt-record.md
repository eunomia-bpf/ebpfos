# 02-network 2026-11-19 attempt: record kept outside the generated analysis.md

`analysis.md` in this folder is regenerated wholesale by `tools/eval/measure.py`
(it ends with `(report/'analysis.md').write_text(...)`), so prose written there is
lost the next time the attempt is published with `measure --resume`. These two
sections are kept here instead. The row's own numbers stay in [runs.csv](../runs.csv)
and the generated analysis.

## 2026-11-20T02:47:44Z: source exposure during live task 1620


The coordinator requested a before/after record at the supplied boundary
2026-11-20 02:23 UTC, without rerunning any guest. Read-only host task 1632
captured the surviving per-batch command and serial-file time observations in
[batch-timeline-20261120.csv](batch-timeline-20261120.csv). This is a snapshot
while live task 1620 is still running, not a new measurement or its final row.

| Surviving record window | Batch records |
| --- | ---: |
| Serial capture completed before the boundary | 1850 |
| Command capture written after the boundary | 305 |
| Crosses the boundary or lacks a completed serial capture | 7 |

Command captures span 2026-11-19T23:06:40.637449+00:00 through
2026-11-20T02:46:18.516678+00:00. Each CSV row names the actual arm, batch,
raw directory, file times and the latest tools/runtime change committed by
that command-record time. The sweep's substantive commits in this interval
are `57512deffb` (image-observation and memory-start refusals), `cddff398f6`
(publication policy), `17d003064e` (output gates), `3e82193e5c` (compiler/AOT
preconditions), `13692f992c` (queue gates), and `ca71c2b36b` (live-summary
gates and this read-only exporter). Test-only fixes can also appear in the
CSV's checkout-history field. The six measurement definitions are unchanged.

These bounds do not establish each guest's loaded source revision. Command
capture precedes memory admission, and a serial file is written after its
run. The long-lived Python transaction process started before the sweep and
can retain already-imported code; fresh helper processes can read later
checkout contents. At inspection the staged loader path's file observation
still dated from November 19; that observation alone does not establish its
bytes or source revision. Per-batch loaded commits were not recorded, so the
CSV states `loaded_commit=unrecorded` instead of inferring execution identity
from checkout commit times. Earlier same-path raw overwritten by a retry is
not reconstructed here. Output comparisons and publication receipts retain
their own scope; this timeline supports neither an isolated compiler delta
nor a claim that all post-boundary guests executed all removed checks.

## 2026-11-20T03:15Z: what is in `build/` and what is in `inputs/` (CORE)

Two compiles were run by hand in the shared build tree while this attempt's live
transaction was running. The coordinator requires them on record
(2026-11-20 02:23 UTC), and they decide what the retained `build/` holds.

| What | When | Under which source |
|---|---|---|
| `build/vmlinux`, `build/vmlinux.o` and ~1,300 objects | 01:05-01:10:57 | kernel checkout held the **withdrawn** `39d7b9d172` (`BPF_F_TRUSTED_KERNEL` given `CAP_SYS_MODULE`); restored to `7538567c23` at 02:03 |
| `build/kernel/bpf/syscall.o` | 02:06:49 (863,564 B) | `7538567c23`; so the branch is empty again (`capable(CAP_SYS_MODULE)` count 0) |

So the retained `build/vmlinux` is the **01:10 relink**, built from the
withdrawn pin's `syscall.c`. `build/` was not rebuilt after the pin was
restored: every object except `build/kernel/bpf/syscall.o` predates the
restore, and the restored source differs from the withdrawn one by that one
branch only, so make would relink from those objects unchanged.

`inputs/` was untouched by both compiles and holds what the census and the live
transaction measured: `aot.bzImage` 5,436,416 B at 11-19 20:19:14,
`aot.vmlinux` 141,422,224 B at 20:19:05, `native.bzImage` 4,146,176 B at
20:51:02, `native.vmlinux` 124,870,864 B at 20:50:57. The attempt's
`image-inputs.json` records the *start* of the attempt (native at 07:08), and
the attempt's own boot step relinked Native at 20:50-20:51; every live guest
in both arms booted `inputs/native.bzImage` after that relink. Checked on all
2,493 unit receipts in `live/`: all 2,492 runtime units and the one native unit
name that path, and the units were recorded from 23:06 through 03:15, i.e. all
after the 20:51 relink.

Next build at the final pin, not here: the withdrawn branch is out of the
kernel, so `build/vmlinux` is not the image any later rung should keep as its
own; a queued build relinks it from `inputs/` and `build/` at the pin the job
starts on.

## 2026-11-20T04:35Z: batches before and after the 02:23 sweep boundary (CONFIGS)

The coordinator (2026-11-20 02:39 UTC) asked for which batches started before and after the
02:23 UTC boundary, with the commits; nothing is rerun for it. Counted from the launch record
each piece leaves (`live/<arm>/<piece>/run-command.json.gz`, written before the guest is
admitted). Snapshot 2026-11-20T04:38:14Z while live task 1620 is still running: every plan
piece's column is final (all 265 were launched before 23:59:36), the retry columns are
through the snapshot and the at/after one keeps growing.

| Batch | Plan piece launched | Retries before 02:23 | Retries at/after 02:23 |
| --- | ---: | ---: | ---: |
| `batch-000` | 23:06:40 | 134 | 157 |
| `batch-001` | 23:08:25 | 66 | 124 |
| `batch-002` | 23:11:35 | 130 | 138 |
| `batch-003` | 23:15:42 | 163 | 164 |
| `batch-004` | 23:17:57 | 257 | 172 |
| `batch-005` | 23:20:55 | 63 | 108 |
| `batch-006` | 23:24:05 | 95 | 143 |
| `batch-007` | 23:27:30 | 92 | 141 |
| `batch-008` | 23:30:47 | 103 | 145 |
| `batch-009` | 23:33:50 | 125 | 100 |
| `batch-010` | 23:36:42 | 122 | 151 |
| `batch-011` | 23:40:17 | 119 | 102 |
| `batch-012` | 23:43:11 | 60 | 82 |
| `batch-013` | 23:46:29 | 24 | 59 |
| `batch-014` | 23:53:24 | 25 | 19 |
| `batch-015` | 23:57:08 | 3 | 1 |
| `batch-016` | 23:57:48 | 1 | 4 |
| `batch-017` | 23:58:34 | 5 | 6 |
| `batch-018` | 23:59:12 | 4 | 7 |
| total, runtime arm | 265 pieces, 23:06:40-23:59:36 | 1591 | 1823 |

Every one of the 265 top-level plan pieces of the runtime arm was launched before 23:59:36,
hence before the boundary; every piece at or after 02:23 is an isolation retry of an earlier
piece. The native oracle arm is a single piece (`batch-000-c00`), launched 23:06:40, no retry.

The commit each at/after-boundary retry launched under, read from the checkout's history at the
launch record's time. At the snapshot that is 1,823 retries under 111 distinct checkouts; the
six that carried the most:

| Retry pieces | Checkout | Commit subject |
| ---: | --- | --- |
| 118 | `c18af21b3b` | CORE: record the two hand compiles and what build/ and inputs/ hold |
| 100 | `a18f8bfbcf` | KOPS: inventory transaction and native register gate removals |
| 82 | `fce3af96d3` | COORD: daily report 2026-11-19 |
| 61 | `5482a41d1a` | CORE: integrate upstream preserving shared edits |
| 61 | `bf6d73d34f` | KOPS: use the entry fixture target at its current module path |
| 61 | `554d035a65` | KOPS: cover operations helper lookups and record resolver call repair |

What the boundary does and does not separate, checked against what the running process holds:

- The live process itself started 23:06:39 (`tools.eval live`, pid 1965879) and imported
  `tools.eval.live_transaction`, `tools.eval.measure` and `tools.aot.prepare` at that moment,
  so a retry launched after 02:23 executes those modules **as imported at 23:06:39**, not as
  the checkout stood when the retry launched. `publication_outcome` (`measure.py`) and
  `plan_inputs` (`prepare.py`) are byte-identical at run start and now (`git log -S` over
  `451400e825..HEAD` returns no change to either).
- Two things a guest does read at execution time: the loader binary
  `/workspaces/.agent-state/toolchain/llvm-bpf/bin/image-link` (mtime 19 15:21:29, ctime
  15:21:29, unchanged through the run) and the prepared payload under `inputs/prepared`
  (0 of 882,617 files newer than 02:23; `inputs/export` likewise 0 of 366,499).
- The parent `tools.eval measure` (pid 1965745) publishes after the run with the
  `measure.py` it imported at 23:06:23, i.e. before `17d003064e` removed the output gates and
  before `57512deffb`.

So the boundary splits launches, and the sweep's `tools/eval` edits did not reach the running
transaction; the divisions are recorded here rather than rerun, as the coordinator directed.

## The row's limits, established before the row is written

Written while live task 1620 is still running, so that the numbers it fills are
read with the right meaning. Nothing here reruns a guest; each item is a fact
read from the arm's own receipts or from the code that turns them into a row.
**Every count below is a snapshot taken while the arm was still running** (the
per-copy class counts at 2026-11-20 07:05Z, the join losses at 07:20Z) and they
move as pieces finish; the row's own numbers come from the join, and the shapes
and causes here are what stay fixed, not the counts.

### Column 5 counts publication and restoration, not verification

`measure.py`'s `publication_outcome` returns `value=1` only when every copy of
a definition published and was restored, and `''` otherwise. It never looks at
the verifier's verdict, so a definition the census rejected can still count.
Measured on the running arm: 4,811 names the census **rejected** are being
published and restored. The column therefore answers "can this definition's
body be replaced in the live kernel", not "was it verified".

### Column 5 needs an attach target, so its ceiling is ~15.5k, not 25,015

A copy's `publication` record is written only when the batch attempted
publication and `entry_bound()` holds (`runtime/link/image_tiers.h:151`);
`entry_bound` is false for a `table_only` callable reached through a prepared
table, for a negative fd, and for an unbound target. Three classes do not
reach it, each reported per name in `live_cause`:

| Class | Copies/names seen | What it is |
| --- | ---: | --- |
| no attach target | 947 copies in leaf pieces | `program_type 26`/`attach_type 59` with `attach_btf_id 0` (struct-ops style), trusted tier |
| `table_only` callable | by design | published through a prepared table field, no text target |
| `pipeline_bug` | 941 copies in leaf pieces | `program_id 0`, `program_type 0`, `load_error 0`: the object loaded, the entry got no fd |

Names with at least one attach target: 15,488; with at least one publication
record: 15,023. So the 25,015 figure is a **name** ceiling — the names the live
arm resolves a tier for — and publication is bounded separately by targets.
A `null` publication record means "published through a table, or not published
at all"; the two are not distinguishable from that field alone, which is why
the gap is itemized from the tier rather than from one count.

### Names that only a split parent piece holds do not reach the receipt

`join_arms` takes a leaf to be a folder no other folder name starts with
(`tools/eval/live_transaction.py:722-726`) and reads only leaves. A split does
not always cover its parent: `batch-000-c00` holds 131 definitions and its six
leaf parts together hold 87, so 44 exist in no leaf; `batch-000-c01` loses 10
of 131; `batch-000-c01-part02` loses 6 of 17. Across the arm at 07:20Z, 2,286
names appeared only in non-leaf pieces, and their parent batches all ended
`rc=0` — not failed pieces whose evidence may be discarded.

What that costs, measured rather than assumed: **nothing in columns 4 or 5.**
Every one of the 653 non-leaf pieces carries `publication_attempted: False` and
**not one** publication record, so a name only a parent holds is unanswered
either way. Adding the parents and letting a leaf's answer win (a parent never
publishes, so it must not overwrite one) changes verified 16,165 and trusted
4,870 not at all; 1,666 names move from *absent* to *unknown*. So the defect is
one of accounting, not of measurement: the row is not short any verdict, but a
definition that did reach a load record is indistinguishable in the receipt from
one the arm never visited. Reported to USECASE, who own the join.

### The census's no-verdict names are inside the live ceiling, and live fills them

The census's 1,976 no-verdict names (1,751 `incomplete`, 223
`budget_exceeded`, 2 `load_infrastructure`) are almost all inside the live
ceiling: only 105 are excluded (104 retired init text, 1 export failure). The
live arm gives verdicts the census could not: 833 of them by 06:15Z (734
trusted, 99 verified). Union of names verified by either measurement, inside
the 25,015-name ceiling: **17,443** (the census's 17,344 plus 99 that only
the live arm verified).

### The execution witness is sparse, and does not bound the row

1,344,048 IP samples across 207 pieces contain **none** in the JIT band
(`0xffffffffa0000010`–`0xffffffffa0409000`); the land histogram is
`default_idle` 4,720/6,320 and 1,672 of 2,219 pieces wrote no `rips` at all.
Cause: `tools/kvm_guest/rip_sampler.py:77-88` waits `delay` (live default 30 s)
and returns silently when `QMP()` raises `OSError`, while guests finish in about
36 s. `executed_while_published` is therefore a sampling fact, not image
evidence, and column 5 does not depend on it.

### The source-copy record is absent by construction

`runtime/link/image_tiers.h:37` defines `append_member`, the only writer of
`function_member.scope`, and nothing calls it: a search over `runtime/` outside
the kernel source finds only the definition. So `member.scope` is always NULL
and `image_tiers.h:229` writes `"scope_record":null` for every copy — measured
on the arm, 1,758 sampled copies, all null. Every definition therefore carries
`missing_unique_source_copy_coverage` in its `live_cause`. That is a record gap,
not evidence about the definition: `publication_outcome` keeps it in `notes`,
and notes do not gate `published`/`restored`, so column 5 is unaffected — but a
reader of the per-definition rows should not take it as a per-definition fact,
and any count of "definitions with a recorded source copy" from this arm would
be zero for a reason that has nothing to do with the definitions.

### The arm spans two loader binaries

`/workspaces/.agent-state/toolchain/llvm-bpf/bin/image-link` was replaced at
2026-11-20 04:58:28 (`runtime/link/image_link.c` last changed 04:58:24,
`4a45e2e49b`). Live task 1620 started at 23:06:23, and every guest executes that
binary **by path**, so the arm is one transaction built by two loader revisions:
3,708 pieces wrote their receipt before the swap and 1,200 after (latest
05:19:33). The publication ratio is the same either side, so the swap did not
change the outcome class — but the row is one arm, two loaders, and says so
here for the same reason the checkout boundary below is recorded.

### The arm ran under later checkout contents than it started with

Pieces launched after 2026-11-20 02:23 executed the modules imported at
23:06:39, while later pieces read the loader and prepared payload unchanged
(0 of 882,617 prepared files and 0 of 366,499 export files newer than the
boundary). The per-command record is
[batch-timeline-20261120.csv](batch-timeline-20261120.csv); pieces that ran
after the boundary name their `loaded_commit` as `unrecorded`.

## The row as published

`measure` (the live parent, pid 1965745) published at 2026-11-20 05:31:22Z when
the live process wrote its join, replacing the `2026-11-19` row in
[runs.csv](../runs.csv) in place:

| Column | Value |
| --- | ---: |
| definitions | 26,867 |
| compiled | 26,867 |
| running as eBPF | 26,866 |
| verified | blank (no verifier evidence in the image path) |
| live-replaceable | **24,327** (90.5% of the denominator) |
| native | 1 |
| wall time | 23,093 s |

The per-definition table is 26,867 rows in six chunks (`2026-11-19.csv` plus
`-001` … `-005`), because `write_tiers` splits at 1 MB. Every row is one of the
26,866 trusted definitions or the single native one.

Column 5 accounts for its own gap exactly. 2,540 definitions are not
replaceable:

| Cause | Definitions | What it is |
| --- | ---: | --- |
| `missing_same_image_transaction_receipt` | 1,951 | no record of the definition in the transaction |
| `missing_publication_record;…` | 589 | a copy with an attach target published nothing |

The 1,951 reconcile with the arm's exclusion list without remainder: 1,837 are
excluded (`retired_init_text` 1,830, `runtime_hang` 6, `export_failed` 1), 114
are planned and not excluded but produced no receipt (pieces the isolation
finished as one-line failures, below), and 15 are excluded yet did get a receipt
(`aot_outside_core_text`), so they are counted in the receipt rather than the
gap. 1,837 + 114 = 1,951.

### The runtime stage is recorded `failed`, and why that is not a row failure

The joined receipt's `returncode` is the first nonzero leaf's
(`live_transaction.py:730`), so 15 of 5,905 pieces returning `-22` make
`live_error` non-empty and the stage `failed`; the row itself stays `passed`
because its status is the boot stage's. The 15 pieces hold the rejections the
trusted tier exists for — `func#0 relies on verifier option B/C`,
`program of this type cannot use helper …` — and 129 one-line pieces could not
be split further, so their definitions are among the 114 above. The workload
output still matched (`during.txt` matched = 1).

## 2026-11-20: `verified` column corrected from blank to 18,794 (no guest rerun)

The row first published with `verified` blank. Cause, traced to one line: the measurement
recipe named the export manifest as the verdict record (`tools/aot/tree.py`, `verdicts=`), and
that manifest no longer carries a verifier verdict at all -- it labels every admitted body
`trusted` (35,362 of 35,362 entries; `inputs/export/<batch>/objects/functions.csv` likewise,
2,712 of 2,712 in batch-000), because the image loads every body with `BPF_F_TRUSTED_KERNEL` to
obtain its JIT image. `tools/eval/measure.py:213-245 verdict_labels` already accepted a census
directory as the other record of the same fact; the recipe just never named one.

Correction, and why it is the same number and not a new definition: the census used is this
image's own. `raw/verified-census-20261119T213344Z/census-summary.txt` states
`# image: inputs/aot.bzImage 5436416 B 20:19:14, aot.vmlinux 141422224 B 20:19:05` and
`# kernel 7538567c23`, definitions 26,867 -- and `inputs/aot.vmlinux` is 141,422,224 B at
20:19:05, the same file the row measures, at the same pin, with the same denominator. The census
verified 18,794 definitions; the corrected row reports 18,794.

The manifest stays as `verdict_fallback`, which is what that field exists for: a definition the
census's loader never answered (1,751 `incomplete`, 2 `load_infrastructure`) keeps the label the
export gave it instead of falling to `native`. That is why column 3 (26,866) and column 6
(native 1) do not move. Without the fallback the same census gives running 25,114 and native
1,753 -- a different, worse answer, and not this one.

| Measure | before | after |
|---|---:|---:|
| Definitions | 26,867 | 26,867 |
| Compiled | 26,867 | 26,867 |
| Running as eBPF from boot | 26,866 | 26,866 |
| Verified | blank | 18,794 |
| Live-replaceable (runtime path) | 24,327 | 24,327 |
| Native | 1 | 1 |

Trusted is 26,866 - 18,794 = 8,072. Per-definition rows: 26,867, tier verified 18,794 /
trusted 8,072 / native 1; `verified` 1 for 18,794 and 0 for 8,073 (the non-running native
definition included); `live_replaceable` unchanged at 24,327 set and 2,540 blank.

How: `measure --resume` of the same attempt with `--live-raw` pointing at its own raw
(`raw/measure-20261119T201928Z`) and the census as `--verdicts`. No stage re-ran, no guest
booted, and the live transaction was joined from the receipts already on disk; the run took 23 s
and its row replaces the previous one in `runs.csv` in place. The image, the kernel pin and the
raw folder are the original attempt's.

## 2026-11-20: the build-time half of column 4 is filled by the same census

`stages/verification.csv` also published `verified` blank, from the same cause: the stage's own
config named no `verification_census`, so it read its verdicts from `verification_records` (the
export's per-batch `functions.csv`), which labels every body `trusted`. Its `verified` is the
pre-boot half of number 4 -- "before boot, the compiled definitions it accepts at build time" -- so
a blank there is a missing measurement, not a zero.

Repaired in the same publish, by adding `--verification-census` (the census directory) to the
`--resume` command. The stage now reads:

| Measure | Definitions |
|---|---:|
| definitions | 26,867 |
| compiled | 26,867 |
| verified | 18,794 |
| native | (empty; build-time stage reports no native split) |

The boot stage's row is unchanged (26,866 running, 18,794 verified, 24,327 live, 1 native), and
`runs.csv` is unchanged. The two halves agree at 18,794 because both come from the same census of
the same image at the same pin -- which is the consistency check that the number is the verifier's
answer and not an artifact of either stage.

Prior rows show what this stage reported when it had a real verdict record: 02-network
2026-11-15-02 published `verified` 26,863 here, so a populated build-time column is the normal
state, and blank since 2026-11-16 is the regression the export-label change introduced.

## 2026-11-20: the 117 definitions of the live transaction without a receipt

The live run (job 1620, ended 11-20 05:31) split 25,030 planned definitions into leaf pieces; the
terminal leaves that could not split further and still failed are 129 pieces naming 129 distinct
definitions. Each joins as `unknown`, never 0, because a piece without a receipt establishes no
accepted program. The coordinator asked for the 117 counted at 05:18; the raw holds 129 today, and
the difference is 12 pieces the resume retry (`--resume` in `live-interrupted-000`) recovered. What
the 129 are, by cause, each read from the piece's own `run/link.rc.gz`, `run/controller.stderr.gz`
and `run-output.tar.gz:kernel.log`:

| Cause | Pieces | Named definitions (examples) | Evidence |
|---|---:|---|---|
| guest OOM: `image-link` killed, `link.rc=137` | 113 | x86_schedule_events; hpet_cpuhp_online; csum_partial; bpf_clear_singular_ids | dmesg `oom-kill:...task=image-link`, `Out of memory: Killed process 72 (image-link)` |
| rc=1: no legacy compiler stack size (BTF frames check) | 15 | get_reg_offset; rb_irq_work_queue; default_do_nmi; writeback_inodes_wb | controller.stderr `object-0_NNN.o: no legacy compiler stack size for <fn>; kernel checks BTF frames` |
| no `link.rc` recorded (interrupted) | 1 | sock_map_free | piece has no run receipt at all |
| **total** | **129** | | |

Sizes and memory, per piece:

- Object size does not predict the OOM. The 113 OOM pieces load objects of median 21,192 B
  (p90 72,696 B), against a corpus median of 18,552 B (p90 58,320 B); both spread over the same
  range (OOM min 10,656 B, max 283,208 B).
- The killed `image-link` itself is small at the kill: `total-vm` 16,096–17,008 kB (mean 16,166),
  `anon-rss` 1,156–5,532 kB (mean 3,827) across the 113. It is not the process that holds the
  memory.
- The memory is guest kernel slab. At every one of the 113 kills, `slab_unreclaimable` reads
  5,892–5,914 MiB of the 6,144 MiB guest (`-m 6144`), `slab_reclaimable` 0, free 15–21 MiB,
  `unevictable` 5 MiB; `image-link`'s own rss is a few MiB. The OOM is CONSTRAINT_NONE inside the
  guest: the piece's loads filled unreclaimable kernel slab, so whichever definition loads next is
  killed, and the piece's first-named function is the record's label, not the memory's owner.
- The 113 therefore share one mechanism, not 113 causes. Per piece, the named function is one name
  from a piece holding up to 150 loads (GUEST_LOAD_CEILING); the tier of the 113 named names is
  `pipeline_bug` for 112 and one name absent from `tier-check.csv` (cell_abi_type_alignment.11938, a
  compiler-generated local). The named names lean `pipeline_bug` because that tier dominates the
  piece contents, not because the OOM selects them.
- The 15 rc=1 pieces are different: each names one definition whose own object fails the kernel's
  BTF frames check (`no legacy compiler stack size`); 10 of the 15 are `verified` and 5 `trusted`.
  Their host peak RSS is 299–4,450 MiB (median 312 MiB), i.e. they complete normally and return
  rc=1. All 15 carry the frames message; 5 of them also print `libbpf: failed to load object` for
  the same object on the line before it.

The number the row publishes is unaffected: `live` counts `published=1`, and none of the 129 has a
receipt, so they read `unknown` in the joined transaction (the `missing_same_image_transaction_receipt`
class, 1,951 definitions at publish time) and no 0 is claimed for them.
