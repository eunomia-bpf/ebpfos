# Loader composition and lifecycle report

Question: which obligations left as model/component premises can a standalone
reader discharge from the real version package and current binding state?

Setup: will's single checkout, existing standalone source-effects reader and
C++ differential comparator; small package/state fixtures. Jobs 1165 and 1166
ran committed code corresponding to `6ad8c19f60` before its publication rebase.
No kernel, Native or AOT image was compiled or run. There is no guest or KVM
result in this report. The existing source controls compile host C fixtures
to LLVM IR; they do not build an image or component for publication.

| Run | Result | Evidence |
|---|---|---|
| 1165 / small packages and real CLI | 35/35 host controls pass, rc0 | `results/loader-obligations/controls-01/results.csv`; queue trial `1795344279010559414` |
| 1166 / existing source effects | 18/18 host controls pass, rc0 | `results/loader-obligations/source-controls-01/results.csv`; queue trial `1795344279743799270` |
| 1167 / recursive providers and producer-entry correspondence | 41/41 host controls pass, rc0 | `results/loader-obligations/controls-02/results.csv`; queue trial `1795344477129670717`, on `fbafa9bf22` |
| 1168 / final small packages including differential-source CLI | 43/43 host controls pass, rc0 | `results/loader-obligations/controls-03/results.csv`; queue trial `1795344553644964906`, on `ce5a0e0f89` |
| 1169 / declared image contracts for new components | 49/49 host controls pass, rc0 | `results/loader-obligations/controls-04/results.csv`; queue trial `1795348027835438856`, on `1bd5de0a1e`; make preview and worker CC/LD/AR each 0/0/0 |

The complete fixture has ten conditional discharged rows. A bare producer
map without scope/current-state facts has ten open rows and exits zero.
Controls exercise distinct missing/mismatching premises: stale snapshot,
callee/type/scope, changed or missing source effects, authority and field
contracts, layouts, verified policy, captured decisions, suspended frames,
provider dependency order, saved inverse, retained providers and entry holes.
These numbers count host controls, not real component obligations or kernel
coverage. The six measurement definitions are unchanged.

The implementation extends the existing `obligations.py` entry point with
`--package` and `--state`. Additional evidence evaluation lives beside it in
`loader.py`; the format and sufficient cases are in `loader.md`. It reuses
the existing source-pair analysis rather than interpreting LLVM IR in Python.
The original config mode remains available. Neither mode is connected to
image-link, tree.mk, perf.mk, the queue, the kernel or loader admission.

Limits: the tool does not obtain a locked live snapshot, prove extraction
faithfulness or instantiate all four model histories. Complete inventories,
field/value summaries, ownership, alias freedom and contracts are supplied
inputs. It reports their consequences conditionally. Equal snapshot numbers
cannot prevent a later race. Unknown suspended/deferred references stay open.
Independent finite field-value contracts are supported; correlated/unbounded
state invariants and correctness of changed-layout migrations remain open.
Saved inverse residency is distinguished from old-state acceptance. Merely
naming a mechanism or reverse function discharges neither lifecycle safety
nor migration correctness.

The first real-version reports are now published under retained-20261122:
case2's five changed versions on Native/AOT, 10 reports and 100 open rows with
0 discharged. Their original normal-load cohort captured no coherent binding
state or complete lifecycle/source inventories. The per-version table and
evidence boundary are in that report's analysis and version-summary.csv.
Reports for the remaining requested versions are still pending. The handoff
is the command and requested version identities in `config.json`,
with full input schema in `loader.md`. USECASE runs the tool manually on the
whole ext4/virtio-net upstream candidates, M10's four components and case
study 2's five versions, then commits per-version reports. Unknown inventory
rows remain open; historical verdict-only reports are not substituted for
these current-image reports. The paper and frozen design are unchanged.

Conclusion: the host control step passes and the report interface is
available. Real per-version discharged/open totals require USECASE's actual
package/state reports. Follow-up source inspection added transitive provider
closure and producer-entry correspondence controls, passed in job 1167.
Job 1168 also passed missing-state reporting and the new binding-mode CLI's
route through the existing real reader/comparator, using committed read-only
LLVM IR without compilation. Job 1169 extends those controls for the new
component's declared image effect and invariant contracts. The same source
reader/comparator runs with the image contract as its reference and the
candidate as the proposal; each actual predecessor remains an independent
comparison. Missing/foreign-scope/incomplete contracts, omitted peers and
shared values beyond the image invariant stay open. Ownership comes from the
image contract, independently of the candidate's proposed address list.
Final control populations are 49 small-package
controls and the 18 existing source controls; repeated intermediate controls
are not extra independent behaviors. The real-version handoff is recorded in
`coordination.md`; the remaining input is USECASE's real package/state reports.
The updated paper todo item 14 is complete at published `eda7f0eae7` (tested
before publication rebase as `1bd5de0a1e`; loader/test/Makefile contents match).
Item 15 adds the
fixed map_create packages to the handoff and remains open for actual per-version
results. Its authorized Changed versions paragraph records tool scope and host
evidence using numbers.tex macros, with a focused todo for the real-version
rows. Other paper paragraphs and frozen artifacts/settings stay as published.
The current handoff also corrects the case-study-2 population: the five
injected filemap versions are memerr, scalar, frame-overrun, uninit-slot and
logic, with exact jobs/trials/producer maps read from the retained requests in
experiments/perf/attribution/post-filesystems-20261121.json. The historical
beneficial syscall candidates in the original task-3 report are separate
evidence; their old verified verdicts do not stand for these five versions.

The M10 portion subsequently arrived in `0ca5d63d51`: sixteen reports for four
actual retained candidates across Native/AOT and left/right descriptions,
0 discharged / 160 open rows. Each component/image/scope description is 0/10;
the per-component table and per-description CSV are under m10-20261122. These
reports reference real producer maps and historical AOT observations while
preserving the absence of current complete binding state, including Native
state. The paper's authorized paragraph and macros include both report sets;
the remaining item15 inputs are whole ext4/virtio-net and repaired map_create.

The repaired map_create portion arrived in `ab0c7ea9c3`: two reports from
jobs2039/2040, one per Native/AOT package, each0 discharged/10 open. Both
original JSON reports agree with all20 aggregate CSV rows and the existing
version summary. Actual global entry publication/restoration observations
remain separate from the complete binding-state and source/lifecycle facts
required to discharge the ten obligations. The authorized paper paragraph
and number macros now include this population. Case2, M10 and map_create
together supply28 reports,0 discharged/280 open evidence rows. Item15 remains
open for whole ext4/virtio-net reports. USECASE records the virtio-net
candidate's source-prototype composition failure under
`experiments/final-real-applications/component-preparation-20261123`; that
preparation boundary supplies no completed candidate package to this checker.
