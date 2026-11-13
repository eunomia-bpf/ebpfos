# Current implementation work

The [generated function table](function-status.md) owns receipt-backed results.
This file records current assignments and next work.
The [design index](design/README.md), [formal design](../formal/design.md)
and [AGENTS.md](../AGENTS.md) retain their authority.

Earlier assignments and outcomes are retained in [implementation history](history/implementation-2026-11-03.md) and the owning experiment reports.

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
| Live caller corruption, then per-file specialization | USECASE | Generic displacement repair and isolated release replay pass twice in KVM; internal loops now stay out of external-caller scanning, with focused KVM proof next ([evidence](../experiments/usecases/uc1-specialized/live-crash/analysis.md)). Coordinator 2026-11-12 10:50: CONFIGS enables production file-path features and builds the file systems configuration before the network configuration. Run headroom there, bind versions per file through object scope, and compare against that configuration's own Native base; every other file in the selected process must remain correct. |
| A3d: configured source ladder | IMAGE / RUNG2 | Share UNITS extraction/cache and keep each matching native oracle; later-rung preparation is not acceptance. Results come from the [generated table](function-status.md). |
| Runtime component publication | LINK; MEASURE owns numbers | Continue the sole matching runtime composition and inline-holder closure. Keep the operator-authorized unlocked continuation and shared Source concurrency. Results come from the [generated table](function-status.md). LIVE owns AOT live replacement. |
| AOT live replacement | LIVE | Complete matching publication and rollback; results come from the [generated table](function-status.md). [Input scope and history](../experiments/aot/liveaot/current-rungs/analysis.md). |
| Native ABI and call-boundary work | VERIFIER / current compiler owners | Continue from current source/compiler failures and [call-boundary inputs](../archive/experiments/verifier-call-boundary/config.json). Additional checks follow the standalone verifier integration state in [AGENTS.md](../AGENTS.md). |
| Verification investigations | VERIFIED / isolation configuration; VERIFIER / standalone verifier work | VERIFIED owns complete retained-object reverification, final-diagnostic refusal classes and generic global-address type recovery. Keep added checks in [verifier/](../verifier/README.md). Production acceptance and measured shares come from the generated function table. |
| Inline-assembly KOperation semantics | KOPS / isolation configuration | Rank the existing template/opcode partitions, implement opcode semantics in native-sequence proof lowering, prove each complete family in KVM, then confirm through VERIFIED's full census. |
| M1 / staged measurement | MEASURE | Maintain the [receipt-generated table](function-status.md). Publish REPRO's first rung1 run at or after `d5ace3408f` through `tools.eval measure`, with commit-tagged six numbers and failure classes, then add later rungs. Historical measurements use old rules and remain separate. Do not wait for LINK or LIVE. [Historical rung4 measurement](../experiments/measure/rungs/04-isolation/2026-11-04-02/analysis.md). |
| M5 / performance | PERF | Run matched-cohort studies; the [generated table](function-status.md) records the function check. [Rung1 study and limits](../experiments/perf/2026-11-02-rung1/analysis.md). |
| Fresh-source reproduction | REPRO | Continue the existing source-rebuild run and retain its matching A/B receipts; [attempts and limits](../archive/experiments/aot/a3d/repro/analysis.md). |
| Central validation | TEST runs real function checks | Run the documented checks; the runner writes receipts and refreshes the [generated table](function-status.md). TESTCUT owns host-unit cleanup. Reuse active producer runs and retained input restoration instructions. |

Job PIDs, partial batch failures and source/profile handovers belong in the
live rung table and raw status receipts, rather than accumulating in this
schedule. Input paths already recorded in running recipes remain in place.

## Remaining mechanism backlog

These are remaining mechanism or model obligations. Additional verification checks follow the standalone integration boundary in [AGENTS.md](../AGENTS.md).

| Items | Unclosed work; not a claim that a second job is running |
|---|---|
| C5 | Native symbol/export/binding classes identified in current compiler and image outputs |
| L5 | General owner discovery, pointer indirections, live population/lifetime admission and complete type intake; [takeover report](../experiments/v-linking/lnk-takeover/analysis.md) |
| L9 | Mutable holders, preinitialized deferred inheritance and complete graph reclamation; [mapping limits](../experiments/v-linking/l9/mapping/analysis.md) |
| Standalone verifier contracts | Additional argument, provider, field and context checks remain outside the production pipeline under [verifier/](../verifier/README.md), following the operator's current instruction. |
| F8 | Formal context/source-effect obligations and correspondence to the standalone verifier; integration follows the current operator instruction. |

Use the [README build/test path](../README.md#build-and-test) and
[function-check documentation](testing.md#function-checks). A focused control,
a successful process launch or a saved receipt cannot replace the complete
current-cohort result.
