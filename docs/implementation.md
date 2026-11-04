# Current implementation work

This is the current schedule, checked on 2026-11-03 against the
[results index](results-index.md). The [generated function table](function-status.md)
owns receipt-backed results; this file records assignments and next work.
The [design index](design/README.md), [formal design](../formal/design.md)
and [AGENTS.md](../AGENTS.md) retain their authority.

Completed detail, earlier failures, old assignments and the original schedule
are preserved in [the implementation history](history/implementation-2026-11-03.md).
The history is evidence of past work, not an instruction to rerun its recipes.
Uncommitted lane additions were retained in the history's working copy and are
not included in REORG's archive commit.

## Current acceptance

A means the configured compiled corpus loads/exports in real KVM. B means the
resulting AOT image boots and matches the same native workloads. Source or
composition completion alone passes neither check.

Current A/B verdicts, full-configuration execution, verified shares, runtime,
replacement/rollback, scoped versions and performance come from the
[generated function table](function-status.md). Regenerate with
`python3 -m tools.eval function-table`; do not hand-write verdicts here.
Historical reports retain their original cohorts; Native49/AOT51 remains the
canonical rung1 record. An absent imported receipt does not revoke that history.

The old WK prepared-image tiers and init pilots remain historical populations.
Do not combine their counts with the configured source ladder. Coverage is
published by the existing measurement path, not estimated from these statuses.

## Work actually continuing

| Work | Owner / status | Remaining acceptance |
|---|---|---|
| A3d: configured source ladder | IMAGE / RUNG2 | Share UNITS extraction/cache and keep each matching native oracle; later-rung preparation is not acceptance. Results come from the [generated table](function-status.md). |
| Runtime component publication | LINK; MEASURE owns numbers | Continue the sole matching runtime composition and inline-holder closure. Keep the operator-authorized unlocked continuation and shared Source concurrency. Results come from the [generated table](function-status.md). LIVE owns AOT live replacement. |
| AOT live replacement | LIVE | Complete matching publication and rollback; results come from the [generated table](function-status.md). [Input scope and history](../experiments/aot/liveaot/current-rungs/analysis.md). |
| C4 and verifier causes | VERIFIER; native ABI/call-boundary and typed pointer evidence | Focused Native/component/callx controls pass; broader caller-context and typed-tail contracts remain. Take actual current-cohort failures; F8 and unassigned verifier work wait; [report](../experiments/verifier-call-boundary/analysis.md) |
| Pointer/storage verifier classes | Active verifier/vpointer investigations | Preserve original normal-verifier refusals and the trusted tier; promote only the actual compiler/verifier/JIT result; [verifier reports](../experiments/verifier/2026-11-02/analysis.md) |
| M1 / staged measurement | MEASURE | Maintain the [receipt-generated table](function-status.md). When NORULE reports done, publish the whole-image six numbers and all failure classes, largest first, through `tools.eval measure`. Runtime/live numbers require matching LINK/LIVE inputs. [Published rung4 measurement](../experiments/measure/rungs/04-isolation/2026-11-04-02/analysis.md). |
| M5 / performance | PERF | Run matched-cohort studies; the [generated table](function-status.md) records the function check. [Rung1 study and limits](../experiments/perf/2026-11-02-rung1/analysis.md). |
| Fresh-source reproduction | REPRO; queued-input durability repair and focused checks | Latest Source attempt ended on a missing queued scratch input, with no complete Source manifest or A/B result. Retain ready inputs before queue submission, then complete its own matching A/B receipts; [attempt and limits](../experiments/aot/a3d/repro/analysis.md#sixth-invocation-failed-on-queued-scratch-lifetime) |
| Central validation | TEST runs real function checks | Run the documented checks; the runner writes receipts and refreshes the [generated table](function-status.md). TESTCUT owns host-unit cleanup. Reuse active producer runs and retained input restoration instructions. |

Job PIDs, partial batch failures and source/profile handovers belong in the
live rung table and raw status receipts, rather than accumulating in this
schedule. Input paths already recorded in running recipes remain in place.

## Completed foundations

These are completed mechanisms or bounded PoCs, with their original scope and
limits. They do not close the remaining full-source or live-image checks.

| Items | Delivered | Evidence |
|---|---|---|
| C1-C3 | Shared per-CPU lowering, typed callx and larger native frames | [C1](../experiments/p-compiler/c1/analysis.md), [C2](../experiments/p-compiler/c2/analysis.md), [C3](../experiments/p-compiler/c3/analysis.md) |
| UNITS; C6 focused work | Lazy extraction/shared source cache; native assembly transfer and section/JIT/AOT controls | [UNITS](../experiments/units/analysis.md), [section integration](../experiments/aot/section/analysis.md) |
| L1-L4 | Entry journal/transactions, private-holder components and operations-table binding; historical L3 attachment replaced by L6 | [L1](../experiments/v-linking/l1/analysis.md), [L2](../experiments/v-linking/l2-fix/analysis.md), [L4](../experiments/v-linking/l4/analysis.md) |
| L6-L8 | Owner-boundary choices, handle identity and per-mm mapping prototype | [L6](../experiments/v-linking/l6/analysis.md), [L7](../experiments/v-linking/l7/analysis.md), [L8](../experiments/v-linking/l8/analysis.md); native ownership and mapping limits remain |
| L8b | Capability-limited no-PCID measurements | [Report](../experiments/v-linking/l8-pcid/analysis.md); tagged PCID/LA57 retest requires capable hardware and implementation |
| X1-X3; W1 | Scalar-region/range/default source contracts and explicit trusted loading | [X1](../experiments/u-verifier/x1-production/analysis.md), [X2](../experiments/u-verifier/x2-fields/analysis.md), [X3](../experiments/u-verifier/x3-defaults/analysis.md), [W1](../experiments/wk-whole-kernel/w1/analysis.md) |
| A1-A2; A3c pilot | JIT ELF emission, Kbuild replacement/link and init-pilot native parity | [A1](../experiments/aot/a1/analysis.md), [A2](../experiments/aot/a2/analysis.md), [A3c](../experiments/aot/a3c/analysis.md); current full-source acceptance is A3d |
| LIVE / AOTDEMO focused mechanisms | Finite resident replacement and concurrent scoped-version controls | [LIVEAOT](../experiments/aot/liveaot/analysis.md), [AOTDEMO](../experiments/aot/aotdemo/analysis.md); central full-image acceptance stays open |
| F1-F7 | Scoped consistency, local composition, mixed trust, same-buffer migration/return, x86-TSO publication and scalar contracts | [History](history/implementation-2026-11-03.md), [formal design](../formal/design.md); native ownership and compiler/JIT assumptions remain explicit |
| TIER, EXTRACT, W2-W5 | Historical prepared-image publication, restore, native parity and workloads | [Results index](results-index.md); populations and native exceptions belong to their own reports |

## Remaining mechanism backlog

| Items | Unclosed work; not a claim that a second job is running |
|---|---|
| C5 | Remaining native symbol/export/binding classes; earlier static/array/storage controls are complete |
| L5 | General owner discovery, pointer indirections, live population/lifetime admission and complete type intake; [takeover report](../experiments/v-linking/lnk-takeover/analysis.md) |
| L9 | Mutable holders, preinitialized deferred inheritance and complete graph reclamation; [mapping limits](../experiments/v-linking/l9/mapping/analysis.md) |
| X4 / former VERIFY2 | Writable argument/provider contracts and actual whole-image admission; focused permission, pointer-cell and budget controls already landed |
| F8 | General context/source-effect closure, exact dispatch-kind/sleepability inference and unresolved mutable effects; completed source-analysis details are in history |
| R1 | Remaining refusal-site review and validation against the current image; [inventory and limits](../experiments/refusals/analysis.md) |
| W6; A3/A3b | W6 is superseded; its reserved-entry approach was removed. Earlier A3/A3b bisections and init-pilot histories are not additional active build routes; use A3d |

Use the [README build/test path](../README.md#build-and-test) and
[function-check documentation](testing.md#function-checks). A focused control,
a successful process launch or a saved receipt cannot replace the complete
current-cohort result.
