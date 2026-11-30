# Missing case 5 userspace reproducers on will (RQ7)

Question: can the previously missing regression executables run inside and
outside the census-selected view?

Setup: c6426300d8's tracked overlayfs selftests, unchanged source and Makefile,
the installed host userspace compiler and libcap. The existing view command
now offers an explicit userspace-only build action, using two parallel make
workers and one output set at inputs/correctness/case5/overlayfs. It invokes
no Kbuild, headers build, image producer or kernel compiler. The view runner
stages these programs and their runtime dependencies through its existing
file map. Original retained executables and raw records remain untouched.

| Executable | Build | Inside/outside |
|---|---|---|
| dev_in_maps | Job 1425: build 0, ELF check 0, 21,400 bytes | Not run |
| set_layers_via_fds | Job 1425: build 0, ELF check 0, 135,072 bytes | Not run |
| CVE-2023-0386 | Public FUSE reproducer still to prepare | Not run |
| CVE-2022-0847 | Public disposable-file reproducer still to prepare | Not run |
| CVE-2016-5195 | Public disposable-file reproducer still to prepare | Not run |

The old mremap_vdso SKIP remains a SKIP. Compilation is not execution or
defect reproduction. Runtime tier flags must come from normal admission and
the actual loaded-program receipts; the old trusted view is not relabelled
verified. Guest data disk and the original view runtime package are absent
on will at intake, so no guest is submitted from this preparation.

Job 1425/trial1795548295206848252 ran committed 3057a71301 and returned 0.
Both userspace compilations completed in under one second, in parallel with
the existing functional jobs and without a quiet marker. The compiler log,
make command, ELF descriptions and queue receipt accompany this report.
No reproducer was executed on the host. The shared code is committed before
the job, and the two binaries remain in the single canonical output set.

## Upstream memory and pipe selftests, 2026-11-24

Following the current assignment to use upstream kernel selftests, job
1450/trial1795550857761660301 compiled the three tracked userspace programs
below concurrently from committed 59c744841d. Each build and ELF check
returned 0. Canonical binaries are under
`inputs/correctness/case5/memory-splice/`; complete commands, compiler logs,
ELF descriptions and queue receipt are in `memory-splice-1450/`.

| Program | Bytes | Purpose | Guest result |
|---|---:|---|---|
| splice_read | 16,360 | Upstream file-to-pipe transfer | Native 1463 returned 0, bytes match |
| cow | 66,000 | Upstream copy-on-write regressions | Native 1463 returned 1, pagemap unavailable |
| gup_longterm | 52,016 | Upstream long-term page-pin regressions | Native 1463 returned 0, all 24 skipped |

The mm builds use the upstream source/support files and flags. Optional
liburing is absent on this host, recorded in the external local_config.h;
affected upstream subtests may skip. The compiler emitted header macro
redefinition warnings, retained in full. Kernel source and its generated
headers were untouched. There were three explicit userspace compiler commands;
kernel/image CC, LD and AR commands were zero. These are regression tests,
not substitutes for the three historical public reproducer results above.

The original kselftest archive is absent on will. The availability record
now preserves that absence while staging the five newly compiled programs.
Historical mremap SKIP is unchanged; it is not a new execution on will.

The existing retained-map adapter prepared the 1368 requested definition
entries from the restored export map, without compilation. `--prepare-view`
sets their manifest request to verified using the existing census-selected
name set. The inside arm invokes the installed loader's existing
`--load-verified-tiers` mode; actual normal admission and publication remain
unmeasured. A normal refusal is retained as a failure rather than requesting
automatic trusted fallback for that selected entry. Unreplaced image callees
still have the baseline's tiers, so this is not complete verified isolation.

Native outside, AOT outside and AOT census-view commands each passed their
shell preparation with the restored service disk at
`raw/will-run-preparation-20261124/service-data/e4/disk.raw`. Fresh run names
are `20261124-will-case5-{native-out,aot-out,aot-census-view}-selftests` beneath
`raw/usecase-applications/`. They preserve existing workload parameters and
the separate nginx/PostgreSQL peers. Their job ids and observed verdicts
will be recorded after submission/execution. No paper or frozen input changed.

| Arm | Job / trial | Actual state |
|---|---|---|
| Native outside | 1455 / 1795551351431218962 | Boot failed: IO-APIC timer panic before workload execution |
| AOT outside | 1458 / 1795551452478707139 | Guest exported; controller failed after premature server stop |
| AOT census view | 1459 / 1795551457811225549 | Guest OOM, process 137, publication not attempted |

The first AOT outside guest 1458 exported real test outputs but its controller
failed before a publication receipt: the nginx client ended at guest uptime
77.54 s, while the before-publication capture began at 78.80 s, after nginx
had already been stopped. This is an experiment controller lifetime defect.
The shared container runner now holds services through its final capture,
then stops them; workload commands and their 30-second windows stay unchanged.

1458's upstream test results remain separate: dev_in_maps and splice_read
returned 0; set_layers_via_fds returned 1 (5 pass, 2 fail); cow returned 1
because opening pagemap failed; gup_longterm returned 1 (8 fail, 16 skip).
The frozen configuration explicitly has CONFIG_PROC_PAGE_MONITOR unset.
The long-term pin test's local mkstemp path embedded the absolute host source
path via __FILE__; the userland builder now compiles from its source directory
with relative source names, matching upstream invocation and preserving local
temporary-file semantics. It does not edit the test or kernel. Job 1461 rebuilt
the same canonical three binaries and all build/ELF checks returned 0; the old
1450 commands and outputs are retained. Corrected guests use fresh `-r2` names.
Neither the configuration-limited tests nor the two overlayfs failures are
reported as successful isolation or defect reproduction.

The inside run 1459 exported its partial loading receipt and guest OOM log
in `aot-view-1459/`. Its receipt records 1,067 verified loads, zero trusted
loads, and `publication_attempted: false`, linked/restored entries 0/0.
Guest OOM killed python3.12 and then image-link; the outer publication process
status is 137. The progress receipt's returncode 0 is not a completed success.
Its 301 pipeline_bugs entries are unfinished placeholders after the kill, not
301 independently observed verifier refusals. No container workload or peer
service result follows from this run. Verified loads demonstrate the requested
normal-loading mode, not a successfully published verified view. No inside
retry of this known OOM input is submitted; its frozen 2 GiB setting remains.

The last retained OOM snapshot reports slab_unreclaimable=454054 pages,
while image-link has 3672 anonymous RSS pages (14688 kB), with total RSS
4096 pages. The dominant observed pressure is therefore kernel memory;
this log does not identify its individual slab owners. It does not support
an assertion that freeing user-space verifier log buffers would make the
same complete view fit. No loader change or repeated inside arm was made
on that assumption.

The two overlayfs failures have the same assertion locations in both outside
arms; overlay-assertions.csv records them. set_override_creds_nomknod stops
at FSCONFIG_CMD_CREATE returning -1 (selftest line516), before mknodat and
its expected EPERM at524--525. The raw kernel logs include "failed to clone
upperpath", but the test does not retain that fsconfig call's errno or join
each kernel message to a test PID. This is a mount-setup failure, not evidence
that the later device-node operation was blocked by the view.

set_layers_via_detached_mount_fds reaches its mountinfo scan and fails the
layers_found assertion at711, then teardown also fails rmdir. Its source
mounts tmpfs at /set_layers_via_fds_tmpfs, builds upper/work under u/upper
and u/work, but scans mountinfo for /tmp/u, /tmp/w and /tmp/l* strings.
That visible fixture/expectation mismatch needs distinction from kernel
data corruption or successful exploit prevention. The original mountinfo
text was not retained, so its exact rendered form cannot be reconstructed
from this result. No selftest, kernel or fixture was changed for this read.

The corrected outside Native command is job 1463/trial1795552153826704870,
raw `20261124-will-case5-native-out-selftests-r2`; the corrected AOT outside
command is job 1464/trial1795552210937629788,
raw `20261124-will-case5-aot-out-selftests-r2`. Both reside beneath
`raw/usecase-applications/`, keep the original service commands and windows,
and use the canonical binaries rebuilt by 1461. Their CLI/shell preparation
passed. The complete inside/outside comparison remains open.

## Corrected Native outside result, job 1463

1463 completed with launch/controller status 0, container overlay/root mount
0/0, container file readback 0, sampled HTTP byte comparisons 0, and
pg_amcheck 0. The complete guest archive, serial, host context, application
metrics and queue receipt are retained in `native-out-1463/`. The raw tree
path is `raw/usecase-applications/20261124-will-case5-native-out-selftests-r2`.
The changed controller kept services alive until the final byte captures;
the original 30-second client commands were unchanged. This run builds no
image or kernel; worker CC/LD/AR are 0/0/0.

`guest-results.csv` preserves each upstream program's outcome. dev_in_maps
and splice_read returned 0, and the spliced output equals the file-operation
record's expected bytes. set_layers_via_fds still has 5 pass / 2 fail.
cow exits 1 because pagemap is unavailable in the frozen configuration.
gup_longterm now returns 0 with 0 pass / 0 fail / 24 skip: fixing the local
temporary-file path removed the prior eight fixture failures, but supplies
no successful page-pin test. Historical mremap has not been rerun.

The services were under concurrent host work: selected nginx p99 1590 ms,
peer nginx p99 1530 ms, with 40 and 61 timeout errors respectively. These
absolute observations are retained; they do not establish zero service
errors or an isolated performance result. PostgreSQL completed with
pg_amcheck success. This is the Native outside control only; the verified
inside publication remains the failed 1459 attempt.

## Corrected AOT outside result, job 1464

1464 completed with launch/publication-controller 0/0, container file check
0 and pg_amcheck 0. Its upstream test outcomes match Native 1463: dev_in_maps
and splice_read return 0; set_layers_via_fds has the same two failed assertions
(mount creation after dropping MKNOD capability, and detached-layer paths
missing from mountinfo); cow cannot open pagemap; gup_longterm reports all
24 skipped. The assertions are retained as failures, with no inferred kernel
bug or rewritten expectation. Full evidence is in `aot-out-1464/`, with raw
path `raw/usecase-applications/20261124-will-case5-aot-out-selftests-r2`.

The controller lifetime repair is exercised by both real outside guests:
the final HTTP byte captures and database checks completed. Client timeouts
remain in the application metrics; these concurrent-host observations are
not a clean timing cohort or an inside/outside speedup. Kernel/image
CC/LD/AR are 0/0/0. Both outside arms have now run; the inside comparison
remains incomplete because 1459 never published its requested view.

1455's serial log, memory record, manifest, queue receipt and worker failure
are retained in `native-out-1455/`. The panic recommends different boot
options, but this experiment keeps its frozen configuration. It supplies no
container, selftest, latency or integrity result. The two AOT attempts use
their original prepared commands; runtime verified-tier admission is still
pending. These are functional/diagnostic runs, not an isolated performance
comparison.

The retained1459 OOM allocation stack supplies a narrower observation:
__kmalloc_cache_noprof -> bpf_is_state_visited -> do_check_common ->
do_check_main -> bpf_check -> bpf_prog_load. The current pinned source
places bpf_is_state_visited in kernel/bpf/states.c, with SCC-backedge and
visited-state-list allocations followed by verifier-state copies. This
establishes that the failed allocation request came from verification state
visitation; it does not assign all unreclaimable slab pages to those objects
or distinguish peak state growth from an earlier leak. No machine-PC-to-C
allocation-site mapping or per-slab owner census was collected.

The partial publication receipt's final verified function record is not a
timestamped current-load marker and cannot identify the inflight program.
The301 unfinished placeholders remain non-verdicts. Filtered allocation
stacks and source-location limits are retained in aot-view-1459/oom-allocation*.
No budget, load-order, memory setting, image or source mechanism was changed,
and no repeat of the OOM arm is submitted. A userspace log-buffer cleanup
therefore remains unproved as a remedy for the observed kernel pressure.

## Eight more upstream userspace programs, and the outside arm on will

Job 1616/trial1795571611985785840 compiled eight upstream mm/x86 userspace
programs with the pinned headers, in parallel, into the single canonical set
`inputs/correctness/case5/mm/`: test_mremap_vdso, mremap_dontunmap,
map_populate, mseal_test, mrelease_test, madv_populate, file_stressor and
mlock-random-test. All eight build and ELF checks returned 0; the compiler
logs, exact argv and ELF descriptions are under `raw/case5-mm-build-1616` and
in `build.json`. Kernel/image CC, LD and AR were zero. The first attempt 1615
failed on an argv shape defect in the build action, retained and fixed in the
same action; it compiled nothing.

The outside arm with all thirteen programs is job 1618/trial1795574164636379895,
`20261125-will-case5-mm-native-out-r2`. It returned 0 with launch and
publication 0, nginx/peer/Pg clients error 0 and pg_amcheck 0. Per-program
results are in `guest-results-mm-1618.csv`:

| Program | rc | Last line |
|---|---:|---|
| dev_in_maps | 0 | pass:1 fail:0 |
| set_layers_via_fds | 1 | pass:5 fail:2 (unchanged from 1463/1464) |
| test_mremap_vdso | 0 | "ok 1 # SKIP Could not open /proc..." |
| mremap_dontunmap | 0 | pass:5 |
| map_populate | 0 | pass:2 |
| mseal_test | 0 | pass:86 |
| mrelease_test | 0 | pass:1 |
| madv_populate | 1 | bail out: /proc/self/smaps unavailable in this rootfs |
| mlock-random-test | 1 | bail out: smaps unavailable |
| file_stressor | 143 | Terminated by the arm's 40 s timeout |
| splice_read | 0 | retained lower bytes match |
| cow | 1 | pagemap unavailable (unchanged) |
| gup_longterm | 0 | all skipped (unchanged) |

Four programs reach a real conclusion on this rootfs and are new evidence:
mremap_dontunmap, map_populate, mseal_test and mrelease_test. madv_populate
and mlock-random-test need `/proc/self/smaps`, which the frozen initramfs does
not mount; file_stressor exceeds the arm's unchanged 40 s timeout. Those three
are recorded as environment limits, not as kernel failures, and no program's
flag or timeout was changed to make it pass.

The inside (verified-view) arm is 1621; `aot-census-view` holds the retained
1368-definition package (all requested `verified`) before the container's
servers start, with the census1802 admission receipts from 1459's partial run.

## Inside arm first attempt, job 1621

1621/trial1795575019919686507 ran `aot-census-view` with the retained 1368
verified-definition package and the same thirteen programs. The loader got to
**1067 verified, 0 trusted** before the guest was killed: the publication
controller exited 137, the same point at which 1459 stopped. The console
retains the per-object loads and JIT addresses up to that point, and the
remaining 301 pipeline entries are unfinished placeholders, not verdicts. No
container arm, no program result and no publication receipt follows from
1621. The 2 GiB guest memory is the frozen plan value; the parcel that
exhausts it is verifier state, as the 1459 allocation stacks already showed.

For the retry only, the arm takes a 4096 MiB guest so the same package can
finish loading. That is a guest size, not a benchmark setting, and the retry
is named separately (1622) so the 2 GiB attempt stays comparable.

## Inside arm completed, job 1622

1622/trial1795575504233537498 ran the same `aot-census-view` arm at 4096 MiB
guest memory and returned 0 (`20261125-will-case5-mm-aot-view-02`). The
retained 1368-definition package loaded **1368 verified, 0 trusted, 0
refused**; publication linked and restored 1334 entries with publication and
restoration errors 0 and pipeline bugs 0. All four byte phases and pg_amcheck
were 0, and the container hook's own checks returned 0 (overlay mount 0,
bind 0, `container-files.json` bytes equal, mode 0600, namespaces distinct,
server 0); the container's cgroup was `0::/case4-nginx`.

The thirteen programs inside the view produced exactly the same outcomes as
the Native outside arm (`inside-outside-1622.csv`, 13/13 identical):

| Program | Outside 1618 | Inside 1622 |
|---|---:|---:|
| dev_in_maps | 0 | 0 |
| set_layers_via_fds | 1 (5 pass, 2 fail) | 1 (5 pass, 2 fail) |
| test_mremap_vdso | 0 (skip) | 0 (skip) |
| mremap_dontunmap | 0 | 0 |
| map_populate | 0 | 0 |
| mseal_test | 0 | 0 (86 passes) |
| mrelease_test | 0 | 0 |
| madv_populate | 1 (no smaps) | 1 (no smaps) |
| mlock-random-test | 1 (no smaps) | 1 (no smaps) |
| file_stressor | 143 (40 s timeout) | 143 (40 s timeout) |
| splice_read | 0 | 0 |
| cow | 1 (no pagemap) | 1 (no pagemap) |
| gup_longterm | 0 (all skip) | 0 (all skip) |

Service values for the two arms (`services-inside-outside-1622.csv`): nginx
8778.7 -> 5932.42 req/s and p99 12.53 -> 54.11 ms; the trusted peer nginx
9525.65 -> 7164.05 and 12.00 -> 50.89 ms; PostgreSQL 657.03 -> 507.28 TPS and
p99 92.24 -> 132.28 ms. Host load1 was 3.37 outside and 5.19 inside
(runqueue wait 21.3 vs 59.5 ms), so these two runs differ in host conditions
as well as in the arm. They are absolute observations of one run each, not a
paired inside/outside ratio; the four GiB guest is also larger than the
outside arm's 2 GiB.

What this establishes for case study 5: the verified tier really carried the
whole retained view (1368/1368 verified, no trusted fallback, no refusal) in a
guest that also ran the container and all thirteen programs; and on this
rootfs every one of those programs behaves identically inside the view and
outside it. What it does not establish: a per-function proof that each
program entered a replaced body, an isolated performance comparison, or a
defect-reproduction difference. Item 19-style provenance for these functions
is unchanged, and the three environment-limited programs are unchanged
environment limits.

## Every case 5 run on will, by job id and path

`runs.csv` names each run: job id, trial, arm, the raw path beneath
`/workspaces/store/trees/edit-loop-native`, its return code and a one-line
note. The inside view is 1622 (`20261125-will-case5-mm-aot-view-02`), the
outside Native arm is 1618 (`20261125-will-case5-mm-native-out-r2`), and the
two AOT outside arms from the previous day are 1464 with 1463 as its Native
counterpart; all four are retained, and the two failed inside attempts (1459
at 2 GiB, 1621 at 2 GiB) are listed rather than dropped.

Three things differ between the inside arm and the outside Native arm, listed
in `arm-differences-1622.json`: the image (AOT with the verified view vs
Native), the guest size (4096 vs 2048 MiB, raised only because the retained
view exhausted 2 GiB during verification) and the publication itself. The
service numbers therefore cannot be attributed to the view; the program
outcomes can be compared as outcomes and are identical. A paired cohort at one
guest size and one host load is still missing.

## Queue record location

The submission and completion records are retained under `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view/reproducers-will-20261124`, mirroring their original relative paths. This set contains 1 requests and 8 receipts; recorded return codes: 0 = 5, 1 = 3. Their original local reader paths remain aliases. These are queue outcomes, with the workload evidence and reported numbers retained separately; this move adds no execution.

## Recorded execution inputs

[config-01.json.gz](config-01.json.gz) from `/workspaces/store/trees/edit-loop-native/raw/orchestration-records-20261130/experiments/case5-verified-view/reproducers-will-20261124/queue-request.json`. These snapshots retain the original command arguments, working directory and declared queue resources. Queue bookkeeping remains in the raw record locations above. They document the retained inputs; no command or cohort is executed by this packaging step.
