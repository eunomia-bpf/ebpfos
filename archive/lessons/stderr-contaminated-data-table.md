# BTF diagnostics entered the numeric operation-ID table

Merging a tool's diagnostic stream into machine-readable numeric output can corrupt a compiler input table. A retained error message belongs in the raw log, not as an apparent operation-ID row.

## What happened

The 2026-10-05 c775 handoff records a temporary BTF driver mixing reader stderr into the operation-ID TSV. The replacement measure-pin.py separated reader stderr into its raw log while existing C/libbpf tools produced IDs and C++ tools produced code. The complete report retains actual refresh/reload outcomes independently of this reporting repair. Raw snapshots and output: results/m2-repin-c775-20261005.tar.gz; PRODUCT-PYTHON.md and REPIN.md identify the observed failure. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Root cause

On 2026-10-10 [2fd4a2c8](https://github.com/eunomia-bpf/ebpfos/commit/2fd4a2c8761e07c8cdaea8b0ff3c817d375bde28) retains a structured-stream recurrence in the final no-execution typed-store probe: an unmatched `*.jit` tar glob prints stderr inside the serial base64 archive. Filtering base64-only lines recovers the full verifier archive, while original contaminated bytes and serial remain. The wrong-value admission is not rerun or executed. Raw `results/u-typed-pointer-stores-20261010.tar.gz`, root summary/serial/archive; [recovery and exact outcome](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

The records identify mixed reader streams, rather than an invalid BTF operation ID. Inference: convenient combined logging was reused as structured compiler input. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Options and trade-offs

Separate stdout data and stderr diagnostics is small orchestration effort and preserves both original streams. Dropping stderr hides failures; filtering arbitrary lines from a combined stream risks accepting partial output. Check the producer's exit separately from table parsing. This changes no source semantics, verifier rules or runtime speed; it fits today's C++ product with Python reports/orchestration. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

Expanding only existing archive inputs avoids this observed missing-glob diagnostic at small runner effort. Recovering a complete retained encoded payload can preserve the real outcome without another guest; arbitrary filtering cannot repair missing encoded bytes. Repeating a known unsafe control to improve transport would add risk without establishing a better safety argument. None changes verifier admission or establishes writer execution. [Actual recovery](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Decision and rule location

The retained orchestration kept diagnostics outside numeric IDs and restored no Python source/IR/ELF generator. [AGENTS.md honest failures](../../AGENTS.md), [Design Compilation and Measurement](../../docs/design.md) and [product generators](product-generators.md) own that boundary. The observed stream contamination was repaired. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

## Notice it early

Exercise a reader that writes a diagnostic and exits unsuccessfully while also emitting partial data. Retain its original output and error; neither a parseable prefix nor missing error rows means success. [Whole canonical handoff](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/REPIN.md), [Python boundary record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/m2-busybox-set/PRODUCT-PYTHON.md).

Check an optional output glob when the guest intentionally runs no program and emits no JIT dump. Treat archive diagnostics, decoded verdicts and actual program executions as separate evidence. [No-JIT probe](../archive/experiments/u-imports/typed-pointer-stores-20261010.md).

## Buffered-record recurrence

The [saved continuation KVM prototype](../experiments/proto/archive/loops/bpf-record-loop-continuation/README.md)
completed its comparisons, but libbpf stderr warnings split two buffered stdout
check records within field names/values. Its initial collector raised a parse
error. Removing only complete `libbpf:` diagnostic spans joined the existing
stdout fragments; no data was inserted. All 80 workload records then matched
the guest's completion counts. Adjacent `stderr-spans.csv` and raw
`results/proto-bpf-record-loop-continuation-20261010/` retain removed spans and
positions, original combined output, collector failure and recovered stdout.
No guest or rejected program was rerun for this repair. Future producers should
keep diagnostics outside the structured stream; recovery is limited to the
observed intact fragments rather than a rule for repairing missing data.

## Related lessons

[Guest output attribution](interleaved-serial-records.md), [interleaved serial records](interleaved-serial-records.md), [typed-store read facts](typed-store-read-facts.md), [headerless result tables](headerless-result-tables.md).

## Empty JIT glob recurrence, 2026-10-11

Both CPU writer loads reject, so `*.jit` is absent. Tar stderr again entered
the base64 stream in `results/u-percpu-symbols-20261011/authority-fix.serial.log`.
Complete encoded lines recover both verifier members in
`authority-fix-verifier-jit-clean.tar.gz`; original serial/corrupt decoding
remain. [Analysis and verdict CSV](../archive/experiments/u-imports/percpu-symbols-20261011.md).
No store or extra guest is executed to repair transport.

## Host compiler-control recurrence, 2026-10-11

SC's combined suite log splits the buffered JSON `callback-store` record
with an LLVM lowering diagnostic (`initial-indirect_calls-suite.log`, lines 239–240).
The same compiled host control is rerun with separate stdout/stderr, yielding
all twelve intact selector records and success. The original mixed log stays
retained; no guest is run and no missing record is synthesized.
[Analysis/CSV](../archive/experiments/sc-static-calls/CPU-SELECTION-20261011.md), raw
`results/sc-percpu-selection-20261011.tar.gz` (`callback-controls.jsonl`,
`callback-controls.log`, exact command).

## Parent/child record ordering, 2026-10-16

The [PP/RT integration and CSVs](../archive/experiments/pp-process-versions/integrated-analysis.md)
passes both native/compiled KVM arms, but its new C++ parent prints before
configuring stdout buffering. Parent records reach the shared output file
after child records, so the collector correctly refuses a claimed ordering
between courier exit and new-policy use. No record is sorted into place.
Configure line buffering before the first parent output and rerun both guests
with the unchanged272 rebased objects. Final ordered output passes; the
earlier complete pair and collector failure stay in
`results/pp-integrated-20261016-04/`, final pair in `-05/`.
