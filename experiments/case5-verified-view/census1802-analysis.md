# Case study 5: census1802 labels over the retained container service paths

Question: what share of each retained container service path and source subsystem
has a verified definition, compared with the census1502 tables published in
`8eb891794e`? This is a host-side reanalysis of the same historical reachable-name
sets; it neither extracts a new graph nor measures a container execution boundary.

## Inputs and identities

- Workspace: phobos-vt, `/workspaces/repository`.
- Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`.
- Census: job **1802**, complete 31,692 rows / 19 batches, 20,980 accepted;
  `/workspaces/store/trees/edit-loop-native/raw/verified-census-04-isolation-20261120T215758Z`.
  Its `progress.json` records the actual Native guest image as 5,006,336 B,
  mtime_ns `1795211259818360614` (2026-11-20 21:47 UTC).
- Verdict and source publications: **committed** `3defefb2c8`,
  `experiments/measure/rungs/04-isolation/2026-11-20/stages/verification.csv`
  and `stages/compilation.csv`, each including every numbered page.
  The running live attempt's dirty working files were not used. Git blobs are
  retained under `raw/case5-retained-paths-census1802-20261121/publication/`.
  The top-level publication's first page is not tracked at that commit, so the
  complete committed verification-stage table supplies the verdicts.
- Compiled image: **04-isolation, relink job 1804**, AOT ELF 176,860,424 B and
  bzImage 6,685,696 B, 2026-11-21 07:14 UTC, relink patch `9f3474274d`.
  This is the image for subsequent guests; 1802 predates this BTF-only relink.
  The publication's recorded 20:17/20:18 image observations describe the earlier
  link and are not relabelled as observations of 1804.
- Baseline: census1502, kernel `7538567c23`, image1495 context, existing
  `census1502-paths.csv` and `census1502-subsystems.csv` at `8eb891794e`.
  See [its analysis](census1502-analysis.md) for the historical binary limits.

The existing `experiments.case5-verified-view.paths` reader ran as queue job
**1852**, four tables in parallel, returncode 0. Its exact command and receipt
are retained as `census1802-1852-request.json` and `census1802-1852-receipt.json`.
Raw summary: `/workspaces/store/trees/edit-loop-native/raw/case5-retained-paths-census1802-20261121/summary.json`.
First attempt1850 failed before reading inputs because the untracked first page
was absent; its raw failure is retained. No compilation or guest occurred here.

## Paths and comparison

Names match only a unique exact published function. Verified share is
verified / exact matches; trusted and unknown stay in that denominator.
Absent and ambiguous names stay separate. Source grouping uses the reader's
first two C-source directory components below `/ebpfos/source`.

| Path | Retained | Matched | Verified | Trusted | Unknown | Absent | 1802 share | 1502 share | Delta pp |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Read/write/fsync/mmap |2185|2010|1217|669|124|175|60.55%|64.02%|-3.48|
| Copy-up |1697|1519|916|522|81|178|60.30%|63.79%|-3.48|
| Lookup/permission |1355|1218|729|424|65|137|59.85%|64.03%|-4.18|
| Union |2424|2218|1368|716|134|206|61.68%|64.96%|-3.28|

Every path has zero multiple matches. The union now has eight fewer exact
matches than1502. These are two censuses across different kernels/corpora,
not a controlled verifier-change effect. The fixed historical name set makes
the comparison readable but does not make the measured definition sets identical.

## Subsystems

All groups for all four paths are in `census1802-subsystems.csv`; the combined
`census1802-vs1502.csv` includes both vintages' counts and share deltas for each
path/subsystem. Selected union groups:

| Subsystem | Matched | Verified | Trusted | Unknown | 1802 share | 1502 share |
|---|---:|---:|---:|---:|---:|---:|
| fs/overlayfs |93|65|22|6|69.89%|72.04%|
| fs (direct files) |273|189|75|9|69.23%|72.16%|
| mm |305|108|178|19|35.41%|38.36%|
| lib (direct files) |176|73|79|24|41.48%|43.75%|
| kernel/sched |111|75|36|0|67.57%|74.77%|
| kernel/cgroup |17|6|9|2|35.29%|47.06%|
| kernel/locking |54|43|11|0|79.63%|79.63%|

The union's 850 matched non-verified definitions comprise 716 trusted and
134 unknown; `mm` alone contributes197. All206 absent names remain visible,
and zero ambiguous matches were found. Per-definition CSVs preserve the exact
name, historical status, new tier/cause, source and subsystem. No name alias
or absent verdict is guessed. Unknown is missing evidence, not a verifier
rejection. Trusted is the publication tier, not a successful verification.

Conclusion: on this retained cohort, the matched verified share is61.68%,
3.28 percentage points below1502. Every path retains trusted, unknown and
absent rows. These numbers establish neither a complete verified container
view nor an isolation or exploit-blocking result. The historical graph omits
unresolved indirect transfers and has known tail-edge limitations; its source
image is not relabelled1804. The common six measurement definitions stay fixed.

## Guest work and the actual execution boundary

The original `plan.md` calls for three arms: native CVE-2023-0386 wrong-owner
positive control, the identical operation in the verified view, and trusted
nginx/PostgreSQL throughput. These remain unmeasured on1804. Inspection found
no case5 guest runner or retained0386/FUSE reproducer; the referenced case1
runner implements allocator configuration and embeds compilation, not this
copy-up experiment. At the pinned kernel, `fs/overlayfs/copy_up.c:1152-1154`
already returns `-EOVERFLOW` for an unmapped uid/gid. Thus the plan's expected
vulnerable-native outcome cannot be assumed for this kernel; a normal copy-up
boot would not establish it, and a second vulnerable kernel would violate the
single-kernel instruction. No source, image or benchmark setting was changed.

CORE labelled profiles1820-1831, then1838-1849, as case5 guest jobs. All twelve
retries have actual queue receipts `DependencyFailed`, empty execution, after
case2 scalar1833 failed. Their commands are fork/file-stat sampling and mapped
page controls from `final-isolation-readers-20261119.json` orders13-24, not
these three arms. They also use a different `PERF_RUN` per profile/compare
instead of one directory per paired comparison. They supply no case5 execution
result and were not duplicated as an isolation proof. The later15:45 coordinator assignment transfers continuation to KOPS, the
sole will assistant lane, including VERIFIED work and these guest arms. The
1502/1802 drop analysis is published separately; will post1100 census1101
precedes further case5 guests. The missing actual case5 inputs remain explicit.
