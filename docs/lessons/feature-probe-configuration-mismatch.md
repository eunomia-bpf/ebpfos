# A feature probe depended on an unavailable program type

A userspace feature probe can report that a kernel lacks global-data support because it tries a program type disabled by that kernel's configuration. The missing capability is then in the probe, while the source object has not yet reached its actual verifier check.

## What happened

On 2026-10-04 [56526faa](https://github.com/eunomia-bpf/ebpfos/commit/56526faa) switched the composed cut runner to the syscall-probe libbpf archive used by U. The pinned guest had `CONFIG_NET=n`; system libbpf's socket-filter probe incorrectly reported unavailable global-data maps. With the matching archive, `copy_fs_struct` advanced from a missing `.bss` map to stock denial of `kmem_cache_alloc_noprof`. All 129 objects were tried; 25 remained enabled, so this repaired diagnostic reachability without increasing composed participation. Evidence: [matching libbpf probe record](../history/runtime-before-end-state/composed-canonical.md), `results/r-f696-cut-route-20261004/round5-static-diagnostic129/`, and the final 25-provider KVM run at `round5-static-final25/` beneath that result directory. The prior 867 compiled /167 admitted census was unchanged.

The earlier [September 8 stored-pointer control](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532/results/arena-pointer-storage-20260908-v2/review.md) retained a NET-disabled first attempt that failed admission before a verifier log. Its separate NET-enabled image then ran the diagnostic; the [runner README](https://github.com/eunomia-bpf/ebpfos/blob/f46c9103/tests/arena-pointer-storage/README.md) explicitly states that the configured upstream syscall test-run depends on CONFIG_NET. This record does not itself attribute the first admission failure to a particular libbpf feature probe. It establishes the configuration dependency and the changed-image boundary; the October socket-filter false-global-data diagnosis is separately observed. A supported driver on a different image must remain an explicit diagnostic rather than becoming evidence for the unchanged canonical guest.

## Root cause

The probe inferred one capability through another configured interface. A socket-filter failure on this guest did not establish that ordinary global-data maps were unsupported. Object loading stopped before the real source-call rejection.

## Options and trade-offs

Enabling networking supplies the probe interface but changes the measured kernel configuration and requires another image. A supported syscall probe can test the intended feature on the same configured guest, at the cost of maintaining the actual loader build. Forcing a positive probe result would conceal genuinely missing support. Retrying with the correct probe preserves Linux behavior and exposes stock rejection; it supplies neither permission for the denied call nor a performance result. Today's compiled source closure must resolve compiled callees, rather than reinstate the historical native import.

## Decision and rule location

The historical runner used the matching syscall-probe library and retained the subsequent denial. [AGENTS.md](../../AGENTS.md) owns real tool identities and raw failures; [Design measurement](../design.md) separates load preparation from stock admission and execution. The observed false capability diagnosis is **fixed** in that scope. Complete source-call admission remains **open**, an inference from the current design rather than this loader repair.

## Notice it early

Record the program type and configuration needed by a failed feature probe. Distinguish map creation, relocation and verifier stages. Test the intended feature through an available stock interface before attributing the probe's failure to the source program.
