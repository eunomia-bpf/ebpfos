# Rebuild derived indices before storing retry state

The new compiler question uses `trace_pid_list_is_set`, recorded as loop_bound
on 841 overlapping BusyBox paths in WK worklist `184705Z`. WK STATUS's current
blockers/next layer and existing prototype READMEs were checked first. Its
two basic cuts are already measured; this experiment changes only placement
of pure setup expressions before the generic cut, without recounting admission.

The original eight integer/GEP operations in `.bb.1` derive an upper-slot
address, second-level index and low-bit index from captured list/PID. C++
rebuilds their expression DAGs at the original consumers `.bb.4/.5/.6`,
retaining types, flags, constants and captured operands. It excludes memory,
calls, side effects and nondeterministic `freeze`. The original NULL/PID
range guard remains. No source read, barrier, comparison or retry changes.
The generic cut then carries captured inputs rather than three derived
values: record 160->136 bytes, fourteen->eleven saved cells. The README and
[saved-state.csv](saved-state.csv) give the exact old/new word mapping.

Both cuts remain `.bb.7 -> .bb.2` after unequal validation and `.bb.3 -> .bb.3`
when a repeated counter stays odd. Source predecessor copies still finish
before pending: return PHI 17->18 becomes 14->15; repeated sequence 12->16
becomes 9->13. Phase 1 resamples sequence and lookup levels; phase 2 samples
the next counter, preserving the source barrier and delaying lookup until
even. The first odd read does not take an inner cut. Rebuilt expressions
use captured inputs, never current source memory or entry argument reloads.

Raw roots, all compressed, are
`results/proto-pid-rematerialize-20261014-preflight/`, `-preflight-02/`,
`-01/` and `-preflight-03/`. The first preparation extracts only this leaf
from canonical IR in place and emits every form. The second uses fixed
insertion anchors instead of generated-name ordering, with identical emitted
sections. The first KVM pair and source-state report pass in `-01/`.
The final host preparation narrows eligibility to deterministic integer
operations/casts and GEP; all actual operations qualify and every native,
observed-native and BPF executable section matches the KVM inputs. Both
successful report versions are retained; no failed guest or report is omitted.
Final construction files are frozen in `-preflight-03/`; final report source
and log are in `-01/`. Selected source IR, the existing assembly plugin,
objects, exact commands, KVM serial/results, native oracle and all returned
records remain compressed. Double `.gz.gz` payloads need two decompressions.

Separate four-vCPU, 1-GiB KVM boots use Linux 7.1.8 #6, Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
The image includes the approved generic checker extensions; limits/analyses
are unchanged. LLVM/BPF is 18.1.3/v3. This recipe differs from historical WK
and the earlier prototype. The uncut fixture rejects as an infinite loop
at instruction 39 / 202 processed. Both step and reader have actual named
independent success at the unchanged 1,000,000 processed-instruction limit.

All 1,594 native histories, 3,188 stable original calls and 3,188 BPF
comparisons agree, zero errors. Both forms preserve 124,124 ordered reads,
final inputs and writer state. Each has 35,470 pending returns: 4,238 outer
validation retries and 31,232 odd polls, maximum 135. All 74,128 finite-case
snapshots match independent source-based models of 128 backing words and
sixteen controls. The model follows native read histories and the source's
predecessor stores, not emitted IR. All 37,064 corresponding records also
match under the layout mapping. Completed/invalid re-entry preserves every
byte. Separate BPF-only permanent-odd controls stay pending for 64 entries /
65 reads and preserve the sentinel; these provide no native terminating
answer or general liveness proof.

The record shrinks 24 bytes. IR record load/store sites fall 29/22->25/19;
BPF slots 471->465, JIT bytes 2181->2131 and proof work 1771->1765. Total/peak
states stay 81/67. Step stack remains zero and reader stack 80 bytes. The
fixed diagnostic map remains 115840 bytes, so no map-allocation saving is
claimed. Rebuilding cheap expressions can reduce state and code here, but
it repeats arithmetic after retries; runtime cycles were not measured.

The finite histories are preservation evidence, not proof for every source
behavior. Private object typing/lifetime, writer synchronization, alias/effect
inference and compiled runtime resumption remain open. No new KOperation,
native entry, product/kernel change or whole-image batch. Python only
orchestrates/reports; C++ transforms LLVM and controls libbpf. Canonical IR,
BTF and images are not copied. All selected workspaces are removed; no workstream
build tree exists. [Measurements](measurements.csv), [expressions](rematerialized.csv),
[boundaries](boundaries.csv), [record audit](record-audit.csv),
[code controls](code-control.csv) and [attempts](attempts.csv) accompany
[extract.py](extract.py); each CSV is below 1 MB.
