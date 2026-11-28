# W3 Bazel action sandbox: completed comparison

**WITHDRAW.** The prewritten primary2048-input action-time rule yields +395.4216465ms for the median of ten paired differences(eBPFOS minus OverlayFS); the median paired relative difference is +10.4500506%. All20 arms passed the retained outcomes. Job2228/trial1795853229398915213 completed0,2026-11-28T08:07:10.035204496Z to08:45:45.539493443Z. Three faster pairs are descriptive; the original median rule decides once. Runtime publication was restored in every arm.

| Pair | eBPFOS boot median ms | OverlayFS boot median ms | Difference ms |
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

Each boot median uses its three original samples at2048; the final statistic is the median of ten paired differences. Relative differences are computed within each pair before taking their median, so they differ from a ratio of the two condition summary medians.

The retained623fcce634 workload runs two concurrent Bazel6.5.0 batch processes in separate action cgroups. Both use the same logical action path with distinct declared-input roots. The unchanged genrule enumerates regular declared files, verifies undeclared and late-added unknown files are hidden, hashes sorted declared contents and emits the original A/B output. The actual180 samples represent360 Bazel action invocations. This is a generated read-only input enumeration/hash action. Its primary timer starts at the release barrier after both genrules are ready and ends when both finish. Whole lifecycle and setup costs remain separate.

The single cohort used ten repetitions, three samples at scales64/512/2048, original scale rotation, alternating condition order, fresh boots, frozen image/kernel c6426300d8,8GiB/4vCPU and current host CPUs0-3 in both conditions. Package2213 and userspace2223 stayed unchanged. Plan4de8524dd2 preceded the first guest. The rule is a negative median primary paired difference plus the retained successful outcomes; no magnitude, all-pairs, confidence or quiet-host gate. There was no repeated cohort.

| Inputs | Metric | eBPFOS median boot median ms | OverlayFS median boot median ms | Median paired difference ms | Median paired relative difference |
|---:|---|---:|---:|---:|---:|
| 64 | setup | 4.483236 | 5.164275 | -1.222597 | -21.177% |
| 64 | action | 120.913488 | 162.892490 | -20.232295 | -12.582% |
| 64 | lifecycle | 5284.854616 | 6864.731622 | -885.152333 | -15.096% |
| 512 | setup | 5.615177 | 8.702068 | -3.503456 | -37.260% |
| 512 | action | 877.265899 | 936.140330 | -97.910606 | -8.697% |
| 512 | lifecycle | 5936.786372 | 6666.813179 | -637.257502 | -10.634% |
| 2048 | setup | 14.909230 | 19.249412 | -3.323967 | -19.009% |
| 2048 | action | 4276.076934 | 3927.095479 | +395.421646 | +10.450% |
| 2048 | lifecycle | 12496.189496 | 10758.232370 | +696.011368 | +5.433% |

The smaller-scale action times and all three setup comparisons favor eBPFOS descriptively. The preselected2048 primary action result and its lifecycle result favor OverlayFS, so the decision remains WITHDRAW. These observations support a bounded, mixed result for this action shape. Host contention and bootstrap uncertainty remain in the data; neither supplies a rerun exception or establishes a universal causal view cost.

The component uses lookup_fast/iterate_dir and component-owned path references plus the retained96B cgroup/device/inode/name keys,8192-entry declared-input table and nine counters. The available native baseline constructs a declared-input hardlink manifest of regular files, mounts OverlayFS and uses per-action private mount namespaces/bind mounts to the same logical path. Manifest links, mounts and child namespace setup are charged to the original setup timer. Fixture/output setup and Bazel startup are included in lifecycle. The original lower directories retain undeclared files and receive unknown.txt after setup.

Scope: this comparison covers the retained read-only action and its output/hidden-file/lower oracles. Hardlink manifests do not establish arbitrary renamed/replaced-source semantics or backing-alias isolation. Plain file symlinks have different find -type f behavior, so no symlink-forest timing is substituted. FUSE_FS=n leaves sandboxfs unavailable; this is the coordinator-authorized OverlayFS comparison. Shared-mm divergent-thread capability is not claimed.

All output hashes matched, unknown/undeclared files stayed hidden and lower contents/manifests remained unchanged. All ten4096-entry capacity probes inserted/looked up/removed4096, leaving0; all90 original counter rows passed. Ten publication transactions each loaded trusted2/verified0 and linked/restored2/2, total20 entries, with both error fields0. Native has no BPF policy or userspace filesystem daemon; retained daemon resource fields are null/N/A. Ordinary2214 rejects both new roots with-13 and site2217 retains two failures each and457/279 pending; complete untruncated reports remain report-only.

All20 arms have host records: samples per arm[72, 130], maximum load1 per arm[5.01, 20.74], vCPU run-queue wait per arm[282.21896, 130643.616061]ms. arms.csv retains each arm and guest CPU/steal counters. These windows cover the full arm, including startup, checks and teardown. The parent queue peak RSS1935200256B/PSS1907631104B used11 RSS-fallback process observations;12GiB budget not exceeded, owned live members0.

Functional admission2226/2227 passed before this cohort. Earlier2220/2221 stopped on unavailable name_to_handle_at(CONFIG_FHANDLE=n), repaired using64-bit cgroupfs inode identity.2224/2225 stopped at Bazel default startup-cache mkdir on the read-only root; both arms then used writable TEST_TMPDIR=/tmp/bazel-cache. The original --batch flags/genrule/JVM options stayed unchanged. [Bazel6.5 startup source](https://github.com/bazelbuild/bazel/blob/6.5.0/src/main/cpp/startup_options.cc#L101-L112) defines that startup-directory path and an idle timeout unused by batch mode. All failed raw attempts and repairs are retained separately.

cohort-2228 contains20 complete raw tarballs(total15628786B),180 sample rows,20 arm rows,60 per-scale boot medians,30 per-scale pair rows,90 counters and10 capacity rows, original source-result.json, summary.json and queue/report receipts. Posthoc report2231 completed0 and ran no guest. Report labels distinguish ten transactions from20 published/restored entries. No image/kernel/Native/compiler/verifier/JIT rebuild, new disk, paper/design edit, persistent installation, Git revert or prior Redis/nginx cohort repeat.
