# A faulty version of the actual replacement is rejected

Raw: `results/ev-eval-20261016-02/repeated/`, `observed/`, `copy-control/` and
`reservoir/`. [All admission, recovery and application checks](real-replacement-checks.csv).
Unlike the first experiment's standalone invalid program, this fault is
inserted into the actual `cputime_adjust` component while preserving its
prototype, source writer table and ordinary load driver.

The evaluation C++ tool inserts a volatile load from scalar address 0x12345678
at the compiled function's entry, before generating BPF with ordinary llc.
The existing real-entry loader loads it against native `cputime_adjust`, with
the same source field-authority preparation. The verifier reaches the actual
global body and rejects it: `R1 invalid mem access 'scalar'`, after 15
processed instructions under the unchanged 1,000,000 limit. Raw
`faulty-replacement.verifier.gz` retains the full path and argument types.
The invalid component is never published; native bindings remain selected.

The positive arithmetic optimization loads through the same interface. Its
ordinary proof work increases from 7,933 to 10,245 processed instructions,
both far below the existing limit. Both versions keep the two original
writer rows, type 57604 offsets 0/8, size 8. The scalar arithmetic guard adds
no authority or pointer assumption. The image's historical subprogram cap
remains explicit in the evaluation overview.

After live switches, stale requests still return ESTALE without changing the
selected version. Each compiled arm deliberately terminates a workload,
restores all 185 native prefixes, closes its binding owner and completes a
fresh BusyBox block. Every retained entry-byte and required controller check
passes. Fixed outputs, worker checksums and accounting monotonicity also pass.
No kernel Oops or panic is reported by the guest transport.

These controls establish rejection before publication and restoration of
bindings after a userspace workload failure. They do not execute corrupt
kernel code or demonstrate undo of its effects, arbitrary state recovery,
partial-publication failure recovery, layout migration or whole-call drain
across every sleeping task. Those safety questions remain in the RQ list.
