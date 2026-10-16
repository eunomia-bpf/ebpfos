# Preserve the failed setup attempts alongside successful execution

Ten primary KVM guests complete with zero controller errors,352 fixed
workloads and1,606 matching entry-byte snapshots: a native/compiled267-entry
counting pair, two ordinary267-entry pairs, and two ordinary one-entry
threaded-memory policy pairs. The128 threaded cases complete339,200 pairs
with data checks and release every arena. Raw:
`results/ev-eval-20261016-11/`.
[Every guest](ready267-completions.csv), [checks](ready267-checks.csv),
[all entry bytes, including mismatches](ready267-entry-bytes.csv).

Five primary compiled guests reject generic invalid memory code and stale
updates, restore native bytes after a terminated-workload stimulus, and
complete recovery work. The two memory guests also reject the same faulty
real replacement with the actual verifier's invalid scalar memory access.
These are cold refusals, separate from the previous24 active-resident
refusals. The killed process stimulates controller recovery; it is not an
unsafe body executing or a demonstration of arbitrary effect undo.

The two initial wrong-image compiled attempts each admit80 rather than267
bodies and report267 controller errors. Each has80 failed active-entry
snapshots and80 matching restored-byte snapshots; load/relocation failures
also remain in the raw logs and [load table](../switching/ready267-loads.csv).
Their fixed-job output cannot establish267-entry execution and contributes
no primary performance credit. The initial old-image native control completes
but stays diagnostic. The long native threaded trial is incomplete after
EV interruption and supplies no timings. No failure is converted to a pass.

The corrected267-entry runs use RT's actual native-complete image. The
one-entry memory runs keep the image matching their retained objects.
Both report Linux7.1.8/Clang18.1.3; that version string alone did not identify
the execution image. The guest table records their actual image identities.
The evaluation request-array data bound grows256→267; no kernel budget,
verifier/JIT rule or type/write check changes. Both images retain the
historical2,048-subprogram cap, not pristine upstream-budget evidence.
Complete source equivalence, suspended-stack drain, physical retirement and
general state restoration remain unestablished.
