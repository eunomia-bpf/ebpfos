# C++ provider target handoff (2026-10-05)

`cut_authority.cpp --provider-targets` reads a previous stock-verifier
coverage table and the C++ split's binding table. It emits exact-name
`id/callee` targets only when the provider both compiled and verified, and
the root has an import or source fallback to that provider. The C++ splitter
consumes this table through its existing provider-target option. No removed
Python generator participates.

The unified orchestrator performs a provisional native cut, applies C++
native authority, then asks the C++ tool for provider targets from the
authoritative binding table and prior admission coverage. It considers only
roots whose authoritative cut emitted a unit, then recuts with those targets.
This binds an admitted provider's source body into the importer for a fresh
compiler and verifier decision; the prior admission alone does not admit the
combined program.

On the recorded matching-image `u-audit` coverage and a partial diagnostic
binding table, the tool found **222 admitted providers and 111 target edges**.
A focused unified extraction of cohort root `vma_set_page_prot` emitted target
`12015/vma_wants_writenotify` and recorded that edge as `compiled_export` in
the final bindings. The LLVM cut fixture passed with the generated table,
including duplicate-edge removal and exclusion of a source-less unavailable
edge. Raw outputs: `results/u-provider-cpp-20261005/`; compiler work:
`.build/u-provider-cpp/`.

The full 1,031-root provisional cut found **823 provider target edges** from
those same 222 recorded admissions. The final raw-tracepoint authority cut
recorded **337 `compiled_export` bindings**; 25 edges occur in 24 units that
survived extraction. Both the previous cut and provider cut emitted 188 units;
843 roots still stopped at unavailable native imports. A paired build of the
24 affected surviving units yielded **0/24 BPF objects before and after**:
23 still stopped at entry shape and one at lowering. The other units were
unchanged, so the canonical compiled count stays **13/1,031, delta 0**.

No guest image or BPF object changed admission in this step. Stock-verifier
admission and composed BusyBox execution remain unmeasured in the unified
pipeline. Historical exact-image cut admission is a separate 891 compiled /
224 admitted result. Arena compatibility provides isolation, not
verification.

## Direct guest coverage input

The recorded guest reload table has `function` and `verified` but no
`bpf_codegen` column. The C++ target generator previously rejected that
table, even though `verified=pass` means an object was built and loaded. Both
the generator and splitter now accept this guest form; a combined compiler
table still requires `bpf_codegen=pass` as well. The LLVM fixture passes both
formats through target emission and the cut.

Against the recorded guest table, the generator reads **224 admitted
providers** and emits **111 edges** on the partial feedback bindings, versus
222 providers and the same 111 edges from the older combined coverage. The
two additional admissions are `arch_align_stack` and
`randomize_stack_top`; neither has an edge in that partial table. On the
full authoritative cut binding table, it sees 4,986 candidate edges,
including source fallbacks unavailable to the provisional frontier. Restricting
to its emitted units gives **32 edges**, seven more than the earlier
provider-first cut found in surviving units. A focused recut of
`atime_needs_update` binds newly exposed `timestamp_truncate` as
`compiled_export`; its BPF build still fails at the unchanged scalar slot
entry. The six roots containing the seven new edges all had that entry-shape
failure in the recorded baseline. These are host decisions only: the current
canonical compiler count remains 13/1,031, and unified admission/composed
execution remain unmeasured. Raw tables and focused run:
`results/u-provider-guest-table-20261005/`.

## Direct stock-load feedback

The C++ splitter and authority tool now also read the loader's direct
`function/accepted` TSV. `accepted=1` is a real stock-verifier guest verdict;
it needs no Python coverage conversion. The LLVM cut fixture exercises both
readers. On the matching-image a306 load table, 17 accepted providers produce
50 exact target edges. None of the five roots whose first diagnostic is
`too many different kernel function calls` has an accepted-provider edge, so
those five programs remain above the unchanged verifier limit after this
provider set is bound. This is a static edge comparison, not a fresh guest
admission count. The next full round must measure any newly affected roots.
Raw stock verdict, target and limit-root tables:
`results/u-provider-stock-20261005.tar.gz`.
