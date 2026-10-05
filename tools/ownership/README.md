# E2 LLVM ownership analysis

`ir_pass.cpp` is a new pass-manager plugin loaded by Clang with
`-fpass-plugin` during ordinary kernel Kbuild. It records typed GEP/TBAA
fields, exact loads/stores, AA may-alias candidates, MemorySSA use/def,
pointer escapes, helper may-modref, direct call edges, candidate lock/RCU
scopes, and constant operation-table slots. `scale_report.py` slices those IR
records for the object catalog in `OBJECTS`; it does not parse C source.
Pointer store/reload forwarding requires AA must-alias slots and stops at
possible modifications, including atomics and memory intrinsics. Run
`python3 tools/ownership/test_forward_ir.py <ownership.so>` to check that
may-alias reloads and overwritten slots cannot create exact field evidence.

Build the plugin with `sh tools/ownership/build-ir-pass.sh /tmp/ownership.so`.
The small fixture runs with `python3 tools/ownership/test_ir.py
/tmp/ownership.so`. For a configured pinned kernel build, pass
`KCFLAGS=-fpass-plugin=/tmp/ownership.so` and
`E2_OWNERSHIP_DIR=/absolute/raw/dir` to Kbuild, then run
`python3 tools/ownership/scale_report.py /absolute/raw/dir
experiments/e2-ownership/scale`. The phase 3 run used an archive of the parent
gitlink and `LLVM=1`, `nice -n 10`, `-j6`; the exact config and build log are
under `results/e2-scale-20261001/`.

Each `<object>.tsv` row is an **exact IR memory operation** on a core struct
inside its owner module or a private struct outside it. `may_alias_candidates`
in `summary.tsv` are excluded from crossing counts. A candidate lock/RCU
scope means acquire dominance, release postdominance, and AA must-alias of
their lock operands were observed. Interprocedural scope and the correctness
of a future transaction are not established. File/dir variants may include the same helper and must
not be summed as independent unique operations. A missing table means its
initializer was in another object or was supplied as a pointer at runtime.
`functions_with_indirect_calls` counts owner functions that still have an
unresolved indirect call, separate from constant ops-table slot resolution.
`candidate_scope_share` is the fraction of exact crossings with any
candidate lock or RCU scope; it is not a synchronization proof.

## Contract consumed by lane Z

`experiments/e2-ownership/contract.yaml` keeps schema `e2-draft-1`.
Top-level keys are `version`, `evidence`, and `transaction_families`.
Each family name is a stable transaction identifier and has:

| Key | Meaning |
|---|---|
| `exact_ir_operations` | Static exact IR operation count used to motivate grouping, not a call budget. |
| `state` | Fields the transaction must coordinate. |
| `calls` | Proposed typed handle calls; names are a contract skeleton. |
| `invariant` | Required atomic state relation to preserve. |
| `synchronization` | Candidate scope or unresolved obligation, when supplied. |

Consumers should treat this as a proposal, not generated component code.
Phase 3 retains the existing file and version unchanged; its per-object TSVs
use `transaction_family` names for exploratory grouping. A future contract
extension should add families without changing the meaning of existing keys.

The optional `E2_INSTRUMENT=1` environment setting inserts ftrace counting
calls at selected exact crossing IR operations. `run-kvm.sh` boots the image
with four vCPUs and parses the guest trace via `parse_trace.py`; phase 3's
raw run and committed count tables are named in the experiment README.

`sync_static.py` reads the pass's `mustlock`, `callmust`, and `function`
records. Its must analysis intersects predecessor locksets and known direct
caller contexts. `parse_sync_trace.py` reconstructs per-task lock instances
from guest lockdep tracepoints and records RCU/IRQ/preemption observations.
`compare_sync.py` joins those views at exact source/IR site IDs. Agreement is
reported by owner/core/RCU side; instance-level protection and lifetime are
separate obligations, so agreement is not a proof of a safe boundary call.

`E2_SYNC_INSTRUMENT=1` adds each exact access's field pointer, byte offset,
and struct size to the trace, including private pipe/eventfd fields in their
owner files. `parse_sync_trace.py` uses lockdep addresses to test whether a
held lock lies inside that same object instance. `focused_sync.py` writes
private-state field and site TSVs; the site view includes inlined headers and
must use IR from the **same Kbuild config** as the guest because lockdep can
change struct offsets. The optional `sync-cutover.yaml` is a reviewed
sync/lifetime proposal for pipe and eventfd, not a change to lane Z's stable
`contract.yaml` (`e2-draft-1`) schema.

## Whole-IR bulk memory accesses

With `E2_WHOLE_IR=1`, the pass also emits `bulk_access` records for LLVM
memcpy, memmove and memset intrinsics. A constant, nonzero byte range must
overlap a member span in a known struct GEP layout, with the same pointer
base and constant offsets; AA may-alias alone is insufficient. Memcpy/memmove destinations
write fields and sources read fields; memset only writes. Partial overlaps
are field accesses. Unknown lengths, zero lengths, ranges that overflow and
unrelated bases do not establish exact accesses. This does not infer types
for opaque objects without field GEPs or follow dynamic array indices.

The record retains the operation, range start/length and field start/size.
`tools/componentizer/discovery/discover.cpp` resolves the fields against BTF
and includes these accesses in candidate ownership and read/write version
sets. `bulk-accesses.tsv` is generated evidence, not a synchronization or
exclusive-ownership proof. Run `python3 tools/ownership/test_bulk_ir.py
<plugin.so>` to check source/destination direction, partial fields and
range boundaries. Ordinary E2 instrumentation is unchanged.
