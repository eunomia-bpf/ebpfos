# AUDIT design and procedure review — 2026-10-31

This is the initial inspection, before approvals. Subsequent repairs and remaining work are in the [current disposition](disposition.csv) and handoff.

## Question

Which current product paths and workstream procedures conflict with the approved design and lead to failures, repeated work or confusion? Findings are proposals for maintainer review, not permission to change code.

## Setup

Read CONTRIBUTING.md, its lessons index, the requested design files, measurement rules, current implementation plan and code map. Inspected the shared main checkout, including pending edits; another workstream may change the inspected code after this pass. The raw source excerpts record the inspected parent and kernel revisions, but the working files are not claimed to equal those revisions.

No kernel was built. No guest was booted and no workload was executed in KVM. The kernel submodule was inspected as source. Host controls used clang-18 and the existing `tools.aot.bind_koperations.relocate` and `tools.aot.constant_pools.pool` functions. Their small assembly/C inputs and outputs remain in the single build directory `/workspaces/AUDIT-inputs/build`. Raw output remains under `results/audit-20261031/`. No coverage command was run.

The live review queue is `/workspaces/.state/notes/AUDIT/review/candidates.csv`. [Candidates](candidates.csv) is the report snapshot, with the code behavior, governing quotation, consequence and proposed repair for each ID. Priorities are qualitative; no whole-image impact was measured.

## Results

| ID | Finding | Evidence and result |
|---|---|---|
| AUDIT-001 | Python changes emitted BPF instructions to rebind KOperation IDs and payloads. Current measurement input recipes call this path. | Direct host control confirms executable bytes change after backend emission. |
| AUDIT-002 | Python generates BTF pool descriptions and tags in emitted BPF objects. | Direct host control confirms BTF changes; executable bytes remain equal. This is distinct from instruction rewriting. |
| AUDIT-003 | Shared test helpers compile live source/header edits into mutable shared output paths. | Source confirms live-checkout inputs and shared output names. This establishes exposure to unfinished edits, not attribution of a particular failed test. |
| AUDIT-004 | Whole-source extraction and unchanged-unit reuse are already UNITS work. | Driver disables its runner cache; UNITS task records the memory problem. Pending unit-extraction improvements were observed and are not pronounced failures here. No duplicate implementation proposed. |
| AUDIT-005 | Default kernel and library build paths are shared and kernel recipes reset configuration. | Makefile and script inspection confirm the shared paths and unconditional configuration steps. Concurrent corruption was not reproduced. |
| AUDIT-006 | MEASURE prompt contains an obsolete branch task and also prohibits its own measurement duty. | Current prompt inspected. Only the maintainer should repair the external task text. |
| AUDIT-007 | Current TODO and attribution retain old totals and retired workstream names. | `running_coverage.owner` routes failures to historical owners; current TODO copies historical coverage. Historical evidence should remain available in its existing reports. |
| AUDIT-008 | Optional native relinker rewrites initcall selectors using regex and symbol names. | Caller and helper inspected. SECTION owns interpretation/placement; AUDIT changes neither. |
| AUDIT-009 | Reusable source files are symlinks into scratch. | Source producer creates units under `/var/tmp` and links retained `source.bc` to them. Cleanup can break the links; no destructive cleanup was performed. Coordinate with UNITS. |
| AUDIT-010 | Standard kernel configuration leaves the design-default per-view mapping disabled. | PTVIEW defaults to `n`, AUTOBIND depends on it, and `configs/ebpfos.config` does not enable it. This is a configuration mismatch, not a demonstrated mapping execution failure. |

The first attempt to import an existing pytest control failed because the default Python lacks pytest. That raw failure is retained. The retry called the existing product functions directly and passed the stated host assertions. It did not install tools, rebuild another workstream's compiler, run the full suite or start KVM.

## Limits

The approved and rejected review files were empty while these findings were collected. No product code, design document, workstream prompt or shared procedure was changed. No candidate is claimed repaired. Focused unit and real KVM acceptance are required before any approved mechanism fix can land; host diagnostics here support only source-level findings.

No new runtime-checked native fallback was established in the inspected paths. Rule resolution, publication checks, object lifetime checks and kernel mapping safety restrictions were not labelled violations merely because they contain checks. Diagnostic selectors and test-only entry builders were not treated as production per-function policy. The audit is not an exhaustive proof of conformance.

## Conclusion

The strongest directly reproduced mismatch is post-codegen Python editing on the current image-preparation path. Generated BTF duplicates compiler responsibilities. Shared mutable builds, scratch-backed inputs, stale task text and obsolete ownership also create concrete routes to repeated work or confusion. Maintainer decisions are required before repairs. Compile/cache changes remain with UNITS, call-boundary changes with VERIFIER and section placement with SECTION.
