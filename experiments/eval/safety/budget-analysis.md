# Resource repair and repeated failure controls

Raw: `results/ev-eval-20261016-07/`. [Checks](budget-checks.csv),
[completed/failed guests](budget-completions.csv). The revised ordinary memory
policy loads through the real verifier and is switched at its original Linux
entry. The deliberately faulty real replacement still fails with invalid
scalar memory access before publication. Invalid binding, stale update,
forced workload failure, entry restoration and recovery workload controls
remain separate from algorithmic correctness.

The first proposed object fails **before the verifier**: libbpf refuses its
mapping-limit symbol's incompatible storage type (controller rc4, load -22).
No candidate is published. The generic typed-global binding fixes the source
declaration, with no compatibility relaxation. Raw failed output is retained;
the runner now reports its real error before looking for a missing summary.

Fourteen guest controllers report zero errors and all 930 recorded entry
bytes match; one earlier guest fails symbol binding. The same deliberately
faulty real replacement rejects in five successful compiled guests (five
repetitions, not five distinct faulty versions). Across the whole follow-up,
608 fixed-work timings and 2,000 resource cases complete without an application
error. [Admission counts and code extents](budget-admissions.csv) retain the
original/revised 137/242 verifier-instruction counts. All data/COW checks, VMA cleanup and mapping-limit restoration
pass. The revised policy avoids the previous early ENOMEM in the tested cases;
that bounded resource result is distinct from verifier memory safety and
from a general replacement-equivalence or in-flight retirement proof.
[Resource evidence](../usefulness/budget-analysis.md). The inherited image's
2,048-subprogram cap remains explicit; verifier/JIT rules and budgets are unchanged.
