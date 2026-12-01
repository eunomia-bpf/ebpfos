# A result parser read the failed attempt after the successful load

Retaining failed attempts is necessary, but a parser must select the actual attempt it reports. Reading an earlier archive after a later successful load can misstate the completed experiment without any compiler or guest defect.

## What happened

On 2026-10-10 [b8dccdc7](https://github.com/eunomia-bpf/ebpfos/commit/b8dccdc7) retained a subtraction-loop execution wrapper whose eight-MiB verbose log saturated. Statistics-only logging admitted the unchanged wrapper. Subsequent host postprocessing read that earlier archive by mistake; corrected processing reused the completed native/statistics observations. [Analysis and CSV](../archive/experiments/u-imports/subtraction-loops-20261010.md) cite `results/u-subtraction-loops-20261010.tar.gz`, including `execution-admission/`, `execution-admission-stats/` and `integrated-canonical/`. The first load returned ENOSPC at 8,388,607 log bytes and 10,322 processed instructions; the statistics load admitted unchanged bytecode. The final integrated wrapper admitted at 10,318 processed instructions. These distinct attempts are not one combined verdict. No additional guest run is credited to the parser correction.

## Root cause

The report explicitly identifies selection of the earlier archive. Inference: adjacent failed/successful attempt paths made an implicit or stale selection unsafe. The retained analysis gives no broader count of affected parsers or claim that the product compiler chose the wrong source.

## Options and trade-offs

Overwriting the old archive would simplify selection but discard real failed evidence. Repeating completed guests costs time without repairing the reporting cause. Passing the intended saved attempt to postprocessing and keeping failed/current records distinct repairs the report with small orchestration effort. Matching recorded program, logging recipe and actual syscall outcome catches this observed selection error; a new product gate or redundant provenance scheme is unnecessary. Linux fidelity, unchanged verifier semantics and runtime cost are unaffected. Honest attempt selection fits [Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

[The subtraction-loop runner](../../tests/subtraction-loops/run.py) and the linked analysis own saved-attempt processing. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns raw failure preservation and analysis/CSV publication before cleanup. Log-capacity handling stays in its existing diagnostic lesson.

## Notice it early

Confirm the selected archive and actual load result before interpreting parsed output. When logging recipes or wrapper variants change, preserve their separate attempt paths and counters. Recover reports from complete saved observations before launching redundant guest work.

## Related lessons

[Verifier log capacity](px2-verifier-log-capacity.md), [guest output attribution](interleaved-serial-records.md), [prepared inventory](px2-prepared-inventory.md), [partial checkpoint scope](partial-stock-cohort-scope.md).
