# Analysis

Five fresh guest boots per image, alternating image order, plus five separate first-prompt boots per image. Performance boots retained TSC before and after each complete workload set. All return codes are zero; all 25 performance comparisons (including console) match, and all five prompt-case comparisons match. Spread below is the full minimum?maximum, not a confidence interval.

| Workload/window | Native median s [min, max] | AOT median s [min, max] | Ratio of medians |
|---|---:|---:|---:|
| busybox | 0.03 [0.01, 0.06] | 0.03 [0.01, 0.06] | unresolved at 10 ms |
| busybox-batch256 | 3.00 [0.89, 4.27] | 7.75 [3.63, 7.96] | 2.583x |
| virtio | 0.03 [0.00, 1.33] | 0.03 [0.00, 0.06] | unresolved at 10 ms |
| virtio-batch256 | 3.12 [1.19, 5.22] | 9.57 [6.12, 10.15] | 3.067x |
| boot-first-measurement-shell | 2.30 [1.93, 2.48] | 2.52 [1.83, 2.78] | 1.096x |
| boot-first-prompt | 2.25 [2.00, 3.16] | 2.45 [1.62, 3.19] | 1.089x |

The batch windows include 256 complete executions of the original case and shell-loop/process overhead. The AOT image is slower in these observed batch medians. The large spreads and shared-host load prevent attributing the full difference to a particular compiler or entry mechanism, or claiming a precise general overhead. The observations do not support a close-to-native performance claim. Individual short jobs remain too quantized for an overhead ratio; a printed zero is not zero elapsed work.

First-prompt time is guest `/proc/uptime` read by the first command accepted at an actual interactive BusyBox `~ #` prompt, with piped input and no controlling tty. This includes the small command/pipe overhead and is not host launch wall time or a getty/login service. The separate measurement-shell readiness value includes the guest module?s TSC wait and must not be substituted for first-prompt time.

The initial exploratory cohort used the general output-comparison command, which intentionally skipped TSC readiness. Six of its ten guests changed clocksource between the before/after readbacks. All initial measurements and comparisons remain in exploratory CSVs and raw `baseline/`; the entire initial cohort is excluded from this performance table. The corrected cohort uses the existing guest module?s TSC path with unchanged workloads/images/inputs.

The source identity is a retained same-native-object cohort at the recorded kernel commit plus shared drafts, not a clean reproducible source snapshot. Inputs are frozen but hardware caches are not reset and other lanes were not interrupted. This is rung-1 workload evidence, not NUMS six-number evidence, an eBPF-tier execution proof, or completion of M3/M5.

View-switch cost: the current hardware exposes neither PCID nor INVPCID. A current-hardware measurement is still possible via the existing L8 prototype?s untagged switch path. Its mechanism and retained inputs were found (`runtime/link/ptview.md`, `/workspaces/ptview-pcid-inputs`); this baseline commit makes no view-switch cost claim. Any follow-up must retain its own kernel/config identity, capabilities, measured window and native counterpart rather than treat it as this rung-1 image.

## BusyBox breadth for M3

Two further native/AOT pairs reuse the frozen rung-1 images and inputs, in opposite arm orders. Each of the original two cases and six added cases runs once per boot. `results.csv` labels these rows `phase=breadth`; do not pool them with the five-repetition performance cohort. All four guest archives completed and kept TSC before/after the whole set. Individual walls are recorded but these short two-repetition checks make no new performance claim.

| Added case | Native rc | AOT rc | stdout/stderr equal in both pairs | Result |
|---|---:|---:|---|---|
| gzip 256-KiB compression/decompression and cmp | 0 | 0 | yes | successful match |
| tar archive/extraction, symlink and content checks | 0 | 0 | yes | successful match |
| find nested files including hidden file | 0 | 0 | yes | successful match |
| awk sum of 1..1000 with count/sum oracle | 0 | 0 | yes | successful match |
| filesystem write/copy/read, hardlink/symlink, rename/unlink, sync | 0 | 0 | yes | successful match |
| guest httpd/wget loopback round trip | 1 | 1 | yes | unsupported, not a successful match |

The HTTP case stops at `ifconfig: socket: Function not implemented` before starting httpd on both images. No networking/kernel configuration was changed to make this pass. The case has cleanup for an httpd process if one starts. Both original workloads and console bytes still match. `breadth-comparison.csv` explicitly separates output equality from successful matching execution; identical failures receive `matched=False`.

`workloads.json` contains only the six new ordinary name/argv workload cases. NUMS can reuse these entries with the existing measurement command without a new runner. `breadth-config.json` records this run's original-plus-added workload set with separate BusyBox timing files. These are rung-1 ramfs/BusyBox observations, not evidence that rungs 2?4 boot or that a disk filesystem/network stack passed; M3 remains open.
