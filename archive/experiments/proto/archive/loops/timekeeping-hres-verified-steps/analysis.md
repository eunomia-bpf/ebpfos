# Compiler result and requested core/RT handoff

The new timekeeping experiment's compressed raw is
`results/proto-timekeeping-hres-20261013-02/`. It contains selected source,
unchanged loop-split implementation, objects, complete named verifier logs,
separate KVM commands/serial output and every compared read. The preflight
folder retains the one-function canonical extraction. Attempt `-01/` fails
on a mixed C++ `auto` declaration before any guest; `-02/` repairs it and
completes both guests. Neither guest reports a warning or BUG. The measured
source/objects remain unchanged after execution. The runner's inherited
context field says native-set measurement pending; selection.json already
records completed WK `025513Z`. Future orchestration fixes that description
and runs the existing evidence readback automatically; no source rerun is
needed for either report correction.

The 120 finite schedules compare complete ordered reads, input bytes,
reader counters and source results for both admitted forms. Source flags
can change from 32 to 0 and vice versa before validation succeeds. An
independent read-sequence model also checks every native observation; 240
uninstrumented original calls check stable initial/final snapshots. These
are scripted observations, not a test of concurrent live Linux writers.
The uncut observer retains both loops and rejects; the accepted 88-byte
record uses five existing full-width SSA spills. No bound, extra memory
policy or encoding change is introduced. Permanent-odd controls execute
65/1,025 reads and preserve the pending result through 64 entries.

The current selection also reuses the strongest already measured core
answers. [core-answers.csv](core-answers.csv) joins completed WK `025513Z`
counts to their committed extracts; counts overlap and are not additive
admission predictions:

| Area / original function | BusyBox paths | Generic transformation | Separate-native comparisons |
|---|---:|---|---:|
| Scheduler `__dequeue_entity` | 844 | Inline real repair/rotation helpers; split six backedges | 1,734 |
| Timekeeping `ktime_get_coarse_real_ts64_mg` | 846 | Split both sequence loops; retain floor and prior timestamp stores | 588 |
| Allocator `pcpu_chunk_refresh_hint` | 847 | Inline two real helpers; split three backedges and retain hint writes | 960 |
| Tree `__radix_tree_lookup` | 844 | Split restart/descent; retain both caller outputs | 640 |

Each linked README in the CSV supplies its real compiler/image and native
execution scope. Scheduler removal executes four of its six cuts; the two
cached-successor cuts are unexercised in that valid-tree cohort. The higher
848-path `pcpu_next_md_free_region` has a
[measured bounded form](../percpu-region-source-bound/README.md), but its
capacity/nonnegative starting-offset facts are private caller conditions,
not automatically recovered Linux-wide facts. Outlining scalar blocks alone
failed the original watermark/pgdat loops; their
[negative evidence](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md) is retained.
Unfolding the proven 32-bit timer mask admits `hrtimer_bases_first`, but its
historical execution is not separate-guest evidence. None is repeated here.

The saved readback in `-02/readback/` checks sixteen earlier core forms and
14,272 published comparisons, then rereads the actual final RT archive
`results/proto-entry-drain-scaling-20261012-07.tar.gz` in place. It reproduces
all 24 compiled timing summaries and all 13,635 matching native/compiled
observations, without a new guest. [runtime-answers.csv](runtime-answers.csv)
retains the timing extracts:

| Entries / records | Close ns | Idle inspection ns | Reopen ns | Total ns | Total after held records complete ns |
|---:|---:|---:|---:|---:|---:|
| 8 | 220 | 80 | 210 | 510 | 520 |
| 32 | 770 | 200 | 770 | 1,740 | 1,780 |
| 128 | 2,980 | 640 | 3,010 | 6,620 | 6,760 |

These are medians across three loaded-copy medians, 101 trials each.
Closing/reopening takes one inventory transaction per binding. Independent
outlining admits the existing runtime functions at 53,431 processed
instructions after inlining hit 1,000,001; ordinary caller-checked non-NULL
contracts retain argument safety. The [RT prototype](../../runtime/entry-drain-scaling/README.md)
measures private binding/pending records, with entry and record counts equal.
It excludes waiting for real callers, contention, publication and retirement;
it does not contain 128 independently loaded source functions. Original
raw availability for the earlier core measurements is recorded by the
readback and is distinct from their already published analyses.

Publication `45cd387e2` contains only the sixteen prototype files and the workstream
update. The temporary index created from HEAD lacks cached file information;
Git therefore refreshes unrelated tracked reports before finishing. The
attempted process stop finds it already complete and sends no signal. A host
metadata diagnostic reproduces zero timestamps/size in the fresh index versus
retained cached information in the shared index. Its initial incorrect literal
size assertion is corrected to the positive-size property. Compressed
`publication.json.gz` and `publication-stat-cache.json.gz` retain scope and
observations; [git-index.csv](git-index.csv) extracts the two metadata rows.
This changes no compiler, guest or timing result. The existing shared-checkout
lesson records the recurrence; no new rule is introduced.
