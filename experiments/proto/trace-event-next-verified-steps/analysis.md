# Trace-event iterator result, 2026-10-13

The exact `t_next.8193` body selected from WK rejects for a loop bound on
841 overlapping BusyBox paths. It is the trace-event sequence iterator;
the other inspected `t_next.7629` body was not transformed or executed.
The [README](README.md) records the question, source field offsets and exact
`bb.4 → bb.1` cut. The selected cursor is stored before pending; resumption
skips the source's once-only position update. No new bound, memory-copy
routine, KOperation, native entry or product change is introduced.

Raw **`results/proto-trace-format-20261013-preflight/`** records scoped
canonical extraction and layout inspection. **`results/proto-trace-event-next-20261013-01/`**
runs 6,288 native cases successfully, then stops in libbpf relocation with
`probe_write: missing .BTF.ext function info` / ENOENT. Its verifier logs
are empty and compiled entries are unexecuted. Debug cleanup accidentally
included the newly retained C fixture writer. Preserving its existing
function record repairs object emission; no executable instruction or source
cut is changed by that repair.

Raw **`results/proto-trace-event-next-20261013-02/`** then passes the native
pair and 12,576 compiled comparisons. Review finds that the rejected unsplit
control stores completion phase 3 although its dispatch expects phase 2;
that form never executes. Correcting this diagnostic constant and repeating
both guests yields the final committed evidence in
**`results/proto-trace-event-next-20261013-03/`**. The admitted forms and
their traces are unchanged. [All attempts](attempts.csv).

The final native guest invokes the original Linux body and its access-observed
clone independently on identical private inputs. Results and all final bytes
match an independent fixture model. Its trace records each short-circuit
class/registration/flags decision and the single position write. The separate
compiled guest loads all three objects through libbpf and the stock verifier,
then executes the admitted forms through the stock JIT. Both named step
checks and the named group check appear in retained logs.

The unsplit fixture rejects with an infinite-loop report at instruction 56
after 129 processed instructions. One step and its sixteen-call group admit
at 330/345, with the unchanged 1,000,000 limit. Each preserves 371,232 accesses
over 6,288 comparisons. Total **742,464 accesses / 12,576 comparisons**, zero
errors, and exactly one position write per comparison. The extract audits
the native access stream to recover 80,592 loop edges and matches them to
the single-step pending returns. It also checks every pending memory prefix,
unchanged pending answer, final source bytes, repeat completion and invalid
phase. [Measurements](measurements.csv), [edge counts](boundaries.csv),
[coverage](coverage.csv), [per-case native edges](native-edges.csv),
[compact compiled extract](cases.csv), [saved cells](saved-state.csv).

This uses LLVM 18.1.3 / QEMU 8.2.2 and the retained Linux #63 diagnostic KVM
image identified in `context.json.gz`; WK's different L1 image is not reused
as an admission claim. Results establish the loop cut on bounded private
observation storage, not original typed-object admission or live `event_mutex`
continuations. Original admission gain, closure gain and BusyBox boot gain
remain unmeasured. U has the exact compiler shape; WK owns any full run.
