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

## Version A: `page_cache_async_ra`, window ramp 8x/4x

| step | job | outcome |
|---|---:|---|
| definition `page_cache_async_ra.c`, plan | — | committed before any run (497ae9e919) |
| producer (one component, no image build) | 1734 | 1 entry, `tier auto`, `text_target true` |
| item 19 site report | 1735 | candidate **verified**; original **rejected** `memory_bounds` (`R2 ptr_inode invalid negative access: off=-656`) |
| cohort, five alternating pairs | 1737 | 10 arms, all rc 0, all integrities 0 |

The single difference between the version and the image: one rung of the ramp.
Below `max_pages / 8` the window grows 8x instead of mainline's 4x, below
`max_pages / 2` 4x instead of 2x; the `max_pages` clamp and the alignment step
are unchanged. Emission check: compiled against `mm/readahead.c`'s own savedcmd
with 0 errors, and in the emitted IR the function is 189 instructions against
the original's 188, whose only difference outside debug metadata is
`lshr i64 %.0.i, 4` becoming `lshr i64 %.0.i, 3` in the expected-sequential
branch.

### Result: withdrawn, sign disagrees (3 of 5)

Task time, `build_seconds` of the libbpf build in each arm (`windows.csv`):

| pair | order | control (image) | candidate | delta | host load1 (ctl/cand) |
|---:|---|---:|---:|---:|---|
| 0 | image, upstream | 31.213 | 29.449 | -1.764 | 3.70 / 4.57 |
| 1 | upstream, image | 32.339 | 30.606 | -1.733 | 4.36 / 4.54 |
| 2 | image, upstream | 32.966 | 34.592 | +1.625 | 4.93 / 5.58 |
| 3 | upstream, image | 33.555 | 31.492 | -2.063 | 6.08 / 4.61 |
| 4 | image, upstream | 31.570 | 31.626 | +0.056 | 6.11 / 4.49 |

Control median 32.339 s, candidate median 30.606 s, median delta **-1.733 s
(-5.36 %)**; candidate faster in **3 of 5** pairs. The pre-stated rule wanted
5 of 5, so the version is **withdrawn** on the sign, not on the magnitude.
Pair 2 is the whole disagreement: its control arm ran at load1 4.93 and its
candidate at 5.58. Under the operator's one-run rule this boot is not repeated,
and host contention is not a bug.

Services, median of the five pairs (control → candidate): nginx 11756.49 →
11328.49 req/s, p99 412.45 → 317.76 ms; PostgreSQL 660.28 → 670.65 txn/s,
p99 111.40 → 108.99 ms; Redis GET 33838.66 → 34128.53, SET 15679.63 →
16014.86. Per-pair nginx p99 swings both ways (26.53 → 147.20, 233.15 → 54.05,
905.57 → 379.37, 537.86 → 735.65, 412.45 → 317.76 ms), so these are reported
as the same order of magnitude with no direction claimed.

Integrity and publication: all 10 arms `build_rc` 0, `elf_rc` 0,
`pg_amcheck_rc` 0, four byte phases 0, three clients rc 0; every candidate arm
published with `linked_entries 1 == restored_entries 1`, `publication_error 0`,
`restoration_error 0`, `pipeline_bugs 0`, and `{"verified": 1, "trusted": 0}`.
No arm hit the `__tcp_transmit_skb` staging-path defect the W2 set carries.

`first_kept_gain_seconds` therefore stays null for this cohort: the deciding
number is the time to the first **kept** gain, and this version was not kept.

## Version B: `page_cache_sync_ra`, initial window 8x/4x

| step | job | outcome |
|---|---:|---|
| definition `page_cache_sync_ra.c` | — | committed before any run |
| producer | 1736 | 1 entry, `tier auto`, `text_target true` |
| item 19 site report | 1738 | candidate **verified**; original **rejected** `memory_bounds`, same signature as A |
| cohort | 1739 | five alternating pairs, running |

The change is the first window instead of a later rung: `roundup_pow_of_two`
of the request is multiplied by 8 below `max_pages / 32` and by 4 below
`max_pages / 8`, where mainline uses 4 and 2 below `max_pages / 32` and
`max_pages / 4`; an `umin` against `max_pages` enforces the same ceiling, and
`ra->async_size` is derived from the chosen size exactly as before. Emission
check: 0 errors against the unit's savedcmd; the emitted branch is
`shl i64 8, %r` / `lshr i64 %.0.i, 3` with `llvm.umin.i64(..., max_pages)`, and
the rest of the function is the original text.

## Results

Only what `windows.csv` of each cohort shows; nothing is predicted.