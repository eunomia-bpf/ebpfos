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
| functional2220/2221 | pending original one sample at scale64, plus4096 capacity probe for component | exact selected requests in jobs/ |

Native comparison is a declared-file hardlink manifest over source regular files, OverlayFS, and per-action private namespace/bind mount to the same logical path. All links/mounts are inside original setup timing; the undeclared and late-added unknown files remain in original lowers. This preserves the retained read-only action's regular-file enumeration without changing its genrule. It is not a symlink forest or a FUSE implementation, and no arbitrary backing-alias or declared-file replacement property is claimed. No userspace filesystem daemon exists; legacy daemon resource fields are null/N/A.

The ten-pair/three-sample/three-scale once-only cohort and primary2048 action_ns median rule were written4de8524dd2 before any W3 guest. run.py retains original8GiB/4vCPU and current host0-3; it emits existing CASE markers for host load/run-queue capture. cohort.py is the implementation of that rule and has not been submitted before functional admission. No image/kernel/compiler/verifier/JIT rebuild, new disk, paper/design edit or earlier cohort repeat.

Functional2220 finished1 before any sample: retained cgroup-ID discovery uses name_to_handle_at and returned ENOSYS(38) on the frozen image. The outer publisher did load trusted2/verified0 and publish/restore2/2 with both errors0. This is an adapter syscall availability failure, not an action-oracle failure or a component verifier verdict. Use the current guest's cgroupfs inode identity (kernfs_id) in the userspace adapter; no kernel/image or action command change. Preserve2220 and run a named-bug continuation only after the corrected userspace source is committed/compiled.

Frozen build/.config confirms CONFIG_FHANDLE is not set. Kernel kernfs_id_ino returns the full id on this64-bit guest; cgroup_id is kn->id. Both original functional attempts2220/2221 ended ENOSYS before any sample;2221 had no component publication. Corrected userspace2223 compiled0; named-bug continuation uses new output paths and the unchanged2213 package. No timed cohort has run.

Cgroup-inode continuations2224/2225 both reached Bazel but failed before genrule execution: both batch processes reported FATAL mkdir('/.cache/bazel/_bazel_root') permission denied on the frozen read-only guest root.2224's existing4096-entry capacity probe inserted/looked up/removed all4096, remaining0; trusted2/pubrest2/2/errors0. Named bug: missing writable Bazel startup cache directory. The pinned6.5.0 official startup_options.cc:101-108 supports TEST_TMPDIR as output_root (and idle timeout15s, unused by unchanged --batch); set that standard directory to writable/tmp/bazel-cache equally in both arms. Both output_base/install_base are still explicit original per-action paths. No Bazel flag, Java memory option, genrule or component source change. Preserve failures; no timing gain or failed output-hiding claim.

Primary source for the setup repair: https://github.com/bazelbuild/bazel/blob/6.5.0/src/main/cpp/startup_options.cc#L101-L112 ; default Linux path: https://github.com/bazelbuild/bazel/blob/6.5.0/src/main/cpp/blaze_util_linux.cc#L46-L67 . The6.5 binary/source has TEST_TMPDIR support; XDG_CACHE_HOME was investigated and not used (this version's Linux default uses the home directory).
