# A coverage field rename silently removed valid results

A report reader that skips unrecognized field names can print success after ignoring the results it was supposed to assess. Unknown input is not an empty or passing experiment.

## What happened

On 2026-10-03 [7e5b265e](https://github.com/eunomia-bpf/ebpfos/commit/7e5b265e) records `check-coverage.sh` ignoring older full-pass tables because their compile column was `compile`, rather than `package_compile`. The repair accepted both observed forms and diagnosed coverage-shaped tables missing that field; its commit reports two negative controls. [c237b3de](https://github.com/eunomia-bpf/ebpfos/commit/c237b3de) subsequently widened the shape test to `source`, `load` and `takeover`, since a table losing just its compile column still escaped the first repair. [The differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) also records a reformatted fixture dictionary parsing to no names: `FIXTURE_PARSE` distinguished failed parsing from an empty fixture set. These are report/host-control observations, not new stock admissions or KVM execution.

## Signed constants in saved-state reports

The [attribute-handler prototype](../experiments/proto/archive/loops/xattr-resolve-verified-steps/analysis.md)
finds a related omission during state-table review: a store-value pattern
accepts unsigned tokens but silently skips `store i64 -22` and `-95`.
All 302 native originals and 604 compiled comparisons already pass. The
report now retains signed constants and asserts both error values in result
PHI word 29 against the captured IR. Earlier/final parsers remain in
`results/proto-xattr-resolve-20261014-01/`; no executable, measurement count or
guest changes. Reviewing the report's complete value domain matters even
when execution audits pass.

## Root cause

The consumer assumed one writer spelling and used silent `continue` on an unsupported schema. The initial diagnostic also depended on too many identity columns. Inference: the reader could turn missing interpretation into fewer obligations and therefore a passing summary.

## Options and trade-offs

Accepting every unknown table hides malformed or stale inputs. Hard-coding one name rejects valid historical output. Explicitly accepting the two actual schemas and reporting uninterpreted coverage-shaped input costs small orchestration effort and preserves the evidence denominator. Parsing a product source inventory with Python regex remains inappropriate; use compiler APIs for Linux IR and structured data for reports. This repair changes neither Linux semantics nor stock verifier authority, and supplies no runtime performance gain. Requiring historical provenance lists for every new kernel image would add a separate, unjustified admission condition.

## Decision and rule location

The historical report reader retained both formats and explicit parse failures. Its native-package evidence bindings were later removed as [the archived STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) explains. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures and C++ product compilation; [Design measurement](../../docs/design.md) owns actual comparable counts. Current report failures should remain unknown rather than silently reducing the claim.

## Notice it early

Change one status-column name in an otherwise valid report and check that the reader reports unsupported input. Compare tables discovered, parsed and summarized; distinguish a real empty set from failed parsing.

## An aggregate summary is not another guest, October 17

The [EV retained-state report](../../experiments/eval/coverage/catalog-state-analysis.md)
first replays successfully before saving its own root summary. A subsequent
recursive summary glob includes that aggregate as a guest and raises ValueError;
the dependent JSON comparison then reads an empty output. Exclude the known
root aggregate, preserving discovery of all eight actual guest summaries.
All 13 CSVs and the primary summary reproduce exactly without another KVM run.
The initial reader and tool-returned diagnostic remain in
`results/ev-eval-20261017-37/`; neither host extraction failure changes the
completed guest outcomes or supplies admission/execution credit.


The [October19 numeric-entry differential/CSVs](../experiments/v-verifier/INFERRED-NUMERIC-REGRESSIONS-20261019/analysis.md) records a loud schema failure after successful KVM execution:the shared report mistook four-column stat output for assertion rows andrequired the file-size column tobe1. The generic report now has an explicit bytes mode,which compares every window byte-for-byte with the native reference andrequires successful exit status. Existing assertion-row mode retains its checks. Sixteen host report tests retain changed-byte andnonzero-status refusals,plus binary output;the saved KVM pair re-extracts without a rerun. Output equality remains distinct from execution:768 sampled calls witness one compiled target,while the other linked body has0 sampled calls.

The [October27 V repeated-switch run/CSVs](../../experiments/v-linking/repeated-scale-20261027/analysis.md) finds five earlier F1 extracts with a mountinfo row in place of their six-column header. The scratch extractor reused its header variable for split mount fields, then rewrote the final table with that value. All data rows still have six columns. Replacing only the first line restores section/cohort/metric/value/unit/detail, and every data row compares unchanged; raw KVM outputs remain in their original result directories, and the prior malformed CSVs are saved under results/v-repeated-scale-20261027/header-repair/. The new extractor keeps the output header separate and reads back all CSV row widths. This is a report repair, with no new guest, function admission or changed execution count attributed to it.

The [October27 V perf-event BPF readback/CSVs](../../experiments/v-linking/perf-bpf-execution-20261027/analysis.md) stops at FileNotFoundError after assuming each F1 stdout file has a matching stderr file. Native execution has separate stderr, while F1 redirects only stdout and combines foreground diagnostics in controller.log. All 33 callback-count pairs are present. The shared reader retains the native record separately and joins the combined records to the 33 ordered, successful foreground jobs; missing records, failed jobs and reordered jobs refuse. A twelve-window control preserves numeric order past workload9, and all four new controls pass. The failed extractor/log remain in results/v-perf-bpf-execution-20261027/host-reader-stderr/. The corrected reader reproduces the saved table without another KVM run or any new execution credit.
