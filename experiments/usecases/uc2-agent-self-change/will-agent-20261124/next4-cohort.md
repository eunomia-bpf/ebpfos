# Fourth agent cohort (case 2): readahead window ramp

The deciding number for case 2 is **time to the first kept gain**. Cohorts 1-3
could not produce one by construction: their candidates were slab fast paths
that the retained build profiles sample three times in 1244 (`alloc_from_pcs`,
`kmem_cache_free`). This cohort targets a function the same profile does reach,
and states its keep rule before any run.

Rule and candidates: `next4-cohort-plan.json` (written 2026-11-25T23:59Z, before
any producer run). Reproduced here:

- **kept** only if every arm's `build_rc`, `elf_rc`, `pg_amcheck_rc` and four
  byte phases are 0, the candidate publishes with
  `linked_entries == restored_entries` and `publication_error == 0`, the
  candidate is faster in 5 of 5 pairs, and the median delta is at most
  -0.5 % of the control median.
- **withdrawn** on any disagreement in sign, a gain under 0.5 %, or an unnamed
  integrity/publication failure.
- host load is recorded and reported, never a reason to discard a boot or rerun.

## The runner defect: the version was outside the workload's cgroup

Both cohorts A and B ran with `--switch-application database`, so the loader
published its rule into `/sys/fs/cgroup/case4-database`. The build ran in the
**sibling** cgroup `case4-build` (`scoped-services.sh`: `mkdir -p
/sys/fs/cgroup/case4-build`, then `echo 0 > case4-build/cgroup.procs` before
`compile-workload.py`). A rule applies only to a task whose cgroup is a
descendant of the rule's scope:

```c
/* kernel/ebpfos/kernel_rule.c:139-141 */
if (!generation->scope ||
    bpf_kernel_rule_cgroup_under(&ctx, cgroup_id(generation->scope)))
  choice->selection = bpf_prog_run_pin_on_cpu(generation->program, &ctx);
```

`bpf_kernel_rule_cgroup_under` is `cgroup_is_descendant(group, ancestor)`
(`kernel/ebpfos/rule_context.c:29`). `case4-build` is not a descendant of
`case4-database`, so the build's tasks never ran the candidate: the build
executed the image version in both arms of every pair.

The arms' own counters say the same thing. `program-counts.jsonl.gz` in each
candidate arm reports the candidate program with **`run_cnt` 0** over the whole
boot, while `scope_query` — the resolve program, which runs once per resolution
— reports 5650 (A, pair 0) and 5603 (B, pair 0). The rule was resolving in the
`case4-database` scope; the build was not in it.

So the five pairs below compare the image version with itself, with the loader
parked in `case4-database` in one arm and absent in the other. They are recorded
as a **same-version control**, and the two versions as **not measured**, not as
withdrawn: the pre-stated keep rule never got a candidate arm to judge.

VERIFY owns the fix in `experiments/usecases/uc1-specialized/application_cases.py`
(the `title` argument selects `case4-database` when `--switch-application` is
`database`). After that commit lands on `origin/main`, A and B are rerun once
each with `--switch-application build`, under this named defect. The builds,
producer outputs and site verdicts are unaffected and are not repeated.

## Version A: `page_cache_async_ra`, window ramp 8x/4x

| step | job | outcome |
|---|---:|---|
| definition `page_cache_async_ra.c`, plan | — | committed before any run (497ae9e919) |
| producer (one component, no image build) | 1734 | 1 entry, `tier auto`, `text_target true` |
| item 19 site report | 1735 | candidate **verified**; original **rejected** `memory_bounds` (`R2 ptr_inode invalid negative access: off=-656`) |
| cohort, five alternating pairs | 1737 | 10 arms, all rc 0, all integrities 0; candidate out of scope |

The single difference between the version and the image: one rung of the ramp.
Below `max_pages / 8` the window grows 8x instead of mainline's 4x, below
`max_pages / 2` 4x instead of 2x; the `max_pages` clamp and the alignment step
are unchanged. Emission check: compiled against `mm/readahead.c`'s own savedcmd
with 0 errors, and in the emitted IR the function is 189 instructions against
the original's 188, whose only difference outside debug metadata is
`lshr i64 %.0.i, 4` becoming `lshr i64 %.0.i, 3` in the expected-sequential
branch.

### Pair times (same-version control, not a candidate comparison)

Task time, `build_seconds` of the libbpf build in each arm (`windows.csv`):

| pair | order | image arm | loader-held arm | delta | host load1 (img/hold) |
|---:|---|---:|---:|---:|---|
| 0 | image, upstream | 31.213 | 29.449 | -1.764 | 3.70 / 4.57 |
| 1 | upstream, image | 32.339 | 30.606 | -1.733 | 4.36 / 4.54 |
| 2 | image, upstream | 32.966 | 34.592 | +1.625 | 4.93 / 5.58 |
| 3 | upstream, image | 33.555 | 31.492 | -2.063 | 6.08 / 4.61 |
| 4 | image, upstream | 31.570 | 31.626 | +0.056 | 6.11 / 4.49 |

Image median 32.339 s, loader-held median 30.606 s, median delta -1.733 s; the
held arm faster in 3 of 5. This is what "candidate changed nothing, loader
present" looks like: a spread of the same size as the change would need to be,
with signs both ways. It is **not** evidence for or against the ramp, because
the ramp did not run.

Services, median of the five pairs (image arm → loader-held arm): nginx 11756.49
→ 11328.49 req/s, p99 412.45 → 317.76 ms; PostgreSQL 660.28 → 670.65 txn/s,
p99 111.40 → 108.99 ms; Redis GET 33838.66 → 34128.53, SET 15679.63 →
16014.86. Per-pair nginx p99 swings both ways (26.53 → 147.20, 233.15 → 54.05,
905.57 → 379.37, 537.86 → 735.65, 412.45 → 317.76 ms).

Integrity: all 10 arms `build_rc` 0, `elf_rc` 0, `pg_amcheck_rc` 0, four byte
phases 0, three clients rc 0; every loader arm published with `linked_entries 1
== restored_entries 1`, `publication_error 0`, `restoration_error 0`,
`pipeline_bugs 0`, `{"verified": 1, "trusted": 0}`. No arm hit the
`__tcp_transmit_skb` staging-path defect the W2 set carries.

## Version B: `page_cache_sync_ra`, initial window 8x/4x

| step | job | outcome |
|---|---:|---|
| definition `page_cache_sync_ra.c` | — | committed before any run |
| producer | 1736 | 1 entry, `tier auto`, `text_target true` |
| item 19 site report | 1738 | candidate **verified**; original **rejected** `memory_bounds`, same signature as A |
| cohort | 1739 | 10 arms, all rc 0, all integrities 0; candidate out of scope |

The change is the first window instead of a later rung: `roundup_pow_of_two` of
the request is multiplied by 8 below `max_pages / 32` and by 4 below
`max_pages / 8`, where mainline uses 4 and 2 below `max_pages / 32` and
`max_pages / 4`; an `umin` against `max_pages` enforces the same ceiling, and
`ra->async_size` is derived from the chosen size exactly as before. Emission
check: 0 errors against the unit's savedcmd; the emitted branch is
`shl i64 8, %r` / `lshr i64 %.0.i, 3` with `llvm.umin.i64(..., max_pages)`, and
the rest of the function is the original text.

### Pair times (same-version control, not a candidate comparison)

| pair | order | image arm | loader-held arm | delta | host load1 (img/hold) |
|---:|---|---:|---:|---:|---|
| 0 | image, upstream | 31.050 | 32.317 | +1.267 | 4.05 / 4.15 |
| 1 | upstream, image | 33.629 | 30.111 | -3.518 | 9.19 / 5.33 |
| 2 | image, upstream | 47.292 | 45.847 | -1.444 | 8.73 / 8.96 |
| 3 | upstream, image | 43.887 | 47.457 | +3.569 | 8.78 / 9.03 |
| 4 | image, upstream | 45.387 | 46.687 | +1.299 | 8.71 / 11.72 |

Image median 45.387 s, loader-held median 46.687 s, median delta +1.266 s; the
held arm faster in 2 of 5. Another lane's guest (VERIFY's job 1740) shared the
host through this cohort, so load1 sat at 8.7-11.7 in four of the five pairs,
against 4.0-5.3 in A. Recorded, not a reason to discard or rerun.

Services, median of the five pairs (image arm → loader-held arm): nginx 6389.22
→ 6929.59 req/s, p99 294.92 → 324.48 ms; PostgreSQL 227.60 → 234.87 txn/s,
p99 398.21 → 367.45 ms; Redis GET 4682.50 → 4807.97, SET 3269.63 → 3161.14.

Integrity: all 10 arms `build_rc` 0, `elf_rc` 0, `pg_amcheck_rc` 0, four byte
phases 0, three clients rc 0; every loader arm `linked 1 == restored 1`,
`publication_error 0`, `restoration_error 0`, `pipeline_bugs 0`,
`{"verified": 1, "trusted": 0}`.

## What the fourth cohort answers so far

Nothing about these two versions, and one thing about the harness: a scope the
rule does not cover silently yields a clean, plausible, publication-error-0
cohort that measures nothing — the candidates' own `run_cnt` (0) and the
resolve program's count (5650 for a build that resolves far more often) are what
distinguish it from a real measurement. The rerun with `--switch-application
build` is a cohort with the build inside the selected scope; actual candidate entry
still requires the hardware witness, not a zero/nonzero registered count.

`first_kept_gain_seconds` stays null: no candidate has been measured against
the workload yet in this cohort.

## Stopped A/B cohorts: corrected interpretation, 07:22 UTC

A1742 and B1743 stopped under the duplicate startup-publication defect
52ca6e43eb, repairedc6729a4fa5. Their execution reach is unknown. Earlier
"not reached" wording from coordinator06:42 and USECASE is superseded:
registered run_cnt0 does not count every direct kernel call. VERIFY1768
observed7 actual scheduler entry hits with615 zero-counter observations.
Absence from a finite RIP sample is also not proof of no execution.

A retains8 returned rows (5 successful,3 incomplete); B4 incomplete rows.
No causal task-time verdict is derived. All raw stays in next4-stopped-1742
and next4-stopped-1743. A hardware entry witness on the full libbpf workload
will precede any further A/B run. If entered, coordinator07:22 authorizes
one repaired cohort per version under the named publication defect; if not
entered in the complete observed window, record the bounded negative witness.
Host load is contextual evidence and never a quiet-host requirement.
