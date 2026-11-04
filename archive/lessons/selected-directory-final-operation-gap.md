# Selected children worked while their directory root failed

Implementing intermediate path selection leaves final-component operations as a separate VFS obligation. Tools can read a child yet fail when they stat or enumerate its logical directory root.

## What happened

The July 13 [first selection increment](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-namei-ext-select-target-implementation.md) resolved `visible/portal/payload` but deliberately rejected final lookup of `visible/portal` with EOPNOTSUPP. The [same-day repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-namei-ext-select-target-final-dir-implementation.md) added final directory stat and O_DIRECTORY lookup while retaining create and non-directory final-open rejection. Modified-kernel KVM raw: `results/phase1/20260713T021039Z-a5adda84/` before and `results/phase1/20260713T031516Z-997cf1c7/` after; workspace root/readdir passed in `results/experiments/agent-workspace/20260713T031638Z-46918d26/`. These were historical manual policies, not stock-admitted source compilation.

The July 29 [final-file design](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-namei-ext-final-file-selection-design.md) and [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-namei-ext-final-file-selection-implementation.md) expose the next missing surface: directory selection still rejected ordinary final regular-file open, blocking the planned Spindle loader. Kernel 621aff8d1bb52fad718f11fd882c956d6a5686ae carried regular final targets through normal VFS validation, permission, LSM and lower open; intermediate/LOOKUP_DIRECTORY still required directories, create remained unsupported and symlink/special targets were excluded. Real modified-kernel KVM passed 117 functional cases under results/phase1/20260729T220000Z-f1e5e1e1/. This closed that bounded hook gap, not Spindle’s later failed preflights or today’s compiled Linux closure.

## Root cause

The initial hook integration handled the intermediate component walk but not the final directory completion/open paths. The report identifies this intentionally incomplete implementation boundary.

## Options and trade-offs

Failing unsupported operations visibly preserves safety but limits Linux workload fidelity. Implementing final-directory behavior required separate VFS integration and tests; final files and create need further permission/lifetime/write-path work. Symlinks or materialized aliases can supply a different path view with setup costs, but do not implement the same hook. Today [design P1/P2/P6](../../docs/design.md) requires faithful compiled Linux behavior rather than reviving a native selection hook; stock admission alone cannot prove these OS semantics. No speed conclusion follows.

## Decision and rule location

Final-directory behavior was repaired in the old prototype, whose architecture was later retired. [AGENTS.md Product architecture](../../AGENTS.md) and [design Execution](../../docs/design.md) own the present complete-source requirement.

## Notice it early

Test the selected root itself as well as descendants: stat, open-directory, readdir, create and final-file operations exercise distinct completion paths. Keep unsupported operations visible in the workload scope.
