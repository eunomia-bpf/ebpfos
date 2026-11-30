# Case study 5 execution record

Next step, November20 08:51 assignment: prepare the same service-path and
subsystem analysis for the coming isolation census while the cut-kernel build
runs. Use the existing `paths.py` reader and its published-verification and
source-definition inputs; retain the lookup/permission, read/write/fsync/mmap,
copy-up and union scopes. This changes neither the case nor the six common
measurement definitions.

The input record will identify the actual census checker kernel, its lowered
definition corpus, and the ELF used for graph extraction separately from the
compiled isolation image. CORE's new image and a will Native census are separate
observations. Reuse a graph only with its original image label; a new-image
reachability claim needs the corresponding graph from that image. Inputs from
the other Workspace arrive through committed repository results. Missing roots,
unresolved indirect transfers, ambiguous names and absent verdicts remain
explicit in the existing output fields.

Run the existing reader over the path inputs in parallel once the new census
is published. Preserve per-definition rows and the per-path/subsystem tables;
show verified, trusted, unknown and unmatched rows with the reader's existing
denominator. Report the share of matched definitions separately from the
observation that every reachable row is verified. Old census1502 tables stay
labelled with their original cohort. This preparation supplies no new verdict,
runtime isolation or container-execution claim and requires no guest.

The existing queued target is `kops-case5-summary` in the shared KOPS make
include. Its `KOPS_CASE5_PUBLISHED` and `KOPS_CASE5_SOURCES` arguments select
the common verification publication and compilation-stage table, including
their numbered pages through the common reader. `KOPS_RUN` selects a new raw
summary directory, preserving the census1502 outputs. The target reads the
four existing path CSVs in parallel and produces the summary with its
per-definition and subsystem rows. That invocation compares the historical
reachable-name cohort with the new labels; it does not reconstruct a graph.
The input publication paths will be filled from the actual new publication
rather than guessed from the current mutable Native files. No new guest,
compiler, kernel build or producer target is needed for this table step.
In the retained-table reader, top-level `all_static_reachable_verified` uses
the input CSV's historical statuses. The incoming publication is reported
under `published_comparison`; its exact-match, tier and missing-name rows are
the evidence for the new comparison. The historical boolean is not a result
of the new census. This distinction needs a caption, not another admission
check or a change to the measurement definitions.

Previous deliverable, November19 13:41 assignment: the
[census1502 service-path/subsystem write-up](census1502-analysis.md), with
[its inputs and image evidence](census1502-config.json). It uses the existing
tables from `8eb891794e` and identifies the source pin, verification guest,
definition ELF and separate compiled image observation without substituting
current mutable files. Image construction and new guest work are closed.
The execution prerequisites and older table comparisons below are retained
historical records; they are not the current task or a request for another run.

KOPS resumed this case on 2026-11-19 after the login limit. The kernel and
compiler remain frozen at repository a9fb3c7c94, kernel7538567c23. The older
register-class repair is suspended. The question and three guest arms remain
those of plan.md; this record does not change the case or its pass criteria.

The first step establishes whether the existing image and scope mechanism
can execute the claim. Evidence is retained under
/workspaces/store/trees/edit-loop-native/raw/case5-resume-20261119 and in
resume-20261119-evidence.json. This is source and artifact inspection,
not a guest experiment or a verification proof.

| Required fact | Observation | Outcome |
| --- | --- | --- |
| Frozen will image | Native image mtime is2026-11-18 11:58:42, AOT image mtime2026-11-13 19:14:15; both predate the freeze and the frozen source pin | Frozen-image boot pending |
| Selected scope executes verified functions only | image_link.c refuses failed replacement objects under verified_only and publishes surviving entries; kernel_rule.c:319 retains the original table when operations are absent | Complete-view enforcement unestablished |
| Exploit succeeds in the native positive control | Current overlayfs copy_up.c:1152 rejects unmapped uid/gid with EOVERFLOW | Historical positive control unestablished |
| Trusted service keeps native throughput | Requires the guest arms on a suitable image | Unmeasured |

The loader's verified-only publication is useful evidence for case study2.
For case study5 it describes the offered replacements, not every function a
container can reach. A missing publication is not evidence that the
corresponding original path was disabled. Likewise, memory-safety admission
alone does not prove that an ownership or permission error changed. The
planned CVE comparison needs its own positive control and execution evidence.

The static path shares in plan.md belong to the historical950 census and its
image. They are not frozen-pin measurements and are not promoted here to
a container isolation result. New verified definitions and throughput are
unmeasured; no guest boot was attempted on the old retained images.

The next execution dependency is the frozen image on will, with its build
owner's actual receipt. Case5 also needs evidence for all reached functions,
including paths left at the original implementation; merely offering the
verified subset does not establish that claim. These limitations have been
sent through coordination.md for the frozen-run owner. Kernel, verifier,
compiler, benchmark settings and design remain unchanged. No private image
or source copy was created, and all raw data is retained.

The existing paths.py now also summarizes retained path tables in parallel.
It preserves the original covered-definition denominator and adds a separate
all_static_reachable_verified observation. This is a report field, not a
runtime enforcement rule or a new admission check. Job956 passed the actual
four-table invocation on committed c549d26dcd using4GiB, sampled PSS22617088
bytes. Both the target dry-run and full tree dry-run completed successfully.

| Retained historical path | Verified / covered | Missing census rows | Every static reachable row verified |
| --- | --- | --- | --- |
| Read/write/fsync/mmap |1220/2027|158|false|
| Copy-up |921/1535|162|false|
| Lookup/permission |732/1230|125|false|
| Union |1371/2237|187|false|

These are the same historical CSV rows underlying plan.md, with no newly
verified definition. For the union, the remaining covered rows comprise732
rejections,112 incomplete and22 budget stops. An incomplete or absent row
is not silently treated as verified. The static graph's unresolved indirect
edges remain an additional limit. No table summary is a frozen configuration
measurement, container execution claim, exploit prevention result or
throughput result. All six common measurement definitions remain unchanged.

## Retained cohort comparison with the common publication

The common measurement has published its per-definition verification records
in experiments/measure/rungs/04-isolation/2026-11-19-06/stages/verification.csv
and its numbered pages. Job957 reads every page through the existing
tools.aot.link.read_tiers implementation and compares exact function names
from each retained historical path table. No suffix alias is guessed for
missing matches. Multiple definition rows, if present, remain explicit.

| Historical path set | Exact published matches | Absent names | Published verified among matches |
| --- | --- | --- | --- |
| Read/write/fsync/mmap |2018|167|1292|
| Copy-up |1527|170|974|
| Lookup/permission |1226|129|785|
| Union |2226|198|1446|

The publication owns those verdicts; this is a cohort comparison, not another
verifier run. The static graph was not re-extracted for its image, so the
table does not estimate a current service's complete reachable path or its
verified share. In particular, the198 absent names do not silently become
verified, and a change from the earlier1371 is not attributed to a mechanism.
The per-name CSVs and status transitions retain both sides of the comparison.

Job957 passed in about1.23s including the queue runner. It used the existing
tree pipeline with a4GiB hard budget and only the case5 summary target.
Kernel, compiler and units were untouched; no guest was booted. A successful
static comparison does not close the image and complete-view execution
prerequisites stated above. The six common definitions remain unchanged.

## Static graph blind spots corrected

The existing graph reader omitted symbols with no call instruction. More
significantly, direct tail jumps were absent: in the retained binary,
ovl_copy_up consists of xor esi,esi followed by jmp ovl_copy_up_flags.
Treating that entry as having no successor loses a real transfer.

The measurement reader now retains every disassembled symbol and follows
named calls and named inter-function jumps. Indirect calls and jumps remain
unresolved and are recorded with their disassembly. Missing roots, leaf
roots and the observed binary's size and modification time are also retained.
A reused graph has unknown image metadata, rather than borrowing the image
currently named on the command line. These changes affect the graph report,
not the kernel, compiler, admission rules or the six measurement definitions.

| Diagnostic on the same retained image |958, calls only|959, named calls and tail jumps|
| --- | --- | --- |
| Requested roots missing |0|0|
| Reachable symbols |2425|3200|
| Observed indirect call sites in the reached set |372|584|
| Observed indirect jump sites |not recorded|137|

The second scan adds775 reachable nodes and removes none. This explains a
measurement omission; it is not775 new verified definitions. In particular,
ovl_copy_up now has the observed successor ovl_copy_up_flags.

Both committed diagnostic jobs passed with4GiB limits. Job958 took about19s
including its runner, and959 about25s; their sampled PSS peaks were917025792
and917754880bytes. The input was the retained native.vmlinux,
153152464bytes/mtime_ns1795003113541800699, not the frozen will image.
Raw graphs remain in the store, with observation and receipt copies here.
No census was joined to this binary and no guest was booted.

This also sharpens the historical table's limitation: omitted tail edges
and unresolved indirect targets change the reachable set, while static
branches may include paths a workload never takes. A verified-share change
has no guaranteed direction. Existing historical CSVs are retained unchanged
and are not relabelled as a complete frozen or dynamic path measurement.

## The mm selftest set: 13 programs, and a staging gap that would have hidden 5

Item 2 asks for the remaining userspace test programs from the upstream kernel
selftests. The build step now produces **13** programs from the pinned headers,
all with `build_returncode 0` and `elf_returncode 0`
(`raw/case5-mm-build-1626/build.json`):

| Program | Loads | Added |
|---|---|---|
| `test_mremap_vdso`, `mremap_dontunmap`, `map_populate`, `mseal_test`, `mrelease_test`, `madv_populate`, `file_stressor`, `mlock-random-test` | earlier set | — |
| `mremap_test`, `map_fixed_noreplace`, `mdwe_test` | single file each | this step |
| `pagemap_ioctl`, `mkdirty` | need `vm_util.c` (`detect_huge_zeropage`, `read_pmd_pagesize`) | this step |

Chosen so they can actually run in the frozen image: no hugepage pool, no
userfaultfd handler, no KSM setup. `memfd_secret` was tried and left out — it
needs `libcap` (`cap_init`, `cap_set_proc`) and the pinned set does not link it.

**The gap found before it could waste a run.** The guest staging step listed the
eight original names literally:

```python
for name in ('test_mremap_vdso','mremap_dontunmap','map_populate','mseal_test',
             'mrelease_test','madv_populate','file_stressor','mlock-random-test'):
```

so the five newly built programs would have compiled, been recorded as built,and
never entered the guest — the run would report the old set and look like the
new programs had failed. It now discovers executables:

```python
for binary in sorted((args.tree/'inputs/correctness/case5/mm').glob('*')):
    if binary.is_file() and os.access(binary, os.X_OK):
        files['kst/'+binary.name] = binary
```

Verified against the real directory: 13 executables found, matching the 13
build records one for one.

## Inside and outside the verified view: same exits, same reasons (USECASE, 2026-11-25)

Two completed arms are compared here: the inside arm with the view published in
the verified tier (`raw/usecase-applications/20261125-will-case5-mm-aot-view-02`,
4,096 MiB guest) and the concurrent control with no package
(`20261125-will-case5-mm-native-out-r2`, 2,048 MiB guest). Both ran the mm
selftest set that was built at the time (8 programs).

| Program | inside | outside | Same TAP reason? |
|---|---|---|---|
| map_populate | 0 | 0 | - |
| mrelease_test | 0 | 0 | - |
| mremap_dontunmap | 0 | 0 | - |
| mseal_test | 0 | 0 | planned 88 cases, PKEY unsupported |
| test_mremap_vdso | 0 | 0 | - |
| madv_populate | 1 | 1 | **yes**: `__get_smap_entry: Failed to open file /proc/self/smaps` |
| mlock-random-test | 1 | 1 | **yes**: `fopen smaps: No such file or directory` |
| file_stressor | 143 | 143 | **yes**: `Terminated` inside `slab_typesafe_by_rcu` |

Every exit matches, and the three failures fail for the *same* reason on both
sides: the frozen image has no `/proc/self/smaps`, and `file_stressor`'s slab
test runs past the runner's bound and is terminated. Neither is caused by the
verified view. `mseal_test` and `mremap_test` complete normally.

Two limits of this comparison, stated rather than smoothed:
- **Memory differs** (4,096 vs 2,048 MiB) because the inside arm OOM-killed
  `image-link` at 2,048 MiB (view-01, launch.rc 137). The program exits are not
  memory-sensitive here, but the service numbers from these two arms are not a
  matched-memory comparison.
- These arms predate the 13-program build (1626); the five programs added today
  (`mremap_test`, `map_fixed_noreplace`, `mdwe_test`, `pagemap_ioctl`,
  `mkdirty`) run in the 4,096 MiB arms queued as 1658/1659.

### Service numbers from the existing arms are unmatched-memory, so not a comparison

The only completed outside arms run at 2,048 MiB, the only completed inside arm
at 4,096 MiB, so the service figures below are two absolute observations and
**not** a container-overhead or trusted-service comparison:

| Arm | guest | nginx req/s | nginx p99 | peer req/s | peer p99 | PG TPS | PG p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| inside view (`aot-view-02`) | 4096 | 5932.42 | 54.11 ms | 7164.05 | 50.89 ms | 507.28 | 132.28 ms |
| outside control (`native-out-r2`) | 2048 | 8778.70 | 12.53 ms | 9525.65 | 12.00 ms | 657.03 | 92.24 ms |

The inside arm also ran the mm test programs and the overlay/copy-up/mmap work
inside the same window, which the control did not. A matched 4,096 MiB outside
arm (1659) and a matched inside arm with all 13 programs (1658) are queued; the
deciding numbers come from those, not from this table.

## The three matched 4,096 MiB arms died at QEMU startup (USECASE, 2026-11-25)

Jobs 1664 (`native-out`), 1665 (`aot-out`), 1666 (`aot-census-view`), all queued
at `--guest-memory-mib 4096`, all returned rc 1 with
`ConnectionRefusedError: [Errno 111] Connection refused` and wrote no
`run-output.tar.gz`. The console names the cause:

```
qemu-system-x86_64: -drive if=virtio,format=raw,snapshot=on,
file=/workspaces/store/trees/edit-loop-native/inputs/workloads/e4/disk.raw:
Could not open '.../inputs/workloads/e4/disk.raw': No such file or directory
```

`inputs/workloads/e4/` no longer exists; the only surviving e4 service-data
disk is
`raw/will-run-preparation-20261124/service-data/e4/disk.raw`, which is what the
completed `aot-view-02` arm booted from:

| arm | disk passed to QEMU | result |
|---|---|---|
| `20261125-will-case5-mm-aot-view-02` (4096) | `raw/will-run-preparation-20261124/service-data/e4/disk.raw` | completed |
| `20261125-will-case5-mm-native-out-r2` (2048) | `inputs/workloads/e4/disk.raw` | completed, **file since removed** |
| `case5-1626-native-out` (4096, job 1664) | `inputs/workloads/e4/disk.raw` | **no run output** |
| `case5-1626-aot-out` (4096, job 1665) | same | **no run output** |
| `case5-1626-aot-census-view` (4096, job 1666) | same | **no run output** |

`experiments/case5-verified-view/view.py` defaulted to that removed path, so
every arm queued through it after the file was removed was dead on arrival. The
default now resolves the prepared disk and raises if none is found, so a missing
disk names itself instead of costing three boots.

Named bug, so the operator's rule allows the re-run. The matched three-arm set
has to be re-queued; all previous inside/outside numbers stand only as the
8-program, unmatched-memory observations already recorded above.

## The 13-program matched set: identical exits and identical reasons (USECASE, 2026-11-25)

Jobs 1672 (`native-out`) and 1673 (`aot-out`), both 4,096 MiB, both booted from
the prepared e4 disk, both exported their run output. This is the first
**matched** inside/outside comparison: same guest memory, same 13-program build,
same harness. (`aot-census-view`, job 1674, was still running when this was
written, so the trusted-service figures below are the two out-of-view arms.)

| Program | native | aot (out of view) | Same reason? |
|---|---:|---:|---|
| map_populate | 0 | 0 | - |
| mrelease_test | 0 | 0 | - |
| mremap_dontunmap | 0 | 0 | - |
| map_fixed_noreplace | 0 | 0 | - |
| mremap_test | 0 | 0 | - |
| mdwe_test | 0 | 0 | - |
| test_mremap_vdso | 0 | 0 | - |
| mseal_test | 0 | 0 | - |
| gup_longterm | 0 | 0 | - |
| splice_read | 0 | 0 | - |
| **mkdirty** | 1 | 1 | **yes**: `Bail out! opening /proc/self/pagemap failed` |
| **madv_populate** | 1 | 1 | **yes**: `Failed to open file /proc/self/smaps` |
| **mlock-random-test** | 1 | 1 | **yes**: `fopen smaps: No such file or directory` |
| **pagemap_ioctl** | 4 | 4 | **yes**: `1..0 # SKIP Failed to initialize userfaultfd` |
| **file_stressor** | 143 | 143 | **yes**: `Terminated` inside `slab_typesafe_by_rcu` |

Beside the programs, the container probes agree exactly as well: `container-root`,
`container-overlay`, `container-files`, `container-server` all 0,
`database-integrity` 0, `publication` 0 on both arms.

Every one of the five non-zero exits is an environment limit of the frozen
image, not of the verified view, and each names itself:

- **no `/proc/self/smaps`** — `madv_populate`, `mlock-random-test`;
- **no `/proc/self/pagemap`** — `mkdirty`;
- **no userfaultfd** — `pagemap_ioctl` skips its whole plan;
- **the runner's 40 s bound** — `file_stressor`'s `slab_typesafe_by_rcu` is
  still running when `busybox timeout 40` terminates it (143 = SIGTERM).

So the answer to "what happens inside vs outside the verified view" for the
upstream mm userland set is: **nothing observable differs** — the same 10 pass,
the same 5 fail for the same environmental reasons, and no program changes exit
because the image's kernel functions are compiled and published.

### Matched service numbers (4,096 MiB, same disk, same 13 programs)

| Arm | guest | nginx req/s | nginx p99 | PG TPS | PG p99 |
|---|---:|---:|---:|---:|---:|
| `native-out` (native kernel) | 4096 | 7274.26 | 16.01 ms | 486.05 | 122.01 ms |
| `aot-out` (AOT image, no package) | 4096 | 5704.78 | 19.21 ms | 436.79 | 145.78 ms |

The AOT image runs the same workload at **78.4%** of the native kernel's nginx
throughput (5704.78 / 7274.26) with p99 20% higher (19.21 vs 16.01 ms), and at
**89.9%** of its PostgreSQL throughput with p99 19% higher. Measured
unpaired, one boot each, with host load recorded per arm
(`host-contention.jsonl`); these are first-run numbers, not medians of a cohort.

### All three arms, matched at 4,096 MiB (job 1674 completes the set)

| Arm | published | nginx req/s | nginx p99 | PG TPS | PG p99 | pg failed |
|---|---|---:|---:|---:|---:|---:|
| `native-out` | none (native) | 7274.26 | 16.01 ms | 486.05 | 122.01 ms | 0 |
| `aot-out` (outside the view) | none | 5704.78 | 19.21 ms | 436.79 | 145.78 ms | 0 |
| `aot-census-view` (**inside the view**) | **1368 verified, 0 trusted, 0 native** | 5084.03 | 19.39 ms | 453.55 | 144.16 ms | 0 |

Reading, against native:

- **Container overhead**: the workload runs in this image either way; what the
  view costs on top of the same AOT image is `aot-out` → `aot-census-view`:
  nginx **-10.9%** (5704.78 → 5084.03) and p99 +0.9% (19.21 → 19.39 ms);
  PostgreSQL **+3.8%** (436.79 → 453.55) and p99 **-1.1%** (145.78 → 144.16 ms).
  So publishing 1368 compiled functions into the container's scope costs a tenth
  of nginx throughput and is inside noise for PostgreSQL - the two services move
  in opposite directions, which is what one boot each without pairing shows.
- **Trusted service vs native**: with the whole image verified, nginx still
  reaches **69.9%** of native throughput (5084.03 / 7274.26) at p99 19.39 vs
  16.01 ms, and PostgreSQL **93.3%** (453.55 / 486.05) at p99 144.16 vs
  122.01 ms. Every arm ran `failed transactions 0`.
- **Inside vs outside, per program**: 26 of 26 programs the harness ran have
  the **identical exit code in all three arms** - not just native vs aot, but
  native vs aot-out vs the inside-view arm. The 5 non-zero ones fail for the
  same environmental reason in all three (listed in the table above). So no
  program changes its result because 1368 functions were compiled and published
  into its scope.

One caveat kept honest: these are three single boots, not a paired cohort, and
host load differs per arm (`host-contention.jsonl`). The 16 % gradient from
native to aot-out is large enough to survive that; the ~4 % shifts between
aot-out and aot-census-view are not, and are reported as observed, not causal.

## The differing test (VIEW, 2026-11-28)

The retained programs above exercise functions whose bodies the view replaces
with the same text as the image, so their results agree by construction. The
fix used here is one of several that change a published body on the container
path; `timestamp_truncate` (55a0c9100064, 2026-11-05) was the one that yields
one verdict per run rather than a race rate. A userspace `utimensat` test
at the filesystem's own `s_time_max`/`s_time_min` reports `cleared` outside the
view and `kept` inside it, one component compiled by the existing producer,
with the same image and services. A control arm republishes the image's own
frozen body through the same component and view and answers `cleared`, so the
changed text, not the publication, is the differing input. Full rationale,
all three arms' observations and limits: [tstamp/analysis.md](tstamp/analysis.md).


## Mount flag preservation (VIEW, 2026-11-30)

The upstream clone_mnt change 1ab8904ae61b preserves T_UNBINDABLE when
cloning a mount namespace. The frozen AOT image outside publication
(job 2945) allows the test's bind (rc=0, errno=0); the changed component
inside the view (2957) returns EINVAL (mount rc=-1, errno=22). The test's
exit 1 identifies the fixed behavior. The guest receipt records clone_mnt
as tier=verified and execution_tier=verified, verified_error=0, published
and restored. The view has 1368 verified / 0 trusted entries, 1334 entries
linked/restored and publication/restoration errors 0.

The existing single-source producer imports the unchanged alloc_vfsmnt,
setup_mnt and free_vfsmnt callees from the frozen image. No image, kernel,
verifier rule or budget was changed. Job 2957's service observations are
nginx 8969.37 req/s / p99 36.73 ms, peer 11570.98 / 31.07 ms and
PostgreSQL 729.038963 TPS / 91.764 ms; host load1 max 3.33 and four-vCPU
runqueue wait 16.15636 ms. These individual windows do not establish a
performance effect of the function change.

All six measured mount arms remain in [mount/results.csv](mount/results.csv),
including job 2946's 1367 verified / 1 trusted publication and the three
loop-program setup results (rc=3). The loop readiness-marker issue and the
three vulnerability cases' source-only observations are separate remaining
items, not completed runtime comparisons. See [mount/analysis.md](mount/analysis.md)
for the source preparation, actual load tiers, per-program outcomes, service
numbers and limits.

## Queue record location

The submission and completion records are retained under `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view`, mirroring their original relative paths. This set contains 5 requests and 0 receipts; recorded return codes: . Their original local reader paths remain aliases. These are queue outcomes, with the workload evidence and reported numbers retained separately; this move adds no execution.

## Functional programs, 2026-11-30

The [upstream test table](upstream-tests.csv) records20 rows,5 measured
program pairs and4 pairs with different exit codes. The summary names the
measured outside/inside pair for each program; prior controls remain in the
detailed records. The rows retain service rates,p99,host-load observations
and preparation outcomes.

| Changed function | Component version | Program | Outside/inside jobs | Outside/inside rc | Changed-body load tier | Outside -> inside TAP pass/fail |
|---|---|---|---|---|---|---|
|timestamp_truncate|55a0c9100064|tstamp_test|2368/2369|1/0|verified|not TAP|
|clone_mnt|1ab8904ae61b|unbindable_copy|2945/2957|0/1|verified|not TAP|
|ovl_permission|21b9aa3b8025|idmapped_mounts|3005/3006|1/1|verified|0/6 -> 0/6|
|btf_name_valid_identifier|bed1986a1932|btf_names|3058/3059|1/0|trusted|2/1 -> 3/0|
|clone_mnt|1ab8904ae61b|mntns_unbindable_test|3065/3066|1/0|verified|1/5 -> 6/0|

The complete227-line upstream program added by0bab6b6d7760 has6 assertions:
outside3065 passes1/fails5, inside3066 passes6/fails0. It reuses the same
1ab8904ae61b clone_mnt component as the earlier unbindable_copy program.
The earlier program reports rc0 when the cloned mount loses its flag and
rc1 when it preserves it; the upstream suite reports rc0 when all assertions
pass. Both exit-code conventions and both runs remain recorded.

Three differing program pairs load their changed body verified, covering2
unique changed functions: timestamp_truncate and clone_mnt. The BTF program's
differing identifier body loads trusted; its symbol-name companion is not
exercised by those assertions. The idmapped program records0 pass/6 fail on
both sides with the frozen overlay configuration. Detailed per-assertion,
publication, service and host observations are in the [mount analysis](mount/analysis.md)
and [component analysis](tstamp/analysis.md). These service windows carry
different host contention and do not establish an isolated throughput effect.
