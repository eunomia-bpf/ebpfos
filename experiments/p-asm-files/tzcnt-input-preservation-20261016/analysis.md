# TZCNT input preservation

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing TZCNT proof/native pair preserves R1 | Pending WK | 32,780 full-result KVM/native comparisons; zero differences |

The compiler retains TZCNT's input, preserving its existing R0 result, R2–R5 clobbers, memory ordering, CPU requirement and proof bytes. No kernel, verifier or instruction-template change. The eight-operation family JIT shrinks64→58 instructions,228→212 bytes: four operand copies and a register save/restore disappear; all eight TZCNTs remain, with zero calls. [Every JIT instruction](jit-instructions.csv), [six removed instructions/origins](removed-instructions.csv), [counts](code-counts.csv), [controls](checks.csv).

The source census has125 sites in56 scheduler functions. The scoped replay uses all50 retained compiled originals containing111 sites: `cpu_attach_domain` shrinks1036→1035 BPF slots;49 retain their size and none grows. All11 previously admitted bodies retain identical emitted text. [Source candidates](source-candidates.csv), [paired originals](scheduler.csv). Six candidates have no retained compiled unit; no substituted body or separate module batch. Restoring only the existing TZCNT intrinsic lets the real before/after passes consume identical final source IR; this is host codegen, not a new admission or original-body execution result.

[The compiled body](scheduler-instructions.csv), [its compiled caller](scheduler-caller.csv) and [native caller/body](native-instructions.csv) retain every decoded instruction. The removed original instruction is the input copy before TZCNT; the source input remains directly in R1. These originals do not have a successful whole-path JIT load, so no unavailable JIT output, new activation or near-native latency is claimed. The earlier [scheduler JIT/caller audit](../scheduler-instruction-audit-20261016/analysis.md) retains the admitted largest-gap paths; arithmetic and typed-load work remain with PX2/RT and U/V.

Keeping R4/R5 live is also physically valid, but its allocator changes grow eight scheduler bodies and add six aggregate slots despite shrinking eight others. That candidate is withdrawn. Its separate family run also matches32,780 comparisons. [Candidate counts](scheduler-scratch.csv); the shipped compiler keeps all scratch clobbers. Twelve binding/fallback controls,279,152 unbound zero-count host cases and984 existing bit-write/register checks pass. No new timing study.

Raw: `results/p-tzcnt-input-20261016/` contains the compressed paired KVM serial/readbacks, host builds, source/IR/codegen and withdrawn scratch candidate. The unsuffixed `tzcnt-input/` files are the shipped R1 experiment; `.attempt1.gz` files are the withdrawn scratch candidate. [Compiler/image identities](identities.csv). Canonical inputs and the active image are borrowed. Admission and active-together counts remain WK/RT's measurements.

Cleanup after push: removed the cited raw directory and two completed temporary diagnostics (1230 files, 344461312 allocated bytes, zero active readers); two active P build trees and WK-owned image links remain. [Retirement extract](retirement.csv).
