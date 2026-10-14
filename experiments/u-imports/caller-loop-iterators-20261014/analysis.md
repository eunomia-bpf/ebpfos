# Source-bounded caller loops and iterator exit repair

| Group | Size | Result |
|---|---:|---|
| Remaining U admission regressions | 5 | **2 new named bodies and 2 new complete KVM loads** |
| Previously admitted controls | 16 | All 16 complete loads retained |
| WK iterator exit-splitting compiler regressions | 11 | All 11 compile again; new admission not measured |

`hash` and `htab_map_hash` now admit with their real compiled callees. The
previous objects stopped before instruction analysis, without a terminal
verifier diagnostic. The same change lets a representative nested caller
complete 2,048 executions matching separate native Linux. It changes the
representation of a proved loop, preserves source effects and does not raise
any verifier limit.

Raw: `results/u-caller-iterators-20261014/`. The [2,166-row extract](data.csv)
contains all 42 paired group loads, four older allocator controls, 22 compiler
outcomes, selection controls and every native comparison. Original kernel
entries are loaded only; their bodies are not executed by this experiment.

## Generic compiler rule

`SourceLoopIterators` selects a function with one unnested natural loop,
a conditional backedge and an unpredicated constant maximum backedge count
from LLVM ScalarEvolution. It selects large bounds, at least 8,192, when an
actual defined callee anywhere in the caller also contains a loop. A callee
before the caller loop still matters: whole-function callback lowering puts
that prefix call below its callback hierarchy. The selection threshold only
chooses a representation; it never limits source work.

The existing numeric iterator lowering keeps this loop inline. For a maximum
of M backedges, b active bits give M < 2^b. The iterator digits cover at least
2^b successful advances, so a defined source execution leaves before iterator
exhaustion. All source branches, calls, stores and returns remain, including
volatile effects. A static source count supplies this proof without a
progress or nonsynchronization promise. Unknown source counts, short loops,
missing real callee bodies, nested loops and unsupported return shapes retain
their existing representation. No nullability or memory permission is inferred
from the loop count. Iterator calls retain the ordinary context, stack and
resource checks.

A missing unique preheader is created for the selected loop. Analysis is
invalidated even if preheader insertion succeeds but the final lowering
refuses. The final host replay produces the exact same 93 objects/authority
artifacts already loaded or executed in the retained guests.

The shared iterator cleanup originally used `SplitEdge` on a cached exit list.
Parallel switch edges could split the same predecessor twice or pass an
unsupported edge shape to LLVM. The repair deduplicates predecessor/destination
pairs and splits all edges from that predecessor together. LLVM maintains the
exit PHIs; the cleanup destroys each iterator once. A switch-exit counterexample
passes LLVM verification. This repair also covers the newly published eleven
WK compiler losses. Their exact extracted source units are read from existing
CAS blobs; identical early frozen stages precede both arms. The old WK plugin
crashes in all eleven refinements; the candidate emits all eleven objects.
This is compilation recovery, not a restored KVM admission claim.

## Scope and remaining stops

The five admission regressions use the matching `221458Z` prepared source and
real callee graphs, the preceding committed scratch-array compiler as before,
and only the two loop source files changed in the candidate. Exactly five of
21 objects change; all authority tables remain byte-identical. Both arms retain
the same other frozen compiler stages. LLVM is 18.1.3. The L1 KVM image is
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`,
with four CPUs and 1 GiB, unchanged limits. The compiler-crash group instead
uses its exact `025937Z` source units and frozen stages; it is a separate host
comparison.

Three complete loads still reject. `btf_ctx_arg_idx` passes its named body,
then `btf_type_skip_modifiers` reports an infinite loop at 246.
`trace_probe_compare_arg_type` passes its named body, then `strcmp` reports an
infinite loop at 231. `trace_probe_match_command_args` reaches the unchanged
1,000,001 processed-instruction rejection; its named body remains unmeasured.
No absent diagnostic is relabeled as a call-depth rejection. The observed
change in nested callback structure is compiler evidence, not a claim that
this identifies the kernel's earlier silent rejection.

The two current allocator closures remain recorded blockers: nullable
`md_blocks` arithmetic in `pcpu_next_md_free_region`, and the same real
metadata callee in `pcpu_chunk_refresh_hint`. Older retained-prefix controls
were also checked in one KVM guest: the former admits in both arms; the latter
rejects an infinite loop at 42 after 57 processed instructions in both arms.
Those older source preparations differ from the current real-caller closure
and add zero admission credit. They do not supersede WK's current failures.

The nested differential fixture preserves a seven-argument child call, every
call count, the complete accumulated result, a prefix store and adjacent
words. Before rejects loading and executes zero cases. After completes all
2,048, including 8,193 and 16,384 iterations, identically to a separately
booted native Linux image
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Seven selection controls, 33 finite-memory controls, six sequential-loop
controls and the existing callback suite pass. Initial missing-preheader and
parallel-exit compiler failures remain compressed under the raw directory;
they are not verifier outcomes. No raw output is deleted by this step.

The rule is wired into WK's compiler pipeline; containing WK acceptance is
pending. No whole-image batch was run by U. Annotations added: **0**; U total:
**1**. No kernel change, new KOperation or budget change.
