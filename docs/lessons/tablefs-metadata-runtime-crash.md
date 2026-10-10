# TableFS still crashed after its build and mount repairs

Successful compilation and a mounted hello-file check did not establish the old filesystem’s metadata workload correctness. Independent groups exposed runtime crashes after earlier compatibility repairs.

## What happened

The July 1 [individual TableFS runs](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-tablefs-fsbench-individual-workload-reproduction.md) isolated twelve tiny fsbench groups with separate data/metadata roots. Six exited 139; compact and small-file/scan operations remained unusable. `smallfilecreate/gdb-backtrace.log` shows `DBImpl::Get → LevelDBAdaptor::Get → InodeCache::Get → TableFS::GetAttr → ... → SmallFileCreate`. Four groups were clean exit-zero outcomes and two others retained bad counts. Raw: `results/reproduction/2026-07-01-official-workloads/tablefs-fsbench-individual/`. This was the in-process `tablefs_user` backend, not the mounted FUSE path or original large evaluation.

## Root cause

The failing execution reached the original TableFS/LevelDB metadata path. Separate roots ruled out dependence solely on a prior workload group. The underlying memory or metadata defect was not diagnosed; assigning it to ABI drift or the stock verifier would be unsupported.

## Options and trade-offs

Keeping independent negative groups preserves source and outcome fidelity. Porting/debugging the old filesystem costs substantial effort and requires new results. Reusing only its successful small operation shapes is cheaper but narrows the claim; replacing it with this project’s compiler would not repair or reproduce the old benchmark automatically. These failures are native userspace runtime evidence, not BPF rejection or useful speed measurements.

## Decision and rule location

The runtime crashes remained open historically; TableFS stayed an appendix/mechanism source. [AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures and [design Measurement](../design.md) owns actual workload scope.

## Notice it early

Run groups independently after a build/mount smoke. Preserve signal exits and backtraces, and distinguish an executable group from a correctness pass.
