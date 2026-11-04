# Linked scheduler publication, 2026-10-15

The requested135-body linked object **cannot yet be published**: a normally
checked caller lacks the typed kernel object required by its admitted callee.
The direct publication mechanics execute successfully on63 scalar scheduler
bodies linked and active together. These are separate results, not135 active
replacements. The [RT handoff](handoff.md) records the precise next step.

The complete selection matches WK's `wk-sched-compiler-refresh-20261015T093420Z`
table exactly:135 own-body admissions /91 closed, compiler`024730ba14b22b32965087a85a818beba26cdb8f`.
[Every member](whole-cohort.csv) is retained; none is dropped to make the whole
object load. RT's prepared `load-component.bc` already imports shared Linux
storage. The prototype freezes that selected derived input under raw output;
it does not recompile a whole image or copy canonical IR, BTF or images.

Raw: `results/proto-sched-set-binding-20261015-01/`. Full-object final build/load
are10/11; scalar final build08, native05, compiled09. The scalar-native05
controller predates the added BTF-retention check, which only affects compiled
loading; its timing, publication and worker code match the final experiment.

## Complete object: real refusals

C++ `link.cpp` inlines only the135 diagnostic load callers into one selector
entry. Source functions remain independently checked globals. The final
entry keeps the existing driver's `optnone`/`noinline` policy so a pure/void
source call is retained. There are153 emitted functions:135 selected bodies,
17 additional source/compiler helpers and the single diagnostic root. This
root is **never executed** or used as an activation adapter.

| Full-object form | Final result | Proof work | Publication |
|---|---|---:|---:|
| Original image-local operation IDs | −EINVAL: ID33266 is not a function in RT's image | 0 | 0 |
| Existing operations rebound to actual image | −EACCES: map storage cannot satisfy `update_rq_avg_idle`'s typed object argument | 297 | 0 |

The final object has3950 BPF slots. Earlier entry layout has3941 and stops
at `calc_global_load_tick` with the same argument class after601 instructions.
Different root traversal explains the changed first name; neither is a body
regression or a verifier-limit failure. Full programs have zero admissions.

The C++ relocation consumes compiler operation-name/ID metadata, resolves
that same existing operation in execution-image BTF and checks the emitted
proof-call prefix against its old ID/payload. It relocates the call operand
and any descriptor ID embedded in its existing payload. Offset/recipe bits,
arguments, clobbers, exception records, memory effects and source bodies stay
intact. Per-CPU read payloads embed IDs at bit24; arithmetic payloads identified
by existing `percpu-rmw`/`percpu-cmpxchg` metadata instead retain offsets/flags.
Unsupported encodings refuse. All79 uses belong to five existing operations;
[exact old/new IDs](relocations.csv) remain explicit. This is compiler symbol
relocation before ordinary verification, not a new operation or hidden loop.

RT's borrowed image SHA256 is
`4da1eb99f71584a51832174fd788cd3179e04f9f720bcdfeef86e9c233add061`,
Linux7.1.8 #6 SMP PREEMPT, built with Clang/LLD18.1.3, from RT's
current shared-storage build; each guest command retains that identity. The verifier, registered
contracts and1,000,000 budget are unchanged. No load-only caller executes.
The initial03-load boot was still on `tsc-early` at its first read and ended
on `tsc`; its admission verdicts are retained, with no timings. The final
11-load waits for `tsc` registration and reads `tsc` at both ends.

## One boundary on an executable linked subset

C++ `scalars.cpp` statically links the63 source-body adapters and original
native oracles retained by the [preceding cost study](../../../../../../experiments/proto/archive/performance/sched-body-cost/README.md).
These are59 configuration-dependent trivial bodies and four arithmetic
bodies. They still have the same unrestricted `u64(4×u64)` fixture ABI;
pointer/object contracts for the other72 are not invented. Version1 and2
preserve source results and differ only in the separate fixture generation
marker. Each parent contains63 source globals, one marker global and one
normal raw-tracepoint admission root.

Both objects admit normally:590 BPF slots,4558 JIT bytes,65 accepted BTF
function records and64 explicit independent-global checks per object;
2134 processed instructions under the unchanged1,000,000 limit. Missing BTF
never qualifies as a global admission. The borrowed scalar image is the same
#63 image used previously, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The full-object admission image is different; their scopes stay separate.
LLVM18.1.3 generates bodies/BPF, GCC13.3.0/Kbuild builds the native carrier.
Native extraction retains the matching return thunk, IBT and frame policy.

The publisher prevalidates every callable global and resolves all targets
before requesting quiescence. Four registered test threads finish their
whole63-call batch plus enclosing markers, signal completion and wait.
The publisher waits once for all four, updates all64 Linux static-call
bindings while they remain parked, checks the cold target addresses, adopts
one parent reference and releases the old parent, then resumes the callers.
No per-function grace period, call counter, reader registration, lookup,
atomic or lock is added to a source-function call. The outer test batch has
a boundary check and scheduling point; it is not hidden in function entry.

On each switch, one thread is deliberately held before the enclosing batch
finishes. The other three park, and the publisher remains blocked until the
held thread returns and parks too. The final test reports zero mixed
enter/exit generation markers and zero per-batch result mismatches across
130550616 worker source calls, including60284574 separately native and
70266042 compiled-arm calls. Timed per-function results are checked separately.
The raw `late` status field counts **cold patch-target mismatches**, not late
executions of retired code. No per-call retirement counter is claimed.

| Compiled-arm publication | One common boundary, ms | Whole64-site patch, ms |
|---|---:|---:|
| Native → compiled version1 | 1.336 | 11.212 |
| Version1 → version2 | 1.067 | 10.572 |

Boundary durations include the deliberately held caller/transport schedule;
they are not a general drain-cost estimate. Native controls update unchanged
targets and cost0.0071–0.0073ms, not a comparable text-patching operation.
The old userspace object is closed while its published parent still owns it;
its last publisher reference is dropped only after all four old callers
have drained. Restoration removes the complete compiled set before module
unload; module/control/unload all return0 in both final guests.

## One TSC clock

Both four-vCPU guests use `clocksource=tsc tsc=reliable`, retain actual before/
after `tsc` readbacks and report2200000kHz. Every timing bracket uses ordered
TSC reads on pinned CPU0, with preemption/IRQs masked only around a short
window. Forcing that boot setting does not prove cross-CPU synchronization;
no interval subtracts timestamps from different CPUs. TSC ticks are the
primary data, not core cycles. Nanoseconds use the recorded TSC frequency.

Each arm records238896 windows,477792 total. The same four input cohorts
from the preceding study are tested in native/first/second phases, with127
single calls and31 windows of1024 calls per input/mode. Four4096-call warm
windows precede timing. Modes rotate direct-native versus the bound site;
workers are stopped during timing. Every timed result matches the separately
run original oracle on252 distinct function/input pairs.

| Cohort1 hot median ns/call | Native separate | Compiled v1 | Compiled v2 |
|---|---:|---:|---:|
| PELT accumulation | 3.047 | 5.488 | 5.488 |
| `calc_load_n` | 3.955 | 4.570 | 4.883 |
| `to_ratio` | 8.496 | 8.506 | 8.506 |
| `sugov_effective_cpu_perf` | 2.744–2.773 | 3.369 | 3.672 |

These include common loop, argument reload, accumulation and amortized clock
costs. Native/compiled differences include code generation, not an isolated
binding cost. In phase0, bound and fixed sites call the identical native body;
the median paired increment across252 function/input cases is0.0215 TSC ticks
in each arm (about0.010ns, noise). Individual case medians range
−0.688…+2.686 ticks native and−2.643…+3.309 compiled-arm native controls.
All tails remain in `latency.csv` and `differences.csv`. Batched p99 is a tail
of window averages, not individual calls; single-call medians include the
44-tick-or-higher clock floor. Host scheduling and placement remain variable.

Disassembly finds exactly two E8 call references per source binding, in the
batch and timing paths. A third reference materializes its trampoline address
in the cold publisher. Linux's enabled inline-static-call machinery patches
those call sites. Cold target readback succeeds for all bindings. There is
no new per-call activation instruction; the preceding same-JIT fixed-site
study remains the controlled direct-BPF binding comparison.

## Failures and remaining scope

Initial relocation attempts refuse unrecognized payload layouts; the repaired
compiler handles the existing descriptor/offset encodings explicitly. A
carrier indentation error and one DIType host compile error are retained.
Scalar attempt06 loads after libbpf discards invalid BTF: all256 parameters
of its64 callable globals were unnamed, as confirmed with libbpf. It stops before publication and supplies no global-admission
or timing credit. Final metadata names all parameters; both actual loads
retain all65 function records and64 global validations. The old/new `.text`
and root BPF instruction bytes are identical; `btf-metadata.csv` records
256→0 unnamed parameters. The added diagnostic
check catches this observed fallback. The first disassembly audit incorrectly
counted a cold address reference as a call; the corrected audit counts E8s.

All135 still require a valid complete linked caller before publication. The
mechanics here stop only four known test callers at their enclosing boundary;
they do not stop actual Linux scheduler/IRQ/NMI callers. No real-entry
replacement, scheduler workload or general kernel quiescence gain is claimed.
RT must supply the corresponding complete caller boundary and actual native/
compiled ABIs. Do not solve the current object failure by casting map storage
to a trusted pointer or bypassing the ordinary checks.
