# Mounting a FUSE view could hide its own backing files

A userspace filesystem that opens backing paths through its own mountpoint can conceal the backing directory it needs. The namespace arrangement must preserve an independent route to the actual stored bytes.

## What happened

The 2026-06-16 [W2 FUSE design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w2-nginx-fuse-baseline-design.md) identified this hazard before execution and rejected mounting directly over the prepared conf directory while continuing to use that same path as backing. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w2-nginx-fuse-baseline-implementation.md) renamed backing to .fuse-conf-backing, created an empty conf mountpoint and directed updates to the backing directory. Two modified-kernel KVM smoke samples and the five-family twenty-sample run passed; raw `results/phase1/20260616T-w2-nginx-fuse-baseline-smoke-v1/` and `results/phase1/20260616T-w2-nginx-baseline-macrobench-release-sample-v4/`. No failed recursive FUSE run is claimed: the report records a design hazard avoided.

## Root cause

The visible view and its backing access would otherwise share a pathname that the mount covers. The design states this namespace problem directly.

## Options and trade-offs

A separate backing directory is simple and keeps updates independent of the read-only view, with additional setup/cleanup objects. A retained pre-mount directory descriptor could preserve access at more lifecycle and relative-path effort; it was not tested here. Merely using a symlink changes the measured mechanism, while accessing backing through the mounted path leaves the hazard. These userspace choices do not alter stock verifier admission. Current compiled Linux must preserve its real mount and file behavior; this layout proves no kernel replacement or speedup.

## Decision and rule location

The historical baseline separated mountpoint and backing. [Design P4 and Measurement](../../docs/design.md) owns faithful Linux observations; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest diagnostic scope. The old baseline is retired, with no additional product gate.

## Notice it early

Draw the actual path taken by a daemon backing open after mount. Check where updates go and whether cleanup still holds the backing resources.

The [October27 V devpts mount readback/CSVs](../../experiments/v-linking/tty-discipline-execution-20261027/analysis.md) retains a failed full-binding run whose background caller opens a slave, locks it through the still-open master, then sees ENOENT when reopening the slave pathname where EIO was expected. Each foreground workload window mounted devpts again in the shared guest mount namespace. Linux's devpts_get_tree explicitly creates a new private instance, so another mount can hide paths for PTYs from the older instance while their descriptors remain live. This source explanation fits the failure; the exact failing lookup was not traced. Both userspace wrappers now query the existing devpts mount in /proc/self/mountinfo and mount only when absent. The initial mountpoint applet candidate was unavailable in BusyBox and failed its mount readbacks despite passing binding controls; it is not accepted as the final setup repair. Per-visit mountinfo readbacks retain one devpts mount ID shared by the background caller and all five final foreground windows. The final KVM run keeps the exact locked-open EIO assertion rather than accepting ENOENT. The earlier successful packet-reader control, three failed F1 attempts and final completed run stay separate. No kernel body, new mount namespace, migration rule or verifier semantics changes.
