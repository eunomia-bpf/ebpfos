# SC: retained callback producers

| Rule | Functions newly admitted | Differential test |
| --- | ---: | --- |
| Retain callback producer statements before lowering changes their values | 0; discovery evidence only | Three existing compiler controls: 28 source rows; target decisions unchanged |
| Order generated dispatcher publication by function name | Pending WK; ordering repair | Reporting on/off emits identical IR in all three controls; no KVM execution |
| Review completed WK `110731` and rank its saved call barriers with M2 | No per-rule credit | 2,046 core counts and four independent traversals agree; no new execution |

WK: **2,866 own-body / 2,659 closure-complete** (+10/+9, no admission losses).
The 2,168 indirect-barrier members are unchanged. Nine functions leave the
binding barrier (134 → 125), all for **dependency not compiled**, with no new
admission or complete closure. This is not evidence that a target set closed.

Priority is `bpf_prog.bpf_func` (**1,414 core / 13,921 image roots**), APIC
read (**1,185 / 13,720**), then clock read (**1,184 / 13,729**). Counts overlap.
The scoped C++ query reads canonical IR/BTF in place and examines only seven
hub writers, without discovery over the image. The BPF program field's
unresolved stored value loads local storage passed to `bpf_jit_binary_pack_alloc`;
its two literal functions do not describe that producer. Two clock-source
record copies already retain `clocksource.read` as a source field; their unknown
write obligations remain. The query records seven stores and seven copies.
APIC/clock stay open.

The publication report now retains initializer/store/copy sites, their original
stored values, defining instructions and operands. The source snapshot precedes
rewriting; reports do not recompute or relax target proofs. The ordering repair
changes only dispatcher-array/metadata order in the paired controls. Target-set,
representation and dispatch decisions match the previous compiler.

[Key checks, producer rows and WK exits](producer-sites-20261010.csv);
[all ranked groups](priority-110731.csv); [current core](../../../experiments/m2-busybox-set/CORE-110731.csv).
Raw: `results/sc-producer-sites-20261010.tar.gz` (`checks.json`, `producers.jsonl`,
`priority.json`, commands, compiler logs, comparison/query sources and initial
failures). Existing WK inputs: `results/wk-20261010T110731Z/` and
`results/wk-history/wk-20261010T073245Z.tar.gz`.
