# Sequential scalar call packets exhausted the BPF stack

Compiler-owned argument packets for separate calls need not remain live for the whole caller. Without their real lifetime boundaries, exact-trip unrolling can turn sequential temporary storage into a stack-limit failure even though the source call sequence is unchanged.

## What happened

On 2026-10-10 [5c2a8c44](https://github.com/eunomia-bpf/ebpfos/commit/5c2a8c44) replayed WK's frozen `001808Z` recipe for `show_stat`. Two exact-trip unrolls produced 33 scalar packets, each allocated at entry and retained until exit. Call-scoped LLVM lifetime markers restored emission, with maximum stack offset 384 bytes. The existing ABI suite passed. A 24-call/nested-call control that the old pass failed to emit matched 256 separate native/eBPF four-vCPU KVM results after the correction. Original `show_stat` admission and execution remained unmeasured. Evidence: [U report](../archive/experiments/u-imports/STATUS.md), `results/u-packet-lifetimes-20261010.tar.gz`, retained `summary.json`, and the commit's C++ packet pass and tests.

The same frozen recipe also restores core `event_trace_init_fields`: eleven
packets share a 48-byte area, the complete body reaches an 80-byte stack
offset including its logging path, and code generation emits 221 instructions.
The targeted `perf_event_ksymbol` check remains a stock stack failure: its
source already has overlapping 40-byte record and 512-byte name storage.
Shortening compiler-owned packet lifetimes does not shrink simultaneous
source objects or authorize moving them into shared storage. Both positive
and negative logs are in `results/u-packet-core-replay-20261010.tar.gz`, with
a retained `summary.json`; original-body admission and execution await WK.

The later `bpf_is_state_visited` negative and its distinct measurement trap
are recorded in [module packet counts versus one frame](module-packet-count-versus-frame.md).

The later WK `033216` trial still used the frozen packet plugin (`c9720afb`), so its two stack failures did not test the repair. A two-body host replay with active `035509`’s actual rebuilt recipe (`32997c40` packet plugin) emits both original cached bodies with the same 384/80-byte stack offsets. This is integration/code-generation evidence only; admission and source execution remain unmeasured. Commands, identities and diagnostics: `results/u-packet-wk-integration-20261010.tar.gz`, retained `summary.json`; [two-row extract](../archive/experiments/u-imports/packet-wk-integration-20261010.csv). Check the actual compiler snapshot before calling a later trial a regression.

## Root cause

On 2026-10-10 [936c15ad](https://github.com/eunomia-bpf/ebpfos/commit/936c15ad) adds WK's own partial `035509` rows to the [integration CSV](../archive/experiments/u-imports/packet-wk-integration-20261010.csv): `event_trace_init_fields` emits 221 instructions and `show_stat` 1,061, both with verification pending. This corroborates integration in the active compiler snapshot, rather than a completed admission delta or exclusive attribution to the packet repair.

The packets contained only scalar copies, were read-only/noncaptured by the packed callee and loaded at callee entry, yet lacked the lifetime information that would allow sequential stack reuse. This is distinct from allocating a fixed temporary at a dynamic callsite.

## Options and trade-offs

Keeping every packet live is simple and avoids reuse reasoning, but inflated the frame beyond the studied stock limit. Sharing one unqualified slot would be unsafe across overlapping calls. Emitting start/end markers around each eligible call communicates actual nonoverlap to LLVM, with small compiler effort and no intended extra runtime work. Nested and recursive calls retain their own frames. Source-visible, escaping or writable storage cannot inherit this scalar-only argument. The rule fits [Design P2/P3/P4/P9](../../docs/design.md), with stock limits unchanged; no runtime speedup or full-image admission gain was claimed.

## Decision and rule location

`idioms/scalar_arg_packets.cpp` emits call-scoped lifetime markers for its compiler-owned scalar packets. [Design Compilation](../../docs/design.md) owns faithful ABI lowering; WK must measure the restored original function's admission in its next run.

## Notice it early

Inspect packet count and stack offsets after unrolling, not just each temporary's size. Test sequential, conditional, nested and recursive calls and prove the packet cannot escape before shortening its lifetime.

## Related lessons

[Static helper scratch](static-helper-scratch-allocation.md), [BPF call ABI](bpf-call-abi.md), [call-live spills](px2-call-live-value-spills.md), [stack boundary diagnostics](px2-stack-diagnostic-boundary.md).

The [native scalar-tail rule/CSV](../../experiments/v-verifier/NATIVE-REGISTER-PACKETS-20261014.md) applies the same call-scoped lifetime to packets sent to generated native C entries. The wrapper only reads scalar cells and passes integer values onward, so the packet ends immediately after its call. Pointer tails and tail argument contracts refuse; first-four contracts remain in place. The complete27 regression roots and the4,096-record separate-native comparison use this rule. Source and failed attempts remain in `results/v-native-register-packets-20261014/`.


## Independent compiled-provider packets, 2026-10-15

The [compiled-unit packet repair/CSVs](../archive/experiments/sc-static-calls/PACKET-IMPORTS-20261015.md) recovers six scheduler callers/ten calls and the remaining hrtimer regression without erasing the packet marker or reconstructing a pointer from integers. Compare complete retained original source graphs, then forward only exact SSA values from private, fully initialized packets; pointer cells require their original `ptrtoint` operand. Captures, ambiguous stores, runtime address escapes and changed contracts refuse. The actual typed provider still faces its normal memory/verifier checks. Rebuilding its declaration must clear definition-only `DIFlagAllCallsDescribed`; retaining that flag failed LLVM verification before codegen. The69 controls and3,096 host pairs are diagnostics, not admissions.

WK's `input_ir_hash` identifies pre-lowering IR, not the separately compiled terminal unit. Following the completed161029 cache recipe chain to its `lower/loop-checks` output recovered all35 scoped terminal products by exact SHA; inspecting the initial blob alone would have missed the real packet/register mismatch. All25 scheduler ABI-stop pairs were checked, with15 other refusals retained and four prior joins byte-identical. Raw commands, failed compiler/debug-declaration preparations and full recipe chains remain in `results/sc-compiled-frontier-20261015/`.


## Compiled-provider packet layouts, October15

The [packet-layout repair/CSVs](../archive/experiments/sc-static-calls/LAYOUT-IMPORTS-20261015.md) checks all three remaining scheduler layout pairs with one source-indexed reconstruction/repacking mechanism. Two caller/provider products emit BPF without changing provider bodies; all29 previous joins remain byte-identical across34 pairs. Require retained address-word member types before treating pointer slots as representations, and never move pointer bits into scalar registers. Recreate each packet at its call and widen the call's argument-memory read effect; preserving an obsolete `memory(none)` would let optimization discard its initialized words.83 controls/8,224 native host comparisons include pure-call optimization, argument side effects and sequential packet lifetimes. Source projection remains separate: `entity_lag` has physical slot3 but only three retained source arguments, so its field mapping stays refused. Full prototypes alone cannot supply an absent source position. The LLVM18 preparation also found `DITypeRefArray` has `size()` but no `empty()`; the initial compiler failure is retained with all controls in `results/sc-packet-layouts-20261015/`. The C++ import rule remains in `component_link/packet_import.h`; no verifier or budget changes, KVM or admission claim follows.


## Narrow input promises after packet recovery, October16

The [15-caller scheduler check/CSVs](../archive/experiments/sc-static-calls/PACKET-EXTENSIONS-20261016.md) reproduces one shared `__sched_setscheduler` join failure: packet-selected booleans retained `zeroext`, while the independent BPF global normalized its inputs without that precondition. The source-indexed packet proof now applies the existing one-way narrow-input rule before comparing physical slots; native/opposite/new extension requirements, result contracts and private SSA pointer proofs remain. All15 callers plus the actual provider join, six direct calls restore and the provider's LLVM body is unchanged;31,287 host pairs and164 controls supply no KVM/admission credit. The first old layout harness run expected two historical comparator refusals that the current baseline already repairs; the scoped replay changes only those two expected comparator outcomes. Raw also retains LLVM18 diagnostic `AttributeSet::print` failure (`getAsString` is supported) and the initial linker failure without `ownership/btf_model.cpp`; both corrected builds are recorded in `results/sc-packet-extensions-20261016/`.


## Folded NULL packet words, October16

The [SC VFS packet check/CSVs](../archive/experiments/sc-static-calls/PACKET-NULL-IMPORTS-20261016.md) ranks219 ABI stops:122 share cleanup_group_ids. Two of its three real callers store literal zero because LLVM folded ptrtoint(NULL), leaving no PtrToIntInst to recover. On integral BPF address-space-zero pointers, recover only NULL;nonzero/dynamic words still require the original typed SSA pointer and every source/transport/private-packet check. Both saved callers now join;the provider and prior live caller join are unchanged.25 NULL/69 prior controls and11,288 host comparisons pass;original admissions await WK. The initial live-caller body comparison used its raw packet form rather than its already normalized baseline join and correctly differed;the corrected comparison uses before/after joined products. Both receipts remain compressed in results/sc-vfs-unit-abi-20261016/.


## Opaque pointer transport, October16

The [SC opaque-packet check/CSVs](../archive/experiments/sc-static-calls/OPAQUE-PACKET-IMPORTS-20261016.md) advances9 saved caller interfaces at3 symbols accounting for91 WK first-stop routes,including generic_permission's84. Its unchanged mnt_idmap pointer has the same retained incomplete declaration on both sides;packet forwarding needs that identity,not an invented record layout. Require identical opaque nodes in both original/transport graphs,retain full known-layout checks,and reject opaque values by value. All32 joins retain prior successes;118 controls/19,480 host comparisons pass;admissions await WK. The first ordinary-call control retained a stale packet marker;removing its whole attribute-group line corrected a subsequent LLVM parser error. The old NULL comparator also expected a refusal already repaired in the baseline. A header-restoration/build overlap invalidated an initial diagnostic build;the final build is sequential and all final checks use it. Initial and corrected receipts remain compressed in results/sc-opaque-packet-20261016/.


## Constant pointer operands, October16

The [SC constant-packet check/CSVs](../archive/experiments/sc-static-calls/CONSTANT-PACKET-IMPORTS-20261016.md) finds freeze_super's remaining packet word is ptrtoint of a constant string symbol. PtrToIntInst misses that expression;LLVM's PtrToIntOperator covers both forms and retains the exact original pointer. Apply the same proof to restoration and repacking without reconstructing integers or changing source/transport/layout checks. One actual caller now joins in both orders;all32 comparisons lose0 prior joins.140 controls/27,672 host comparisons pass;admissions await WK. The initial alias positive reaches the separate “alias needs compiled definition” refusal after forwarding;the corrected control retains that refusal rather than relaxing alias ownership. Stored pollwake callbacks likewise keep their incompatible-publication-ABI refusal. Initial/corrected evidence remains compressed in results/sc-packet-frontier-20261016/.


## Private packet calls versus exported C registers, October16

The [four-caller scheduler readback/CSVs](../archive/experiments/sc-static-calls/PACKET-CONVENTIONS-20261016.md) reproduces eight `vruntime_eligible` joins where LLVM selected fastcc for the private packet call but the independently compiled BPF provider exports C registers. Changing convention alone would preserve the wrong argument roles. First prove both retained source conventions are ordinary C and apply the complete private-packet/SSA-pointer reconstruction;then create the actual provider convention on both declaration and calls. The same generic proof covers ordinary-to-packet and differing packet layouts. Native/reverse/non-C conventions and unknown pointer words still refuse. Four actual pairs join in both orders,emit BPF and retain the provider body;45 controls/5,382 host result/store pairs establish no KVM admission or execution. Initial builds lacked the retained tree's libbpf headers;freezing tools/lib and tools/include corrects both. Initial real-library audits used canonical source BTF and therefore lacked runtime instruction bindings;the matching native ELF makes all4 audits pass. Both failed preparations remain compressed in `results/sc-packet-conventions-20261016/`.


## Native register entries with retained private storage, October17

The [RT four-root class/CSVs](../../experiments/rt-live/packet-registers-analysis.md)
finds that register restoration's compiler_packet_remains gate conflated full
SROA elimination with public ABI compatibility. All4 complete native/source
contracts already match;three source bodies retain their readonly argument
packet through a synchronous loop callback,and one keeps an opaque readonly
consumer. Inline the original body into the native C-register entry,retain
all typed stores/consumers and ordinary function lifetime,and report remaining
private allocations rather than using elimination as an admission prerequisite.
This grants no permission to escape pointers,share scratch or shorten source
lifetimes:the unchanged verifier still checks all emitted memory/context paths.
Ten compiler controls/8643 host result/state pairs pass. Real normal/failure KVM
admits/links3 new graphs,reaches342/restores342 with7140 matching byte checks;
the fourth retains its scalar/void-result refusal before body checking. No
verifier/JIT/budget change,new timing sample,hot instruction reduction or
individual-function equivalence is claimed. Full graph readback exposes the
remaining packet/context,loop transport and readonly-helper costs;root-only
instruction counts would conceal that outlined work.

## Private packets at a checked native import, October17

The [RT eight-offer runtime check/CSVs](../../experiments/rt-live/cpu-offers-analysis.md) reproduces two native-call refusals: the exported call passes a private packet address where the real C kfunc expects the queue pointer stored in it. Reuse the private-slot proof, require the exact current native prototype/source layout/witness, and forward only the original SSA pointer or literal NULL. Unique stores may dominate across the intervening NULL-guard block; every other reader, capture or ambiguous write still refuses. Native contracts remain checked, and no integer address is reconstructed. Ordinary SROA removes one8-byte packet/two BPF instructions from each root. Thirty-two actual-module controls pass; same-header paired outputs reproduce the measured baseline, and final guards emit identical tested graphs.

Own separate before/after native/normal/forced-failure KVM triplets move linked scheduler259→261 and total362→364. Both new entries share the next journal and restore with all residents; kick_process keeps its trusted-pointer refusal. Source own-admission credit stays with WK; BusyBox membership stays134 and neither new statistics-entry hit nor individual state differential/per-call cost is measured. Full JIT/native instruction readback retains the remaining CPU-boundary, NULL-check, frame and assembly-transport instructions; no speedup from previously rejected code is claimed. Existing CONTRIBUTING.md/design own safety/evidence; no verifier, JIT, budget or KOperation change.
