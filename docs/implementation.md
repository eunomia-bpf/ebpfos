# Current implementation work

This is the current schedule, checked on 2026-11-03 against the
[results index](results-index.md) and the owning Workspace's A/B table at
`/workspaces/.agent-state/full-test/functions.md`. That table owns live job
state. The [design index](design/README.md), [formal design](../formal/design.md)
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

| Rung | A | B | Evidence and next step |
|---|---|---|---|
| 1 minimal | **Done** | **Done** | Native49/AOT51, complete v6 export and matching BusyBox, virtio block and console; [report](../experiments/aot/a3d/rung1/analysis.md) |
| 2 network | **Done** | **Done** | Native42/AOT45, complete callback-repaired export and matching network plus preceding workloads; [report](../experiments/aot/a3d/rung2/analysis.md) |
| 3 filesystems | **Done** | **Done** | Native36/AOT50: complete matched-JIT export, production AOT link, and matching BusyBox, virtio/block, TCP/Unix, filesystem and console output. Earlier capture/AOT46/AOT47 failures remain retained; [completed acceptance](../experiments/aot/a3d/rung3/analysis.md) |
| 4 isolation | **Done** | **Done** | Native37/global-VAR Source and matched engine44 complete canonical A; production full-manifest AOT link and paired B pass after generic pool binding698f925af7. MEASUREbec2cc2e8a comparison checked before B. BusyBox, console/block, network, filesystems and cgroup/namespaces match; [completed report](../experiments/aot/a3d/rung4/analysis.md). Raw results/rung4-isolation/full-source/rung4-acceptance.json |
| 5 BPF subsystem | **Pending** | **Pending** | No completed priority-sequence A/B result |
| 6 full configuration | **Pending** | **Pending** | Finite build/boot smoke controls do not replace the full-source A/B checks |

The old WK prepared-image tiers and init pilots remain historical populations.
Do not combine their counts with the configured source ladder. Coverage is
published by the existing measurement path, not estimated from these statuses.

## Work actually continuing

| Work | Owner / status | Remaining acceptance |
|---|---|---|
| A3d: configured source ladder | IMAGE rung4 A/B complete; RUNG2 prepares shared-cohort rung5 | Rungs1-4 complete A/B pass. Rung5 complete acceptance remains pending. Share UNITS extraction/cache and keep each matching native oracle; later-rung preparation is not acceptance |
| Runtime component publication | LINK alone; MEASURE owns numbers after runtime passes | Kernel28d294236 repairs non-rejecting optional exception decoding;05a9c680c also preserves first-instruction KOperation annotations. Actual decoder host controls pass, including the reproduced first-instruction regression. Refreshed matching Native1-derived ftrace capture and selected UNITS composition pass. Global seq_putc KVM passes compiled execution/native outputs and independent original-entry byte restoration; global state publication, native workload parity and synchronous detach pass separately. The sole complete runtime continuation is running without the test lock per operator, after12GiB preflight, using shared Source compiler concurrency; no complete result or inline-holder qualification yet. Earlier ENOENT/JIT failures remain historical. Partial-selection linker lifetime repair is qualified. LIVE owns AOT live replacement |
| AOT live replacement | LIVE; repaired full-rung attempt completed with a target-binding failure | Matching Native2/AOT4 boot parity passed; the full entry check loaded its corpus, then `entry_prepare` resolution failed with ENOENT before publication. Full replacement/restoration remain unproved; [current attempt and limits](../experiments/aot/liveaot/current-rungs/analysis.md#whole-repaired-rung-1-load-reaches-target-binding) |
| C4 and verifier causes | VERIFIER; native ABI/call-boundary and typed pointer evidence | Focused Native/component/callx controls pass; broader caller-context and typed-tail contracts remain. Take actual current-cohort failures; F8 and unassigned verifier work wait; [report](../experiments/verifier-call-boundary/analysis.md) |
| Pointer/storage verifier classes | Active verifier/vpointer investigations | Preserve original normal-verifier refusals and the trusted tier; promote only the actual compiler/verifier/JIT result; [verifier reports](../experiments/verifier/2026-11-02/analysis.md) |
| M1 / staged measurement | MEASURE | Rungs1/2, original rung3 and corrected rung4 compilation/admission/AOT boot published; rung4 definitions/compiled/running27953, verified2811, native0, live unknown; corrected rung3 and runtime/live wait for matching receipts; [rung4 six numbers](../experiments/measure/rungs/04-isolation/2026-11-04-02/analysis.md) |
| M5 / performance | PERF; network-cohort follow-up | Rung1 paired timings are supporting results, with shared-host/PCID limits; rung2 study is ongoing; [rung1 report](../experiments/perf/2026-11-02-rung1/analysis.md) |
| Fresh-source reproduction | REPRO; queued-input durability repair and focused checks | Latest Source attempt ended on a missing queued scratch input, with no complete Source manifest or A/B result. Retain ready inputs before queue submission, then complete its own matching A/B receipts; [attempt and limits](../experiments/aot/a3d/repro/analysis.md#sixth-invocation-failed-on-queued-scratch-lifetime) |
| Central validation | TEST maintains real KVM verdicts and current input state | Production protocol passes with actual diagnostic arm0; finite Native1 import closure, component/container and experimental task checks pass separately. Real AOT5 original and compact packed entry replacement passes; per-view fails Native2 configuration prerequisites. Corrected rung3 is coordinator-paused for disk space; sole rung4 A continues. Restore all IMAGE completed-IR archives before any full rung4 stage1 retry; exact Source0 resumes without replay. Complete runtime/live work stays held. LIVE retired the held Native9 capture, so future supported full-source scope needs a new coherent capture. TESTCUT owns host-unit cleanup. |

The live table still records the rung3 state at 18:14 UTC. The newer committed
rung4 config at 18:39 UTC and its active Source command establish preparation
only; the earlier rung4 report remains a native-input control.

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
