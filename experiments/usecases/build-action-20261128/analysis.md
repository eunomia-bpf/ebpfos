# W3 Bazel action sandbox status

W2 is complete: the actual five-pair libbpf comparison2211 withdrew under its prewritten median rule (+5.768835522s). W3 now reuses the original623fcce634 two-action Bazel workload and unchanged output/lower/hidden-file oracles.

| Stage | Result | Scope |
|---|---|---|
| pinned Bazel fetch2210 | 6.5.0 original artifact pin matches | userspace executable only |
| component producer2213 | two roots emitted | no runtime admission inferred |
| ordinary replay2214 | original lookup/iterate verified; both candidates -13 | complete logs, not truncated |
| site review2217 | each candidate two failures(normal_verifier,new_relaxation_site); lookup457/iterate279 pending | report only, never gates trusted |
| userspace preparation2218 | failed before generation: missing repository import path | repaired167002fb0c; no guest |
| userspace preparation2219 | compile0 | retained driver/API adapters, no action result |
| functional2220/2221 | ENOSYS before samples | retained failure and cgroup-ID repair |
| functional2224/2225 | Bazel startup cache mkdir denied | retained failure and writable startup directory repair |
| functional2226/2227 | COMPLETE0, original scale64/one-sample oracle passed in both conditions | full outputs, hashes, manifests and host metadata retained |

Native comparison is a declared-file hardlink manifest over source regular files, OverlayFS, and per-action private namespace/bind mount to the same logical path. All links/mounts are inside original setup timing; the undeclared and late-added unknown files remain in original lowers. This preserves the retained read-only action's regular-file enumeration without changing its genrule. It is not a symlink forest or a FUSE implementation, and no arbitrary backing-alias or declared-file replacement property is claimed. No userspace filesystem daemon exists; legacy daemon resource fields are null/N/A.

The ten-pair/three-sample/three-scale once-only cohort and primary2048 action_ns median rule were written4de8524dd2 before any W3 guest. run.py retains original8GiB/4vCPU and current host0-3; it emits existing CASE markers for host load/run-queue capture. cohort.py is the implementation of that rule and has not been submitted before functional admission. No image/kernel/compiler/verifier/JIT rebuild, new disk, paper/design edit or earlier cohort repeat.

Functional2220 finished1 before any sample: retained cgroup-ID discovery uses name_to_handle_at and returned ENOSYS(38) on the frozen image. The outer publisher did load trusted2/verified0 and publish/restore2/2 with both errors0. This is an adapter syscall availability failure, not an action-oracle failure or a component verifier verdict. Use the current guest's cgroupfs inode identity (kernfs_id) in the userspace adapter; no kernel/image or action command change. Preserve2220 and run a named-bug continuation only after the corrected userspace source is committed/compiled.

Frozen build/.config confirms CONFIG_FHANDLE is not set. Kernel kernfs_id_ino returns the full id on this64-bit guest; cgroup_id is kn->id. Both original functional attempts2220/2221 ended ENOSYS before any sample;2221 had no component publication. Corrected userspace2223 compiled0; named-bug continuation uses new output paths and the unchanged2213 package. No timed cohort has run.

Cgroup-inode continuations2224/2225 both reached Bazel but failed before genrule execution: both batch processes reported FATAL mkdir('/.cache/bazel/_bazel_root') permission denied on the frozen read-only guest root.2224's existing4096-entry capacity probe inserted/looked up/removed all4096, remaining0; trusted2/pubrest2/2/errors0. Named bug: missing writable Bazel startup cache directory. The pinned6.5.0 official startup_options.cc:101-108 supports TEST_TMPDIR as output_root (and idle timeout15s, unused by unchanged --batch); set that standard directory to writable/tmp/bazel-cache equally in both arms. Both output_base/install_base are still explicit original per-action paths. No Bazel flag, Java memory option, genrule or component source change. Preserve failures; no timing gain or failed output-hiding claim.

Primary source for the setup repair: https://github.com/bazelbuild/bazel/blob/6.5.0/src/main/cpp/startup_options.cc#L101-L112 ; default Linux path: https://github.com/bazelbuild/bazel/blob/6.5.0/src/main/cpp/blaze_util_linux.cc#L46-L67 . The6.5 binary/source has TEST_TMPDIR support; XDG_CACHE_HOME was investigated and not used (this version's Linux default uses the home directory).

## Real functional admission completed

2226/2227 completed0 on the same frozen image. Both concurrent action A/B output hashes matched original expected64f84a2a...ddf135f3 /6fdb814f...743783a1; unknown/undeclared files hidden and original lower manifests/content unchanged.2226 capacity4096 inserted/lookup/removed4096, remaining0; all nine original policy counters passed(total139621,lookup134866,readdir4755,select4,allowlookup128,allowreaddir384,hidelookup4,hidereaddir402,pass138699). Actual trusted2/verified0, linked/restored2/2, both errors0, controller0. Namespace/Overlay has no BPF policy or daemon counters. This is functional admission only, not a matched performance conclusion.

Existing markers captured host load/run-queue: eBPFOS49 samples/maxload9.31/wait57005.031363ms over57.640339938s; Overlay39/maxload10.58/wait50842.814582ms over51.625287355s. Both admissions ran concurrently under existing queue admission; no quiet host requirement. The prewritten full cohort remains fixed, alternating fresh-boot arms with original scale rotation and ten paired primary2048 boot medians. No functional admission repeat or cohort retiming is planned.

## Once-only cohort submitted

2228/trial1795853229398915213 is the single full ten-pair comparison. Exact request is in cohort-2228/job.json: USECASE/kvm12GiB, AS12GiB; run.py guest8GiB/4vCPU/host0-3, pinned unchanged2213 package and2223 userspace. Out tree/raw/bazel-action-cohort-20261128. Twenty fresh-boot arms, nine samples each, scales64/512/2048 with original rotation and alternating condition order; primary is ten paired differences of the three-sample boot median action_ns at2048. No partial-arm performance or KEEP conclusion is made. Wait for this job, never submit the cohort again for noise or a losing result.

## Completed once-only cohort2228: WITHDRAW

2228 completed0 at2026-11-28T08:45:45.539493443Z (start08:07:10.035204496Z). All20 arms passed the retained outcomes; all driver return codes0. Primary2048 action time uses each boot's median of three samples, followed by the median of ten paired differences(eBPFOS-OverlayFS). The median is **+395.4216465ms**, so the prewritten rule yields **WITHDRAW**. Three negative pairs are descriptive only; no all-pairs gate. All runtime publications were already restored by normal teardown; no persistent installation or Git revert is implied.

| Pair | eBPFOS boot median ms | OverlayFS boot median ms | Paired difference ms |
|---|---:|---:|---:|
| 1 | 6334.472328 | 5463.738168 | +870.734160 |
| 2 | 7038.746690 | 4628.644888 | +2410.101802 |
| 3 | 4362.129182 | 4017.007257 | +345.121925 |
| 4 | 4280.838208 | 3186.071283 | +1094.766925 |
| 5 | 6499.483601 | 5775.197076 | +724.286525 |
| 6 | 2749.323312 | 6092.329605 | -3343.006293 |
| 7 | 3350.505361 | 3496.954045 | -146.448684 |
| 8 | 4271.315659 | 3837.183700 | +434.131959 |
| 9 | 4077.770940 | 3721.059606 | +356.711334 |
| 10 | 3487.987998 | 3698.715531 | -210.727533 |

All180 original sample observations (360 concurrent-action invocations), original output hashes/lower manifests, ten4096-entry probes, nine policy counters per component arm, actual trusted/verified tiers, publication/restoration, full host load/run-queue and guest counters are retained by posthoc report.py. This report performs no guest execution or new acceptance gate. Primary timing brackets the generated input enumeration/hash action after its release barrier; it is not total Bazel build or C/C++ compilation time. Startup/setup/lifecycle are separate secondary observations. Native comparison remains closed-manifest hardlinks+OverlayFS, not sandboxfs or a symlink forest. No rerun for contention or this withdrawal; ordinary/site refusals remain unchanged/report-only.
