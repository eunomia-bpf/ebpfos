# Original per-CPU area: typed-base control

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Original section alias and BTF layout; stock typed selection; exact field authority | 0 canonical; WK pending. Control: 3 admit / 6 required reject | 1,024/1,024 private-field effects match separate native Linux GS INC32 |

Four-vCPU KVM, unchanged verifier rules/limits, **0 annotations**.
Raw: **`results/u-percpu-area-20261011/`**, compressed, retained.
[Verdicts/messages](percpu-area-20261011-verdicts.csv),
[differential](percpu-area-20261011-differential.csv),
[identities](percpu-area-20261011-identities.csv),
[setup](percpu-area-20261011-setup.csv),
[WK first stops](percpu-area-20261011-wk.csv).

Kernel **739db8dfb** was pushed first. The tested image is base 66167d80e
plus this patch and the existing private storage carrier; SHA identities
describe that image, not a clean production kernel. Native Linux runs in a
separate canonical guest. No canonical IR/BTF/image was copied.

`matrix-final/`: selected base/scalar read and authorized write admit;
missing authority, section bounds, scalar 7 into a pointer, incompatible
pointee, nullable destination and NULL-store/reload destination reject.
Only the private scalar sample executes. Its JIT selects the real CPU area
with **one GS ADD**, then ordinary typed accesses. Native original GS INC32
source runs separately; full return/neighbor effects match. This controls
the producer, not compiler emission or concurrent RMW semantics.

The DATASEC describes the area once. Overlapping alias/member allocations
are invalid stock BTF; source members retain their exact types/offsets in
the struct. `VMLINUX_PERCPU_LAYOUT=1` is opt-in until compiler symbol bindings
and write tables migrate together. WK must retain its existing metadata
meanwhile. The 1,071 INC32 first stops are a screening pool, not predicted
admissions. `init_cea_offsets`/`nr_processes` still lack remote-delta typing.

`first/` failed before verification: optional pahole `global_var` generated
overlapping DATASEC records, and the attempted alias/member inventory also
overlapped. Standard Kbuild BTF features and a single area entry repair both
without changing the validator. `standard/` executed matching records; its
parser dropped the CSV header. `final/` and `matrix-final/` retain corrected
checks. Host alias validation also rejects `this_cpu_off` as a base alias.
