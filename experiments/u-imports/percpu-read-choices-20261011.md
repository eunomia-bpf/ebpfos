# Source-selected GS reads — 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Original-layout GS read with two source-selected field addresses, 8/16/32/64 bits | **0 canonical admissions measured; WK pending.** `__cyc2ns_read` and `native_sched_clock` now compile, then reject their sequence retry loops. | **1,024/1,024** records match separate native Linux on four CPUs, including both addresses, returns and neighboring bytes. |

The compiler proves exactly two complete addresses within the matching BTF
object, including signed i1 indices, constant selects and single-bit masks.
It retains the source choice and emits one GS read on the chosen path at the
original effect point. It adds no NULL/bounds guard or non-null fact.
**Annotations 0.** Scalar writers and the two historical remote-offset
regressions remain open.

Raw: `results/u-percpu-read-choices-20261011/final/`, compressed and retained.
The runner checks only these two canonical bodies and the existing instruction
family. Both compiler arms use identical prepared inputs/BTF, with recorded
plugin identities. Candidate image `7dabaf9b7d45` (L1 **a79e8e343**) reuses the
existing private per-CPU storage carrier; native image `b068d04e3e74` runs
separately. LLVM 18.1.3/pahole 1.31; verifier limits unchanged. Canonical
IR/BTF/images are read in place. This is execution of the source instruction
family, not execution of the rejected clock bodies.

The complete canonical globals reach `infinite loop detected at insn 9`
(`__cyc2ns_read`, 33 processed instructions) and `infinite loop detected at
insn 8` (`native_sched_clock`, 100). No loop cap or alternate representation
is used. Five existing valid memory controls admit; six required refusals
retain NULL-reload, pointer-poison, authority, origin and bounds checks.
The incidental `UNKNOWN` argument-size diagnostic also appears in successful
controls and is retained alongside their actual verdicts.

Host diagnostics: 172 checks, including 28 address cases; unbounded,
out-of-object and four-address inputs refuse lowering. The first build raced
its unfinished plugin, a signed-index diagnostic was corrected, and a source
CFG split stalled the assembly traversal. Those failed attempts are retained
in `preliminary-*.tar.gz`; snapshotting calls and resetting the builder repairs
the traversal. The final complete compiler inputs and LLVM checks are retained.

[Verifier messages](percpu-read-choices-20261011-verdicts.csv),
[baseline/candidate stages and canonical refusals](percpu-read-choices-20261011-selected.csv),
[native comparison](percpu-read-choices-20261011-differential.csv),
[host address cases](percpu-read-choices-20261011-host.csv),
[real identities](percpu-read-choices-20261011-identities.csv),
[focused runner](percpu-read-choices-20261011.py).
