# Code rollback succeeds while application allocation still fails

Eleven KVM guests complete with zero controller errors, 352 successful fixed
workloads and **1,024 matching entry-byte checks**. Three counting attempts
remain incomplete: one 240-s timeout and two explicit diagnostic stops.
They receive no completed-guest or source-execution credit. Raw:
`results/ev-eval-20261016-08/`.
[All outcomes](lifecycle-completions.csv), [checks](lifecycle-checks.csv).

Two ordinary 254-entry compiled guests preserve native workload output,
reject invalid code/bindings, refuse stale updates and restore all entries
after the generic failure control. The deliberately invalid real memory
replacement additionally rejects in two one-entry guests: repetitions of
the same faulty version, not two new mutations.

The new persistent-process test supplies a stronger semantic failure control.
The verified memory policy makes allocation fail with ENOMEM after retained
fragmentation and a lower guest mapping limit. Error-triggered rollback
restores the native entry, while the same application's VMAs and ENOMEM
remain. Ordinary protection operations then merge the known regions and
restore allocation success without changing the lowered limit. Page values,
final unmapping and limit restoration all pass in both native/compiled pairs.
[State evidence](../usefulness/lifecycle-analysis.md).

Static memory safety, successful code restoration and application-state
recovery are therefore measured separately. This does not establish general
source-effect undo, layout migration, code retirement or an inverse for
arbitrary application state. The separate counting stall occurs before
opening any binding set; it is neither a verifier-rejection verdict nor
an observed faulty replacement execution. No verifier/JIT rule or budget is
changed; the inherited-cap image remains explicit.

These standalone admission checks do not exercise loading a bad new candidate
while an old body is already active. [RT's separate refusal report](../../rt-live/native-forwarder-refusal-analysis.md)
records a second-version refusal reducing a 254-entry ready set to 253. Live
resident preservation on that path needs its own test; it is not credited here.
