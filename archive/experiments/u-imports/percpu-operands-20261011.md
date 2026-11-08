# Loaded per-CPU operands, 2026-10-11

LLVM 18.1.3; canonical Clang L1 `abcf8e9b6`; four-vCPU KVM, unchanged
limits. Constant source displacements now travel with loaded/formal template
pointers into existing single-instruction GS descriptors. Their ordinary
proofs check the actual pointer, field, width and function authority. No
pointer promotion, inserted guard, instance array or kernel change.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Loaded/formal GS read and arithmetic operands | WK pending. `__do_trace_initcall_level` newly compiles; its two writes remain unresolved for authority. Static read/update controls admit. | 1,024/1,024 read results match separate original-Linux/native GS execution; one GS load in JIT |
| Regression recheck | `init_cea_offsets`, `nr_processes` still reject at 98/99 processed instructions: scalar CPU delta plus map pointer | Not executed |

[Every verifier message](percpu-operands-20261011-verdicts.csv),
[differential counts](percpu-operands-20261011-differential.csv),
[identities](percpu-operands-20261011-identities.csv),
[machine instruction](percpu-operands-20261011-machine.csv),
[selected compilation and host checks](percpu-operands-20261011-selected.csv).
Raw **`results/u-cpu-bindings-20261011/`** is compressed and retained, including
the frozen compiler sources and initial failures. The first arm rejects two
required global positives; its native GS setup also fails and supplies no
comparison. Final matrix: two static admissions, five required rejections,
two valid trusted per-CPU globals still blocked by argument type classification.
Only the read executes; no admitted writer or failed program executes.

The native arm executes the same source IR with a private userspace GS area;
this tests instruction semantics, not canonical SRCU execution, migration or
field lifetime. The core zone writer retains its unchecked dynamic index.
Field extraction's temporary-GEP lifetime crash is repaired; all 37 existing
host arithmetic controls pass. Annotation delta **0**, total **1**; read
promotions **0**. This is a compiler step, with no full-image admission credit.
