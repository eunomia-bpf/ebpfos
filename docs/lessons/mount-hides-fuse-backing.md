# Mounting a FUSE view could hide its own backing files

A userspace filesystem that opens backing paths through its own mountpoint can conceal the backing directory it needs. The namespace arrangement must preserve an independent route to the actual stored bytes.

## What happened

The 2026-06-16 [W2 FUSE design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w2-nginx-fuse-baseline-design.md) identified this hazard before execution and rejected mounting directly over the prepared conf directory while continuing to use that same path as backing. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-16-w2-nginx-fuse-baseline-implementation.md) renamed backing to .fuse-conf-backing, created an empty conf mountpoint and directed updates to the backing directory. Two modified-kernel KVM smoke samples and the five-family twenty-sample run passed; raw `results/phase1/20260616T-w2-nginx-fuse-baseline-smoke-v1/` and `results/phase1/20260616T-w2-nginx-baseline-macrobench-release-sample-v4/`. No failed recursive FUSE run is claimed: the report records a design hazard avoided.

## Root cause

The visible view and its backing access would otherwise share a pathname that the mount covers. The design states this namespace problem directly.

## Options and trade-offs

A separate backing directory is simple and keeps updates independent of the read-only view, with additional setup/cleanup objects. A retained pre-mount directory descriptor could preserve access at more lifecycle and relative-path effort; it was not tested here. Merely using a symlink changes the measured mechanism, while accessing backing through the mounted path leaves the hazard. These userspace choices do not alter stock verifier admission. Current compiled Linux must preserve its real mount and file behavior; this layout proves no kernel replacement or speedup.

## Decision and rule location

The historical baseline separated mountpoint and backing. [Design P4 and Measurement](../design.md) owns faithful Linux observations; [AGENTS.md](../../AGENTS.md) owns honest diagnostic scope. The old baseline is retired, with no additional product gate.

## Notice it early

Draw the actual path taken by a daemon backing open after mount. Check where updates go and whether cleanup still holds the backing resources.
