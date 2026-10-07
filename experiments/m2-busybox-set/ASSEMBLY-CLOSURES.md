# Assembly bodies and static-call closure accounting

**75/21,462 configured-image functions confirmed closure-complete (0.3495%) in checked private-fixture contexts.** This joins the two population-count bodies to the previous 73-function ledger. There are 39 distinct successful fixture selections, 68,672 paired cases and zero differences. No complete subsystem admission, concurrent switch, kernel-view execution or all-eBPF boot result is added.

## Original assembly, compiler replay and stock admission

P-ASM `a0f086d2` supplies `__sw_hweight32` and `__sw_hweight64` from the configured `arch/x86/lib/hweight.S` object. The original-image MC/object census reports matching instruction bytes and no special-section obligations for both extents. Their original direct caller sets are empty; the census records ten and 72 inline-assembly callers respectively. Those caller ABIs, surrounding instructions and complete contexts are separate obligations.

M2 rebuilt the recorded C++ LLVM MC lifter and component subprogram pass from that commit. With the retained driver and original assembly object, the replayed lifted IR, optimized/final IR, BPF object and lift report are byte-identical to the producer's successful selection. A read-only C++ idiom census of both lifted bodies records no detected blocking idiom, direct callee, indirect site or inline assembly. This is an explicit supplement to the original source census, not inference from the symbol name or a rewritten population-count implementation.

The exact BPF object passed a fresh four-vCPU KVM load on `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`, Linux `7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026`. Function information retains the driver and both assembly bodies. The unchanged stock verifier reports:

```
processed 99 insns (limit 1000000) max_states_per_insn 0 total_states 6 peak_states 6 mark_read 0
```

The source ledger records both bodies in one program and one fixture selection. The driver's two function selectors are two 512-case input groups, not two separately loaded programs. Stock verification of this scalar closure does not establish any original kernel caller or concurrent execution context.

## Separate differential execution and state review

The producer's separately run native Linux oracle links the original configured `.S` object. Its BPF guest runs the translated driver through `BPF_PROG_TEST_RUN`; it does not substitute either helper into native Linux. All 1,024 raw observations match: function/seed, returned population count, untouched word and four value words. Independent report arithmetic reproduces the driver's 64-bit input generation, checks 32/64-bit population counts and checks every answer word. Single-bit, complemented single-bit, zero, all-one and generated inputs are retained.

LLVM/Clang is 18.1.3. The execution guest reports `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC Sat Oct 3 23:25:12 UTC 2026`; its historical image hash was not recorded. A current image-file hash is not substituted for that missing measurement. The exact-object canonical load above is separately recorded. These bounded comparisons are neither an instruction-semantics theorem nor a proof of caller-context equivalence.

## Compiler graph and closure-wide coverage

The [structured graph join](compilation_graph.py) combines the original saved graph with SC's compiler binding graph and the two added assembly definitions. The assembly compiler's whole-module graph preserves every original body's direct edges and indirect/assembly counts. Only its added definitions enter SC's graph, so unresolved binding target markers and candidate target edges survive. The original idiom rows are unchanged; the two new rows come from LLVM objects, not source or IR text parsing.

| First structural barrier | Previous original graph | Joined compiler graph |
| --- | ---: | ---: |
| No available root body | 497 | 495 |
| Closure reaches unavailable body | 13,767 | 8,769 |
| Closure reaches unresolved target | 1,271 | 6,269 |
| Closed direct graph, unverified | 5,854 | 5,854 |
| Confirmed closure-complete | 73 | 75 |

SC's 374 compiler binding nodes are graph obligations, not configured source functions or extra denominator entries. Its target representation moves 4,998 image functions from unavailable-body to unresolved-target obligations, with **zero caller admissions**. The two assembly leaves add two available bodies and scoped admissions; they do not resolve their inline callers. The synthetic static-call fixture in [SC's report](../sc-static-calls/CLOSURE-TEST.md) remains outside configured-source coverage and supplies no live switching proof.

[IDIOMS.md](IDIOMS.md) now uses the joined compiler graph for closure-wide idiom unions, bottom-up dependencies and barriers. Its 5,929 closed direct graphs include 2,672 with no detected idiom; those counts do not imply admission. The conditional greedy gains and one/two-body deficit list are unchanged, with two extra idiom-free leaf graphs. Legacy failure agreement remains 339/367 (92.4%), with 28 disagreements and 438 ambiguous diagnoses; it is not a current load verdict.

[MILESTONE.md](MILESTONE.md) preserves the original-IR/MC candidate rows and adds a separate compiler callback envelope. Binding nodes are excluded from source-function counts but their open targets remain obligations. Original callback-table declarations are retained conservatively; original known-target and MC site inventories cannot be replayed as if lowered call sites were unchanged. Pipes remain the smallest measured full construction/lifecycle candidate in the original MC ranking; every candidate's exact complete closure remains unresolved.

## Switching and views remain open

Population-count leaf admission and static-call selection do not implement compiled quiescence, direct-patch publication, abstract-state migration, callback rebinding, rollback or independent handover. The [switching design](../../docs/idioms/component-switching.md), [formal obligations](../../docs/idioms/switching-preservation.md) and [pipe view census](VIEWS.md) retain those limits. Private object reachability, all-view domain drain and the level-3 shared-state interleaving premise are unproved. Complete subsystem and KVM switching counts remain zero.

## Raw evidence and reproduction

`results/m2-assembly-bindings-round-20261007.tar.gz` retains producer raw serial/verifier output and exact object, frozen C++ compiler sources, replay commands/comparisons, independent case review, fresh canonical load, original/bound/lifted graph inputs, generated reports and ledger snapshots. Original linked IR and images stay canonical. The known persistent `vmlinux` discrepancy is not used to recount the denominator. All compressed payloads are read back and hash-compared before removing M2's expanded output.

Report tools are [assembly_state_review.py](assembly_state_review.py), [compilation_graph.py](compilation_graph.py), `idiom-census.py --compiled-census` and `milestone.py --compiled-census`. Python only orchestrates and reports structured data; C++ LLVM passes/libraries produce and inspect code. All 82 removed product-path Python generators remain absent.

## Correction after typed field target discovery (2026-10-07)

The graph table above records the earlier frozen SC graph. SC `e9099476` restores candidate target dependencies omitted by that graph: 4,945 of its 4,998 unavailable-to-unresolved shifts return to the unavailable-body barrier. M2 reran the join with those typed initializer/store targets, retaining both lifted assembly bodies. Current disjoint classes are 495 unavailable roots, 13,714 reaching unavailable bodies, 1,324 reaching unresolved targets, 5,854 closed unverified graphs and 75 scoped admitted functions. No admission is added or removed. [STATUS.md](STATUS.md), [IDIOMS.md](IDIOMS.md) and the compiler supplement in [MILESTONE.md](MILESTONE.md) use the corrected graph. Original source envelopes, conditional idiom gains and one/two-body deficits are unchanged. This correction supplies no runtime publication or switching evidence. Raw: `results/m2-static-field-correction-20261007.tar.gz`.
